# Version 3 audit

Phase 0 of version 3, dated 2026-12-25. Everything here describes version 2
(0.2.0.0), before any version 3 change. "Reproduced" means it was run; anything
found only by reading says so.

**In one paragraph.** Version 2 is a good curve fitter that often finds the law
as a by-product. It is close in 1049 of the 1180 clean benchmark runs and exact
in 536. It cannot say which of the two happened, because it has no way to
compare two formulas other than their values. The laws it misses are mostly of a
few general kinds (a reciprocal, a root or an exponential of a simple sum) that
its regression step cannot express. And it sometimes reports formulas that are
undefined on its own training data.

## 1. Architecture

31 library modules, about 10,400 lines, `base` only, no dependency cycles.

| Layer | Modules | Job |
|---|---|---|
| Language | `Expr` `Eval` `Pretty` `Simplify` `Canonical` `Differentiate` | trees, protected arithmetic, algebra |
| Numbers | `Vector` `Columns` `LeastSquares` `Random` `Parallel` | columns, regression, random numbers |
| Data | `Data.Dataset` `Spectral` | rows, folds, frequency detection |
| Scoring | `Fitness` `LocalSearch` `Solve` | error, size, constants, the stepwise rival |
| Search | `Gen.Grow` `Ops.*` `Population` `Evolution` | generations |
| Judging | `Consensus` `Uncertainty` `DomainStats` | agreement between seeds, intervals |
| Outside | `Config` `Checkpoint` `Report` `Benchmark` `Problems` | settings, files, suites |

One run: read rows → detect frequencies → make a population → repeat (score,
select, breed, refine constants every 5th generation) → polish the finalists →
add the formulas `stepwise` built by regression alone → pick the shortest
description → tidy → report.

A new operator touches 12 places. The compiler finds all but three: the
generation weights in `Expr`, the parser in `Checkpoint`, and the names in
`Benchmark`.

## 2. Mathematical subsystems

| Finding | Status |
|---|---|
| **Formulas undefined on the training rows can win.** `y = 3 log(x²) + y`, x from −3 to 3, is reported as `y + 6 * log(x)`, undefined on 46% of rows. The warning is printed, but `6 * log(abs(x))` has the same values and is valid | reproduced, 2 of 2 seeds |
| `sqrt` of a negative number counts as valid everywhere, because the printed form is `sqrt(...)` while the program computes the root of the absolute value | by reading |
| `canonicalise` has no common denominator, so `1/(1/a + n/b)` and `a b/(b + n a)` are not recognised as equal | by reading |
| No trigonometric identities. `sin(x)cos(y)` and its sum form look different | by reading |
| `Consensus.sameLaw` treats numerical agreement on the data and a 1.5× wider range as equality. That is a sound heuristic, but it is not proof and is not labelled as one | by reading |
| `Expr.provablyNonNegative` has a branch that can never succeed (even powers written with `Pow`) | by reading, harmless |

## 3. Numerical correctness

| Finding | Status |
|---|---|
| Regression by twice-applied Gram–Schmidt, damping by Levenberg–Marquardt: sound, and tested | tests |
| **The same law is found or missed depending on the unit of x.** `5 exp(-1.25x)` with x to 2 is found by 2 of 3 seeds. With x to 20000 it is found by 0 of 3, which all return a difference of two sines and a root | reproduced |
| Oscillation does not have this problem: `2 sin(3x)` is found by 3 of 3 seeds with x multiplied by 1000 and by 0.001 | reproduced |
| Division treats any denominator under 1e-9 as zero, whatever the unit | by reading |
| Derivatives in the solver are forward differences, about 7 good digits. Enough near a solution, slower than exact ones | by reading |
| **With noise no constant is ever simplified, and nothing says that it could be.** `x*y` plus noise gives `0.9998 * (x * y) + 0.0095`, with no statement that 1 and 0 fit equally well | reproduced, 3 of 3 seeds |

## 4. Search

- `stepwise` builds only sums of simple terms. It has no reciprocal, root or
  exponential of a sum. **This matches the list of failures**: gaussian 0%,
  keijzer-14, lens, resonance, relativity, planck and the Livermore
  exponentials are all one outer function away from a sum it could build.
- Probe outside the benchmark: `1/(1/x + y²/5)`, 100 clean rows: 0 of 3 seeds.
- Every run spends nearly all its time in evolution, and evolution contributes
  little on problems regression can reach (see the ablation in
  [v2-results.md](v2-results.md)).
- Crossover and mutation rates are fixed. Diversity is by distinct score only,
  with nothing on behaviour. No evidence yet that this costs anything.
- The seed changes little in the regression step, by design. So on a problem
  regression gets wrong, all seeds tend to be wrong **in the same way**, and
  agreement between seeds is weaker evidence than it looks. The three identical
  wrong answers in section 3 are an example.

