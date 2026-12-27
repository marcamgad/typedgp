# Structural discovery report

Does the program find the *form* of a law, and what helps it? This covers what was
added after the blind test in [v3-results.md](v3-results.md). The default engine
was not touched: on six suites its output is identical to the frozen program, line
for line. Everything here is switched on by a flag.

Definitions, statistics and limits are those of `v3-results.md`: *law* means equal
to the truth, *right form* means equal once the constants are refitted, the unit is
the problem, p is a sign test and is not corrected for the number of comparisons.

## 1. Summary

Every row is a set of problems written down before the method was run on them,
and run once. All were written by the author of the method, so they are fair but
not independent.

| Added | Unseen problems | Without | With | |
|---|---|---:|---:|---|
| `--units`, clean, first set | 16 laws of physics | 64% law | **100%** | p = 0.004 |
| `--units`, clean, second set | 8 | 89% law | 100% | 2 better, 0 worse: not significant |
| `--units`, 5% noise, second set | 8 | 79% form | 84% | not significant; **close fits fell from 96% to 88%** |
| `--pieces`, clean | 8 laws with a corner or jump | 0% law | **94%** | p = 0.008 |
| `--pieces`, 5% noise | 8 | 0% form | 29% | p = 0.03 |
| `--ode`, 0, 1 and 5% noise | 5 systems it can express | | 100%, 100%, 72% right terms | |
| `--pde`, 0, 1 and 5% noise | 3 fields it can express | | 50%, 100%, 83% right terms | |

And four ideas for a better search that **did not help**: section 6.

## 2. Units

