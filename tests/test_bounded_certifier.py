"""Tests of experiments/bounded_certifier.py (Phase 1, Block 9): the shards by a1 sum to the
unsharded bounded run, a deleted shard is recomputed on resume, and the assembler refuses a
missing shard."""
from __future__ import annotations

from fractions import Fraction

import pytest

from core import omega6, omega_k
from experiments import bounded_certifier as bc


@pytest.fixture
def restore(monkeypatch):
    # the script sets the module globals itself; monkeypatch puts them back afterwards
    monkeypatch.setattr(omega6, "ALVO", Fraction(9, 5))
    monkeypatch.setattr(omega6, "SIZE_BOUND", None)
    yield
    omega_k.disable_prime_ledger()


def _run_all(k, E, out):
    a1s, _ = bc.a1_values(k, E)
    return a1s, [bc.run_shard((k, E, a, str(out), False, None)) for a in a1s]


def test_shards_sum_to_the_unsharded_run_at_k8(tmp_path, restore, monkeypatch):
    a1s, res = _run_all(8, 32, tmp_path)
    assert len(a1s) >= 2 and all(r["status"] == "complete" for r in res)
    code, summ = bc.assemble(8, 32, tmp_path)
    assert code == 0 and summ["problems"] == [] and summ["friends"] == []
    monkeypatch.setattr(omega6, "SIZE_BOUND", 10**32)
    st = omega_k.certifica_omega(8, light=True)
    whole = bc.counters(st)
    fb = whole.pop("index_fallbacks")
    got = dict(summ["counters"])
    got.pop("max_claim_bits")
    whole.pop("max_claim_bits")
    assert got == whole
    assert summ["index_fallbacks"] == fb


def test_resume_recomputes_only_a_deleted_shard(tmp_path, restore):
    a1s, _ = _run_all(7, 32, tmp_path)
    victim = bc.shard_path(tmp_path, 7, 32, a1s[0])
    keep = bc.shard_path(tmp_path, 7, 32, a1s[-1])
    before = keep.read_text(encoding="utf-8")
    victim.unlink()
    _, res = _run_all(7, 32, tmp_path)
    assert [r["skipped"] for r in res] == [a != a1s[0] for a in a1s]
    assert victim.exists() and keep.read_text(encoding="utf-8") == before
    assert bc.assemble(7, 32, tmp_path)[0] == 0


def test_the_assembler_refuses_a_missing_or_partial_shard(tmp_path, restore):
    a1s, _ = _run_all(7, 32, tmp_path)
    bc.shard_path(tmp_path, 7, 32, a1s[0]).unlink()
    code, summ = bc.assemble(7, 32, tmp_path)
    assert code == 2 and "a1 values of the root" in summ["problems"][0]
    bc.run_shard((7, 32, a1s[0], str(tmp_path), False, 1))     # stopped after one node
    code, summ = bc.assemble(7, 32, tmp_path)
    assert code == 2 and any("not complete" in p for p in summ["problems"])


def _edit(path, **changes):
    import json
    r = json.loads(path.read_text(encoding="utf-8"))
    r.update(changes)
    path.write_text(json.dumps(r), encoding="utf-8")


def test_the_assembler_checks_the_header_of_every_shard(tmp_path, restore):
    # the file name, the record and the request must agree on k, the bound and a1
    a1s, _ = _run_all(7, 32, tmp_path)
    assert bc.assemble(7, 32, tmp_path)[0] == 0
    first = bc.shard_path(tmp_path, 7, 32, a1s[0])
    for field, value in (("k", 6), ("log10_bound", 30), ("a1", a1s[-1])):
        text = first.read_text(encoding="utf-8")
        _edit(first, **{field: value})
        code, summ = bc.assemble(7, 32, tmp_path)
        assert code == 2 and any("records k=" in p for p in summ["problems"]), field
        first.write_text(text, encoding="utf-8")
    # a shard of another k copied over a file name of this k
    _run_all(6, 32, tmp_path)
    foreign = bc.shard_path(tmp_path, 6, 32, 2).read_text(encoding="utf-8")
    first.write_text(foreign, encoding="utf-8")
    code, summ = bc.assemble(7, 32, tmp_path)
    assert code == 2 and any("records k=6" in p for p in summ["problems"])


