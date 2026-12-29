# Version 4 roadmap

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

From finding formulas to stating, checking and proving claims. The reasons and the full
plan are in [V4_AUDIT.md](V4_AUDIT.md). Every phase keeps the frozen search identical and
adds its tests.

| Phase | Content | State |
|---|---|---|
| 0 | Audit | done, reviewed |
| 1 | Exact numbers, claims with types and assumptions, exact normal forms, intervals | **done**: [foundations](MATHEMATICAL_FOUNDATIONS.md) |
| 2 | Conjecture registry and a real counterexample search | **done**: [protocol](CONJECTURE_PROTOCOL.md) |
| 3 | Lean 4 export and checking, axiom audit | **done**: [protocol](FORMAL_VERIFICATION_PROTOCOL.md) |
| 4 | Sequences, recurrences, search for identities and inequalities | **done**: [methodology](DISCOVERY_METHODOLOGY.md) |
| 5 | Proof search: induction for sums, cases, inequalities | **done**: [proof search](PROOF_SEARCH.md) |
| 6 | Complex numbers, ζ and Z(t) with error bounds | **done**: [ζ and its zeros](ZETA.md); the other domains the directive lists for this phase (algebra, differential equations, physics) are not started |
| 7 | Riemann module on known results | **done**: [plan and list](RIEMANN_RESEARCH_PLAN.md) |
| 8 | Comparison with other systems | **done** for PySR and gplearn: [report](SOTA_COMPARISON_REPORT.md) |
| 9–10 | Independent reproduction, release | |

## Phase 1 acceptance

| Criterion, from the audit | Result |
|---|---|
| Claims are read back as written | 2000 random terms, all exact |
| Conversion keeps values | every found formula that claims can express, exactly |
| Near-identities rejected | 0 of 9,713 accepted; version 3's floating check accepted 9,080 |
| Identities confirmed | 9,952 of 9,952 |
| Enclosures always hold | 981,484 of 981,484 |
| Search output unchanged | identical on all six check suites |
| Tests | 1128, on GHC 9.10.3 and 9.8.4 |

## Phase 2 acceptance

| Criterion, from the audit | Result |
|---|---|
| Planted false statements refuted with an exact witness | 200 of 200 within 1000 values; 124 within 10 |
| True ones never refuted | 0 of 200, at every budget up to 10,000 |
| No status change without its evidence | 400 entries pass the audit; 1194 of 1194 forged entries caught |
| Refutation rate against budget | in [CONJECTURE_PROTOCOL.md](CONJECTURE_PROTOCOL.md), section 6 |
| Search output unchanged | identical on all six check suites |
| Tests | 1150, on GHC 9.10.3 and 9.8.4 |

## Phase 3 acceptance

| Criterion, from the audit | Result |
|---|---|
| 50 textbook identities and inequalities proved in Lean | 50 of 50, with a fixed list of 8 tactics; the list was tuned on these claims (44, 49, then 50), see the protocol, section 6 |
| 50 false variants rejected | 0 of 50 proved |
| Axiom audit; no `sorry` | every proof uses at most propext, Classical.choice, Quot.sound; the registry audit rejects anything else |
| Reproducible with a pinned toolchain | Lean 4.37.1 and Mathlib v4.37.1 pinned in `lean/lean-toolchain` and `lean/lake-manifest.json` |
| Success and time per tactic | in the protocol, section 6 |
| Translation table | in the protocol, section 2 |
| Lean optional | TypedGP builds and its tests pass with GHC alone |
| Registry | 7 of the 8 open example claims formally verified; `--audit --recheck` runs Lean again on each |
| Search output unchanged | identical on all six check suites |

## Phase 4 acceptance

