"""Tests of the size bound and of the refusal guards of Block 9 (core/omega_k.py, header
"SIZE BOUND" and "REFUSAL GUARDS"; results/PHASE_1.md Block 9).

With core.omega6.SIZE_BOUND = B the certifier proves "no solution N <= B". The boundary
tests drive every planted friend N0 <= 10^45 of tests/test_planted.py with B = N0 (it must
be found, and no node of its path may drop it) and with B = N0 - 1 (it must not be found).
The node tests pin the equality cases of Lemmas S1 and S2, and the unit tests compare the
helpers with an independent implementation.
"""
from __future__ import annotations

import random
from fractions import Fraction
from math import prod

import pytest
from sympy import nextprime, prevprime

from core import omega6, omega_k
from core.omega_k import NaoCertificavel, StatsK, certifica_omega
# imported by its bare name, as pytest itself imports it (tests/ is not a package): a
# `tests` package installed in site-packages would shadow `tests.test_planted`
from test_planted import PLANTED, _I, _found, _run_checked


def _N(sig: dict[int, int]) -> int:
    return prod(p ** a for p, a in sig.items())


BOUNDED = sorted(pid for pid, (sig, _) in PLANTED.items() if _N(sig) <= 10**45)


@pytest.fixture
def alvo(monkeypatch):
    def set_target(t: Fraction) -> Fraction:
        monkeypatch.setattr(omega6, "ALVO", t)
        return t
    return set_target


@pytest.fixture
def bound(monkeypatch):
    def set_bound(B: int | None) -> int | None:
        monkeypatch.setattr(omega6, "SIZE_BOUND", B)
        return B
    return set_bound


def _primo_ingenuo(n: int) -> bool:
    if n < 2:
        return False
    d = 2
    while d * d <= n:
        if n % d == 0:
            return False
        d += 1
    return True


def _u_ingenuo(lo: int, s: int, C: list[int]) -> list[int]:
    out, q = [], lo
    while len(out) < s:
        q += 1
        if _primo_ingenuo(q) and q not in C:
            out.append(q)
    return out


# ---------------------------------------------------------------------------
# The helpers, against an independent implementation
# ---------------------------------------------------------------------------

def test_the_bound_of_lemma_s1_is_the_independent_one():
    rng = random.Random(9)
    for _ in range(400):
        C = sorted({5} | {rng.choice([7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67,
                                      71, 73, 79, 83, 89, 97, 101, 103]) for _ in range(rng.randint(0, 5))})
        s = rng.randint(0, 4)
        lo = rng.randint(5, 120)
        fixos = {p: 2 * rng.randint(1, 4) for p in C if rng.random() < 0.4}
        minimos = {p: 2 * rng.randint(1, 5) for p in C if p not in fixos and rng.random() < 0.4}
        assert omega_k._u_menores(lo, s, tuple(p for p in C if p > lo)) == tuple(_u_ingenuo(lo, s, C))
        esperado = prod(p ** (fixos.get(p) or minimos.get(p, 2)) for p in C) * \
            prod(u * u for u in _u_ingenuo(lo, s, C))
        assert omega_k._n_min_node(C, s, lo, fixos, minimos) == esperado


@pytest.mark.parametrize("s", [1, 2, 3, 4, 5])
def test_index_cap_is_exact_at_perfect_powers(s):
    # floating point gets these wrong (int((q^6)^(1/6)) = q - 1 for most q at s = 3)
    for q in list(range(2, 400)) + [3423, 102507529]:
        x = q ** (2 * s)
        assert omega_k._cap_indice(1, s, x) == q
        assert omega_k._cap_indice(1, s, x - 1) == q - 1
        assert omega_k._cap_indice(7, s, 7 * x) == q            # B // N_C
        assert omega_k._cap_indice(7, s, 7 * x - 1) == q - 1


