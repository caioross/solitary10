"""Time of one certificate of experiments/ecpp_generator.py at a few sizes.

A measurement, not a proof and not a certificate: it prices the generation step that
experiments/certify_primes.py --generate would have to run on the primality claims of a
larger tree. It reads data/primality_certificates.json.gz and writes nothing.

For every requested size the number tested is
  - the key of the store whose bit length is nearest to the request, when the request is
    at most the largest size in the store (a proved prime that a tree really produced), or
  - nextprime(2^(bits-1) + 12345) of sympy otherwise (a probable prime only: what is timed
    is the generator, and the chain it returns is checked by core.primality.verify_chain).
Each size runs in its own process with its own timeout, so that a size that does not
finish is reported as such instead of blocking the others. The times depend on the machine
and on its load; the choice of the numbers is deterministic.

Usage:
    python experiments/ecpp_timing.py                      # 1000, 1797 and 3000 bits
    python experiments/ecpp_timing.py --size 1000:900 --size 1797:1800
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments"))

from core import primality as pr  # noqa: E402

STORE = ROOT / "data" / "primality_certificates.json.gz"
DEFAULT_SIZES = ("1000:900", "1797:1800", "3000:2400")


def pick(bits: int) -> int:
    store = pr.load_store(STORE)
    if store and bits <= max(n.bit_length() for n in store):
        return min(store, key=lambda n: (abs(n.bit_length() - bits), n))
    from sympy import nextprime
    return int(nextprime(2 ** (bits - 1) + 12345))


def one(bits: int) -> int:
    import ecpp_generator as gen
    n = pick(bits)
    t0 = time.perf_counter()
    chain = gen.certify(n)
    t1 = time.perf_counter()
    ok = chain is not None and pr.verify_chain(n, chain)
    t2 = time.perf_counter()
    print(f"bits={n.bit_length()} generated={chain is not None} "
          f"steps={len(chain) if chain else 0} verified={ok} "
          f"generate_s={t1 - t0:.1f} verify_s={t2 - t1:.1f}", flush=True)
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--size", action="append", metavar="BITS:SECONDS",
                    help="a size and its timeout; repeatable (default: %s)"
                         % ", ".join(DEFAULT_SIZES))
    ap.add_argument("--one", type=int, metavar="BITS", help=argparse.SUPPRESS)
    args = ap.parse_args()
    if args.one is not None:
        return one(args.one)
    status = 0
    for item in args.size or DEFAULT_SIZES:
        bits, timeout = (int(x) for x in item.split(":"))
        t0 = time.perf_counter()
        try:
            r = subprocess.run([sys.executable, __file__, "--one", str(bits)],
                               capture_output=True, text=True, timeout=timeout)
            print(r.stdout.strip() or r.stderr.strip()[-300:], flush=True)
            status |= r.returncode
        except subprocess.TimeoutExpired:
            print(f"bits~{bits}: NOT FINISHED in {timeout} s "
                  f"(wall {time.perf_counter() - t0:.0f} s)", flush=True)
    return status


if __name__ == "__main__":
    sys.exit(main())
