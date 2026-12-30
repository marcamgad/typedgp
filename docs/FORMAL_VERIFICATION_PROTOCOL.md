# Formal verification protocol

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

Version 4, phase 3. How a TypedGP claim becomes a Lean 4 theorem, how Lean is asked to prove
it, and what a Lean proof does and does not establish. The claims and their meaning are in
[MATHEMATICAL_FOUNDATIONS.md](MATHEMATICAL_FOUNDATIONS.md); the registry is in
[CONJECTURE_PROTOCOL.md](CONJECTURE_PROTOCOL.md).

## 1. What a Lean proof establishes

Five things are kept apart, as the version 4 directive asks:

| | Established by |
|---|---|
| The Lean file is valid | Lean accepts it |
| The theorem compiles | no error in that theorem |
| It uses accepted foundations | `#print axioms` lists only `propext`, `Classical.choice`, `Quot.sound`; no `sorry`, no `native_decide` |
| Its hypotheses are correctly stated | the translation below, which is mechanical and tested |
| It says what the claim means | **a person**, reading the Lean statement, which is printed and stored with every proof |

Lean is the final authority on the proof, not on whether the statement is the right one.
TypedGP records a claim as *formally verified* only after the first three, and keeps the Lean
statement next to it for the last two.

## 2. Translation

Every term is read in the real numbers, as in TypedGP:

| TypedGP | Lean 4 with Mathlib |
|---|---|
| `x : real` | `(x : ℝ)` |
| `n : nat`, `k : int`, `q : rat` | `(n : ℕ)`, `(k : ℤ)`, `(q : ℚ)`, used as `(n : ℝ)`: arithmetic never truncates |
| `5`, `-3`, `1/3`, `0.1` | `(5 : ℝ)`, `(-3 : ℝ)`, `((1 : ℝ) / 3)`, `((1 : ℝ) / 10)` |
| `a + b`, `a - b`, `a * b`, `a / b` | the same, fully bracketed |
| `-a` | `(-a)` |
| `a^n`, n ≥ 0 | `(a ^ n)`, a natural-number power |
| `a^-n` | `(a ^ (-n : ℤ))`, an integer power |
| `sin cos exp log sqrt` | `Real.sin Real.cos Real.exp Real.log Real.sqrt` |
| `abs(a)` | `|a|`, and `|(|a|)|` for one inside another, since Lean reads `||` as "or" |
| `pi`, `e` | `Real.pi`, `Real.exp 1` |
| `= /= < <= > >=` | `= ≠ < ≤ > ≥` |
| `sum(k = a .. b, t)`, `prod(...)` | `(∑ k ∈ Finset.Icc a b, t)`, `∏`: limits and index in ℕ if the limits use only `+`, `*`, powers, whole numbers from 0 and `nat` variables; otherwise in ℤ, with `-` and `int` variables too |
| any other limit: division, `abs`, a sum, a negative power, a `rat` or `real` variable | `sorry`, so Lean can never prove it |
| a name Lean reserves, such as `at` | `«at»` |

**Where terms are defined becomes hypotheses.** In Lean, `x / 0 = 0`, `Real.sqrt` of a negative
number is 0 and `Real.log 0 = 0`. TypedGP's claims are about points where both sides are defined,
so the theorem assumes it, in this order:

1. where the assumptions' terms are defined;
2. the assumptions;
3. where the two sides of the conclusion are defined: `t ≠ 0` for each divisor and base of a
   negative power, `0 ≤ t` under each square root, `0 < t` under each logarithm.

```
forall x : real. (x^2 - 1)/(x - 1) = x + 1
theorem claim : ∀ (x : ℝ), (x - (1 : ℝ)) ≠ 0 → (((x ^ 2) - (1 : ℝ)) / (x - (1 : ℝ))) = (x + (1 : ℝ))
```

**Limits are where the two languages differ most.** In ℕ, `0 - 1` is 0. Until 28 December 2026 limits were always written in ℕ, so a range `0 .. n - 1` that is empty at
n = 0 had one term in Lean, and Lean proved a false claim ([V5_AUDIT.md](V5_AUDIT.md), F3). A condition from inside a sum is assumed only where the sum has terms:
`(1 ≤ n → x ≠ 0)`. One that uses the index is not stated: the theorem then says more than the claim, which is safe for a false claim.

