# Version 3 results

What was measured, how, and what it does and does not show. The plan and the
targets were written down before the test, in [V3_ROADMAP.md](V3_ROADMAP.md).
The state before the work is in [V3_AUDIT.md](V3_AUDIT.md).

## 1. Summary

The fair test is 50 physics equations from the Feynman set, never run before the
engine was frozen, 10 seeds each:

| Blind test | Version 2 | Version 3 | Difference, 95% interval |
|---|---|---|---|
| Finds the law | 44.6% | **58.6%** | +14.0 points (6.4 to 22.8) |
| Close fit | 60.6% | **76.8%** | +16.2 points (9.2 to 24.0) |
| Right structure, 5% noise | 41.8% | **49.4%** | +7.6 points (2.4 to 14.0) |
| Undefined on its own data | 3.0% | **0.2%** | −2.8 points (−4.4 to −1.4) |

- **The improvement is real.** The law is found more often on 11 problems and
  less often on none (sign test, p = 0.001).
- **The target was missed.** It was 20 points; the gain is 14.
- **Development results were much too rosy.** On the suites used for
  development the gain was 28 and 42 points. Quote the blind numbers.
- 16 of the 50 laws were never found on clean data.

## 2. Targets

| | Target | Result | |
|---|---|---|---|
| Blind suite | at least 20 points above version 2 | +14.0 | **missed** |
| Extended, law | 60% | 65.7% | met |
| Livermore, law | 60% | 77.3% | met |
| Core, law | no lower than version 2 | 91.1% → 97.8% | met |
| Core with 5% noise, right structure | 70% | 90.0% | met, but too easy: version 2 has 77.8% |
| Formulas undefined on their own rows | none | 5 of 1960 runs | **missed** |
| Pure noise, a formula with a term in it | no more than version 2 | 40 of 40 → 0 of 40 | met |
| Time per run | at most 1.5 times | 1.04 times | met |

The targets said "exact", meaning error under one in a million. What is reported
is "finds the law", defined below.

## 3. How it was measured

**Definitions.** *Finds the law*: equal to the true formula, by algebra or in
value both inside and outside the range of the data. The last is a numerical
check and not a proof. *Right structure*: equal to it once the constants are
refitted; the measure to use with noise, where no constant is ever exact.
*Close fit*: error on fresh noise-free data under 5% of the target's spread.

**Procedure.** One frozen program, run as `--engine v2` and `--engine v3` on the
same data with default settings, seeds 1 to 10, 1960 runs for each engine. All
finished. It was run once and nothing was changed afterwards.

**Statistics.** The unit is the problem, not the run. Intervals are a bootstrap
over problems; p is a sign test over the problems that differ. Several measures
were tested and p is not corrected for that.

**Limits**

- *Not perfectly blind.* The equations were typed in, and so read, before the
  engine was built. No result on them had been seen.
- The Feynman set is well known, and transforming the target (links, section 6)
  is an idea that AI Feynman already used on it.
- Two of the 50 laws, I.26.2 and I.30.5, cannot be written in this language.
  They count as failures.
- Some equations use narrower ranges, or scaled inputs, so that they are defined
  everywhere. See `src/TypedGP/Feynman.hs`.
- Pure noise was 40 data sets, 60 rows, two inputs. Time was measured on 8
  problems, 3 seeds; single problems range from 0.3 to 1.8 times.
- No other program was run. These numbers must not be put next to published ones.

## 4. The suites used in development

Seeds 1 to 10. These problems were seen while building version 3, so this is
evidence of progress and not of quality.

| Suite | Finds the law | Close fit | Undefined |
|---|---|---|---|
| Core, 9 problems | 91.1% → 97.8% | 100% → 100% | 0% → 0% |
| Extended, 28 | 37.9% → 65.7% | 76.8% → 85.7% | 8.6% → 1.1% |
| Livermore, 22 | 35.5% → 77.3% | 98.6% → 99.5% | 0.9% → 0% |

| With 5% noise | Right structure | Simplest form offered is the law | Close fit |
|---|---|---|---|
| Core | 77.8% → 90.0% | 46.7% → 52.2% | 98.9% → 100% |
| Extended | 31.8% → 47.1% | 10.0% → 16.8% | 70.7% → 83.6% |
| Feynman (blind) | 41.8% → 49.4% | 29.6% → 34.4% | 57.2% → 69.8% |