A law has to work in metres and in feet. So the inputs are first combined into
quantities without units (Buckingham's theorem), the law is searched for among
those, and candidates with wrong units cannot win.

**On clean data this is the largest single gain in the project.** On noisy data it
is not a gain. The history, because it matters:

1. First run on the first set, planned in advance: clean 64% → 100%. With noise the
   right form *fell* from 52% to 48%. That part of the test failed.
2. The cause: dividing the target by its scale distorts the noise. The repair was
   to fit sums of products with the right units directly to the target, and to try
   dropping each term.
3. That repair was developed on the first set, so it was tested on a second one,
   written down before the repair existed. The form improved from 79% to 84%, which
   could be chance (3 problems better, 2 worse). Close fits got worse on 4 problems
   and better on none. The lamp law `u² r / (r + s)²` is found every time on clean
   data and never with noise.

**Use it on accurate data. With noise, look at both answers**: the program prints
them side by side.

## 3. Corners and jumps

Each threshold on an input, or on a product or ratio of two, is screened with a
quadratic on both sides. For the best four, a law is found on each side and the two
are joined as a maximum, a minimum or a step.

Right form out of 10 seeds:

| Law | clean, without → with | 5% noise, without → with |
|---|---:|---:|
| tax: rate rises above 2 | 0 → 10 | 0 → 6 |
| yield: min(2x, 5) | 0 → 10 | 0 → 0 |
| regime: max(x², 3x) | 0 → 10 | 0 → 0 |
| valve: factor changes at 2.5 | 0 → 9 | 0 → 5 |
| shipping: surcharge above 3 | 0 → 10 | 0 → 8 |
| phase: another law above y = 3 | 0 → 10 | 0 → 2 |
| stall: another law above x = 2 | 0 → 10 | 0 → 1 |
| winner: max(x, 2y) | 0 → 6 | 0 → 1 |

With noise the two sides usually get slightly different constants, or a smooth
imitation wins because it is shorter. Close fits still rise from 35% to 90%.

On 33 ordinary problems with noise, switching it on changed nothing: 0 better,
0 worse. It stays off by default because the default engine is frozen, not because
it does harm. That test used the version before the threshold was kept away from
rows with round values; that repair cannot matter for random inputs.

## 4. Laws of change

**Ordinary differential equations.** The equation is integrated over windows of
three lengths instead of differentiating noisy data, and terms are chosen by
description length. *Right* means exactly the true terms, coefficients within 10%.

| System, 10 seeds | exact data | 1% noise | 5% noise |
|---|---:|---:|---:|
| van der Pol | 10 | 10 | 10 |
| pendulum | 10 | 10 | 9 |
| Duffing | 10 | 10 | **0** |
| epidemic | 10 | 10 | 9 |
| tumbling body | 10 | 10 | 8 |
| saturation (cannot be written) | 0 | 0 | 0 |

Duffing's `x − x³` loses to a sine at 5% noise. For `saturation` the program found a
wrong equation that forecasts well (error 0.5% on exact data), so **a good forecast
does not prove the equation**.

**Conserved quantities.** On exact data the true one is found for the pendulum, the
epidemic and the tumbling body. For Duffing, whose energy has a fourth power that is
not in the library, a close imitation is returned instead. **With noise most answers
for the epidemic and the tumbling body are imitations**, conserved to a fraction of
a percent and still not the law. Van der Pol's
system has none, and none was reported in 30 runs. The report says "may only resemble the true one" when the
variation is above 0.1%.

**Partial differential equations.** Same idea in space and time.

| Field, 10 seeds | exact data | 1% noise | 5% noise |
|---|---:|---:|---:|
| Burgers | 5 | 10 | 10 |
| Fisher | 10 | 10 | 10 |
| Korteweg–de Vries | **0** | 10 | 5 |
| forced (cannot be written) | 0 | 0 | 0 |

On exact data the failures have the right terms plus a tiny extra one (0.015 next to
coefficients of 1 and 3) that absorbs the error of the grid. The impossible case is recognisable: more than
100% of the later change is left unexplained.

## 5. Difficult data

`v2 → v3`, percent of runs, 17 problems from the core and extended suites, 3 seeds.
These problems were seen in development. The test points always cover the whole
range, without noise.

| Condition | Law | Right form | Close fit | Undefined on its data |
|---|---:|---:|---:|---:|
| 1% noise | – | 59 → 84 | 90 → 100 | 2 → 0 |
| 10% noise | – | 51 → 71 | 71 → 86 | 0 → 0 |
| 20% noise | – | 45 → 49 | 41 → 45 | 4 → 0 |
| noise that grows with the value | – | 43 → 53 | 27 → 29 | 2 → 0 |
| inputs measured with 2% error | – | 35 → 47 | 35 → 43 | 6 → 0 |
| 5% corrupted rows | – | 10 → 8 | 2 → 2 | 12 → 0 |
| only 15 rows | 49 → 51 | 49 → 51 | 61 → 61 | 4 → 0 |
| inputs from a fifth of the range | 53 → 78 | 53 → 78 | 53 → 82 | 0 → 0 |
| most rows at the low end | 69 → 90 | 69 → 90 | 92 → 100 | 0 → 0 |
| inputs that move together | 65 → 92 | 67 → 92 | 82 → 100 | 2 → 0 |
| highest 30% of values missing | 59 → 90 | 61 → 90 | 76 → 94 | 2 → 0 |
| two useless columns | 57 → 86 | 57 → 86 | 92 → 100 | 2 → 0 |

With noise no constant is exact, so the law column does not apply.

- Missing high values, correlated inputs, useless columns and uneven sampling cost
  version 3 little.
- **Fifteen rows are too few**: version 3 is no better than version 2 there.
- **Corrupted rows defeat both** with the default error. Use `--metric mae`.
- At 20% noise about half the forms are right.
- No formula was undefined on its own data in these 612 runs.

## 6. What did not help

Four ideas for the evolutionary part, on 33 problems with 5% noise,
3 seeds, against the same engine without them:

| Idea | Flag | Right form | Close fit | Decision |
|---|---|---:|---:|---|
| Operators chosen by recent success | `--adaptive` | 58.6 → 60.6% | 87.9 → 85.9% | off |
| Keep the best of every kind (MAP-Elites) | `--diverse-elites` | 58.6 → 58.6% | 87.9 → 88.9% | off |
| Combine whole parents with fitted weights | `--semantic-share 0.3` | 58.6 → 55.6% | 87.9 → 84.8% | off |
| A neural network that sets the odds of each function | `--guide on` | 58.6 → 60.6% | 87.9 → 86.9% | off |
| The first three together | | 58.6 → 54.5% | 87.9 → 85.9% | off |

No difference is significant, and the trend is not encouraging. A likely reason is
that regression supplies most of the good formulas, and evolution has little left to
improve. With 33 problems and 3 seeds an effect under about 5 points would not be
noticed. They stay in the code as switches so that the measurement can be repeated.

**The neural guide** is a network with one hidden layer of 20 units, written in plain
Haskell and trained on 12,000 random formulas, never on a benchmark. On random formulas
it had not seen it tells laws with a given function from laws without it 75 to 85% of the
time (50% is guessing). The search did not profit. With evolution alone, on clean data and
the same budget, the law was found in 40.4% of runs without it and 46.5% with it, which
could be chance; repeated with ten new seeds, 40.6% and 40.9%. **No benefit.**

**Constants.** 186 fits with every constant moved by up to a factor of 5, from a single
start. Laws found again on clean data:

| Method | up to 1.2× off | up to 2× | up to 5× | time |
|---|---:|---:|---:|---:|
| variable projection (in use) | 95% | 90% | 84% | 1.0 s |
| Levenberg–Marquardt, all constants | 98% | 92% | 84% | 0.6 s |
| BFGS | 100% | 89% | 85% | 0.9 s |
| CMA-ES | 97% | 95% | **92%** | 9.5 s |

CMA-ES is best from far away and costs about ten times as much. Whether it would help
inside the search was not tested. No change was made.

`--forbid "sin in sin"` restricts the grammar. It is for the user's knowledge, not a
performance claim, and was not benchmarked.

## 7. How far to trust one result

`--study report.md` repeats the search about 36 times: other rows, resampled rows,
more noise, and without the top or bottom fifth of each input, which it is then
tested on. It reports how often the same form came back, the rival laws, intervals
for the constants, simple regressions for comparison, and what an error in each input
does to the prediction. `--nested-cv` also chooses the settings inside every fold.

It also moves each constant while the others are fitted again, to see whether the rows
determine it, and lists what leaves the law unchanged: scaling, shifts, rotations,
exchanged inputs and signs.

**Does stable mean right?** Measured on 33 problems with 5% noise, 2 seeds each:

| The form came back in | Right form |
|---|---:|
| 90% or more of the repetitions | **21 of 23** |
| 50 to 89% | 8 of 9 |
| less than 50% | 12 of 34 |

So stability is worth looking at. Both stable mistakes were the same problem,
`xy + sin((x − 1)(y − 1))`, where the sine is small next to the noise: **a stable result
can lack a small term**. These problems were seen in development, so expect somewhat less
elsewhere.

## 8. Limits

- The new problem sets are small, and the author of the method wrote them.
- Several measures were tested without correcting p. After a Bonferroni correction
  over the seven rows of section 1, units and pieces on clean data stay near or under
  0.05 (0.03 and 0.05); pieces with noise does not.
- Separate populations that exchange formulas (islands) were not built. Repeated runs
  with different seeds (`--runs`) are the nearest thing.
- Delays, stochastic equations, vectors and matrices are not supported.
