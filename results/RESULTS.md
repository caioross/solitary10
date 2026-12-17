# RESULTS — labelled statements (rigour rules: `docs/METHODOLOGY.md`)

Last update: 2026-12-17 (Phase 1, Block 9). Details: `PHASE_0.md`, `PHASE_1.md`.

## Notation

N denotes a hypothetical friend of 10: N ≠ 10 and 5·σ(N) = 9·N (equivalently I(N) = 9/5).

## Theorems re-derived in Phase 0 (own proof + numerical verification + adversarial pass)

| # | Statement | Label |
|---|---|---|
| A | N is odd | `[PROVED]` (PHASE_0.md §4; adversarial §6) |
| B | N is a perfect square | `[PROVED]` |
| C | 25 \| N | `[PROVED]` |
| D | the least prime divisor of N is 5 (2 ∤ N, 3 ∤ N, 5 \| N) | `[PROVED]` |
| E | N ≥ (5·7·11·13·17·19·23·29·31·37)² = 1 529 648 735 150 649 937 048 225 ≈ 1.53·10²⁴ | `[PROVED-CONDITIONAL: A–D + ω(N) ≥ 10 (arXiv:2310.15900)]` |
| E′ | N ≥ 49·(5·7·⋯·37)² = 74 952 788 022 381 846 915 363 025 ≈ 7.50·10²⁵ | `[PROVED-CONDITIONAL: A–D + ω(N) ≥ 10 + Thm 1.9 of arXiv:2404.00624]` |

Remark: A–D reproduce results of Ward 2008 (they are not new); the proof of D here is an
independent variant (it uses only the forced prime 13, not Ward's pair {13, 31}).
E/E′ are direct arithmetic consolidations of the constraints in the literature — no
novelty claim (no search for an identical statement was made; the value is internal to
the project).

## Phase 1, Block 1 — certificates of the search engine (PHASE_1.md)

| # | Statement | Label |
|---|---|---|
| F | Every friend of 10 has ω(N) ≥ 6 (independent reproduction of Ward 2008 by the engine: exact prunings + cyclotomic closure) | `[PROVED-CONDITIONAL: Theorems A–D and the Phase 0 Lemmas + Zsygmondy/cyclotomic identity (classical) + correctness of the engine (adversarial pass PHASE_1.md §1.5) + correctness of sympy in the calls consumed (re-verified without sympy in tests/test_motor_crosscheck.py)]` |
| G | The least friend of 10, if it exists, exceeds **10³²** (certified exhaustive sweep of every signature with ω ∈ {10,11,12} and N ≤ 10³²; ω ≥ 13 impossible for N ≤ 10³² by the product rule; 34.5 million exact equalities tested, zero friends) | `[PROVED-CONDITIONAL: Theorems A–D and the Phase 0 Lemmas + ω(N) ≥ 10 (arXiv:2310.15900) + correctness of the engine (§1.5)]` |

Context for G: certifies, and improves 100×, the UNCERTIFIED claim "least friend
> 10³⁰" (OEIS A074902, cited in arXiv:2404.00624). Honest frontier of the engine:
ω = 6 is not certifiable by index pruning alone (`RamoNaoLimitado`) — coinciding with
the point where the literature needed divisibility chains (target of Block 2).

## Phase 1, Block 2 — divisibility chains (PHASE_1.md, Block 2)

| # | Statement | Label |
|---|---|---|
| H | **Every friend of 10 has ω(N) ≥ 7** (no friend has ω = 6: 19 prefixes, 2 745 complete sets, all killed by the closure by orders; the only prefix with an infinite space, {5,7,11,13,23}, closed by pinning the 6th prime to P ∈ {31, 3221}) | `[PROVED-CONDITIONAL: Theorems A–D and Lemmas/Fact 0 of Phase 0 + Zsygmondy and the Nielsen/Voight valuation formula (classical; formula re-tested exhaustively) + correctness of core/omega6.py and core/cadeias.py (adversarial pass PHASE_1.md §2.5) + correctness of sympy.n_order/factorint/nextprime in the calls consumed (all re-verified by own implementations)]` |

Context for H: **independent, mechanical** reproduction (0.1 s) of Theorem 1.2 of
arXiv:2404.00624, whose published proof is a manual analysis of 19 chains. The
automatic pinning rediscovers by itself the entry **f_3221^11 = 5** of Table 4 of the
paper (built by hand by the authors). Not a new result — it is cross-validation of the
literature by an independent route, and the infrastructure for attacking ω = 8 in Block 3.

## Phase 1, Block 3 — recursive certifier (PHASE_1.md, Block 3)

No new statement. The recursive certifier `core/omega_k.py` (complete case partition
by the budgets v₅ and v₃, with the universal bound a₁ ≤ 1 + (c₅+s)(c₅+s−1) and injective
feasibility of witnesses) **re-certifies ω(N) ≥ 7 independently and briefly** (27
complete sets, 57 nodes) — still without its own adversarial pass, therefore NOT
load-bearing for the label of H, which continues to rest on Block 2.
**ω = 7 remains open** for the method; the frontier is characterised in PHASE_1.md §3.5
and FAILURES.md (state {5,7,11,13,31,331}+P, a_P = 14 forced). *(Superseded in Block 4.)*

## Phase 1, Block 4 — tightening, direct valuations, tails (PHASE_1.md, Block 4)

| # | Statement | Label |
|---|---|---|
| I | **Every friend of 10 has ω(N) ≥ 9** (no friend has ω = 7: 549 nodes, 153 complete sets, 1.5 s; none has ω = 8: 210 456 nodes, 145 659 complete sets, 323 tails, 72 s; zero friends, zero `NaoCertificavel`) | `[PROVED-CONDITIONAL: Theorems A–D and Lemmas/Fact 0 of Phase 0 + Zsygmondy, LTE and the Nielsen/Voight valuation formula (classical) + correctness of core/omega_k.py (STILL WITHOUT its own adversarial pass — NOT load-bearing) and of this block's changes to core/cadeias.py and core/omega6.py (§4.2, not yet adversarially reviewed) + correctness of sympy.n_order/factorint/isprime/nextprime/cyclotomic_poly/divisors in the calls consumed]` |

Context for I: **not new** — Thackeray (arXiv:2310.15900) proves ω(N) ≥ 10. The value is
the mechanical, independent and short (75 s of CPU) reproduction of part of the state of
the art, and the method (exponent commitments closed piece by piece through cyclotomic
factors, branching with a Nielsen tail under a termination measure, complete sets with one
large prime without factoring r − 1) is the instrument for k ≥ 9. The Block 3 wall was a
tightening defect (a₁ committed but left out of the index bounds), not missing theory —
recorded in FAILURES.md. The label of H (ω ≥ 7) continues to rest on Block 2; I only
moves up in label after the recursive certifier's own adversarial pass (targets listed in
PHASE_1.md §4.8 and §5.5).
[Block 7: that pass was carried out (PHASE_1.md §7.4). The counts in row I are those of
Block 4; the current trees have 459 nodes (ω = 7) and 18 390 nodes (ω = 8). Result I is
now the k ≤ 8 part of Result J below and carries its label.]

