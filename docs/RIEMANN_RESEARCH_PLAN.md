# Riemann research plan

<!-- defect-notice -->
> **Defect notice, 28 December 2026.** Version 0.3.0, the only version that checks claims, can call a **false claim proved**:
> 1. **Repaired in the source on 28 December 2026.** `--check` could give a wrong *Proved* or *False* when a number passed about 10³⁰⁸ (`log(1e400) > 1000` was "Proved"). `--conjecture`, `--audit` and the counterexample search use the same code. Every copy up to and including commit `98d93c8` has this defect, and the version number has not changed yet.
> 2. **Repaired in the source on 28 December 2026.** Nested powers whose exponent reached 2⁶⁴ wrapped round, so x^(2^66) = x^(2^67), written with nested powers, was "Proved" by `--check` and `--prove`. Every copy up to and including commit `98d93c8` has this defect too.
> 3. **Repaired in the source on 28 December 2026.** `--lean` mistranslated the limits of sums and products, such as `sum(k = 0 .. n - 1, ...)`, so Lean could prove a different statement. Every copy up to and including commit `98d93c8` has this defect too.
> 4. **Repaired in the source on 28 December 2026.** Claims that say nothing, because a sum in them is never defined or their assumptions can never hold, could be "Proved" without a warning. Now they never are, and a proof names the undefined places and empty sums it rests on. Every copy up to and including commit `98d93c8` has this defect too.
> 5. **Repaired in the source on 28 December 2026.** `--audit` accepted a forged Lean proof, invented searches and other text it had not checked. It now makes every check again, and a Lean proof counts only with `--audit --recheck`. Every copy up to and including commit `98d93c8` has this defect too.
> 6. **Repaired in the source on 28 December 2026.** Not a wrong proof, but lost work: a registry file that was damaged, or being written when the program was stopped, or written by two programs at once, could lose its entries. Every copy up to and including commit `98d93c8` has this defect too.
>
> "No false claim was proved" is true only of the test sets it is said about. [Details](V5_AUDIT.md).
<!-- /defect-notice -->

Version 4, phase 7. The Riemann Hypothesis is the long-term challenge the directive names. It is
not a release requirement, and nothing here pretends to approach a proof. This document
fixes what the Riemann module checks, how, and what each check can and cannot show. It was
written before the module's code, and the list in section 3 is the acceptance list.

## 1. What can honestly be built

- **Trustworthy numbers.** ζ, log Γ, θ and Z with proven error bounds (phase 6, [ZETA.md](ZETA.md)).
- **Known results, checked two ways:**
  - **by TypedGP**: proven enclosures and exact arithmetic, at specific points or over finite
    ranges;
  - **by Lean with Mathlib**: Mathlib's own theorems, reused, not re-proved.
- **ζ in the claim language,** so that a claim such as `zeta(3) < 1.21` can be stated, checked
  and sent to Lean, where `zeta(x)` becomes `(riemannZeta (x : ℂ)).re`.
- **A dependency record:** for each result, what its check rests on.

What cannot be built: a proof of RH. No finite computation decides it. Checking more zeros, or
more cases of an equivalent statement, is evidence of the kind that has existed for a century,
and nothing more.

## 2. The kinds of check

| Kind | Meaning | What it shows |
|---|---|---|
| **Enclosure** | a proven range from ball arithmetic contains the stated value, or lies on the stated side of a bound | the statement holds at that point, or is consistent with it there; never an equality between different expressions |
| **Exact** | exact rational arithmetic over a finite range | the statement holds for every case in the range |
| **Zeros** | sign changes of Z and the argument principle (phase 6) | the zeros below a height, all of them |
| **Mathlib** | a Lean theorem in the pinned Mathlib whose statement is the result | the result holds in general; the proof is Mathlib's |
| **Claim** | a TypedGP claim with `zeta`, translated to Lean and proved there with Mathlib's lemmas | the translation means what it should, and the claim holds |

## 3. The known results (acceptance list)