**Every known difference between Lean's functions and TypedGP's.** Lean's functions have a value everywhere. So Lean can prove a statement about places where the claim says nothing, and such a proof
shows nothing. Since 28 December 2026 every proof, also one by Lean, first passes one check (`TypedGP.Exact.Standing`): is there a value the claim speaks of, and what does the proof rest on?

| Lean with Mathlib | TypedGP | What happens to a claim that depends on it | Test (`MeaningSpec` unless named) |
|---|---|---|---|
| `x / 0 = 0` | undefined | "says nothing" if no value is left, otherwise the divisor is named | Lean's 1/0 = 0; a divisor that can be 0 is named |
| `0 ^ (-1) = 0` | undefined | the same | Lean's 0^-1 = 0; a power's base |
| `log 0 = 0` | undefined | the same | Lean's log(0) = 0 |
| `log (-x) = log x` | undefined | the same | Lean's log(-x) = log(x); a logarithm's argument |
| `sqrt (-x) = 0` | undefined | the same | Lean's sqrt(-x) = 0; a root's argument |
| `riemannZeta 1` is a number | undefined | the same | Lean's zeta(1); zeta's argument |
| any of these for one index of a sum or product | the whole sum is undefined | the same; the condition reads "for every k from .. to .." | six tests "inside a sum" or "inside a product" |
| in ℕ, `0 - 1 = 0` | -1 | written in ℝ or ℤ, never cut off | Lean's natural 0 - 1 = 0; `LeanSpec`: 6 tests of limits |
| in ℕ, `1 / 2 = 0` | 1/2 | written in ℝ; in a limit refused | Lean's natural 1 / 2 = 0; `LeanSpec`: a limit that may be no whole number |
| a limit must have a whole type | a limit that is not whole is undefined | Lean gets `sorry`; TypedGP names the limit | a limit that is no whole number; a real limit |
| a sum over an empty range is 0, a product 1 | the same | a warning, since it is a convention | six tests of sums without terms |
| `x ^ 0 = 1`, also for x = 0 | the same | no warning | none needed: no difference |

Assumptions that can never hold are the same trap without Lean, and are caught by the same check (nine tests). **This list is what was found by reading and by tests; no one has proved it complete.**

`x^0` is 1 for every x in both. A claim TypedGP calls *conditionally proved* states its
conditions as hypotheses in Lean, so a Lean proof of it is a proof of the claim as TypedGP
means it.

## 3. Tactics

A fixed list, the same for every claim, tried one at a time:

| Tactic | For |
|---|---|
| `norm_num` | arithmetic with numbers |
| `ring` | polynomial identities |
| `field_simp`, `ring` | identities with denominators, using the hypotheses that they are nonzero |
| `positivity` | after moving everything to one side |
| `nlinarith` with squares | inequalities; hints are squares of the variables, of each variable minus and plus 1, of their sums and differences, and products of positive hypotheses |
| `simp` with known facts | identities of the functions (`sin² + cos² = 1`, `log (exp x) = x`, …), then `field_simp`, `ring_nf`, `nlinarith` |
| `nlinarith` with known facts | inequalities with functions; hints are Mathlib facts about each function at its argument in the claim, such as `Real.add_one_le_exp` |
| facts from the hypotheses | facts that need a condition, with the condition taken from the theorem's hypotheses: `Real.exp_log`, `Real.log_mul`, `Real.log_le_sub_one_of_pos` for each logarithm, `div_mul_cancel₀` for each division, `Real.pi_gt_three` when π appears, `Nat.cast_nonneg` for natural variables; then `linarith`, `nlinarith`, or moving the goal to the integers with `norm_cast`, where a strict inequality leaves a gap of one. Added after the first measurement, see section 6 |

Hints are made from the parts of the claim, never chosen for one claim by hand. `polyrith` is
not used because it needs a network.

## 4. Using it

The Lean project is `lean/` in the repository: Lean 4.37.1 and Mathlib v4.37.1, pinned by
`lean/lean-toolchain` and `lean/lake-manifest.json`. TypedGP does not need it to build.

```bash
# once: install elan, then in lean/
lake update          # fetches the pinned Mathlib and its prebuilt files

typedgp --lean "forall a b : real. a^2 + b^2 >= 2 a b" --lean-bin <toolchain>/bin/lean --lean-project lean
typedgp --formalise              # every open claim in the registry
typedgp --audit --recheck        # replay the registry, and run Lean again on every Lean proof
```