## Phase 1, Block 5 — the last unknown by cyclotomic equations (PHASE_1.md, Block 5)

No new statement. The lemma Φ_ℓ(U) = ℓ^ε·∏_{q∈C_ℓ} q^{e_q} (ℓ | a_U + 1 with a
witness in C, finite right-hand side, U by exact integer root) replaces the index
enumeration of the last unknown; verified against independent brute force. k = 8 drops
from 210 456 to 90 032 nodes (36 s), same verdict. k = 9 stays blocked by almost-tight
nodes with **two** unknowns (FAILURES.md), the regime in which Thackeray spent 25 h of
CPU; 12 h of brute force were not enough. *(Superseded in Block 7.)*

## Phase 1, Block 6 — Cor. 6 + Prop. 9 (PHASE_1.md, Block 6)

No new statement. Re-derived and implemented with tests against brute force:
Proposition 9 (Wieferich levels through the subgroup of order r−1 of (Z/rᵃ)*) and
Corollary 6 (finite bound a_r ≤ v_r(den) − v_r(num) + levels + Wieferich). An unsafe
bound L on the unknowns was caught by the test comparing it with the real index loop and
closed; in its sound form the bound never fires for k ≤ 8 (same tree as Block 5). The code
keeps `maximos` (inherited upper bounds) and the total-closure lemma. k = 9 remains
open; the diagnosis of §6.3 (partition by B′ with a virtual factor in the tails) is the
candidate Block 7. *(Superseded in Block 7: k = 9 is certified, Result J, and with the
split the bound fires at k = 8 too, 17 branchings.)*

## Phase 1, Block 7 — split at B_min, adversarial pass, ω = 9 (PHASE_1.md, Block 7)

