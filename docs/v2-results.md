# Version 2 results

What was measured, how, and what it does and does not show. The design is in
[v2-design.md](v2-design.md), the state before the work in
[v2-audit.md](v2-audit.md), the version 1 history in
[experiments-v1.md](experiments-v1.md).

## 1. Summary

Twenty seeds per problem, default settings, noise-free data. "Version 1" is
the engine before this work.

| Suite | Runs | Within 5% | Exact | z (exact) |
|---|---|---|---|---|
| Core, 9 problems | 180 | 64% → **100%** | 33% → **92%** | 11.4 |
| Extended, 28 problems | 560 | 31% → **77%** | 11% → **38%** | 10.5 |
| Livermore, 22 problems | 440 | 66% → **99%** | 16% → **36%** | 6.7 |

- The new engine is better on all three suites and about three times faster.
- **Livermore is the fairest number.** Those problems were chosen and written down
  before any was run, and nothing was adjusted afterwards.
- On Livermore the formula is *close* in 99% of runs and *the law* in 36%. Most
  of what is left is close imitations.
- Four of the new mechanisms show no measurable benefit in the final engine
  (section 5). They are listed so that nobody assumes otherwise.
- With noisy data, version 1 sometimes wrote a law down exactly and version 2
  never does (section 4).

## 2. How it was measured

**Definitions.** *Within 5%* ("recovery"): the error on fresh noise-free data is
under 5% of the spread of the target. *Exact*: under one part in a million, which
in practice means the formula is the law. *Extrapolation* is the same error on
inputs outside the training range.

**Seeds.**

| Purpose | Data |
|---|---|
| Development, every design choice | core problems, seeds 101 and up |
| Evaluation | core, extended and Livermore, seeds 1 to 20 |

**What was seen when.** This matters more than the numbers:

- *Core, seeds 1 to 20* were run twice: once on an earlier version of the engine
  and once on the final one. The problems themselves were also used in
  development, with other seeds. Treat the 92% as optimistic.
- *Extended* was run once on the earlier engine. It showed cubics being answered
  with sine waves, and that led to the stepwise rival (design note, section 3).
  So the final extended numbers are not untouched either. The earlier engine
  scored 77% and 29% there.
- *Livermore* was added because of that. It was run on the final engine only.

**Statistics.** z is a two-proportion test on pooled runs. It is given only where
every cell has at least five successes and five failures, so recovery on core and
Livermore has none: there are too few failures left. Both engines saw the same
data for the same seed, and the test ignores that pairing.

**Not done.** No other symbolic regression system was run, because this machine
has no Python. Published numbers for other systems use different samples and
budgets and must not be put next to these.

## 3. Problem by problem

Each cell is version 1 → version 2. Errors are medians over 20 seeds.

### Core

| Problem | Law | Within 5% | Exact | Extrapolation error |
|---|---|---|---|---|
| polynomial | `3x² − 2x + 7` | 75% → 100% | 35% → 100% | 0.1850 → 0.0000 |
| rational | `(2x + 1) / (x + 3)` | 0% → 100% | 0% → 90% | 3.5421 → 0.0000 |
| power-law | `4 x^1.7` | 100% → 100% | 0% → 95% | 0.1944 → 0.0000 |
| exponential | `2 exp(0.7x)` | 80% → 100% | 10% → 100% | 1.0195 → 0.0000 |
| logarithmic | `3 log(x) + 2` | 60% → 100% | 15% → 100% | 4.9096 → 0.0000 |
| trigonometric | `2 sin(3x + 0.5)` | 95% → 100% | 95% → 100% | 0.0000 → 0.0000 |
| mixed | `2x² + exp(−x) + sin(y)` | 20% → 100% | 5% → 55% | 0.4663 → 0.0000 |
| nested | `exp(sin(x²))` | 65% → 100% | 55% → 85% | 0.0000 → 0.0000 |
| interaction | `x1 x2 + sin(x3)` | 85% → 100% | 85% → 100% | 0.0000 → 0.0000 |

### Livermore

