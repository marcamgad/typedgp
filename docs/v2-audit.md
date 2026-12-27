# Audit and baseline before the v2 work

Date: 2026-12-24. Code audited: commit `e8ab676`. GHC 9.10.3, Windows 11,
8 logical cores.

Sections 1 to 7 were written **before** any engine change and are left as they
were. Findings are split into what was reproduced by running the program and what
is only suspected from reading it. Section 8, added afterwards, says what became
of each.

## 1. Baseline

`typedgp-bench --seeds 20`, clean variant, default settings (population 500,
80 generations, 100 points, 25% holdout), from a frozen copy of the binary.

| Problem | Recovery | Exact | Median test nRMSE | Median extrapolation nRMSE | Size | s/run |
|---|---|---|---|---|---|---|
| polynomial | 75% | 35% | 0.0151 | 0.1850 | 22 | 4.35 |
| rational | 0% | 0% | 0.2109 | 3.5421 | 10 | 1.66 |
| power-law | 100% | 0% | 0.0062 | 0.1944 | 19 | 3.35 |
| exponential | 80% | 10% | 0.0189 | 1.0195 | 20 | 3.55 |
| logarithmic | 60% | 15% | 0.0372 | 4.9096 | 17 | 2.62 |
| trigonometric | 95% | 95% | 0.0000 | 0.0000 | 12 | 3.41 |
| mixed | 20% | 5% | 0.0870 | 0.4663 | 26 | 4.40 |
| nested | 65% | 55% | 0.0000 | 0.0000 | 7 | 3.17 |
| interaction | 85% | 85% | 0.0000 | 0.0000 | 6 | 3.00 |
| **mean** | **64%** | **33%** | | | | |

*Recovery* means normalised error under 5% on fresh noise-free data. *Exact*
means under 1e-6, so the formula is the law. Times were taken with three
benchmark processes running side by side on two threads each. Compare them
only with times measured the same way.

Memory is not a problem: 5 MB maximum residency, garbage collection 3% of
elapsed time. Allocation is heavy, at 74 GB for 60 runs.

Tests: 786 of 786 pass.

## 2. Confirmed defects

Each was reproduced by running the frozen binary.

| # | Defect | Evidence |
|---|---|---|
| D1 | **A single `NaN` target makes every formula perfect.** `sanitize` maps NaN to 0, and the aggregated error goes through it. The parser accepts the word `NaN`. | 60 rows of `2x + sin(y)`, one target replaced: the run reports `x`, error `0.000000`, "converged" at generation 0 |
| D2 | `NaN` inputs and infinite values are accepted silently. | One infinite target: every formula scores 1e12 and the search is blind |
| D3 | **Results depend on the units of the target.** Error is in raw units while parsimony and the stopping target are fixed numbers. | Same law, 6 seeds: 6/6 at normal scale, 1/6 with the target × 1000. At × 0.01 it reports 6/6 "converged" at generation 0 with formulas such as `0` and `log(0)` |
| D4 | **`--resume` with `--holdout` leaks the holdout.** The restored population is rescored on all rows. | Restored generation shows error 4.304 where the original had 4.494, and the paths diverge |
| D5 | `--resume` with age-fitness selection changes the search, because ages are not saved. | Generation 7 mean fitness 136.7 against 60.1 |
| D6 | `--resume` with different flags silently continues a different experiment. | Documented in the module, not prevented |
| D7 | **The two elites are nearly always the same formula.** | Identical in about 90% of runs from generation 20 onward, so half the constant tuning is spent twice on one formula |
| D8 | **Winning formulas often rely on invalid arithmetic.** | 8 of 36 winners left their domain on at least 12% of rows, and 6 of those on every row, mostly logs of negative numbers. The report never says so |
| D9 | The configuration dump omits settings that change the run. | `refine-iters`, all binder settings, frequency threshold and resolution are missing |
| D10 | The README and one design comment were out of date. | Fixed separately |

## 3. Suspected, not proven

- Point mutation moves constants by ±0.5 whatever their size, which is far too
  much for 0.01 and far too little for 500.
- The reported best formula is only constant-tuned if its generation was a
  multiple of five.
- Bootstrap refits start from the fitted constants, so the intervals describe
  one local optimum.

## 4. Architecture

```
Expr ── Eval ── Simplify ── Pretty
 │        │
 │      Fitness ── LocalSearch ── Uncertainty
 │        │
Gen.Grow ─ Ops.* ── Population ── Evolution ── Report ── app
 │                                   │
Spectral                          Checkpoint
```

The layering is sound: no cycles, no hidden state, every setting in one place.
Three structural bottlenecks:

1. **Evaluation is row by row**, and every variable reference is a string
   comparison against an association list, for every node, row, formula and
   generation.
2. **Only scoring is parallel.** Breeding, selection and tuning are serial, so
   8 threads give about 2× over one.
