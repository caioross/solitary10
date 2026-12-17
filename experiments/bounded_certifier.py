"""Size-bounded certificate of omega(N) = k, sharded by the exponent of 5 (Phase 1, Block 9).

With core.omega6.SIZE_BOUND = B = 10^E the recursive certifier proves the bounded statement
"no friend of 10 with omega(N) = k and N <= B" (core/omega_k.py, header "SIZE BOUND",
Lemmas S1-S4). This script runs it in shards and assembles them.

Shards. The root node is (C = [5], s = k - 1, lo = 5, no fixed exponent). Every child that
its partition returns has the exponent a1 of 5 fixed (core/omega_k.py, _particao): at the
root `fixos` is empty, so step 1 (closures of fixed primes) and the total-closure lemma do
nothing, and in step 2 every case is registered with f1 = {**fixos, 5: a1} or with
branches built on f1 (_ramos_expoente and _ramos_cor6 extend the `fixos` they receive; the
split and the child "a1 newly fixed" use f1 itself), while an open case is left only when
f1 == fixos, impossible at the root. The script also asserts it at run time. _certifica, at
a node whose partition returns, recurses on exactly those children and returns, so the
shards "children with a1 = A", one per A, cover the root's subtree; the root node itself
(its partition and its counters) is recomputed by the assembler. If the partition of the
root raises NaoCertificavel, or the root dies by Lemma S1, there are no shards.

Each worker sets ALVO = 9/5 and SIZE_BOUND (Windows starts workers fresh), enables the
ledger of primality claims first, recomputes the root partition, runs every child with its
a1 with light=True, and writes k{K}_B1e{E}_a1{A}.json atomically: status, counters, friends,
refusals, the primality claims >= 2^64 (decimal strings), the largest claim in bits, wall
and CPU seconds, and the sha256 of every core/*.py. A shard whose file exists is skipped
(resume). --assemble recomputes the root partition under the bound, checks that the shard
files are exactly its a1 values, all complete, all on the same code as now, sums the
counters (maxima for the *_max fields), unions friends, refusals and claims, and prints the
certificate line. A certificate needs every shard complete, no friend and no refusal: a
refused or partial shard means no certificate for that k.

--census records every refusal and goes on with the next sibling (survey semantics: never
a certificate). --max-nodes stops a shard after that many nodes (status "node limit":
never a certificate; for cost probes).

Usage:
  python experiments/bounded_certifier.py --k 10 --log10-bound 32 --out scratch/bounded
  python experiments/bounded_certifier.py --k 10 --log10-bound 32 --out scratch/bounded --assemble
  python experiments/bounded_certifier.py --k 11 --log10-bound 45 --census --max-nodes 20000000 \\
      --out scratch/probe
Exit status of --assemble: 0 certificate, 1 a friend, 2 no certificate (refusal, partial,
missing, stale, foreign or unreadable shard; a refusing root). A run (no --assemble) exits
0 when every shard it ran is complete and 2 otherwise; it never prints a certificate.
Provenance: a shard records k, the bound and a1 (checked against its file name and the
request), and the sha256 of every core/*.py and of this driver with the versions of Python
and sympy (all must equal the assembler's). Resume reuses only a complete, non-census shard
of the same k, bound and a1 on the same code; any other existing file is recomputed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import fields
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import core.omega6 as o6  # noqa: E402
import core.omega_k as ok  # noqa: E402
from core import primality as pr  # noqa: E402

MAX_FIELDS = {"index_span_max", "solver_leaves_max", "max_claim_bits"}
SKIP_FIELDS = {"k", "light", "conjuntos", "pins", "amigos", "index_fallbacks"}


class _Limite(Exception):
    pass


def core_hashes() -> dict[str, str]:
    """sha256 of every core/*.py and of this driver (the shard loop, the a1 filter and the
    status logic live here), plus the versions of Python and sympy: a shard is accepted
    only if all of them equal the assembler's."""
    files = sorted((ROOT / "core").glob("*.py")) + [Path(__file__).resolve()]
    h = {("experiments/" + p.name if p.parent.name == "experiments" else p.name):
         hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    import sympy
    h["python"] = platform.python_version()
    h["sympy"] = sympy.__version__
    return h


class RootRefused(Exception):
    """The partition of the root raised NaoCertificavel: no shards, no certificate."""


def _read_shard(path: Path) -> dict:
    """The record of a shard file, or a ValueError naming the file and the problem
    (unreadable JSON, missing field): never a KeyError escaping to exit status 1."""
    try:
        r = json.loads(path.read_text(encoding="utf-8"))
        for key in ("k", "log10_bound", "a1", "status", "census", "counters", "friends",
                    "refusals", "claims", "core_sha256", "seconds", "cpu_seconds"):
            r[key]
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise ValueError(f"{path.name}: unreadable or incomplete shard file ({e!r})") from None
    return r


def _header_problems(r: dict, k: int, E: int, a1: int) -> list[str]:
    """The record must say the k, the bound and the a1 that its file name says and the
    assembler asks for; the assembler trusts neither the name nor the content alone."""
    out = []
    if (r["k"], r["log10_bound"], r["a1"]) != (k, E, a1):
        out.append(f"k{k}_B1e{E}_a1{a1}.json records k={r['k']}, bound 10^{r['log10_bound']}, "
                   f"a1={r['a1']}")
    return out


def _reusable(path: Path, k: int, E: int, a1: int) -> tuple[bool, str]:
    """Resume reuses a shard file only if it is a complete, non-census shard of this k,
    bound and a1 on the present code; anything else is recomputed, with the reason."""
    try:
        r = _read_shard(path)
    except ValueError as e:
        return False, str(e)
    if _header_problems(r, k, E, a1):
        return False, "header mismatch"
    if r["census"] or r["status"] != "complete":
        return False, f"status {r['status']}" + (" (census)" if r["census"] else "")
    if r["core_sha256"] != core_hashes():
        return False, "other code or other versions"
    return True, "complete on this code"


def shard_path(out: Path, k: int, E: int, a1: int) -> Path:
    return out / f"k{k}_B1e{E}_a1{a1}.json"


def _set_globals(E: int) -> None:
    o6.ALVO = Fraction(9, 5)
    o6.SIZE_BOUND = 10 ** E


def root_cases(k: int, stats: ok.StatsK) -> list:
    """The children of the root under the current SIZE_BOUND, counted in `stats` exactly as
    _certifica counts the root (one node, its partition). [] when Lemma S1 kills the root."""
    if k < 2:
        raise ValueError("k >= 2")
    stats.nos += 1
    if ok._n_min_node([5], k - 1, 5, {}, {}) > o6.SIZE_BOUND:
        stats.mortos_tamanho += 1
        return []
    try:
        casos = ok._particao([5], k - 1, 5, stats, {}, {}, {}, None)
    except ok.NaoCertificavel as e:
        raise RootRefused(str(e)) from None
    for caso in casos:
        assert 5 in caso.fixos, f"a root child without a1: {caso}"
    return casos


def _child(caso):
    C = sorted([5] + list(caso.pins))
    hi = None if caso.hi == ok._INHERIT else caso.hi       # the root has hi = None
    return C, caso.lo if caso.lo is not None else 5, hi


def counters(st: ok.StatsK) -> dict:
    d = {f.name: getattr(st, f.name) for f in fields(st) if f.name not in SKIP_FIELDS}
    d["index_fallbacks"] = sorted([s, a1, *v] for (s, a1), v in st.index_fallbacks.items())
    return d


def run_shard(task) -> dict:
    k, E, a1, out, census, max_nodes = task
    path = shard_path(Path(out), k, E, a1)
    if path.exists():
        ok_to_skip, why = _reusable(path, k, E, a1)
        if ok_to_skip:
            return {"a1": a1, "skipped": True, "why": why}
        print(f"recomputing a1={a1}: existing file not reusable ({why})", flush=True)
    _set_globals(E)
    ledger = ok.enable_prime_ledger()
    t0, c0 = time.perf_counter(), time.process_time()
    casos = root_cases(k, ok.StatsK(k=k, light=True))
    st = ok.StatsK(k=k, light=True)
    refusals: list[str] = []
    status = "complete"
    real = ok._certifica

    def watched(C, s, lo, stats, *rest):
        if max_nodes is not None and stats.nos >= max_nodes:
            raise _Limite()
        if not census:
            return real(C, s, lo, stats, *rest)
        try:
            return real(C, s, lo, stats, *rest)
        except ok.NaoCertificavel as e:          # census: recorded, the run goes on
            refusals.append(f"C={list(C)} s={s} lo={lo}: {e}")
            return None

    ok._certifica = watched
    try:
        for caso in casos:
            if caso.fixos[5] != a1:
                continue
            C, lo, hi = _child(caso)
            ok._certifica(C, k - 1 - len(caso.pins), lo, st, caso.fixos, caso.minimos,
                          caso.maximos, hi)
    except _Limite:
        status = "node limit"
    except ok.NaoCertificavel as e:
        status = "refused"
        refusals.append(str(e))
    finally:
        ok._certifica = real
    if census and status == "complete" and refusals:
        status = "census"
    claims = sorted(ledger)
    st.max_claim_bits = max((n.bit_length() for n in claims), default=0)
    rec = {"k": k, "log10_bound": E, "a1": a1, "status": status, "census": census,
           "max_nodes": max_nodes, "counters": counters(st),
           "friends": [sorted(f.items()) for f in st.amigos], "refusals": refusals,
           "claims": [str(n) for n in claims], "max_claim_bits": st.max_claim_bits,
           "seconds": round(time.perf_counter() - t0, 3),
           "cpu_seconds": round(time.process_time() - c0, 3), "core_sha256": core_hashes()}
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(rec), encoding="utf-8")
    os.replace(tmp, path)
    return {"a1": a1, "skipped": False, "status": status, "nodes": st.nos,
            "seconds": rec["seconds"]}


def a1_values(k: int, E: int) -> tuple[list[int], ok.StatsK]:
    _set_globals(E)
    st = ok.StatsK(k=k, light=True)
    casos = root_cases(k, st)
    return sorted({c.fixos[5] for c in casos}), st


def assemble(k: int, E: int, out: Path) -> tuple[int, dict]:
    """(exit status, summary). Recomputes the root, checks the cover and sums the shards."""
    a1s, st_root = a1_values(k, E)
    files = sorted(out.glob(f"k{k}_B1e{E}_a1*.json"))
    problems = []
    recs = []
    for f in files:
        try:
            r = _read_shard(f)
        except ValueError as e:
            problems.append(str(e))
            continue
        a1_name = int(f.stem.rsplit("a1", 1)[1])
        problems += _header_problems(r, k, E, a1_name)
        recs.append(r)
    got = sorted(r["a1"] for r in recs)
    if got != a1s:
        problems.append(f"shards {got} != the a1 values of the root {a1s}")
    sha = core_hashes()
    if any(r["core_sha256"] != sha for r in recs):
        problems.append("a shard was run on other code or other versions "
                        "(hashes of core/*.py and of this driver, Python, sympy)")
    not_complete = [r["a1"] for r in recs if r["status"] != "complete" or r["census"]]
    if not_complete:
        problems.append(f"shards not complete (or census): a1 = {not_complete}")
    tot = counters(st_root)
    fb: dict[tuple, list[int]] = {}
    for s, a, n, sm, mx in tot.pop("index_fallbacks"):
        fb[(s, a)] = [n, sm, mx]
    friends, refusals, claims = [], [], set()
    secs = cpu = 0.0
    for r in recs:
        c = dict(r["counters"])
        for s, a, n, sm, mx in c.pop("index_fallbacks"):
            v = fb.setdefault((s, a), [0, 0, 0])
            v[0] += n
            v[1] += sm
            v[2] = max(v[2], mx)
        for name, val in c.items():
            if name not in tot:
                problems.append(f"a1={r['a1']}: unknown counter {name!r}")
                continue
            tot[name] = max(tot[name], val) if name in MAX_FIELDS else tot[name] + val
        friends += r["friends"]
        refusals += r["refusals"]
        claims |= {int(x) for x in r["claims"]}
        secs += r["seconds"]
        cpu += r["cpu_seconds"]
    tot["max_claim_bits"] = max((n.bit_length() for n in claims), default=0)
    if not a1s and not problems:
        problems_note = ("root killed by Lemma S1" if st_root.mortos_tamanho
                         else "the root partition has no child")
    else:
        problems_note = ""
    summary = {"k": k, "log10_bound": E, "a1": a1s, "root_note": problems_note, "counters": tot,
               "index_fallbacks": sorted([*key, *v] for key, v in fb.items()),
               "friends": friends, "refusals": len(refusals), "claims": len(claims),
               "shard_seconds": round(secs, 1), "shard_cpu_seconds": round(cpu, 1),
               "problems": problems}
    if friends:
        return 1, summary
    if problems or refusals:
        return 2, summary
    return 0, summary


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--k", type=int, required=True)
    ap.add_argument("--log10-bound", type=int, required=True, help="E: the bound is B = 10^E")
    ap.add_argument("--a1", default="all", help="comma-separated a1 values (default: all)")
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--out", required=True, help="directory of the shard files")
    ap.add_argument("--census", action="store_true", help="record refusals and go on")
    ap.add_argument("--max-nodes", type=float, default=None, help="node limit per shard")
    ap.add_argument("--assemble", action="store_true", help="assemble the shard files")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    k, E = args.k, args.log10_bound
    if args.assemble:
        try:
            code, summ = assemble(k, E, out)
        except RootRefused as e:
            print(f"NO CERTIFICATE: the root partition refused: {e}")
            return 2
        c = summ["counters"]
        print(json.dumps({x: summ[x] for x in summ if x != "counters"}))
        print(f"nodes={c['nos']} size_kills={c['mortos_tamanho']} friends={len(summ['friends'])} "
              f"refusals={summ['refusals']} claims>=2^64={summ['claims']} "
              f"max_claim_bits={c['max_claim_bits']} cpu={summ['shard_cpu_seconds']}s")
        if code == 0:
            note = f" [{summ['root_note']}, 0 shards]" if summ["root_note"] else ""
            print(f"CERTIFIED (bounded): no friend of 10 with omega(N) = {k} and N <= 10^{E} "
                  f"(primality claims >= 2^64 still to be proved by certify_primes){note}")
        elif code == 1:
            print(f"!!! FRIEND(S) FOUND: {summ['friends']}")
        else:
            print("NO CERTIFICATE: " + "; ".join(summ["problems"] or ["refusals"]))
        return code
    try:
        a1s, _ = a1_values(k, E)
    except RootRefused as e:
        print(f"NO CERTIFICATE: the root partition refused: {e}")
        return 2
    if args.a1 != "all":
        wanted = [int(x) for x in args.a1.split(",")]
        a1s = [a for a in a1s if a in wanted]
    max_nodes = None if args.max_nodes is None else int(args.max_nodes)
    tasks = [(k, E, a, str(out), args.census, max_nodes) for a in a1s]
    print(f"k={k} B=10^{E}: a1 shards {a1s}", flush=True)
    results = []
    try:
        if args.jobs <= 1:
            for r in map(run_shard, tasks):
                print(json.dumps(r), flush=True)
                results.append(r)
        else:
            # largest a1 first is not known to be cheapest; a1 = 2 is usually the heaviest shard
            with ProcessPoolExecutor(max_workers=args.jobs) as ex:
                for r in ex.map(run_shard, tasks):
                    print(json.dumps(r), flush=True)
                    results.append(r)
    except RootRefused as e:
        print(f"NO CERTIFICATE: the root partition refused: {e}")
        return 2
    # exit status of a run: 0 if every shard that ran is complete, else 2 (a friend is
    # reported by --assemble; a run never claims a certificate)
    return 0 if all(r.get("status", "complete") == "complete" for r in results) else 2


if __name__ == "__main__":
    sys.exit(main())
