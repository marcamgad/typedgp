# Proof search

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

Version 4, phase 5. TypedGP proves claims about finite sums and products, polynomial and
rational inequalities, and absolute values, and writes the proof out step by step. Each step is
either an exact decision or a certificate checked again in exact arithmetic. Code:
`TypedGP.Exact.Prove`, `TypedGP.Exact.Univariate`. The fixed claim set is in `TypedGP.Exact.ProofSet`.

```
typedgp --prove "forall n : nat. sum(k = 1 .. n, k^2 + k) = n * (n + 1) * (n + 2) / 3"
typedgp-bench --proofs development
typedgp-bench --proofs acceptance
typedgp-bench --proofs-lean --lean-bin <lean> --lean-project lean
```

## 1. Sums and products in claims

`sum(k = a .. b, body)` and `prod(k = a .. b, body)` range over the whole numbers from `a` to
`b`. They are empty when `b < a`: an empty sum is 0 and an empty product is 1. The index is bound
inside the body. Powers with a variable exponent are written as products: 2^n is
`prod(j = 1 .. n, 2)` and n! is `prod(k = 1 .. n, k)`.

- **Value**: written out when the bounds are whole numbers, up to 200 terms and 4096-bit numbers.
  Past that there is no value, and the counterexample search treats the point as undecided.
- **Normal form**: a sum with number bounds is written out if it has fewer than 64 terms.
  Otherwise it is an atom, the same atom for equal bounds and equal bodies whatever the index is
  called.
- **Lean**: `∑ k ∈ Finset.Icc a b, body`, with the index a natural number cast to ℝ in the body.
- **The search language** has sums but no products. A product becomes `exp` of a sum of
  logarithms there, which is faithful only where every factor is positive. This is used only for
  numerical work.

## 2. Methods

Claims hold where their sides are defined, as everywhere in the exact layer. A derivation found here is called a proof only after `TypedGP.Exact.Standing` has found a value the claim speaks of; the
conditions that the assumptions do not give, and sums that may have no terms, are printed with it. Of the 96 claims proved in the fixed set, 57 carry such a warning, all of them because a sum or product
from 1 to n is empty at n = 0. The methods are
tried in this order. Each one closes a goal or gives up, and each one is sound on its own.

1. **Normal form.** Both sides have the same exact normal form, or for an inequality their
   difference is a constant of the right sign.
2. **One variable, decided exactly.** Every numerator and denominator is a polynomial with
   rational coefficients. The distinct real roots of their product are isolated between
   rationals by Sturm sequences, starting inside Cauchy's bound. The signs are then read at a
   rational point in each open interval and at each root: at a root, a polynomial is 0 if its
   common factor with the product has a root in the root's interval, and otherwise has the sign
   it has at the interval's left end. For a natural or integer variable, every whole number up
   to the roots' bound is checked, plus one past it. This is a decision procedure: it answers
   true or false for every claim in its fragment.
3. **Cases on `abs`.** Take the innermost `abs(u)`. It is `u` where `u >= 0` and `-u` where
   `u <= 0`, and both cases are proved.
4. **Certificate.** Facts are the assumptions, `v >= 0` for natural variables, squares of
   variables and of their sums and differences, and the induction hypothesis. Each fact is a
   polynomial that is nonnegative, or positive when strict. A denominator is cleared once its
   sign is itself proved. The goal, times 1 or a positive denominator, must equal a nonnegative
   combination of the facts and their pairwise products plus a nonnegative constant. For a
   strict goal, the combination must have a strict part. The combination is found by the first
   phase of the simplex method over the rationals, with Bland's rule. It is then **multiplied out
   again and compared exactly** before it is believed, and it is printed in the proof. This is a
   degree-2 Positivstellensatz certificate, the kind of proof nlinarith looks for.
5. **Induction** on a natural variable in the bounds of a sum or product:
   - Every assumption that mentions the variable must be a numeric lower bound on it. Induction
     starts from the largest such bound.
   - The parts of the claim outside the sums are first proved defined for every value. A
     hypothesis is never empty because of them.
   - The base case is the claim with the variable replaced by its value and the sums written out.
   - In the step, every sum and product at `n + 1` is written through the one at `n`, with the
     last terms taken off. A sum whose lower bound grows loses its first terms. Each rewrite is
     made only where the range is shown not to be negative.
   - The step then closes in one of two ways:
     - **through the hypothesis as an equation**: the goal's difference of sides, as a
       polynomial, is the hypothesis's times a factor that is a nonzero constant or is proved
       nonzero;
     - **by a certificate** with the hypothesis among the facts.
6. **Lemmas.** A sum or product in one natural variable is fitted with a rational function
   `p(n)/q(n)` of least total degree, at most 10, to 30 exact values, with at least 4 values more
   than unknowns. The fit is proved by induction, and `q` is proved nonzero for every `n` from
   the start of the range. Only then does the closed form replace the sum. This is how
   `sum(k)^2 = sum(k^3)`, nested sums, and `sum 1/(k(k+1)) < 1` (true, but not by induction on
   itself) are proved.