3. **Coefficients are searched instead of solved.** This is the main reason
   recovery (64%) and exactness (33%) are so far apart.

## 5. Mathematical contracts

| Operator | Search value outside the domain | True domain |
|---|---|---|
| `a / b` | 1 when `abs(b) < 1e-9` | `b ≠ 0` |
| `log x` | `log(abs(x))`, 0 near zero | `x > 0` |
| `sqrt x` | `sqrt(abs(x))` | defined as `sqrt(abs(x))`, so everywhere |
| `x ^ p` | `abs(x) ^ p` | defined that way, except 0 to a negative power |
| `exp`, others | clamped to ±1e12 | wherever the result is finite |
| `gamma`, `zeta` | 1 at poles | away from poles |
| `sum` | at most 1000 terms | up to 1000 terms |

`evalDomain` already implements the right-hand column. What is missing is
using it on the final answer (D8).

## 6. Complexity

`P` formulas, `R` rows, `N` nodes, `k` constants, `V` variables.

| Step | Cost per generation |
|---|---|
| Scoring | `P · R · N`, times `V` string comparisons per variable |
| Tournament | `P · t` |
| Lexicase | up to `P · P · R` |
| NSGA-II | `P²` |
| Nelder–Mead on one elite | about `360 · R · N` when due |

## 7. Roadmap

Ordered by expected value for the effort. Each item is kept only if a
controlled experiment supports it.

| Priority | Change | Addresses |
|---|---|---|
| 1 | Correctness: D1, D2, D4, D5, D6, D9 | trust |
| 2 | Column-wise evaluation, bit-identical | bottleneck 1 |
| 3 | Scale-free fitness | D3 |
| 4 | Linear scaling: solve slope and intercept in closed form | bottleneck 3 |
| 5 | Regression on additive terms, and Levenberg–Marquardt with the linear part eliminated | bottleneck 3 |
| 6 | Distinct elites, islands | D7, bottleneck 2 |
| 7 | Canonical form, equivalence, consensus over seeds | reading results |
| 8 | Domain check on the final formula | D8 |
| 9 | Wider benchmark | measurement |

**Considered and not planned**, with reasons:

- *Piecewise, comparison and logical operators, physical units.* Each is a
  language extension, and no benchmark here could show a benefit.
  `max(a, b)` is already reachable as `(a + b + abs(a - b)) / 2`.
- *Geometric semantic GP.* Its offspring grow without bound, which conflicts
  with readable formulas.
- *CMA-ES, BFGS.* Once linear coefficients are eliminated, few parameters
  remain and the problem is a least-squares one, which Levenberg–Marquardt
  is built for.
- *MAP-Elites, novelty search.* Diversity losses are moderate (about 60% of
  formulas are still distinct at generation 60). Distinct elites and islands
  are cheaper and are tried first.

## 8. What became of each finding

Added on 2026-12-25, after the work.

| # | Outcome | Where |
|---|---|---|
| D1, D2 | **Fixed.** `NaN` and infinite values are refused when data is read, with the row named. A `NaN` error now scores as the worst and never the best. | `Dataset`, `Fitness` |
| D3 | **Fixed.** Error is measured in units of the target's spread. The same law is found in millions and in millionths. | `Fitness`, `EngineSpec` |
| D4, D5, D6 | **Fixed.** Checkpoints now hold the command line, a fingerprint of the data, lineage ages and the best formula so far. A resumed run ends exactly where an unbroken one does, tested for seven configurations. | `Checkpoint`, `CheckpointSpec` |
| D7 | **Fixed.** Elites must differ in score. | `Population` |
| D8 | **Now reported.** The program warns when the formula leaves its domain on the training rows. The search may still use such formulas unless `--domain-penalty` is set. | `Evolution` |
| D9 | **Fixed.** | `Config` |
| D10 | **Fixed.** | `README` |
| D11 | **Found later, fixed.** The domain check accepted the log of tiny positive numbers, which evaluation replaces by 0. A property test for the canonical form exposed it. | `Eval` |
| D12 | **Found later, fixed.** Finding the accuracy-versus-size front compared every pair of formulas. At a population of 4000 that was 95% of the run. | `Ops.Selection` |

The suspected problems:

- *Point mutation moves constants by ±0.5 whatever their size.* Still true, and
  now mostly harmless, because constants are solved and not mutated into place.
- *The best formula is only tuned if its generation was a multiple of five.*
  Fixed by the final polish.
- *Bootstrap refits start from the fitted constants.* Still true. The intervals
  describe one local optimum.

The bottlenecks: evaluation now runs over columns (3.7× faster on one core,
bit-identical), coefficients are solved, and refinement is parallel. Breeding and
selection are still serial, so eight cores give less than two times the speed of
one.

On the roadmap, islands were built, measured and removed. Everything else was
kept, but not everything earned its place in accuracy: distinct elites (D7) make no
measurable difference in the final engine. The evidence is in [v2-results.md](v2-results.md).
