"""Survey of omega(N) = k by the recursive certifier: measures the open frontier, certifies NOTHING.

Runs core.omega_k.certifica_omega(k) at the target 9/5, but every NaoCertificavel raised by a
node is recorded and the run goes on with the next sibling, so that the refusals of a k that
does not close can be counted and their kind seen. A run that skips refused nodes is not a
certificate of anything; this script exists to measure the size of the obstruction of
results/PHASE_1.md §8.8 (Block 8: 47.5 million nodes in 4 hours at k = 10, six refusals, all
with s = 3 and a1 = 2).

Prints the first node of each value of a1, every refusal (node state and message), a heartbeat
with the current node every --beat seconds, and a summary by a1, by s and by kind of refusal.
Stops at --max-nodes nodes (deterministic) or after --seconds of wall-clock time, whichever
comes first.

Block 9: --span-cap S lowers the refusal threshold of the index fallback (MAX_INDEX_SPAN) to
S for this run only. A fallback whose interval exceeds S is then recorded with its state
(C, s, lo, a1, span, R - 1) and skipped, like any refusal: survey semantics only, never a
certificate. With S = 10**6 at k = 10 this lists the nodes that would need the band
machinery (Block 12 of the plan), without spending hours inside any of them. The census
counters of core.omega_k.StatsK (Block 9) are printed at the end.

Usage:
  python experiments/survey_omega_k.py --k 10 --seconds 14400     # the run of Block 8
  python experiments/survey_omega_k.py --k 10 --max-nodes 20000   # a few seconds
  python experiments/survey_omega_k.py --k 10 --span-cap 1000000 --seconds 14400
  python experiments/survey_omega_k.py --from-log LOG    # inventory of the WIDE lines of a log
"""
from __future__ import annotations

import argparse
import re
import sys
import threading
import time
from collections import Counter
from dataclasses import fields
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import core.omega6 as o6  # noqa: E402
import core.omega_k as ok  # noqa: E402


class _Stop(Exception):
    pass


_WIDE = re.compile(r"\s*WIDE C=\[([\d, ]+)\] s=(\d+) lo=(\d+) a1=(\S+) span=(\d+) ")


def _wide_from_log(path: str) -> list:
    """The (C, s, lo, a1, span) of the WIDE lines of a log of this script."""
    rows = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = _WIDE.match(line)
            if m:
                rows.append(([int(x) for x in m.group(1).split(",")], int(m.group(2)),
                             int(m.group(3)), m.group(4), int(m.group(5))))
    return rows


