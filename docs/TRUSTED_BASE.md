# What must be correct for TypedGP's words to be true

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

*27 December 2026.* If a module in a row is wrong, the word in that row can be false. Sizes count every module the word depends on.

| Word | Means | Rests on |
|---|---|---|
| **Proved** (`--check`) | true wherever the printed conditions hold | `Term` (reading and printing), `Poly`, `Normal`, `Interval`, `Ball`, `BallEval`, `Complex`, `Zeta`, `Check`; GHC's integers; **the system's `exp`, `log`, `sin`, `cos`**. 3,558 lines |
| **Proved** (`--prove`) | the same | `Term`, `Poly`, `Normal`, `Univariate`, `Prove`, and `Zeta` for exact values. 3,498 lines, no floating point in the decisions |
| **False** | the printed values break the claim | `Term`, `Interval`, `Decide`, `Ball`, `Zeta` |
| **Internally certified** | proved by TypedGP and by nobody else | the rows above |
| **Lean verified** | Lean accepted the printed Lean statement | Lean's kernel and Mathlib; `Lean.hs` for the translation, for matching messages to claims and for refusing `sorry`; **a person** for whether the Lean statement says what was meant |
| **Audit passed** | the records are consistent | `Json`, `Registry`, and everything above. **It does not run Lean unless `--recheck` is given** |
| **Law found** | equal to the known law under the frozen judge | `Parse`, `Canonical`, `Identities`, `Equivalence`; protected arithmetic; an added constant is forgiven |

*Internally certified* and *Lean verified* must never be added into one number.

## State of the evidence

*All gates were run again on 1 January 2027 on the program of the real-data study.*

| Gate | Wanted | Now |
|---|---|---|
| Share of the code run by tests | 90% of lines | 91.9% of the expressions of the library, 92.2% of the exact layer with `Files` ([by module](../experiments/v5/w04/coverage.txt)). Far below in single modules: `Exact.ProofSet` 12%, `Exact.RegistryFile` 60%, `Files` 78%, `Exact.Registry` 80% |
| Planted bugs caught | 80% | 83% (50 of 60 new ones), 29 December 2026; 58% (21 of 36) before. The same 60 planted again: 59 of the 59 that still fit the code are caught, but the tests have since been written knowing ten of them, so this is no new estimate |
| False claims accepted | 0 of 3,000 or more | `--check`: 5 of 4,686, and **0 of 4,717 new ones after the repair**. `--prove`: 0 of both. Lean: 1 mistranslated claim (W24), repaired; since then 0 of 3,706 statements mean something else. **1 January 2027: 0 of 3,749 new false claims** by `--check` and by `--prove` ([output](../experiments/v5/w04/false-claims.txt)); Lean again 0 |
| Checked against another program | yes | mpmath for functions and zeros; exact fractions for claims |
| Readers of claims and files fuzzed | yes | claims: 3,000 damaged and 1,500 oddly written ones, two ways each, no crash, hang or wrong verdict ([program](../experiments/v5/w04/fuzz_claims.py)); registry files: 4,075 damaged ones, nothing lost, 300 programs stopped while writing and 40 races included |

Zero failures would not mean a zero failure rate: these claims are not independent random samples, so the result is a stress test.