def test_exponent_cap_and_cabe_at_the_boundary():
    for n_min, p, e_p in ((25, 7, 2), (25 * 49, 5, 2), (10**20, 31, 4), (3, 2, 2)):
        for B in (n_min, n_min * p**3, n_min * p**3 - 1, n_min * p**7 + 1, n_min - 1):
            a = omega_k._cap_expoente(n_min, p, e_p, B)
            if n_min > B:
                assert a == e_p - 1
                continue
            assert n_min * p ** (a - e_p) <= B < n_min * p ** (a + 1 - e_p)
    assert omega_k._cabe(10, 2, 0, 10) and not omega_k._cabe(11, 2, 0, 10)
    assert omega_k._cabe(1, 2, 3, 8) and not omega_k._cabe(1, 2, 4, 15)
    assert not omega_k._cabe(1, 2, 10**6, 10**300)              # exponent beyond the bits of B


# ---------------------------------------------------------------------------
# End to end: every planted friend below 10^45, at B = N0 and at B = N0 - 1
# ---------------------------------------------------------------------------

def test_the_planted_friends_below_10_45_are_all_but_r24():
    assert len(BOUNDED) == 75 and set(PLANTED) - set(BOUNDED) == {"R24"}


@pytest.mark.parametrize("pid", BOUNDED)
def test_bounded_run_finds_the_friend_at_n0_and_not_below(pid, alvo, bound):
    sig, _ = PLANTED[pid]
    alvo(_I(sig))
    N0 = _N(sig)
    key = tuple(sorted(sig.items()))
    bound(N0)
    st, kills, _ = _run_checked(sig)
    assert key in _found(st)
    assert kills == [], kills[:3]                 # no node of its path drops it
    assert all(_N(f) <= N0 for f in st.amigos)
    bound(N0 - 1)
    st = certifica_omega(len(sig), light=True)
    assert key not in _found(st)
    assert all(_N(f) <= N0 - 1 for f in st.amigos)


def _tight_node(sig: dict[int, int]):
    """The node with every prime but the largest, U, known and fixed, s = 1 and lo the prime
    just below U: when a_U = 2, the bound of Lemma S1 there is N0 itself."""
    S = sorted(sig)
    U = S[-1]
    C = S[:-1]
    return C, int(prevprime(U)), {p: sig[p] for p in C}


TIGHT = [pid for pid in BOUNDED
         if PLANTED[pid][0][max(PLANTED[pid][0])] == 2 and max(PLANTED[pid][0]) < 10**6]


def test_there_are_enough_tight_nodes():
    assert len(TIGHT) >= 30


@pytest.mark.parametrize("pid", TIGHT)
def test_lemma_s1_equality_is_live_at_the_tight_node(pid, alvo, bound):
    sig, _ = PLANTED[pid]
    alvo(_I(sig))
    N0 = _N(sig)
    C, lo, fixos = _tight_node(sig)
    assert int(nextprime(lo)) == max(sig)
    assert omega_k._n_min_node(C, 1, lo, fixos, {}) == N0
    bound(N0 - 1)
    st = StatsK(k=len(sig))
    omega_k._certifica(C, 1, lo, st, dict(fixos), {}, {}, None)
    assert (st.nos, st.mortos_tamanho, st.amigos) == (1, 1, [])
    bound(N0)
    st = StatsK(k=len(sig))
    try:
        omega_k._certifica(C, 1, lo, st, dict(fixos), {}, {}, None)
    except NaoCertificavel:
        pytest.skip("this node is refused, with or without the bound")
    assert st.mortos_tamanho == 0
    assert tuple(sorted(sig.items())) in _found(st)


@pytest.mark.parametrize("E", [45, 40])
def test_the_refused_k10_node_dies_by_size(E, bound):
    # results/PHASE_1.md 8.8: refused without a bound (an index interval of 5.1e8)
    assert omega6.ALVO == Fraction(9, 5)
    C, lo = [5, 7, 11, 13, 31, 97, 52361], 102507528
    n_c = omega_k._n_c(C, {5: 2}, {})
    assert n_c == 620998976249558224543225
    assert omega_k._cap_indice(n_c, 3, 10**E) == {45: 3423, 40: 502}[E]
    bound(10**E)
    st = StatsK(k=10)
    omega_k._certifica(C, 3, lo, st, {5: 2}, {}, {}, None)
    assert (st.nos, st.mortos_tamanho, st.amigos) == (1, 1, [])