| # | Statement | Label |
|---|---|---|
| J | **Every friend of 10 has ω(N) ≥ 10** (no friend has ω = 9: 2 298 715 nodes, 22 653 splits at B_min, 44 403 branchings by the finite exponent bound, 201 complete sets with a large prime, zero friends, zero `NaoCertificavel`, about 6 minutes on one core; k ≤ 8 as in I) | `[PROVED-CONDITIONAL: Theorems A-D and Lemmas/Fact 0 of Phase 0 + Zsygmondy, LTE and the Nielsen/Voight valuation formula (classical) + correctness of core/omega_k.py, core/cadeias.py, core/omega6.py, core/primality.py and of the primitives ALVO, I_pp, sigma_pp and sup_pp of core/motor.py (adversarial passes: results/PHASE_1.md sections 1.5, 2.5, 7.4, 8.4 and 8.9; replay audit 7.6 with its open items closed in 8.6 except a run on other hardware; planted friends driven end to end, 8.2, with the limit stated in 8.3: the finite exponent bound is tested statement by statement, not end to end) + the primality claims of the run above 2^64, proved when experiments/certify_primes.py --k-max K exits 0 for the same K (this script does not check them; without that run they rest on sympy's BPSW), and sympy.isprime below 2^64 and its answers 'composite' above 2^64 at the sites listed in 8.5 + correctness of sympy.factorint/nextprime/primerange/integer_nthroot/cyclotomic_poly/divisors/totient in the calls consumed]` |

Context for J: **not new** — it is Thackeray's theorem (arXiv:2310.15900, about 25 h of
CPU there, almost all in k = 9). The value is an independent reproduction of the state of
the art by a different method and implementation, in minutes, and a certifier that has
now been attacked (ten claims of the block twice each, on the pre-split code with the
reviewers' own prototypes of the split; eleven accumulated targets on the first commit of
the block; every claimed refutation re-examined twice there; the three code changes made
after that commit sent to two further reviewers; no false kill or false certificate
found; six defects found and closed, two of them latent soundness holes that no completed
run had triggered — PHASE_1.md §7.4, FAILURES.md), and whose k = 9 run has been replayed
and re-derived
decision by decision, family by family, with no defect claimed (PHASE_1.md §7.6). The
finite exponent bound it uses is Thackeray's own (Cor. 6 and Prop. 9). **Not
load-bearing**: E, E′ and G keep citing the published theorem. ω(N) ≥ 11 (k = 10) is NOT
claimed by this project: it was attempted in Block 8 and is not obtained (PHASE_1.md
§8.8). It has since been announced by F. Fifka with a port of this code (arXiv:2611.28126,
preprint; see "Results of others built on this repository" below). *(Label of J updated in Block 8: the target-generic
partition lets planted friends travel through the real partition, every primality claim
above 2⁶⁴ is proved, `n_order` is no longer consumed; see below.)*

## Phase 1, Block 8 — generic target, planted friends, primality proved (PHASE_1.md, Block 8)

No new statement about 10. What changed:

- **Generic target.** `core/omega_k.py` certifies the absence of solutions of
  I(N) = t, or refuses, for any t = num/den with the structural hypotheses (N an odd square, 5 its
  least prime, 3 ∤ N); for t = 9/5 every counter (and, before the last changes of the block, every node) equals the one of
  Block 7. `[PROVED-CONDITIONAL: the statements of PHASE_1.md §8.1, each with a proof in the
  header and docstrings of core/omega_k.py, adversarial round §8.4]`
- **Planted friends end to end.** The 76 planted friends of tests/test_planted.py and
  the 9 145 of the default grid of experiments/planted_sweep.py are found, and no node
  on a friend's path drops it; the mutation check: 74 of 75 mutants killed, with and without the frozen counts; the survivor removes the discriminant check of the certificate verifier, which the step theorem does not need (PHASE_1.md §8.3, §8.5).
  `[VERIFIED-NUMERICALLY: tests/test_planted.py, experiments/planted_sweep.py,
  experiments/planted_mutations.py --no-frozen]`
- **Primality.** All 3 890 integers ≥ 2⁶⁴ that the runs k ≤ 9 rely on being prime are
  proved: 1 191 below ψ₁₃ by trial division and 13 Miller–Rabin bases, 2 699 above by
  elliptic-curve certificates (`data/primality_certificates.json.gz`) checked by the exact
  verifier of `core/primality.py`. `[PROVED: Sorenson–Webster (ψ₁₃) and the
  Goldwasser–Kilian/Atkin–Morain step theorem + correctness of core/primality.py
  (tests/test_primality.py, independent audit PHASE_1.md §8.5)]`