| Problem | Law | Within 5% | Exact | Test error | Extrapolation error |
|---|---|---|---|---|---|
| livermore-1 | `1/3 + x + sin(x^2)` | 40% → 95% | 40% → 35% | 0.1346 → 0.0089 | 0.8048 → 1.2463 |
| livermore-2 | `sin(x^2) cos(x) - 2` | 10% → 100% | 0% → 15% | 0.1795 → 0.0001 | 2.0691 → 0.5472 |
| livermore-3 | `sin(x^3) cos(x^2) - 1` | 10% → 100% | 0% → 0% | 0.1260 → 0.0009 | 1.8601 → 6.7904 |
| livermore-4 | `log(x+1) + log(x^2+1) + log(x)` | 85% → 100% | 5% → 0% | 0.0149 → 0.0019 | 0.8064 → 0.3808 |
| livermore-5 | `x^4 - x^3 + x^2 - y` | 100% → 100% | 5% → 25% | 0.0160 → 0.0002 | 0.4033 → 0.4888 |
| livermore-6 | `4x^4 + 3x^3 + 2x^2 + x` | 70% → 100% | 0% → 100% | 0.0374 → 0.0000 | 0.5434 → 0.0000 |
| livermore-7 | `sinh(x)` | 90% → 100% | 0% → 0% | 0.0416 → 0.0005 | 0.2731 → 0.0361 |
| livermore-8 | `cosh(x)` | 90% → 100% | 0% → 0% | 0.0327 → 0.0001 | 0.4590 → 0.0444 |
| livermore-9 | `x + x^2 + ... + x^9` | 85% → 100% | 0% → 0% | 0.0360 → 0.0013 | 0.4627 → 0.1806 |
| livermore-10 | `6 sin(x) cos(y)` | 40% → 100% | 0% → 70% | 0.0546 → 0.0000 | 1.5445 → 0.0000 |
| livermore-11 | `x^2 y^2 / (x + y)` | 40% → 100% | 10% → 15% | 0.0566 → 0.0127 | 0.2286 → 0.4680 |
| livermore-12 | `x^5 / y^3` | 40% → 85% | 25% → 55% | 0.0563 → 0.0000 | 0.4753 → 0.0000 |
| livermore-13 | `x^(1/3)` | 100% → 100% | 70% → 100% | 0.0000 → 0.0000 | 0.0000 → 0.0000 |
| livermore-14 | `x^3 + x^2 + x + sin(x) + sin(x^2)` | 100% → 100% | 0% → 0% | 0.0157 → 0.0005 | 0.3291 → 0.1345 |
| livermore-15 | `x^(1/5)` | 100% → 100% | 85% → 100% | 0.0000 → 0.0000 | 0.0000 → 0.0000 |
| livermore-16 | `x^(2/5)` | 100% → 100% | 80% → 100% | 0.0000 → 0.0000 | 0.0000 → 0.0000 |
| livermore-17 | `4 sin(x) cos(y)` | 50% → 100% | 5% → 65% | 0.0514 → 0.0000 | 1.3801 → 0.0000 |
| livermore-18 | `sin(x^2) cos(x) - 5` | 10% → 100% | 0% → 15% | 0.7242 → 0.0001 | 1.0254 → 0.5658 |
| livermore-19 | `x^5 + x^4 + x^2 + x` | 90% → 100% | 25% → 100% | 0.0195 → 0.0000 | 0.4425 → 0.0000 |
| livermore-20 | `exp(-x^2)` | 85% → 100% | 5% → 0% | 0.0113 → 0.0000 | 0.2358 → 0.0664 |
| livermore-21 | `x + x^2 + ... + x^8` | 85% → 100% | 0% → 0% | 0.0297 → 0.0017 | 0.3668 → 0.1969 |
| livermore-22 | `exp(-0.5 x^2)` | 25% → 100% | 5% → 5% | 0.0557 → 0.0000 | 0.4154 → 0.0196 |

### Extended

