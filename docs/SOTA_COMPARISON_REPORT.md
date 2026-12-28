# TypedGP against PySR and gplearn

*Run on 27 December 2026. The rules were [fixed and checksummed](BENCHMARK_PROTOCOL.md) before any program
saw the problems. Every answer is in [compare/results/answers.csv](../compare/results/answers.csv).*

## In short

- **TypedGP is clearly better than gplearn** at every time limit.
- **With 5 seconds, TypedGP is clearly better than PySR** by the fixed rules: 67% against 40.5% of the laws. A second judge confirms this
  on clean tables (65% against 43%) and **not with noise** (22% against 27%).
- **With 30 seconds they are close**: 70% against 65%, which can be chance.
- **With 300 seconds the fixed rules say TypedGP** (75% against 59%, p = 0.004, 0.009 corrected), **but this does
  not survive a check of the rules.** Judged more leniently the lead could be chance. Judged more strictly, PySR wins.

**So do not claim that TypedGP beats PySR.** It is faster to an answer on clean tables. Given enough time, which one is better
depends on which small flaw you forgive.

## The test

50 physics equations TypedGP had never been run on, each as a clean table and one with 5% noise, 100 rows. One core
for each run, and the same time limits. *Right structure* means the true law once its constants are refitted. It was
chosen as the main measure in advance.

2,100 runs in 5.6 hours. No formula was unreadable. 24 runs at 5 seconds gave no answer in time: 9 of TypedGP, 13 of
gplearn, 2 of PySR.

## Results

Settings recommended by each program's authors:

| Time | Program | Structure, clean | Structure, 5% noise | Law with exact constants, clean | Close fit | Time used (median) |
|---|---|---:|---:|---:|---:|---:|
| 5 s | TypedGP | **70%** | **64%** | **52%** | **78%** | 2.1 s |
| | PySR | 44% | 37% | 37% | 51% | 5.6 s |
| | gplearn | 4% | 4% | 3% | 3% | 5.3 s |
| 30 s | TypedGP | **74%** | 66% | 54% | **80%** | 8.5 s |
| | PySR | 64% | 66% | **64%** | 78% | 30.7 s |
| | gplearn | 14% | 18% | 10% | 16% | 26.6 s |
| 300 s | TypedGP | **80%** | **70%** | 58% | **88%** | 63.5 s |
| | PySR | 68% | 50% | **64%** | 85% | 300.5 s |
| | gplearn | 28% | 26% | 28% | 30% | 297.2 s |

Default settings, structure on clean and noisy tables together:

| Time | TypedGP | PySR | gplearn |
|---|---:|---:|---:|
| 5 s | **63%** | 31.5% | 6% |
| 30 s | **65%** | 56% | 8% |

The four main comparisons, by problem:

| Time | Against | Difference | 95% interval | Better on | Worse on | p, corrected |
|---|---|---:|---|---:|---:|---:|
| 30 s | gplearn | +54 | 41 to 67 | 30 | 0 | < 0.0001 |
| 30 s | PySR | +5 | −1 to 12 | 6 | 2 | 0.29 |
| 300 s | gplearn | +48 | 35 to 61 | 29 | 1 | < 0.0001 |
| 300 s | PySR | +16 | 7 to 26 | 16 | 3 | 0.009 |

## Why the last line should not be trusted alone

PySR got *worse* with noise as it got more time: 66% → 50%. That looked wrong, so all the misses were read by hand.
Both programs add something meaningless to correct laws, but in different ways:

| Program | Typical noisy answer | What the judge says |
|---|---|---|
| TypedGP | `1.0051 * (a * (k / d * (t2 - t1))) + (-0.04611)` | right structure |
| PySR | `(n - (cos((sqrt(h) ^ n) ^ 4.1477723) * (-0.039429955))) * h` for `n h` | different |

The judge refits constants, so an extra constant can become zero and is forgiven. An extra term is not. **The same rule
applies to every program, but it was written by the author of TypedGP and it suits TypedGP**, which prints such a
constant in all 35 of its correct noisy answers. The protocol did not point this out, and its words "without any part
dropping out" can be read as forbidding it.

Two other readings of the same answers, made **after** seeing the results:

| Reading | 30 s | 300 s |
|---|---|---|
| **The fixed rules** | +5 (p = 0.29) | **+16** (p = 0.004) |
| Lenient: a law plus tiny extra terms also counts (9 PySR answers at 300 s, 1 at 30 s, none of TypedGP's) | +4 (p = 0.45) | +7 (p = 0.23) |
| Strict: a constant added to a law that has none is also wrong | **−24** (p < 0.001) | **−14** (p = 0.02) |

Under the strict reading TypedGP's score with noise falls to 4% at 300 seconds, against 48% for PySR. On *clean* tables
TypedGP leads under all three, by 8 to 16 points. `compare/sensitivity.py` repeats this table. The p values in it are not
corrected for the number of comparisons.

The figures for noise in version 3 use the same rule. They compare TypedGP with its own older version, which prints
such constants too, so that comparison is not tilted, but the percentages themselves are generous.

**A second judge, 27 December 2026.** All 2,100 answers were scored again with SymPy, following SRBench's definition, by rules written and
hashed before the run. At 5 seconds TypedGP leads on clean tables only. At 30 and 300 seconds it has no reliable advantage over PySR, and with noise at 30 seconds PySR is ahead.
The fixed rules above stay the primary result. [Table](STATE_OF_THE_ART_COMPARISON.md#2-the-comparison-with-pysr-and-gplearn-judged-again).

**Start-up.** PySR's loading and compiling were not counted. On this laptop they take 20 seconds or more in a fresh process, so PySR could not answer in 5.

## Where each one is stronger

**TypedGP**
- Speed: 70% of clean laws in a median of 2 seconds. PySR did not reach that in 300 seconds.
- Laws hidden in a ratio, such as `1 + n a / (1 − n a/3)`, which PySR did not find at any limit.
- More time does not make its answers longer.

**PySR**
- Exact constants: at 30 and 300 seconds it wrote more laws with constants right to six digits. TypedGP often had
  the right formula but printed four digits, such as `0.07958` for 1/(4π).
- No useless constant at the end.
- It found `n µ tanh(µ b/(k t))`, which TypedGP missed at every time limit.
- It is a general library with many settings, and this test used few of them.

**Found by none of the three at 300 seconds** (8 of 50): II.11.3, II.13.23, II.35.18, II.6.15a, III.14.14, III.4.32,
III.4.33 and III.9.52. Most have an exponential, a root or a sine of something compound inside a larger formula.

## Limits

- One or two seeds for each problem, one laptop, 100 rows, one level of noise.
- About half the equations are products and quotients, which suit TypedGP's regression. Harder or longer laws could
  change the order.
- The author of TypedGP chose the settings of the other programs, following their documentation. An expert in PySR
  could do better. Its `turbo` option was left out, because it took minutes to compile here.
- TypedGP has no time limit of its own. It ran one search, then up to 60 more and took the most repeated law.
- In rare cases one TypedGP search takes two minutes instead of three seconds, when `zeta` gets into its formulas. Seven
  answers were missing at 5 seconds with the default settings, and two with `zeta` and `gamma` left out.
- Operon, AI Feynman and SINDy were not run. Nothing is claimed about them.

## What to do about it

1. Drop the constant at the end when the data do not support it. This is TypedGP's most visible flaw here.
2. Print enough digits for exact constants.
3. Write a judge that treats extra constants and extra terms alike, **before** the next comparison, and on new problems.
4. Keep `zeta` and `gamma` out of the search unless the user asks for them.

## Repeating it

```bash
cabal run typedgp-bench -- --problems feynman-rest --variants clean,noisy --seeds 2 --export tables
python -m pip install -r compare/requirements.txt
python compare/run.py --workers 4 --tables tables --out runs.jsonl --typedgp <typedgp> --plan pysr:tuned:300:1
python compare/score.py --results runs.jsonl --bench <typedgp-bench>
python compare/sensitivity.py compare/results/answers.csv
```

A plan is `program:setting:seconds:seeds`, several joined by commas. To judge any other program, write one line for each
table (`I.12.1 clean 1 0.98*x1*x2**2`) and run `typedgp-bench --judge answers.txt`.