def _inventory(wide: list) -> None:
    """Integer summary of the recorded wide nodes, by (s, a1, |C|, C without its last prime)."""
    groups: dict = {}
    for w in wide:
        C = w[0]
        groups.setdefault((w[1], str(w[3]), len(C), tuple(C[:-1])), []).append(w)
    for (s, a1, nc, head), rows in sorted(groups.items()):
        spans = sorted(r[4] for r in rows)
        last = [r[0][-1] for r in rows]
        los = [r[2] for r in rows]
        print(f"  s={s} a1={a1} |C|={nc} C[:-1]={list(head)}: {len(rows)} nodes; "
              f"last prime of C {min(last)}..{max(last)}; lo {min(los)}..{max(los)}; "
              f"span min {spans[0]}, median {spans[len(spans) // 2]}, max {spans[-1]}, "
              f"sum {sum(spans)}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--k", type=int, default=10, help="number of distinct primes (default 10)")
    ap.add_argument("--seconds", type=float, default=4 * 3600, help="wall-clock limit (default 4 h)")
    ap.add_argument("--max-nodes", type=int, default=None, help="node limit (deterministic stop)")
    ap.add_argument("--beat", type=float, default=600, help="heartbeat period in seconds")
    ap.add_argument("--span-cap", type=int, default=None,
                    help="record and skip index fallbacks wider than this (survey only)")
    ap.add_argument("--from-log", metavar="LOG", default=None,
                    help="print the inventory of the WIDE lines of a log of this script and exit")
    args = ap.parse_args()
    if args.from_log is not None:
        rows = _wide_from_log(args.from_log)
        print(f"wide index nodes in {args.from_log}: {len(rows)}")
        _inventory(rows)
        return 0
    if args.span_cap is not None:
        ok.MAX_INDEX_SPAN = args.span_cap        # this process only; see the docstring
    wide: list = []

    t0 = time.perf_counter()
    original = ok._certifica
    st = ok.StatsK(k=args.k, light=True)
    first: dict = {}
    refusals: list = []
    current: dict = {"a1": None, "state": None}

    def surveyed(C, s, lo, stats, *rest):
        if time.perf_counter() - t0 > args.seconds or (args.max_nodes is not None and stats.nos >= args.max_nodes):
            raise _Stop()
        fixos = rest[0] if rest else {}
        a1 = (fixos or {}).get(5)
        current["a1"] = a1
        current["state"] = (list(C), s, lo, dict(fixos or {}))
        if a1 not in first:
            first[a1] = (time.perf_counter() - t0, stats.nos)
            print(f"a1={a1} first at {first[a1][0]:.0f}s, node {stats.nos}: C={C} s={s}", flush=True)
        try:
            return original(C, s, lo, stats, *rest)
        except ok.NaoCertificavel as e:          # recorded, and the survey goes on
            refusals.append((a1, s, len(C), str(e)))
            if "MAX_INDEX_SPAN" in str(e):
                fx, mn, mx = (list(rest[:3]) + [{}, {}, {}])[:3]
                _, ps = ok._prod_min_sup(list(C), fx or {}, mn or {}, mx or {})
                m = re.search(r"over \((\d+), (\d+)\]", str(e))
                span = int(m.group(2)) - int(m.group(1)) if m else None
                r1 = o6.ALVO / ps - 1
                wide.append((list(C), s, lo, a1, span, r1))
                print(f"  WIDE C={list(C)} s={s} lo={lo} a1={a1} span={span} "
                      f"R-1~{float(r1):.3e}", flush=True)
            print(f"  REFUSAL #{len(refusals)} a1={a1} s={s} |C|={len(C)} at "
                  f"{time.perf_counter() - t0:.0f}s, node {stats.nos}: {str(e)[:240]}", flush=True)
            return None

    def beat():
        while True:
            time.sleep(args.beat)
            print(f"[{time.perf_counter() - t0:8.0f}s] nodes={st.nos} refusals={len(refusals)} "
                  f"a1={current['a1']} state={str(current['state'])[:220]}", flush=True)

    ok._certifica = surveyed                   # the recursion calls the module-level name
    threading.Thread(target=beat, daemon=True).start()
    status = "complete"
    try:
        ok.certifica_omega(args.k, st, light=True)
    except _Stop:
        status = "stopped at the limit"
    finally:
        ok._certifica = original
    print(f"SURVEY k={args.k} ({status}; NOT a certificate): nodes={st.nos} friends={len(st.amigos)} "
          f"refusals={len(refusals)} time={time.perf_counter() - t0:.0f}s", flush=True)
    print("refusals by a1:", dict(Counter(r[0] for r in refusals)))
    print("refusals by s:", dict(Counter(r[1] for r in refusals)))
    print("refusals by kind:", dict(Counter("index span" if "MAX_INDEX_SPAN" in r[3] else r[3][:40]
                                            for r in refusals)))
    if args.span_cap is not None:
        print(f"wide index nodes (span > {args.span_cap}): {len(wide)}; by (s, a1):",
              dict(Counter((w[1], w[3]) for w in wide)))
        _inventory(wide)
    print("census:", {f.name: getattr(st, f.name) for f in fields(st)
                      if f.name not in ("conjuntos", "pins", "amigos", "light", "k",
                                        "index_fallbacks")})
    print("index fallbacks by (s, a1) -> [count, span sum, span max]:",
          dict(sorted(st.index_fallbacks.items(), key=lambda kv: (kv[0][0], kv[0][1] or 0))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