The search depth is 7. Cases, induction, lemmas and side goals each use one level.

## 3. Acceptance protocol

The audit fixed the acceptance: the completion rate on 100 summation identities and
inequalities, written before the search. The set was written on 2026-12-26 before any of
`Prove` existed:

- 30 polynomial sums;
- 12 telescoping and rational sums;
- 13 products and sums of products;
- 15 inequalities with sums and products;
- 15 inequalities in one real variable;
- 15 claims with absolute values.

20 false variants were written with it, and none of them may be proved. Before any proof
search existed, the counterexample search was run on all 120:

- it refuted all 20 false ones;
- it refuted none of the 100 true ones;
- the existing checker proved 2 of the 100, by normal form.

**Disclosure.** The set and the search were written by the same author in the same session. The
methods were designed after the set had been written, so the set guided which methods were
built, though no method was changed after the acceptance run. The search was debugged on 12
separate development claims and 3 false ones, all in the same module, which the tests use. The
acceptance run was made once. A second run followed a change that only prints and re-checks
certificates, and it gave the same verdict on every claim.

## 4. Results

| | Result |
|---|---|
| True claims proved | **96 of 100**; since 28 December 2026, 57 of them with a warning |
| False claims proved | **0 of 20** |
| Time, all 120 | 1.5 s |

By group:

| Group | Proved |
|---|---|
| Polynomial sums | 30 of 30 |
| Telescoping and rational sums | 12 of 12 |
| Products and sums of products | 13 of 13 |
| Inequalities with sums and products | 11 of 15 |
| One real variable | 15 of 15 |
| Absolute values | 15 of 15 |

The four not proved, and why:

| Claim | Why not |
|---|---|
| `n >= 1 => sum(k = 1 .. n, 1/k^2) <= 2 - 1/n` | true by induction, but the step needs the hypothesis times `(n + 1)^2/n`, a multiplier of a kind the certificate does not try |
| `sum(k = 1 .. n, 1/k^2) < 2` | not inductive as stated; needs the claim above as a lemma, and the lemma search only fits closed forms |
| `prod(k = 1 .. n, k) <= prod(k = 1 .. n, n)` | the body depends on `n`, so the step cannot take off a last term |
| the Wallis bound with `sqrt(3n + 1)` | square roots are outside the certificate's polynomials |

## 5. Lean as the judge

The proofs above are checked by TypedGP's own exact arithmetic. As an independent check, the
same 120 claims went to Lean 4.37.1 with Mathlib (`--proofs-lean`), with no proof from TypedGP
attached. For every claim Lean tried phase 3's eight fixed tactics. Where the claim has a sum
or a product, it also tried two fixed induction scripts: induction on the natural variable in
the bounds, `Finset.sum_Icc_succ_top` and `Finset.prod_Icc_succ_top` to take off the last
terms, the hypothesis, then `ring`, `field_simp` or `nlinarith`. There were 1,126 theorems
in one file, the scripts were written before the run, and nothing was changed after it.

| | TypedGP | Lean |
|---|---|---|
| True claims proved | 96 of 100 | 54 of 100 |
| with sums or products | 66 of 70 | 30 of 70 |
| without | 30 of 30 | 24 of 30 |
| Proved by both | 54 | |
| False claims proved | 0 of 20 | 0 of 20 |

Every claim Lean proved, TypedGP proved too. Every Lean proof uses at most the three standard
axioms (propext, Classical.choice, Quot.sound). The run took 2970 s, most of it loading Mathlib
from the hard disk. Lean's proofs came from:

| Tactic | Claims |
|---|---|
| induction, last terms off | 24 |
| induction, then nlinarith | 5 |
| simp with known facts | 9 |
| nlinarith with squares | 8 |
| nlinarith with known facts | 4 |
| norm_num | 4 |

So 54 of TypedGP's 96 proofs are confirmed by a proof assistant. The other 42 rest on TypedGP's
exact arithmetic: the Sturm decision, the certificates it re-checks, and the induction steps.
Turning those 42 into Lean proofs is the next step. Each certificate already lists the exact
multipliers that `nlinarith` or `linear_combination` would need, so this is translation work,
not search.

## 6. What it does not do

- No general lemma invention. Lemmas are rational closed forms of single sums, nothing else.
  Strengthening a claim, as `sum 1/k^2 < 2` needs, is out of reach.
- Certificates are degree-2 combinations with at most 22 base facts. Claims needing higher
  products or other multipliers fail.
- No transcendental functions in the deciding methods. Normal forms treat them as atoms, and
  the certificate gives up on them.
- Induction only on natural variables in bounds, one step at a time. No strong induction, and no
  induction on a variable that is not in a bound.
- The certificates and decisions are checked by TypedGP's own exact arithmetic, not by a proof
  assistant. Section 5 shows how many of the claims Lean also proves with its own fixed
  tactics.