def test_the_wide_family_of_k10_dies_at_its_root(bound):
    # results/PHASE_1.md 9.3: the 1 669 wide nodes of the k = 10 census all lie under the
    # side "smallest unknown > 52334" of the split of {5, 7, 11, 13, 31, 97}, a1 = 2, s = 4
    assert omega6.ALVO == Fraction(9, 5)
    C, lo = [5, 7, 11, 13, 31, 97], 52334
    n_min = omega_k._n_min_node(C, 4, lo, {5: 2}, {})
    assert n_min == 25 * 3010007**2 * (52361 * 52363 * 52369 * 52379)**2
    assert 10**52 < n_min < 10**53
    assert [omega_k._cap_indice(omega_k._n_c(C, {5: 2}, {}), 4, 10**E)
            for E in (45, 42, 40, 39)] == [6770, 2855, 1605, 1203]
    bound(10**52)
    st = StatsK(k=10)
    omega_k._certifica(C, 4, lo, st, {5: 2}, {}, {}, None)
    assert (st.nos, st.mortos_tamanho, st.amigos) == (1, 1, [])


def test_bounded_k8_at_10_32_agrees_with_result_g(bound):
    # Result G: no friend of 10 below 10^32 (an independent engine, core/motor.py)
    assert omega6.ALVO == Fraction(9, 5)
    bound(10**32)
    st = certifica_omega(8, light=True)
    assert st.amigos == [] and st.mortos_tamanho > 0 and st.nos < 18390


# ---------------------------------------------------------------------------
# Refusal guards (Block 9, 9.2): a decline is never a kill
# ---------------------------------------------------------------------------

# planted friends whose own path goes through the last-unknown solver (measured by
# _run_checked at the default budget)
SOLVER_ON_PATH = ["P01", "P02", "P09", "P12", "R05", "R20", "R22", "R23", "X16"]


@pytest.mark.parametrize("pid", SOLVER_ON_PATH)
def test_a_tiny_leaf_budget_never_loses_a_friend(pid, alvo, monkeypatch):
    sig, _ = PLANTED[pid]
    alvo(_I(sig))
    monkeypatch.setattr(omega_k, "SOLVER_LEAVES", 0)       # every solver call declines
    try:
        st, kills, steps = _run_checked(sig)
    except NaoCertificavel:
        return                                              # refused: no certificate, no loss
    assert tuple(sorted(sig.items())) in _found(st)
    assert kills == []
    assert "solver" not in steps and st.leaves_declines > 0


def test_the_leaf_budget_declines_exactly_past_the_count(monkeypatch):
    # the decision depends only on the number of vectors of the whole call
    assert omega6.ALVO == Fraction(9, 5)
    C = [5, 7, 11, 13, 31]
    ps = omega_k._prod_min_sup(C, {5: 2}, {}, {})[1]
    out = omega_k._ultimo_desconhecido(C, 31, {5: 2}, 0, 0, ps)
    n = omega_k._SOLVER_INFO["folhas"]
    assert out is not None and n > 1 and omega_k._SOLVER_INFO["declinio"] is None
    monkeypatch.setattr(omega_k, "SOLVER_LEAVES", n)
    assert omega_k._ultimo_desconhecido(C, 31, {5: 2}, 0, 0, ps) == out
    monkeypatch.setattr(omega_k, "SOLVER_LEAVES", n - 1)
    assert omega_k._ultimo_desconhecido(C, 31, {5: 2}, 0, 0, ps) is None
    assert omega_k._SOLVER_INFO["declinio"] == "leaves"


def _ordem(p: int, r: int) -> int:
    o, x = 1, p % r
    while x != 1:
        x = x * p % r
        o += 1
    return o