| Problem | Law | Within 5% | Exact | Test error | Extrapolation error |
|---|---|---|---|---|---|
| damped | `3 exp(-0.4t) cos(2.5t)` | 10% → 100% | 0% → 40% | 0.4679 → 0.0003 | 3.0817 → 3.6709 |
| gaussian | `exp(-(x - m)^2 / (2 s^2)) / (2.5066 s)` | 0% → 0% | 0% → 0% | 0.6129 → 0.3441 | 1.4917 → 1.7239 |
| gravitation | `6.674 m1 m2 / r^2` | 50% → 100% | 35% → 100% | 0.0688 → 0.0000 | 0.8980 → 0.0000 |
| hinge | `max(0, x - 1)` | 65% → 100% | 0% → 15% | 0.0393 → 0.0099 | 0.8032 → 0.7770 |
| ideal-gas | `8.314 n T / V` | 55% → 100% | 25% → 100% | 0.0423 → 0.0000 | 0.4930 → 0.0000 |
| keijzer-11 | `x y + sin((x - 1)(y - 1))` | 0% → 5% | 0% → 5% | 0.2151 → 0.2170 | 0.0964 → 0.0872 |
| keijzer-14 | `8 / (2 + x^2 + y^2)` | 0% → 35% | 0% → 10% | 0.3209 → 0.1180 | 1.3663 → 1.5299 |
| keijzer-4 | `x^3 exp(-x) cos(x) sin(x) (sin(x)^2 cos(x) - 1)` | 0% → 75% | 0% → 0% | 0.4394 → 0.0243 | 3.8349 → 56.3555 |
| kinetic | `m (u^2 + v^2 + w^2) / 2` | 0% → 45% | 0% → 20% | 0.1665 → 0.0516 | 0.6617 → 0.5495 |
| large-units | `2.0e6 x^2 + 5.0e6 x` | 45% → 100% | 10% → 100% | 0.0952 → 0.0000 | 1.8843 → 0.0000 |
| lens | `1 / (1/a + n/b)` | 30% → 35% | 30% → 35% | 0.1829 → 0.0595 | 0.3499 → 0.5652 |
| michaelis | `5 s / (2 (1 + i/3) + s)` | 0% → 90% | 0% → 15% | 0.1613 → 0.0098 | 1.6704 → 0.2321 |
| nguyen-1 | `x^3 + x^2 + x` | 95% → 100% | 75% → 100% | 0.0000 → 0.0000 | 0.0000 → 0.0000 |
| nguyen-10 | `2 sin(x) cos(y)` | 45% → 100% | 20% → 65% | 0.0517 → 0.0000 | 0.9742 → 0.0000 |
| nguyen-12 | `x^4 - x^3 + y^2/2 - y` | 0% → 100% | 0% → 100% | 0.2584 → 0.0000 | 1.5783 → 0.0000 |
| nguyen-4 | `x^6 + x^5 + x^4 + x^3 + x^2 + x` | 95% → 100% | 0% → 10% | 0.0322 → 0.0010 | 0.8878 → 0.9589 |
| nguyen-5 | `sin(x^2) cos(x) - 1` | 25% → 100% | 0% → 15% | 0.0684 → 0.0001 | 2.1491 → 0.5658 |
| nguyen-6 | `sin(x) + sin(x + x^2)` | 95% → 100% | 25% → 0% | 0.0286 → 0.0002 | 0.6129 → 0.6574 |
| nguyen-7 | `log(x + 1) + log(x^2 + 1)` | 100% → 100% | 0% → 0% | 0.0429 → 0.0004 | 1.1374 → 0.8445 |
| nguyen-9 | `sin(x) + sin(y^2)` | 70% → 100% | 45% → 15% | 0.0053 → 0.0008 | 1.3271 → 2.4574 |
| pagie-1 | `1 / (1 + x^-4) + 1 / (1 + y^-4)` | 5% → 15% | 0% → 0% | 0.3059 → 0.0854 | 538.3226 → 60.7338 |
| planck | `x^3 / (exp(x) - 1)` | 10% → 95% | 0% → 0% | 0.1485 → 0.0018 | 23.8090 → 51.4862 |
| relativity | `m / sqrt(1 - v^2)` | 10% → 100% | 0% → 0% | 0.0789 → 0.0101 | 1.5149 → 0.8277 |
| resonance | `1 / ((x - 2)^2 + 0.05)` | 5% → 45% | 0% → 0% | 0.1774 → 0.0558 | 492.3529 → 115.6415 |
| small-units | `3.0e-5 exp(0.7x)` | 0% → 100% | 0% → 100% | 1.0018 → 0.0000 | 1.8371 → 0.0000 |
| step | `1 if x > 0.5, else 0` | 25% → 25% | 15% → 10% | 0.1363 → 0.1224 | 0.1049 → 0.0137 |
| ten-inputs | `3a b - 2c + d^2, with six irrelevant inputs` | 25% → 100% | 25% → 100% | 0.1163 → 0.0000 | 0.2446 → 0.0000 |
| two-tone | `sin(2x) + 0.5 sin(7x)` | 0% → 100% | 0% → 100% | 0.3567 → 0.0000 | 1.0201 → 0.0000 |