def test_the_assembler_refuses_foreign_code_and_unreadable_files(tmp_path, restore):
    a1s, _ = _run_all(7, 32, tmp_path)
    first = bc.shard_path(tmp_path, 7, 32, a1s[0])
    text = first.read_text(encoding="utf-8")
    h = dict(bc.core_hashes())
    assert set(h) >= {"omega_k.py", "experiments/bounded_certifier.py", "python", "sympy"}
    h["experiments/bounded_certifier.py"] = "0" * 64
    _edit(first, core_sha256=h)
    code, summ = bc.assemble(7, 32, tmp_path)
    assert code == 2 and any("other code" in p for p in summ["problems"])
    first.write_text(text[: len(text) // 2], encoding="utf-8")       # truncated: exit 2, not 1
    code, summ = bc.assemble(7, 32, tmp_path)
    assert code == 2 and any("unreadable" in p for p in summ["problems"])
    first.write_text(text, encoding="utf-8")
    assert bc.assemble(7, 32, tmp_path)[0] == 0


def test_resume_recomputes_a_shard_that_is_not_a_complete_one(tmp_path, restore):
    a1s, _ = _run_all(7, 32, tmp_path)
    first = bc.shard_path(tmp_path, 7, 32, a1s[0])
    _edit(first, status="node limit")
    r = bc.run_shard((7, 32, a1s[0], str(tmp_path), False, None))
    assert r["skipped"] is False and r["status"] == "complete"
    _edit(first, census=True)
    r = bc.run_shard((7, 32, a1s[0], str(tmp_path), False, None))
    assert r["skipped"] is False
    r = bc.run_shard((7, 32, a1s[0], str(tmp_path), False, None))
    assert r["skipped"] is True
    assert bc.assemble(7, 32, tmp_path)[0] == 0


def test_a_refusing_root_is_a_clean_refusal(tmp_path, restore, monkeypatch):
    def refuse(*a, **kw):
        raise omega_k.NaoCertificavel("forced at the root")
    monkeypatch.setattr(omega_k, "_particao", refuse)
    with pytest.raises(bc.RootRefused):
        bc.a1_values(7, 32)
    with pytest.raises(bc.RootRefused):
        bc.run_shard((7, 32, 2, str(tmp_path), False, None))


def test_census_inventory_reads_the_wide_lines_of_a_log(tmp_path, capsys):
    from experiments import survey_omega_k as sv
    log = tmp_path / "census.log"
    log.write_text(
        "a1=2 first at 0s, node 1: C=[5, 31] s=8\n"
        "  WIDE C=[5, 7, 11, 13, 31, 97, 52361] s=3 lo=102507528 a1=2 span=512537636 R-1~9.755e-09\n"
        "  REFUSAL #1 a1=2 s=3 |C|=7 at 1s, node 10804: C=[5, 7, 11, 13, 31, 97, 52361], s=3\n"
        "  WIDE C=[5, 7, 11, 13, 31, 97, 70879] s=3 lo=200021 a1=2 span=1000104 R-1~4.999e-06\n"
        "  WIDE C=[5, 7, 11, 13, 31, 97, 70891, 399851] s=2 lo=399851 a1=2 span=1199556 R-1~2.501e-06\n",
        encoding="utf-8")
    rows = sv._wide_from_log(str(log))
    assert rows == [([5, 7, 11, 13, 31, 97, 52361], 3, 102507528, "2", 512537636),
                    ([5, 7, 11, 13, 31, 97, 70879], 3, 200021, "2", 1000104),
                    ([5, 7, 11, 13, 31, 97, 70891, 399851], 2, 399851, "2", 1199556)]
    sv._inventory(rows)
    out = capsys.readouterr().out.splitlines()
    assert len(out) == 2
    assert out[0].startswith("  s=2 a1=2 |C|=8 C[:-1]=[5, 7, 11, 13, 31, 97, 70891]: 1 nodes")
    assert ("2 nodes; last prime of C 52361..70879; lo 200021..102507528; "
            "span min 1000104, median 512537636, max 512537636, sum 513537740") in out[1]