- **ω = 10 not obtained**: the method closes near-tight nodes with at most two unknowns;
  ω = 10 needs three (PHASE_1.md §8.8, FAILURES.md). `[HEURISTIC: measured size of the
  obstruction, 47.5 million nodes in 4 h without leaving a₁ = 2]`
- **New corrigendum** E6 below (Corollary 6 of arXiv:2310.15900).

## Phase 1, Block 9 — size-bounded certifier, census counters, cost probe (PHASE_1.md, Block 9)

No new statement about 10. What changed:

- **Size lemmas S1–S4.** Every friend of the target in a node of the recursive certifier
  satisfies N ≥ N_C·∏u_i² (u_i the s smallest primes above lo outside C), the smallest
  unknown of an index fallback is at most ⌊(B/N_C)^{1/2s}⌋, a fixed or minimum exponent
  and every feeder level must fit under B, and a complete signature above B is not a friend
  ≤ B. With `core.omega6.SIZE_BOUND = B` the certifier proves the bounded statement "no
  friend with ω(N) = k and N ≤ B" or refuses; with `None` the code path is the old one and
  every frozen count of Blocks 3–8 is unchanged. `[PROVED: header of core/omega_k.py,
  experiments/check_size_lemmas.py, adversarial pass PHASE_1.md §9.7]` — a statement about
  the nodes, not about ω(N).
- **Bounded runs** (`experiments/bounded_certifier.py`, PHASE_1.md §9.6): k = 10 at 10⁴⁵
  closes in 33 211 695 nodes with 0 friends, 0 refusals and no primality claim ≥ 2⁶⁴
  (1.45 CPU-hours); k = 9 at 10³², 10⁴⁰, 10⁴⁵ and k = 13, 14, 15, 16 at 10⁴⁵ close too;
  no friend of 10 has seventeen or more prime factors below 10⁴⁵ (the product of the
  seventeen smallest admissible primes squared has 49 digits). `[VERIFIED-NUMERICALLY:
  the stated (k, B), shard files of one code version; the production statement "the least
  friend of 10 exceeds B*" with its full label is the object of Block 10, after the k = 11
  tree at 10⁴⁵ is run; the k = 12 census at 10⁴⁵ closed with 92 711 372 nodes, 0 friends,
  0 refusals, 5.3 CPU-hours]`
- **Census of k = 10 without a bound** (PHASE_1.md §9.3): 17 542 617 nodes before the
  survey stopped at 1 671 wide index fallbacks, all in one family under the node
  {5, 7, 11, 13, 31, 97} with a₁ = 2 and four unknowns; that family dies by S1 for every
  B ≤ 10⁵². `[VERIFIED-NUMERICALLY: survey with --span-cap 1e6; not a certificate]`
- **Cost of a primality certificate** (PHASE_1.md §9.5): seconds below 900 bits, 387 s at
  1 500 bits, 6 178 s at 1 797 bits, unfinished in 2 400 s at 3 000 bits, on one loaded
  core. `[HEURISTIC: one number per size]`
- **Records** (PHASE_1.md §9.0): the submission record of the corrigenda note, with the
  unrecorded items marked as such; `CITATION.cff` version 1.0.0.

## Results of others built on this repository

| Statement | Source | Status here |
|---|---|---|
| Every friend of 10 has ω(N) ≥ 11 | F. Fifka, arXiv:2611.28126 (v1, 18 Nov 2026; math.GM preprint, not refereed) — a PARI/GP port and extension of this certifier, citing commit f4ac551 | Cited, not reproduced: read in full and spot-checked (literature/note_2611.28126.md); the k = 10 run (157 210 962 nodes) is not re-run here. Not used as a hypothesis by any result of this file |
| A friend of 10 exceeds 10³⁸ | same, Corollary 9.1: ω ≥ 11 plus the bounded search of this repository (ported) to B = 10³⁸ for k = 11–14 | Cited, not reproduced: the size argument for k ≥ 15 checked exactly; the bounded search not re-run here. G (10³²) remains this project's own certificate |
| The closure count of commit f4ac551 is unsound (Proposition 7.1) | same, Section 7 | `[VERIFIED-NUMERICALLY: exact arithmetic on the counterexample]` — found independently here as defect 2 of PHASE_1.md §7.4 and closed in §7.3 item 3 before the paper; its counterexample is the regression test `tests/test_omega_k.py::test_fifka_prop_7_1_a_later_pin_dividing_an_earlier_residue_is_not_counted_twice`. No result of this project depended on the faulty count (§7.4) |