### What got worse

- **Exact answers were lost** on `livermore-1` (40% → 35%), `livermore-4` (5% → 0%),
  `livermore-20` (5% → 0%), `nguyen-6` (25% → 0%), `nguyen-9` (45% → 15%) and
  `step` (15% → 10%). With 20 seeds, only `nguyen-6` and `nguyen-9` are more than
  a run or two. In both the law is a sum of sines with something inside, such as
  `sin(x) + sin(x + x^2)`, and a sum of plain sine waves now fits so well that
  the true shape has no advantage left to be found by.
- **Extrapolation got worse** on 4 of the 22 Livermore problems and 9 of the 28
  extended ones, although the fit improved on nearly all of them. The largest are
  `keijzer-4` (3.8 → 56), `planck` (24 → 51) and `livermore-3` (1.9 → 6.8). A closer imitation
  can be a worse one outside the data.
- **Formulas are longer:** 19 nodes on average on Livermore against 11, mostly from
  the problems where the law is not found.

### What still fails

- `gaussian`: never within 5%. The constants sit inside an exponential of a
  quotient of a product, and nothing leads there step by step.
- `keijzer-11`: 19 of 20 runs settle on `x*y` and miss the `sin((x-1)(y-1))`.
- `pagie-1`, `lens`, `keijzer-14`, `resonance`: sums inside a denominator, or
  denominators inside one another.
- `step`: a sharp threshold has no short formula in this language.
- Laws that are nearly flat or nearly straight on the sampled range are imitated
  and not found. `exp(-x^2)`, `sinh(x)` and `cosh(x)` on a small interval
  can be matched to four digits by two sine waves.

## 4. Difficult data

Core problems, 20 seeds, 180 runs per row.

| Condition | Within 5% | Exact |
|---|---|---|
| Noise of 5% of the spread added to the target | 64% → 99% | **13% → 0%** |
| Irrelevant input columns added | 54% → 100% | 27% → 84% |
| 5% of rows corrupted, `--metric mae` | 54% → 93% | 25% → 87% |
| 5% of rows corrupted, default metric | not run → 9% | not run → 4% |

**Noise.** Zero exact answers is a real change and not a bug. Version 2 fits every
constant, and a constant fitted to noisy data is never right to six digits.
Version 1 left constants alone, so a law that needs none, such as
`x1*x2 + sin(x3)`, could come out perfectly clean. Version 2 writes the same law
as `1.0012 * (x1 * x2) + 0.9938 * sin(x3) + 0.002`. The structure is right and
the prediction is more accurate overall, but the reader has to notice that 1.0012
means 1. `--bootstrap` helps: its intervals show which constants could be 1 or 0.

**Outliers.** With corrupted rows the default metric is close to useless and
`--metric mae` is essential. The program warns when a few rows carry most of the
error. In development the warning gave no false alarm in 81 clean runs and fired
in 19 of 27 corrupted ones, so its silence proves nothing.

## 5. Which parts matter