## 5. Benchmark method

| Finding | Consequence |
|---|---|
| Truths are functions, not formulas | nothing about structure can be measured |
| "Exact" means values within 1e-6 | impossible with noise, where the score is 0% even if every law is right |
| No count of runs that have the right form with imprecise constants | the most useful number for real data is missing |
| No count of formulas that are undefined on the training data | the fault in section 2 is invisible in the tables |
| Every problem has now been run on version 2 | **no blind problem is left** |
| Four or more inputs: 2 problems of 59 | says little about physics-like data |

[SRBench](https://arxiv.org/abs/2107.14351) (La Cava et al. 2021, definition
4.1) counts a formula as a *symbolic solution* if it differs from the truth only
by a constant or a factor. Version 3 needs a measure of that kind.

## 6. Performance

Profile of one run (500 formulas, 80 generations, 100 rows, optimised build):

| Where | Time | Memory |
|---|---|---|
| Dot products in regression | 46% | 66% |
| Evaluating columns | 17% | 17% |
| `exp` and `pow` | 16% | 3% |
| Building the linear fits | 7% | 5% |

This is arithmetic that has to be done, not waste. There is no cheap win left of
the kind version 2 found. `dot` was the exception:
written without its arguments it was not inlined, and took 2.4 ns per element
instead of 1.1. Fixed, with identical results; whole runs did not get
measurably faster.
Speed is not what limits version 3.

## 7. Technical debt

- `Config` has 48 fields; four version 2 mechanisms show no measurable benefit.
- `bench/Main.hs` duplicates flags of `app/Main.hs`.
- `Checkpoint`'s parser is not checked by the compiler against `Expr`.
- `descriptionLength` charges nine symbols per node regardless of how many
  inputs there are, and every constant the same.
- CI tests GHC 9.6.7 and 9.10.1 on Linux. Neither was run locally; 9.10.3 and
  9.8.4 on Windows were.

## 8. Research opportunities

| Idea | Expected gain | Evidence so far |
|---|---|---|
| Fit a sum to a *transformed* target: log y, 1/y, y², 1/y² | large | failure list, section 4; used by AI Feynman (Udrescu and Tegmark 2020) |
| Rational functions through `y·Q(x) = P(x)` | large | same |
| Measure structure, not only values | makes everything else measurable | section 5 |
| Say which simple constants the data allow | large with noise | section 3 |
| Write protected functions with what they compute | removes a class of wrong answers | section 2 |
| Compare against a formula the user already has | useful, cheap | none |
| Piecewise formulas | 2 known problems | hinge is already 100%; step 25% |
| Units of measurement | large in physics | needs the user to supply units |
| Differential equations from time series | new kind of problem | none |
| Adaptive operators, archives of diverse formulas | unknown | none |
| Neural guidance | unknown | would break "no dependencies" |

## 9. The five changes, in order

Scored 1 (poor) to 5 (good). For complexity and risk, 5 means low.

| | Change | Impact | Feasible | Simple | Verifiable | Safe | Sum |
|---|---|---|---|---|---|---|---|
| 1 | **Measure laws**: truths as formulas, levels of equality, structure recovery | 4 | 5 | 4 | 5 | 5 | 23 |
| 2 | **Links and rationals**: regress on log y, 1/y, y², 1/y², and `y·Q = P` | 5 | 5 | 3 | 5 | 4 | 22 |
| 3 | **Valid by construction**: never report a formula its own rows break | 3 | 5 | 4 | 5 | 4 | 21 |
| 4 | **Constants with evidence**: intervals, and which simple values fit | 4 | 4 | 3 | 5 | 4 | 20 |
| 5 | **Rival explanations**: report formulas the data cannot tell apart, and where they would differ | 4 | 4 | 3 | 4 | 5 | 20 |

Change 1 goes first although change 2 matters more, because without it nobody
could tell whether change 2 worked.

## 10. Baseline

Version 2, 20 seeds, default settings; full tables in
[v2-results.md](v2-results.md). The program that produced them is kept unchanged
for comparisons.

| Suite | Within 5% | Exact |
|---|---|---|
| Core | 180 / 180 | 165 / 180 |
| Extended | 433 / 560 | 211 / 560 |
| Livermore | 436 / 440 | 160 / 440 |
| Core with 5% noise | 179 / 180 | 0 / 180 |

## Risks

| Risk | Guard |
|---|---|
| Tuning on the known failures | the blind suite below; only seeds 101 and up while developing |
| Links make close imitations more convincing | description length still decides; count "close but not the law" |
| A numerical check is mistaken for proof | every level of equality carries its own name |
| More candidates, more false discoveries | the significance bar rises with the number tried; the pure-noise test |
| Version 2 stops being reproducible | a flag restores it, checked against its saved output |