## 5. What got worse, and what still fails

**Worse.** No problem in any suite lost laws or structure. Close fits were lost on
`step` (3 → 1 of 10), `hinge` with noise (10 → 9) and I.30.3 (1 → 0).

**Still undefined.** Five runs report a formula that is undefined on one of their
own rows: four on `hinge` and one on I.13.12. The program prints a warning.

**Outliers.** With 5% of rows corrupted and the default metric, development builds
got a close fit in 30% of runs, against 19% for version 2 (54 runs each). That is
still poor. `--metric mae` gives 86% for both engines.

**Laws never found**, 16 on clean data:

- the relativistic root `sqrt(1 - v²/c²)` with other factors around it: I.10.7,
  I.15.3x, I.15.3t, I.34.14, I.48.20
- ratios whose denominator is itself a sum: I.9.18, I.16.6, I.18.4, I.32.17
- a sine, cosine or exponential of a product or quotient, inside something
  larger: I.29.16, I.30.3, I.37.4, I.40.1, I.41.16
- not expressible in this language: I.26.2, I.30.5

**Close is still not the law.** On the blind test 18% of runs fit closely with a
different formula.

## 6. What made the difference

From development, 2 seeds on the extended suite (56 runs each), so only the large
effect is meaningful:

| Switched off | Finds the law |
|---|---|
| nothing | 66% |
| links: regression on 1/y, y², log y and ratios | **38%** |
| evolution (`--gens 0`) | 62% |
| stepwise regression | 66% |

Nearly the whole gain comes from links. Evolution adds little on these problems.

## 7. The blind test, problem by problem

Runs out of 10, version 2 → version 3.