`--lean-bin` is the `lean` of the pinned toolchain; `lean` on the path works if elan has made
4.37.1 the default. TypedGP writes `lean/work/<name>.lean`, runs `lean --json` on it with the
search path `lake env` would set (the build folder of every package in
`lean/lake-manifest.json`), and reads Lean's messages. Lake is not run, because loading it
costs as much as loading Mathlib. `--formalise` records a failed proof as a failed attempt with
Lean's last error; `--refresh --recheck` records the tactic that failed, without the error.

**Speed.** Every run of Lean loads Mathlib, about 2.3 GB of compiled files. On a solid-state
disk that takes seconds. On the hard disk of the machine these results were measured on, it
took 15 to 40 minutes, because Lean reads those files in small scattered pieces, and once 85 s
when they were still in memory. So TypedGP puts everything it wants checked into one file, and
`--formalise` checks the whole registry in one run. Antivirus software that inspects each file
Lean opens makes this far slower again; on Windows, excluding the Lean toolchain and
`lean/.lake` from scanning, for the folders and for the `lean.exe` process, removed that.

## 5. In the registry

A Lean proof is stored with Lean's version, Mathlib's version, the Lean statement, the tactic
and the axioms. It moves any status except *refuted* to *formally verified*; a Lean proof of a
refuted claim would be a contradiction, and is recorded as one. The audit checks that the stored
statement is the one TypedGP writes for the claim today, that the axioms are the standard three
at most, and that the tactic is one TypedGP knows. All of that is text anyone can copy, so it is
not enough: the entry is confirmed only by `--audit --recheck`, which runs Lean again on the
statement and the tactic and compares the axioms. Without it the audit fails and says so.

**Failed attempts** are tried again with `--audit --recheck`, with the tactics the note speaks of. If Lean now proves the claim, the
entry is not confirmed. Without `--recheck` the audit counts such notes as not checked; they give no status ([W56](WEAKNESS_REGISTER.md)).

## 6. Measured

`typedgp-bench --lean-acceptance`: the 50 textbook claims of `TypedGP.Exact.Textbook` and their
50 false variants, every claim with every tactic, 800 theorems in one file. Lean 4.37.1,
Mathlib v4.37.1 (commit 58f6e1ab), Windows, hard disk.

| Tactic | true proved | false proved | seconds on 100 claims |
|---|---|---|---|
| `norm_num` | 12 | 0 | 13.1 |
| `ring` | 14 | 0 | 5.0 |
| `field_simp`, `ring` | 16 | 0 | 16.5 |
| `positivity` | 2 | 0 | 4.9 |
| `nlinarith` with squares | 21 | 0 | 115.5 |
| `simp` with known facts | 45 | 0 | 205.6 |
| `nlinarith` with known facts | 30 | 0 | 254.5 |
| facts from the hypotheses | 42 | 0 | 354.8 |
| **some tactic** | **50 of 50** | **0 of 50** | |

Every proof uses at most `propext`, `Classical.choice` and `Quot.sound`; none uses `sorry`.
Times are Lean's own clock between theorems, so they leave out loading Mathlib; the whole run
took 1347 s with the files still in memory from an earlier run.

The list was not right the first time, and the record of how it changed is part of the result:

1. Seven tactics, `lake env lean`, Lean's default limit of 100 errors: Lean stopped after the
   first 29 claims. 0 proved, a fault of the harness, not of the tactics. The limit is now
   raised, since every failed attempt is an error.
2. Seven tactics: 44 of 50 true, 0 false. Not proved: `exp (log x) = x`, `log (xy)`,
   `log x ≤ x − 1`, `n² ≥ n` over the naturals, `x + 1/x ≥ 2`, `π > 3`, all needing a fact
   with a condition or a fact about π.
3. Eighth tactic, *facts from the hypotheses*: 49 of 50, 0 false. Not proved: `x + 1/x ≥ 2`,
   which after clearing the denominator needs `(x − 1)² ≥ 0`.
4. Squares of each variable minus and plus 1 added to every `nlinarith` hint list: 50 of 50,
   0 false.

Steps 3 and 4 were made after seeing which claims failed, on the same 50 claims, so 50 of 50
measures how well the list fits these claims, not how it does on claims it has not seen. Each
change is general, made from the shape of the claim and never naming one claim, but a fresh set
of claims is the honest test, and has not been run.

A false claim can never be proved if Lean is sound and the translation is right, so 0 of 50
checks the translation more than Lean: a wrong translation, such as integer division where
real division was meant, could make a false claim provable.