Reproducing ω(N) ≥ 11 independently, with this project's own proofs of the band machinery
(saturation dichotomy, region step, saturated listing), planted friends and proved
primality, is the candidate next block.

## Numerical verifications

| Statement | Label |
|---|---|
| No n ≠ 10 with I(n) = 9/5 in [1, 2·10⁶] | `[VERIFIED-NUMERICALLY: exact sieve, experiments/busca_direta.py]` |
| No friend of 10 up to 10¹² | `[PROVED (A–C) + VERIFIED-NUMERICALLY: N = m², m odd, 5\|m, m ≤ 10⁶ — experiments/busca_estrutural.py; unconditional after Phase 0]` |
| The only solution of 5σ(n) = 9n in [1, 10⁷] is n = 10 | `[VERIFIED-NUMERICALLY: adversarial reviewer, independent exact sieve]` |

## Corrections to the literature (full catalogue: `results/ERRATA.md`)

Re-verified on 2026-08-21 in a second independent pass, on the verbatim arXiv text, with
certificates in `experiments/verifica_erratas.py` and `tests/test_erratas.py`
(31 tests). Publication material: `publication/` (E1–E5). The last row was
added on 2026-11-11 (Block 8).

| Finding | Label |
|---|---|
| arXiv:2404.00624 v5 Lemma 2.3 = arXiv:2409.04451 v4 Lemma 23: false as stated (equality at the all-ones partition); statements of Lemma 3.6/24 and Thm 1.10 intact, proofs need the corrected form | `[PROVED: exact counterexample + proved correction]` |
| arXiv:2404.00624 v5, Remark 3.7 eq. (7): the displayed derivation gives Ω(m) ≥ ω(N) + 2a − 2, not +2a−1; eq. (8) becomes Ω(m) ≥ ω(m) + 2a − 1 | `[PROVED: re-derived algebra + 152 integer witnesses]` |
| The bound of Thm 1.10 (2ω+6a−4) is the **exact optimum** of the relaxation used in its proof — the unit missing in eq. (7) is not recoverable by that argument | `[PROVED: exhaustive minimisation, 48 pairs (a, ω)]` |
| arXiv:2404.00624 v5, Cor. 1.11: as proved it supports only N < 5·6^((2^{K−2a+2}−1)²); the original form is repeated in arXiv:2504.08295 §1 | `[PROVED: direct consequence of the item above]` |
| arXiv:2412.02701 v4, Thm 1.2: effective only for 2 ≤ r ≤ 5 (X₆ = 82944/85085 < 1, F₆ = 17017/9216 > 9/5); title/abstract promise all primes | `[PROVED: exact arithmetic, both readings of the condition]` |
| arXiv:2404.00624 v5, Case 12 of Thm 1.2: printed factor 381/361 = I(19²) in place of I(23²) = 553/529; conclusion of the case maintained | `[PROVED: exact recomputation]` |
| arXiv:2310.15900 v2 (and v1), Corollary 6: false as printed — the hypothesis v_q(σ₋₁(n)) = 0 is imposed only on the prime factors q > r of n, but the proof applies it to primes of σ(n) that need not divide n; counterexamples n = 11²·5⁶⁰⁴ (r = 11, bound 1, v₁₁(n) = 2) and n = 13²·3⁵⁰⁶; correct with the hypothesis for every prime q > r. Corollary 7 and the theorem ω(N) ≥ 10 are not affected (the numerator of 9/5 has no prime above 5) | `[PROVED: exact counterexamples (Φ₁₁(5) and Φ₁₃(3) prime) + corrected statement; verifica_erratas.py --bloco e7]` |

## Annotated candidates (WITHOUT own proof yet — do not use as hypotheses)

- q₅ < p_{28ω} (sketch in the note on 2404.05771) and r = 5 admissible in 2412.02701 v4 — `[HEURISTIC/PENDING]`
- Converse of Ward's mod 18 (p ≡ 1 mod 3, 2e ≡ 8 mod 18 ⟹ 9 | σ(p^{2e})) — `[VERIFIED-NUMERICALLY: p ≤ 73, e ≤ 199; short proof sketched in the Ward note]`
- Candidate uniform lemmas for the 2p family: Thackeray's Cor. 6 (odd squares) in its corrected form (hypothesis on every prime q > r, ERRATA.md E6; as printed it is false); N > d(N)²/r² generalising Thm 1.5 of 2504.08295 — `[CONJECTURE/PENDING]`