| Equation | Law | Finds the law | Close fit | Right structure, 5% noise |
|---|---|---|---|---|
| I.6.20a | `exp(-t^2/2)/sqrt(2 pi)` | 1 → 10 | 10 → 10 | 0 → 0 |
| I.6.20 | `exp(-t^2/(2 s^2))/(sqrt(2 pi) s)` | 0 → 10 | 2 → 10 | 0 → 3 |
| I.6.20b | `exp(-(t-u)^2/(2 s^2))/(sqrt(2 pi) s)` | 0 → 5 | 0 → 5 | 0 → 0 |
| I.8.14 | `sqrt((x2-x1)^2 + (y2-y1)^2)` | 0 → 1 | 0 → 2 | 0 → 0 |
| I.9.18 | `G m1 m2 / ((x2 - x1 + 2)^2 + (y2 - y1 + 2)^2 + (z2 - z1 + 2)^2)` | 0 → 0 | 0 → 0 | 0 → 0 |
| I.10.7 | `m / sqrt(1 - (v/6)^2/c^2)` | 0 → 0 | 3 → 10 | 0 → 0 |
| I.11.19 | `x1 y1 + x2 y2 + x3 y3` | 8 → 10 | 8 → 10 | 7 → 10 |
| I.12.1 | `mu n` | 10 → 10 | 10 → 10 | 10 → 10 |
| I.12.2 | `q1 q2 / (4 pi eps r^2)` | 9 → 9 | 10 → 10 | 9 → 9 |
| I.12.4 | `q1 / (4 pi eps r^2)` | 10 → 10 | 10 → 10 | 10 → 10 |
| I.12.5 | `q2 ef` | 10 → 10 | 10 → 10 | 10 → 10 |
| I.12.11 | `q (ef + b v sin(t))` | 8 → 8 | 8 → 8 | 6 → 6 |
| I.13.4 | `m (v^2 + u^2 + w^2) / 2` | 3 → 10 | 4 → 10 | 3 → 10 |
| I.13.12 | `G m1 m2 (1/r2 - 1/r1)` | 3 → 3 | 3 → 3 | 4 → 4 |
| I.14.3 | `m g z` | 10 → 10 | 10 → 10 | 10 → 10 |
| I.14.4 | `k x^2 / 2` | 10 → 10 | 10 → 10 | 10 → 10 |
| I.15.3x | `(x - (u/6) t) / sqrt(1 - (u/6)^2/c^2)` | 0 → 0 | 4 → 9 | 0 → 0 |
| I.15.3t | `(t - (u/6) x/c^2) / sqrt(1 - (u/6)^2/c^2)` | 0 → 0 | 1 → 8 | 0 → 0 |
| I.15.10 | `m (v/6) / sqrt(1 - (v/6)^2/c^2)` | 0 → 10 | 3 → 10 | 0 → 0 |
| I.16.6 | `(u + v) / (1 + u v/c^2)` | 0 → 0 | 0 → 3 | 0 → 0 |
| I.18.4 | `(m1 r1 + m2 r2) / (m1 + m2)` | 0 → 0 | 0 → 2 | 0 → 0 |
| I.18.12 | `r f sin(t)` | 10 → 10 | 10 → 10 | 10 → 10 |
| I.18.16 | `m r v sin(t)` | 10 → 10 | 10 → 10 | 10 → 10 |
| I.24.6 | `m (w^2 + w0^2) x^2 / 4` | 5 → 5 | 5 → 8 | 2 → 2 |
| I.25.13 | `q / c` | 10 → 10 | 10 → 10 | 10 → 10 |
| I.26.2 | `arcsin(n sin(t))` | 0 → 0 | 10 → 10 | 0 → 0 |
| I.27.6 | `1 / (1/d1 + n/d2)` | 3 → 10 | 3 → 10 | 1 → 10 |
| I.29.4 | `w / c` | 10 → 10 | 10 → 10 | 10 → 10 |
| I.29.16 | `sqrt(x1^2 + x2^2 - 2 x1 x2 cos(t1 - t2))` | 0 → 0 | 0 → 0 | 0 → 0 |
| I.30.3 | `i0 sin(n t/2)^2 / sin(t/2)^2` | 0 → 0 | 1 → 0 | 0 → 0 |
| I.30.5 | `arcsin(l / (6 n d))` | 0 → 0 | 10 → 10 | 0 → 0 |
| I.32.5 | `q^2 a^2 / (6 pi eps c^3)` | 6 → 6 | 6 → 9 | 6 → 6 |
| I.32.17 | `eps c ef^2/2 (8 pi r^2/3) w^4/(w^2 - (w0+5)^2)^2` | 0 → 0 | 0 → 0 | 0 → 0 |
| I.34.8 | `q v b / p` | 10 → 10 | 10 → 10 | 10 → 10 |
| I.34.10 | `w / (1 - v/(6 c))` | 1 → 10 | 3 → 10 | 0 → 8 |
| I.34.14 | `(1 + v/(6c)) / sqrt(1 - (v/(6c))^2) w` | 0 → 0 | 3 → 10 | 0 → 0 |
| I.34.27 | `h w` | 10 → 10 | 10 → 10 | 10 → 10 |
| I.37.4 | `i1 + i2 + 2 sqrt(i1 i2) cos(d)` | 0 → 0 | 1 → 1 | 0 → 0 |
| I.38.12 | `4 pi eps h^2 / (m q^2)` | 10 → 10 | 10 → 10 | 10 → 10 |
| I.39.10 | `3 pf v / 2` | 10 → 10 | 10 → 10 | 10 → 10 |
| I.39.11 | `pf v / (g - 1)` | 6 → 10 | 10 → 10 | 5 → 7 |
| I.39.22 | `n k t / v` | 10 → 10 | 10 → 10 | 10 → 10 |
| I.40.1 | `n0 exp(-m g x / (k t))` | 0 → 0 | 0 → 0 | 1 → 1 |
| I.41.16 | `h w^3 / (pi^2 c^2 (exp(h w/(k t)) - 1))` | 0 → 0 | 0 → 0 | 0 → 0 |
| I.43.16 | `mu q ve / d` | 10 → 10 | 10 → 10 | 9 → 9 |
| I.43.31 | `mob k t` | 10 → 10 | 10 → 10 | 10 → 10 |
| I.43.43 | `k v / (a (g - 1))` | 5 → 5 | 9 → 10 | 2 → 2 |
| I.44.4 | `n k t log(v2/v1)` | 1 → 1 | 6 → 6 | 0 → 0 |
| I.47.23 | `sqrt(g p / rho)` | 4 → 10 | 10 → 10 | 4 → 10 |
| I.48.20 | `m c^2 / sqrt(1 - (v/6)^2/c^2)` | 0 → 0 | 10 → 10 | 0 → 0 |

## 8. For the next version

Every built-in suite has now been seen. The next engine change needs a new set of
problems, chosen and written down before the work starts.