def test_e_ordem_with_the_minimal_divisors_and_its_decline(monkeypatch):
    divs = omega_k._divisores_impares_maiores_que_1
    for r in [7, 11, 13, 31, 43, 61, 127, 151, 211, 331, 337]:
        for p in [5, 7, 11, 13, 17, 19]:
            if p == r:
                continue
            o = _ordem(p, r)
            for m in range(3, 3 * r, 2):
                d = divs(m)
                exato = o == m
                assert omega_k._e_ordem(p, r, m, omega_k._primos_minimos(set(d))) == exato
                # any divisors > 1 of m in place of its primes: False stays a proof
                if not omega_k._e_ordem(p, r, m, sorted(d)):
                    assert not exato
    assert omega_k._primos_minimos({3, 9, 5, 15, 45}) == [3, 5]
    monkeypatch.setattr(omega_k, "FATORA_BITS", 0)                 # decline above 0 bits
    st = StatsK()
    assert omega_k._e_ordem(5, 31, 3, None, st) is True            # 5^3 = 1 mod 31: decline
    assert omega_k._e_ordem(5, 31, 9, None, st) is True            # ord is 3, declined: True
    assert omega_k._e_ordem(5, 31, 7, None, st) is False           # 5^7 != 1: a proof
    assert st.e_ordem_calls == 3


# ---------------------------------------------------------------------------
# The call sites of S1 and S2, isolated at the tight nodes
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("pid", TIGHT[:12])
def test_lemma_s1_kills_only_above_the_bound_and_never_reads_maximos(pid, alvo, bound,
                                                                    monkeypatch):
    # one prime of C left free with minimos = its exponent and a larger upper bound: the S1
    # bound is still N0 (an upper bound must never enter it)
    sig, _ = PLANTED[pid]
    alvo(_I(sig))
    N0 = _N(sig)
    C, lo, fixos = _tight_node(sig)
    p = C[-1]
    del fixos[p]
    minimos, maximos = {p: sig[p]}, {p: sig[p] + 10}
    monkeypatch.setattr(omega_k, "_particao", lambda *a, **k: [])   # only the entry acts
    for B, mortos in ((N0, 0), (N0 - 1, 1)):
        bound(B)
        st = StatsK(k=len(sig))
        omega_k._certifica(C, 1, lo, st, dict(fixos), dict(minimos), dict(maximos), None)
        assert st.mortos_tamanho == mortos


def _recusa(*a, **k):
    raise NaoCertificavel("forced decline: the index fallback runs")


@pytest.mark.parametrize("pid", TIGHT[:12])
def test_lemma_s2_cap_is_attained_in_the_index_loop(pid, alvo, bound, monkeypatch):
    # at the tight node the fallback enumerates U and N0 = N_C·U^2: the cap of S2 is U itself
    sig, _ = PLANTED[pid]
    alvo(_I(sig))
    N0 = _N(sig)
    C, lo, fixos = _tight_node(sig)
    n_c = omega_k._n_c(C, fixos, {})
    assert omega_k._cap_indice(n_c, 1, N0) == max(sig)
    monkeypatch.setattr(omega_k, "_particao", _recusa)
    bound(N0)
    st = StatsK(k=len(sig))
    omega_k._certifica(C, 1, lo, st, dict(fixos), {}, {}, None)
    assert st.ramo_i == 1 and tuple(sorted(sig.items())) in _found(st)
    bound(N0 - 1)
    st = StatsK(k=len(sig))
    omega_k._certifica(C, 1, lo, st, dict(fixos), {}, {}, None)
    assert st.amigos == []


def test_size_lemmas_on_random_consistent_nodes():
    # a short run of experiments/check_size_lemmas.py (its default is 10^4 signatures)
    from experiments import check_size_lemmas as chk
    rng = random.Random(1)
    erros = []
    for _ in range(300):
        sig = chk.assinatura(rng, pequena=False)
        N0 = _N(sig)
        for no in chk.nos_aleatorios(rng, sig, 6):
            erros += chk.checa(sig, N0, *no)
    assert erros == []
