"""Brute-force check of the size lemmas S1-S3 of Block 9 (core/omega_k.py, header "SIZE
BOUND"; results/PHASE_1.md 9.1).

For random signatures N0 (5 the least prime, 3 not a prime, even exponents) the script builds
nodes that contain N0, in two ways:
  - random consistent nodes: C = {5} plus a random part of the primes of N0, lo anywhere
    below the smallest unknown, random fixed exponents (equal to those of N0) and random
    lower bounds (at most those of N0);
  - path nodes (every --path-every-th signature, with the target t = I(N0)): the nodes that
    contain N0 in a run of the certifier with SIZE_BOUND = N0, watched as in
    tests/test_planted.py::_run_checked; a node that contains N0 and has no child that
    contains it (or, at s = 0, does not report it) is a false kill.
At each node it checks, with N0 as the bound:
  S1  the bound computed here independently (own trial division for the u_i) equals
      omega_k._n_min_node, and is <= N0;
  S2  N_C · U_1^(2s) <= N0 and U_1 <= omega_k._cap_indice(N_C, s, N0);
  S3  a_p <= omega_k._cap_expoente(N_min, p, e_p, N0) for every p in C; for ell in {3, 5},
      every free known feeder q at level j = v_ell(a_q + 1) >= 1 passes the level test of
      _casos_ell, and the levels r carried by the unknowns pass the test of its open cases.
Every violation is printed; the exit status is 0 iff there is none (and no false kill).
Path runs use R_MAX_PROP9 = 5000 (Prop. 9 costs O(r) per level and stalls random targets;
the gate only withholds a finite exponent bound, it never kills) and stop at --max-nodes
nodes or --path-seconds seconds, checked at the entry of each node.

Usage:
  python experiments/check_size_lemmas.py                 # 10^4 signatures
  python experiments/check_size_lemmas.py --n 500 --path-every 10
"""
from __future__ import annotations

import argparse
import random
import sys
import time
from fractions import Fraction
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import core.omega6 as o6  # noqa: E402
import core.omega_k as ok  # noqa: E402
from core.motor import I_pp  # noqa: E402


def primo(n: int) -> bool:
    """Trial division (independent of sympy and of core/)."""
    if n < 2:
        return False
    if n % 2 == 0:
        return n == 2
    d = 3
    while d * d <= n:
        if n % d == 0:
            return False
        d += 2
    return True


def u_menores(lo: int, s: int, C: list[int]) -> list[int]:
    out, q = [], lo
    while len(out) < s:
        q += 1
        if q not in C and primo(q):
            out.append(q)
    return out


def v(ell: int, n: int) -> int:
    k = 0
    while n % ell == 0:
        n //= ell
        k += 1
    return k


def assinatura(rng: random.Random, pequena: bool) -> dict[int, int]:
    k = rng.randint(2, 7)
    teto = 2000 if pequena else rng.choice([200, 3000, 10**5, 10**7])
    primos: set[int] = set()
    while len(primos) < k - 1:
        q = rng.randint(7, teto)
        if primo(q):
            primos.add(q)
    sig = {5: 2 * rng.randint(1, 8)}
    for q in primos:
        sig[q] = 2 * rng.choice([1, 1, 1, 2, 2, 3, 4, 6])
    return sig