Each row switches one part off in the final engine. Recovery stays between 95%
and 100% everywhere, so the table shows exact answers.

| Switched off | Livermore (440 runs) | z | Core (180 runs) | z |
|---|---|---|---|---|
| *nothing* | *36.4%* | | *91.7%* | |
| Final polish, and with it the stepwise rival and growth | 25.9% | **−3.35** | 83.3% | −2.39 |
| Stepwise rival | 26.6% | **−3.12** | 86.1% | −1.68 |
| Linear scaling | 29.5% | −2.15 | 77.8% | **−3.66** |
| Description length | 30.5% | −1.86 | 89.4% | −0.72 |
| Relative fitness | 34.1% | −0.71 | 87.2% | −1.37 |
| Distinct elites | 35.5% | −0.28 | 92.2% | 0.19 |
| Growing a missing term | 36.4% | 0.00 | 91.7% | 0.00 |
| Cancellation limit | 37.5% | 0.35 | 93.9% | 0.81 |
| Refining ten formulas (two instead) | 38.4% | 0.63 | 90.6% | −0.37 |
| Regression during the search (Nelder–Mead instead) | 38.4% | 0.63 | 90.0% | −0.55 |

This is 20 comparisons, so by chance alone one would pass |z| = 1.96. The
threshold corrected for that is 3.02, and the values beyond it are in bold.

**Supported by evidence:** linear scaling and the stepwise rival. The final polish
contains the rival, and little of its effect is left once the rival is taken out.

**Suggestive only:** description length. It won or tied on every problem in both
suites, but the pooled difference could be chance.

**No measurable effect in the final engine:** distinct elites, growing a term,
refining ten formulas, and doing regression *during* the search. Smaller
development samples (72 runs each, on an earlier engine) had pointed the other way
for all four, by 3 to 10 points of exactness, but none of those differences was
significant either. Regression during the search still pays in time: a run takes
roughly half as long as with Nelder–Mead. Growing a term costs almost nothing, but
it is the first candidate for removal.

**Kept for another reason:** the cancellation limit does not make more laws come
out right. It exists so that formulas like `1.275e6 - 1.275e6 * sin(...)` are not
reported, and it is not complete: a product of a huge coefficient and a tiny
exponential still gets through now and then (one of the 180 core runs). Relative
fitness exists so that `--target` means the same for metres and millimetres. With
it off, both unit problems were still solved in 20 of 20 runs.

## 6. Speed

The nine core problems with 2 seeds each, run alternately on an idle machine with
8 logical cores. Total seconds:

| | Version 1 | Version 2 | Ratio of medians |
|---|---|---|---|
| Eight cores | 25.4, 33.7, 28.3 | 8.3, 15.4, 9.1 | 3.1 |
| One core | 44.5, 53.8, 37.8 | 12.6, 16.9, 10.0 | 3.5 |

The spread between repeats is wide, so read "about three times" and no more. Version
2 also runs a different search, so this is the time to an answer and not the speed
of the same work.

Where it comes from, with details in [performance-notes.md](performance-notes.md):

- Evaluating formulas over whole columns: 3.7 times on one core.
- Finding the accuracy-versus-size front by sorting: nothing at the default size, and
  28.5 s → 0.7 s at a population of 4000 on eight cores.

Breeding and selection are still serial, so eight cores give less than twice the
speed of one.

## 7. Tried and rejected

| Idea | Result | Decision |
|---|---|---|
| Islands with migration | 15% faster at population 4000, no accuracy gain | removed |
| Growing terms on half the islands | same | removed |
| Growing terms at every refinement | 86.1% against 88.9% exact (180 development runs), 60% slower | off, `--grow-during on` |
| A cancellation limit of 100 | disguised parabolas got through | 20 |
| Stepwise formulas in consensus mode | they do not depend on the seed, so agreement was 8 of 8 by construction | excluded there |
| Larger allocation areas (`-A16m`, `-A64m`) | no gain at the default size | default kept |
| Stopping later | not the cause of the misses it was meant to fix | dropped |

## 8. Defects found and fixed