| Id | Result | TypedGP check | Lean |
|---|---|---|---|
| R01 | ζ(2) = π²/6 | enclosure | `riemannZeta_two`; claim |
| R02 | ζ(4) = π⁴/90 | enclosure | `riemannZeta_four`; claim |
| R03 | ζ(2k) = (−1)^(k+1) 2^(2k−1) π^(2k) B_2k / (2k)!, k = 1..10 | enclosure for each k | `riemannZeta_two_mul_nat` |
| R04 | ζ(0) = −1/2 and ζ(−n) = −B_(n+1)/(n+1), n = 1..20 | enclosure contains the exact rational | `riemannZeta_zero`, `riemannZeta_neg_nat_eq_bernoulli'`; claims at 0, −1, −3, −5 |
| R05 | Trivial zeros: ζ(−2n) = 0, n = 1..20 | enclosure contains 0 | `riemannZeta_neg_two_mul_nat_add_one`; claims at −2, −4 |
| R06 | Functional equation ζ(1−s) = 2 (2π)^(−s) Γ(s) cos(πs/2) ζ(s) | both sides at 12 complex points, enclosures overlap | `riemannZeta_one_sub` |
| R07 | Euler product: Π_(p≤P) (1 − p^(−s))^(−1) ≤ ζ(s) ≤ that + P^(1−s)/(s−1), for real s > 1 | s = 2, 3, 4, 3/2, with P = 1000 | `riemannZeta_eulerProduct_tprod` |
| R08 | Dirichlet series: ζ(s) − Σ_(n≤N) n^(−s) lies between (N+1)^(1−s)/(s−1) and N^(1−s)/(s−1), for real s > 1 | s = 3/2, 2, 3, with N = 100 | `zeta_eq_tsum_one_div_nat_cpow` |
| R09 | ζ(s) ≠ 0 for Re s > 1 | enclosures exclude 0 on a grid: σ = 1.01, 1.1, 1.5, 2; t = 0, 10, …, 100 | `riemannZeta_ne_zero_of_one_lt_re` |
| R10 | Pole at 1 with residue 1: (s−1) ζ(s) → 1 | `|(s−1)ζ(s) − 1| ≤ |s−1|` at s = 1 ± 10^(−k), k = 1..6, and at 1 + 10^(−3) i | `riemannZeta_residue_one` |
| R11 | ζ(s̄) is the conjugate of ζ(s) | 10 points | `riemannZeta_conj` |
| R12 | ζ(x) > 0 for real x > 1 | x = 1.001, 3/2, 2, 5, 10, 50 | `riemannZeta_pos_of_one_lt`; claim at 3 |
| R13 | ζ(x) < 0 for real 0 < x < 1 | x = 0.001, 1/4, 1/2, 3/4, 0.999 | none in Mathlib |
| R14 | The first 100 nontrivial zeros lie on the critical line, are simple, and there are no others below them | zeros (phase 6), and comparison with Odlyzko's table | none |
| R15 | Trudgian's bound: \|S(T)\| ≤ 0.112 log T + 0.278 log log T + 2.510 for T ≥ e | S(T) = N(T) − θ(T)/π − 1 between each pair of consecutive zeros of R14, where N(T) is known exactly | none |
| R16 | Bertrand's postulate: a prime in (n, 2n] for every n ≥ 1 | exact, n ≤ 100000 | `Nat.exists_prime_lt_and_le_two_mul` |
| R17 | Rosser–Schoenfeld: π(x) > x / log x for x ≥ 17, and π(x) < 1.25506 x / log x for x > 1 | whole numbers x ≤ 100000, with proven logarithms | none |
| R18 | Lagarias's inequality σ(n) ≤ H_n + exp(H_n) log H_n, equivalent to RH | n ≤ 10000, strict for n > 1 | none; Mathlib's `RiemannHypothesis` is the target statement, not checked |

## 4. Sources

- ζ values, the functional equation, the Euler product and the trivial zeros: standard
  (Titchmarsh, *The Theory of the Riemann Zeta-Function*, ch. 2). In Lean, the Mathlib theorems
  named above.
- R14: Odlyzko's table `zeros1`, used only for comparison. That zeros this low lie on the line is
  classical (Gram, Backlund, Hutchinson, Titchmarsh).
- R15: T. Trudgian, *An improved upper bound for the argument of the Riemann zeta-function on
  the critical line II*, J. Number Theory 134 (2014).
- R17: J. B. Rosser and L. Schoenfeld, *Approximate formulas for some functions of prime
  numbers*, Illinois J. Math. 6 (1962), Corollary 1 and (3.6).
- R18: J. Lagarias, *An elementary problem equivalent to the Riemann hypothesis*, Amer. Math.
  Monthly 109 (2002).

## 5. Acceptance

Phase 7 is accepted when:
- every TypedGP check in section 3 passes;
- every Mathlib theorem named there is confirmed by Lean to have the stated form;
- the TypedGP claims named there are proved in Lean through the translation, or each failure
  is explained.

A failed check is reported as a failure, not dropped. The list is not extended to show success.

## 6. Later, and not promised

- Searching for new relations among zeros, such as gaps and pair correlations against the GUE
  prediction, with the same refutation machinery as phase 4.
- Explicit formulas linking primes and zeros, checked numerically with error bounds.
- Turing's method and the Riemann–Siegel formula, for heights beyond a few thousand.