| Criterion, from the audit | Result |
|---|---|
| Recurrences rediscovered on held-out classics | 40 of 40 holonomic found, checked on 84 to 95 equations not used to find them; 10 of 10 non-holonomic, nothing found. Two of the 50 (Catalan, primes) were tried by hand before the run; without them 39 of 39 and 9 of 9 |
| Bell numbers and other non-holonomic sequences fail | all 10 |
| Share of non-trivial verified outputs reported | 148 Lean-verified of 3,267 candidates (4.5%), of 1,723 judged (8.6%), of 277 survivors (53%) |
| Feeds phases 2 and 3 | survivors go to the registry with their search evidence; `--formalise` runs Lean on them |
| Search output unchanged | identical on all six check suites |
| Tests | 1176, on GHC 9.10.3 and 9.8.4 |


## Phase 5 acceptance

| Criterion, from the audit | Result |
|---|---|
| Completion rate on 100 summation identities and inequalities fixed before the work | 96 of 100, in 1.5 s; the set was written before the search, the methods after the set, see the disclosure in the protocol |
| False variants | 0 of 20 proved |
| Decidable first | exact decision for rational inequalities in one variable (Sturm sequences); induction whose step is a polynomial identity; cases on signs; certificates checked again in exact arithmetic |
| Lean as the final judge | Lean 4 with Mathlib, with fixed tactics and two fixed induction scripts, proved 54 of the 100, all among TypedGP's 96, and 0 of the 20 false; standard axioms only |
| Search output unchanged | identical on all six check suites |
| Tests | 1189, on GHC 9.10.3 and 9.8.4 |

## Phase 6 acceptance

| Criterion, from the audit | Result |
|---|---|
| First 100 nontrivial zeros enclosed | 100 of 100, each to under 10⁻¹² |
| No others below them | the argument principle gives N(T) = 100 at T = 236.89, so the 100 are all of them, simple and on the line |
| Matching published values | 100 of 100 within Odlyzko's stated 3·10⁻⁹; largest distance 5·10⁻¹⁰ |
| ζ(2), ζ(4) around π²/6, π⁴/90 | both overlap, to 25 digits |
| Error bounds | Euler–Maclaurin remainder derived in [ZETA.md](ZETA.md); Stirling remainder from DLMF 5.11(ii); exact whole-number arithmetic, no floating point |
| Frozen search unchanged | identical on all six check suites; the search's `zeta` is untouched |
| Tests | 1219 on GHC 9.10.3 and 9.8.4 |

## Phase 7 acceptance

| Criterion, from the plan | Result |
|---|---|
| Every TypedGP check of the 18 known results | 18 of 18 pass (`--riemann`, 58 s) |
| Every Mathlib theorem named in the plan has the stated form | 14 of 14 confirmed by Lean, on the second run; the first run failed R12 because the file lacked `open scoped ComplexOrder` |
| Claims with `zeta`, through the translation | 10 of 12 true proved in Lean, 0 of 5 false; misses: `zeta(-1) = -1/12` (the Bernoulli form is not reduced) and `zeta(4) < zeta(2)` (needs π² < 15, not found by nlinarith) |
| The same claims through TypedGP's checker | 10 of 12 true proved (6 exactly, 4 by enclosure; the 2 equalities with π stay undecided, as they must), 5 of 5 false refuted |
| Search and earlier results unchanged | frozen output identical on six suites; phase 4's identity search gives the same counts |
| Tests | 1231 on GHC 9.10.3 and 9.8.4 |

## Phase 8 acceptance

| Criterion | Result |
|---|---|
| Unseen problems chosen by others | rows 51 to 100 of the published Feynman table |
| Rules, scorer, programs and tables fixed before the first run | yes, with checksums in `compare/results/frozen.txt` |
| Same tables, time, cores and judge | yes; 2,100 runs, none unreadable, late answers counted as failures |
| Default and recommended settings | both at 5 and 30 s; recommended only at 300 s |
| Losses reported | yes: PySR gets more exact constants, and wins under a strict reading of the answers |
| Systems covered | PySR and gplearn. **Not run:** Operon, AI Feynman, SINDy |
| Search output unchanged | identical on all six check suites |
| Tests | 1231 on GHC 9.10.3 and 9.8.4 |