Twelve, D1 to D12, each with evidence and outcome, in
[v2-audit.md](v2-audit.md#8-what-became-of-each-finding). The three that could have
misled someone:

- A single `NaN` in the target made every formula look perfect.
- `--resume` with `--holdout` trained on the held-out rows.
- The same law succeeded or failed depending on the units of the target.

## 9. What changed, part by part

| Limitation | Change | Evidence | Cost |
|---|---|---|---|
| Evolution had to stumble on coefficients | Linear scaling | section 5 | a constant offset appears in formulas that need none |
| Constants were tuned one formula at a time by Nelder–Mead | Regression and Levenberg–Marquardt | half the time per run; no accuracy difference in the final engine | about 700 lines |
| The answer was whatever won the last generation | Final polish over finalists of every size | section 5 | a little time at the end |
| Sine look-alikes beat plain polynomials | Stepwise rival | section 5, `nguyen-1` 15% → 100% since the earlier engine | favours laws that are sums of simple terms |
| Size and accuracy were traded at a fixed rate | Description length | suggestive | a heuristic, not a probability |
| Units changed the outcome | Relative fitness | D3 | fitness values are not comparable with version 1 |
| One run says nothing about the next | `--consensus` | tests; agreement is not proof | K times the work |
| Equal formulas looked different | Canonical form | property tests | used only when it agrees on every row |
| Formulas quietly relied on `log` of a negative number | Domain warning | D8 | a warning, not a cure |
| Resumed runs were different experiments | New checkpoint format | tested for seven configurations | version 1 checkpoints still load, without these guarantees |
| One row at a time | Columns | bit-identical, 3.7 times faster | uses `GHC.Exts` |

**New modules:** `Vector`, `Columns`, `Parallel`, `LeastSquares`, `Solve`,
`Canonical`, `Consensus`, `Problems`. **Changed substantially:** `Fitness`,
`Evolution`, `Population`, `Checkpoint`, `Config`, `Data.Dataset`,
`Ops.Selection`. **Kept:** every version 1 capability, with `--engine classic`
giving the version 1 engine.

**Tests:** 904 assertions, up from 786. All pass on GHC 9.10.3 and 9.8.4, with the
same benchmark output from both compilers and from one or eight cores in the
configurations compared.

## 10. Limits

- The benchmark laws are short, the data mostly clean, the ranges friendly.
- Only one machine and one operating system (Windows) were used. GHC 9.6.7 and
  Linux, which the project's CI covers, were not tried locally.
- A blind spot shared by all seeds is invisible to consensus.
- No conditionals, no units, and sums are not evolved beyond their constants.
- Results may differ in the last digits, and then in the search path, with
  another maths library.

**Overall rating.** A self-assessment, not an independent review:

| Aspect | Rating | Why |
|---|---|---|
| Correctness and tests | 8/10 | property tests, two compilers, known defects fixed |
| Finding the law | 6/10 | 36% on problems it was not developed on |
| Fitting closely | 9/10 | 99% on the same problems, but 77% on the harder extended suite |
| Honesty of the output | 8/10 | intervals, warnings, consensus; some look-alikes still pass silently |
| Speed | 6/10 | about a second per run by default, but poor use of many cores |
| Evidence | 7/10 | one untouched suite, no comparison with other systems |

It is a solid, readable tool for small, tidy problems and a good base for
experiments. It is not shown to be competitive with the leading systems, because
that was not tested.

## 11. Reproducing this

```bash
cabal run typedgp-bench -- --seeds 20
cabal run typedgp-bench -- --seeds 20 --problems livermore
cabal run typedgp-bench -- --seeds 20 --problems extended
```

Add `--engine classic` for the version 1 column. For section 4 add
`--variants noisy`, `--variants irrelevant`, or
`--variants outliers --metric mae`. For section 5 add one of:

```
--final-polish off     --stepwise off            --linear-scaling off
--grow-terms off       --description-length off  --relative-fitness off
--refine-count 2       --distinct-elites off     --max-cancellation 1e30
--solver simplex
```

The scores are the same on every run. The times are not.