def nos_aleatorios(rng: random.Random, sig: dict[int, int], quantos: int):
    S = sorted(sig)
    for _ in range(quantos):
        C = [5] + sorted(q for q in S[1:] if rng.random() < 0.5)
        unk = [q for q in S if q not in C]
        s = len(unk)
        lo = rng.randint(5, min(unk) - 1) if unk else rng.randint(5, S[-1])
        fixos = {p: sig[p] for p in C if rng.random() < 0.4}
        minimos = {p: 2 * rng.randint(1, sig[p] // 2) for p in C
                   if p not in fixos and rng.random() < 0.4}
        yield C, s, lo, fixos, minimos


def checa(sig: dict[int, int], N0: int, C, s, lo, fixos, minimos) -> list[str]:
    erros = []
    unk = sorted(set(sig) - set(C))
    e = {p: fixos[p] if p in fixos else minimos.get(p, 2) for p in C}
    n_c = prod(p ** e[p] for p in C)
    us = u_menores(lo, s, C)
    n_min = n_c * prod(u * u for u in us)
    estado = f"N0={sig} node C={C} s={s} lo={lo} fixos={fixos} minimos={minimos}"
    # S1
    if ok._n_min_node(C, s, lo, fixos, minimos) != n_min:
        erros.append(f"S1 helper {ok._n_min_node(C, s, lo, fixos, minimos)} != {n_min}: {estado}")
    if n_min > N0:
        erros.append(f"S1 bound {n_min} > N0: {estado}")
    # S2
    if s:
        U1 = unk[0]
        if n_c * U1 ** (2 * s) > N0 or U1 > ok._cap_indice(n_c, s, N0):
            erros.append(f"S2 U1={U1} cap={ok._cap_indice(n_c, s, N0)}: {estado}")
    # S3: exponents
    for p in C:
        if sig[p] > ok._cap_expoente(n_min, p, e[p], N0):
            erros.append(f"S3 exponent of {p}: {sig[p]} > cap: {estado}")
    # S3: levels (the forms used by _casos_ell, whose bound takes minimos = {})
    n2 = ok._n_min_node(C, s, lo, fixos, {})
    for ell in (3, 5):
        for q in C:
            if q in fixos or q % ell != 1:
                continue
            j = v(ell, sig[q] + 1)
            if j and not ok._cabe(n2, q, ell ** j - 3, N0):
                erros.append(f"S3 level {j} of {q} for ell={ell}: {estado}")
        r = sum(v(ell, sig[U] + 1) for U in unk if U % ell == 1)
        if r and not ok._cabe(n2, us[0], ell ** (-(-r // s)) - 3, N0):
            erros.append(f"S3 {r} levels of ell={ell} on the unknowns: {estado}")
    return erros


def contem(sig, C, s, lo, fixos, minimos, maximos, hi) -> bool:
    S = set(sig)
    unk = S - set(C)
    return (set(C) <= S and s == len(unk)
            and all(sig.get(p) == a for p, a in fixos.items())
            and all(sig.get(p, a) >= a for p, a in minimos.items())
            and all(sig.get(p, a) <= a for p, a in maximos.items())
            and all(u > lo for u in unk)
            and (hi is None or (len(unk) > 0 and min(unk) <= hi)))


class _Limite(Exception):
    pass


def caminho(sig: dict[int, int], N0: int, max_nos: int, segundos: float = 1e9):
    """Nodes containing N0 in a bounded run at B = N0, and the false kills."""
    real = ok._certifica
    chave = tuple(sorted(sig.items()))
    pilha, nos, mortes = [], [], []
    st = ok.StatsK(k=len(sig), light=True)
    t0 = time.perf_counter()

    def certifica(C, s, lo, stats, fixos=None, minimos=None, maximos=None, hi=None):
        if stats.nos >= max_nos or time.perf_counter() - t0 > segundos:
            raise _Limite()
        no = (list(C), s, lo, dict(fixos or {}), dict(minimos or {}), dict(maximos or {}), hi)
        dentro = contem(sig, *no)
        if dentro:
            nos.append(no)
            if pilha:
                pilha[-1][1] = True
        pilha.append([dentro, False])
        antes = len(stats.amigos)
        try:
            real(C, s, lo, stats, fixos, minimos, maximos, hi)
        finally:
            teve_filho = pilha.pop()[1]
        if dentro and (not teve_filho if s >= 1 else
                       chave not in {tuple(sorted(a.items())) for a in stats.amigos[antes:]}):
            mortes.append(no)

    ok._certifica = certifica
    try:
        ok.certifica_omega(len(sig), st, light=True)
        completo = True
    except (_Limite, ok.NaoCertificavel):
        completo = False
    finally:
        ok._certifica = real
    return nos, mortes, completo, st


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=10_000, help="random signatures (default 10^4)")
    ap.add_argument("--seed", type=int, default=9)
    ap.add_argument("--nodes-per-sig", type=int, default=6, help="random consistent nodes each")
    ap.add_argument("--path-every", type=int, default=20,
                    help="every n-th signature also gets its path nodes (0: never)")
    ap.add_argument("--max-nodes", type=int, default=3000, help="node limit of a path run")
    ap.add_argument("--path-seconds", type=float, default=20, help="time limit of a path run")
    args = ap.parse_args()
    rng = random.Random(args.seed)
    t0 = time.perf_counter()
    salvo = (o6.ALVO, o6.SIZE_BOUND, ok.R_MAX_PROP9)
    ok.R_MAX_PROP9 = 5000
    violacoes: list[str] = []
    n_nos = n_caminho = n_runs = n_completos = n_achados = 0
    falsas: list = []
    try:
        for i in range(args.n):
            com_caminho = args.path_every and i % args.path_every == 0
            sig = assinatura(rng, pequena=bool(com_caminho))
            N0 = prod(p ** a for p, a in sig.items())
            for no in nos_aleatorios(rng, sig, args.nodes_per_sig):
                violacoes += checa(sig, N0, *no)
                n_nos += 1
            if com_caminho:
                t = Fraction(1)
                for p, a in sig.items():
                    t *= I_pp(p, a)
                o6.ALVO, o6.SIZE_BOUND = t, N0
                ok._alvo_de.cache_clear()
                try:
                    ok._alvo()
                except ok.NaoCertificavel:
                    continue                                   # inadmissible target
                nos, mortes, completo, st = caminho(sig, N0, args.max_nodes, args.path_seconds)
                n_runs += 1
                n_completos += completo
                n_achados += any(a == sig for a in st.amigos)
                falsas += [(sig, m) for m in mortes]
                for C, s, lo, fixos, minimos, _, _ in nos:
                    violacoes += checa(sig, N0, C, s, lo, fixos, minimos)
                    n_caminho += 1
    finally:
        o6.ALVO, o6.SIZE_BOUND, ok.R_MAX_PROP9 = salvo
        ok._alvo_de.cache_clear()
    for x in violacoes[:20]:
        print("VIOLATION", x)
    for sig, m in falsas[:20]:
        print("FALSE KILL", sig, m)
    print(f"signatures={args.n} random nodes={n_nos} path runs={n_runs} (complete {n_completos}, "
          f"friend found {n_achados}) path nodes={n_caminho} violations={len(violacoes)} "
          f"false kills={len(falsas)} time={time.perf_counter() - t0:.0f}s")
    return 0 if not violacoes and not falsas else 1


if __name__ == "__main__":
    raise SystemExit(main())
