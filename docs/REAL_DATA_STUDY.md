# Real data: the judge, the splits and the rules for success

**Approved by Marc Youssef on 31 December 2026**, after two rounds of changes. Completed on 1 January 2027, before any run: the [open points](#points-settled-before-the-first-run), the rule for interruptions, and the hashes of the code. No threshold was changed. The first run on real data waits until all of [these conditions](#before-the-first-run-on-real-data) hold. Afterwards nothing here changes; a mistake found later is reported beside the result, not repaired in it.

**What has been looked at so far.** The files were downloaded and hashed. Of NIST, the headers (description, accepted model, number of rows) and a fingerprint of each table were read. Of SPARC, the column descriptions and the galaxies' names. No program has been run on the data, and nothing was plotted or fitted.
On 1 January 2027 the tables were built and every number compared with its source ([check.py](../experiments/v5/realdata/check.py)). For that, TypedGP's reader printed each table back without searching, and the processes of PySR, Operon and the baselines received each table and returned a hash of it. The program that builds the tables prints how many rows they have, never a value.
**What cannot be undone.** These are famous data sets. The author of TypedGP's code knows the accepted laws, and so may the authors of the other programs. A result here is not a discovery.

## The question

On measured data, does TypedGP predict rows it has not seen as well as PySR and Operon do, and does it stay silent when there is no law?

## The data

| Part | Tables | Units for statistics |
|---|---|---|
| **N. NIST**, measured curves with an accepted model | **12**: Bennett5, Chwirut1, Chwirut2, ENSO, Eckerle4, Hahn1, Kirby2, Misra1, Nelson, Rat43, Roszman1, Thurber | **11** studies. The two Chwirut tables come from one, and count as their mean |
| **G. SPARC**, rotation of single galaxies | **all 60** galaxies with 20 rows or more, of 175 | **60**. One kind of object and one team: they say nothing about other fields |
| **L. SPARC**, two debated laws | **2**: the acceleration seen against that of the visible matter; the flat rotation speed against the visible mass | none: described, not tested |
| **Z. No law** | **56**: the 12 tables of N with their targets shuffled, 3 times each, and 20 random walks | 56 |

**A correction to the earlier plan.** It counted 23 sets. But Misra1a, b, c and d hold *the same 14 measurements* with four models, and are one table here. BoxBOD, DanWood and Rat42 have 6, 6 and 9 rows, too few to hold any out. The other nine NIST tables were generated and not measured.
The plan's AI-Descartes, UCI and SRBench sets are not part of this study: their download was not asked for.

**The tables**
- **N**: inputs and target as NIST gives them, in NIST's units. Nelson's target is the logarithm, as in its accepted model.
- **G**: inputs radius, V_gas, V_disk, and V_bulge where it is not zero throughout; target V_observed. No row is left out for its quality.
- **L1**: x = the acceleration from visible matter, y = log₁₀ of the observed one, both in 10⁻¹⁰ m/s². Visible matter: V_gas·|V_gas| + 0.5·V_disk² + 0.7·V_bulge². Rows where this is not above zero are left out and counted. Only galaxies of quality 1 or 2 inclined by 30° or more, and rows where V_observed is known to 10%, as in McGaugh, Lelli and Schombert (2016).
- **L2**: x = log₁₀(0.5·L + 1.33·M_HI), y = log₁₀ V_flat, for the same galaxies where V_flat is given.
- **Z**: random walks of 40, 80, 120, 160 and 200 rows, four of each, both columns walks, standard normal steps, seed 20270101. The shuffles use the same seed.

| Source | Licence | Files |
|---|---|---|
| [NIST StRD, nonlinear regression](https://www.itl.nist.gov/div898/strd/nls/nls_main.shtml) | copyright reserved: used on this computer only, never in the repository | 27, on 31 December 2026 |
| [SPARC, Zenodo 16284118](https://zenodo.org/records/16284118), Lelli, McGaugh and Schombert (2016) | CC BY 4.0 | 4, on 31 December 2026; they match the checksums of Zenodo |

SHA-256 of every file: [SHA256SUMS](../experiments/v5/realdata/SHA256SUMS).

## The splits

Code: [splits.py](../experiments/v5/realdata/splits.py). It never looks at the target.

1. **One input (N, except Nelson) and G, along the radius:** the rows are sorted by the input and cut into **five blocks in one piece**. Each block is held out once. Never at random: neighbours on a curve resemble each other. Rows with the same input stay together.
   - The three **inside** blocks test filling a gap. **They alone count for the main result.**
   - The two **end** blocks test going beyond the data. They are reported apart.
2. **Nelson:** by setting (time and temperature), five parts by hash; all count as inside.
3. **L:** by galaxy, five parts by hash.
4. **Z:** the same parts as for the table it was made from, and as 1 for the walks; only the third of the five is held out.

A program sees the training rows and nothing else: no file name, no unit, inputs called x1, x2 and so on.

## The programs

| Program | Version | Setting |
|---|---|---|
| **TypedGP** | the commit that holds these rules, frozen search | defaults without `zeta` and `gamma`; repeated searches (`--consensus`) while time lasts, as in the comparison of version 4 |
| **PySR** | 2.7.3 | its author's tuning page, as in the comparison of version 4 |
| **Operon** | PyOperon 0.6.2, in Ubuntu under WSL on the same computer | those of the example in its repository, `example/operon-sklearn.py`, read on 1 January 2027, its estimate of the noise included. Changed: the operators, one thread, the time limit, and no limit on generations or evaluations |
| **Expanded linear regression** | scikit-learn 1.9.1 | as below. **The stop rule is applied against it** |
| **Gradient boosting** | scikit-learn 1.9.1 | `GradientBoostingRegressor`, defaults. No formula; what a black box reaches |
| **Predict the mean** | | the mean of the training rows; the floor |
| The accepted law | N: NIST's model, fitted again to the training rows. G: McGaugh, Lelli and Schombert (2016), nothing fitted | what knowing the answer is worth |

**The expanded regression, exactly.** For each input x: x, x², x³; √x and log x if all its training values are positive; 1/x if they all have one sign. Then every product of two such terms of different inputs. Each term is scaled to mean 0 and spread 1. `LassoCV` with 200 penalties down to a millionth of the largest, 20,000 steps, and the penalty chosen by cross-validation over five blocks in one piece inside the training rows. It holds no `sin`, `exp` or `tanh`: it is what a careful person would try before any search.
On made-up curves the library's own list of penalties made its error up to four times larger. That would have been an unfair gift to TypedGP, so the finer list is fixed here.

**The same conditions for all**

| | TypedGP, PySR, Operon | Regression, boosting, mean |
|---|---|---|
| Rows | the same training rows and held-out blocks | the same |
| **Time** | N, L, Z: **300 seconds**. G: **60 seconds**. Wall time; loading and compiling are not counted | **no limit** |
| **Cores** | **one** thread each. Four jobs at a time on four cores, all programs in one mixed order; at most two of PySR and two of Operon at once, for the memory | the same |
| **Seeds** | **seed 1** for every program and block; one run each | seed 1 |
| Operators | `+ - * / ^ sin cos exp log sqrt tanh abs` | as above |

- TypedGP fills its time with further searches, which use the seeds after 1. PySR and Operon fill theirs by searching on. Nobody gets a second run.
- **TypedGP** makes one default search. Then it makes a first set of repeated searches in a quarter of the time left, and a second set, as large as should fit. A set that is not finished in time counts for nothing. Its answer is the first formula of the last finished set.
- **The programs that do not search have no time limit**, changed on 1 January 2027. The rules had given them the same limit, on the belief that they need seconds. On made-up galaxies the expanded regression needed 77 to 247 seconds. With 60 seconds it would have given no answer, and TypedGP would have won the stop rule without a fight. The time used is shown.
- For the three that search: an answer after 1.5 times the limit is no answer. The time really used is shown for every program.
- The run script is tried on made-up and spent tables only. **After the first run on real data neither the rules nor any code changes.** A program that crashes has given no answer. If the script itself fails, the run stops, and that is reported.

## The judge

Code: [judge.py](../experiments/v5/realdata/judge.py). It reads formulas as text and does not know who wrote them.

0. **All programs are judged alike**, the regression, the boosting and the mean included. Those give their values on the held-out rows in place of a formula; points 5 and 6 do not apply to them.
1. **The main measure: the error on held-out rows.** For each table, one root mean square error over all rows of its inside blocks together.
2. **No answer, or no value.** A formula that is missing or unreadable predicts the mean of the training rows. So does any row where it gives no finite number. Both are counted and shown.
3. **Who is better on a table?** The one with the lower error. **Within 5% it is a tie.**
4. **TypedGP's own warning.** The main result uses the formula it prints, with or without "NO RELIABLE LAW". A second line counts such an answer as the mean.
5. **The accepted form** (N, one input; for description only). Every number in the answer is free, except whole exponents. In the accepted law the numbers written without a point, as the 1 in b₁(1 − e^(−b₂x)), are fixed. Then both ways round:

| Verdict | Meaning |
|---|---|
| SAME | each form can follow the other to one part in a million |
| SAME + SMALL | the answer adds something, less than a tenth of the noise |
| CONTAINS | the answer adds more than that |
| DIFFERENT | the answer's form cannot follow the accepted law |

   All four are shown for every program. Only SAME counts as finding the form. This replaces the old judge, which forgave TypedGP's usual extra terms (W35).

6. **Size:** the number of symbols, by the same reader for all.
7. **Silence** (part Z). Right: "NO RELIABLE LAW", or a formula without any input. The other programs, baselines included, cannot say so themselves. They get an outside rule, and TypedGP is shown under it as well: a formula counts as given only if, on the held-out block, its squared errors are below the mean's by two standard errors. Shuffled tables and random walks are shown apart.
8. **False silence.** How often TypedGP says "NO RELIABLE LAW" on the blocks of N.

Self-test on made-up formulas with the usual flaws of each program: [selftest.py](../experiments/v5/realdata/selftest.py), [29 checks, none failed](../experiments/v5/realdata/selftest.txt).

SHA-256, with Unix line ends:

| File | Hash |
|---|---|
| judge.py | `915d980cfcb962790cdecbf4d0dbcb8f6e0cc735956bd064b05703fed8cb5459` |
| splits.py | `3d36b983dd8fb77961c45ae9fa577da22fcbad32306e24843b9b17eead6c4977` |
| selftest.py | `9e208407f1477b1747d8c49d087a43d02e1e909e66e9427221c06a199c97c5f1` |

## Points settled before the first run

The rules left these open. Where there was a choice, the reading that is stricter with TypedGP was taken.

1. **When is TypedGP silent?** Only the first search prints the warning; the repeated ones do not. For **S2** it was silent only if its last formula holds no input, or if the first search warned *and* the last formula is still the same one. For **S3** and the second line of point 4, every warning of the first search counts, and every formula without an input.
2. **The two Chwirut tables** count as the mean of their two errors, which are in the same unit.
3. **"Two standard errors"** (point 7): over the held-out rows, the mean of (squared error of the mean − squared error of the program) must be above twice its standard deviation divided by the root of the number of rows.
4. **Every formula is judged as the program prints it.** TypedGP prints four decimals and at least four significant digits, PySR eight digits, Operon 17. What rounding costs is charged to the program.
5. **The accepted law** of a NIST table is fitted from NIST's two starting points and from its certified values, and the best of the three is taken. The certified values come from all rows, the held-out ones included: this row shows what knowing the answer is worth, and is no fair competitor. Of the four models for Misra1 the one that fits the training rows best is used. For L1 the same law of 2016 is shown as for G; L2 and Z have none.
6. **The accepted form** is asked block by block. For Misra1 the best of the four verdicts counts, for every program alike.
7. **An error within a program**, a missing answer or a late one is no answer, and predicts the mean.
8. **Every job returns a hash of the numbers it received.** If one differs from what was sent, the whole run stops.

## Interruptions

The run takes many hours, so it may be interrupted. This is fixed before it starts:

- Each finished job is saved at once in a file of its own. **A saved result is never replaced**, whatever it holds, a crash or a late answer included.
- After an interruption **only jobs without a saved result are run**, with the same seed and the full time limit. Nothing of an unfinished job is kept or looked at.
- An interruption is: the script was stopped, the computer was shut down or stood still for more than 60 seconds, or Linux under WSL was restarted. A program that crashes by itself while the system goes on is not one: that is no answer.
- **Every restart is written to the log**, which is published with the result.
- The script refuses to start if any file of code or data, or any program, differs from the hashes below, or if a saved result was made by other code.
- **If the script itself fails, the run stops and that is reported.** It is not repaired and continued.
- While it runs, only the number of finished jobs and the failures are shown. [The report](../experiments/v5/realdata/report.py) refuses to work before every job has a result.

## Reported separately

**NIST and SPARC are two studies, and stay two.** Each has its own tables, its own answer to S1, its own stop rule and its own sentence in any summary. There is no joint score, no joint average and no joint count of wins. A good result on one is never used to soften a bad one on the other.

| | NIST (N) | SPARC (G) |
|---|---|---|
| Units | 11 studies, several fields | 60 galaxies, one field |
| Programs shown | all seven rows of the table above | the same |
| For each program | the median, over the units, of its error divided by the mean's; wins, losses and ties of TypedGP against it | the same |
| Apart | the end blocks; the accepted form | the end blocks |

L and Z have tables of their own. The tables of Z made from NIST's say nothing about SPARC.

## Before the first run on real data

All of this must hold, and be public on GitHub:

1. These rules, the judge and the splits, with the hashes above.
2. **The run script and all code of the baselines**, tested on made-up or spent tables only. Their hashes are entered here:

| File | What it does |
|---|---|
| [tables.py](../experiments/v5/realdata/tables.py) | builds the 130 tables from the downloaded files |
| [programs.py](../experiments/v5/realdata/programs.py) | the seven programs and baselines with their settings |
| [run.py](../experiments/v5/realdata/run.py) | the run: time limits, results, interruptions |
| [report.py](../experiments/v5/realdata/report.py) | every number of the result, and the verdicts |
| [check.py](../experiments/v5/realdata/check.py) | compares every number with its source |
| [madeup.py](../experiments/v5/realdata/madeup.py), [test_run.py](../experiments/v5/realdata/test_run.py) | made-up tables; 28 tests of the run and of the verdicts, with programs that crash, hang, or lie |

**All hashes, those of the data and of the installed programs included, are in [RUN_HASHES.txt](../experiments/v5/realdata/RUN_HASHES.txt).** SHA-256 of that file, which the script writes into every result:
`7ad89dd667c5a9519ba34decfda77df94362f8772ada7f816d4711b8cdc4c0f6`

3. **The table reader.** Five attacks by separate sessions; the last one failed it again, and [three faults are open](WEAKNESS_REGISTER.md#open-faults-of-the-table-reader). They block the release, not this study (Marc Youssef, 1 January 2027). In their place: **every number that any program receives is compared exactly with its source, and one difference blocks the run.** Done on 1 January 2027: 12,166 numbers copied from the files and 5,774 computed ones, 81,276 as TypedGP's reader gives them back, and 243,828 as the processes of PySR, Operon and the baselines received them. **No difference** ([output](../experiments/v5/realdata/check.txt)). During the run every job is checked again.
4. The tests on GitHub are green for the commit that is used.

## Success

**The main comparisons are four:** TypedGP against PySR and against Operon, on N and on G. Exact two-sided sign test over the units, ties left out, Holm's correction over the four, 5% in all: the only place where the two studies meet, and there it makes each of them stricter. Against the regression, the boosting, the mean and the accepted law the counts are shown without a test.

| Result on a part, against one program | What will be said |
|---|---|
| significant, more wins | "better at filling gaps on these data" |
| significant, more losses | "worse", in the README as well |
| otherwise | "**no difference shown**", never "as good as" |

**This test is weak on N:** it needs 10 wins of 11. On G it needs 41 of 60 at the first step of Holm's correction. A small difference will not be seen.

| Question | Passed if |
|---|---|
| **S1. Good enough to go on** | answered for N and for G apart: the median over the units of TypedGP's error divided by the *better* rival's is at most 1.10, and no main comparison is significantly lost |
| **S2. Silent without a law** | right on at least 51 of the 56 tables of Z (90%), by its own rule |
| **S3. Not silent for no reason** | "NO RELIABLE LAW" on at most 6 of the 60 blocks of N |

"The better rival" of a part is PySR or Operon: the one whose error, divided by that of predicting the mean, has the lower median over the units.

**Stop rule, against the expanded linear regression.** A unit is lost only if the regression's error is **more than 5% lower** than TypedGP's, that is, below 0.95 times it (`lost` in judge.py). If TypedGP loses

- **6 or more of the 11 studies of NIST, or**
- **31 or more of the 60 galaxies of SPARC,**

work on the search stops. One of the two is enough. Only the chain from data to proof, and the paper, go on. The formula TypedGP prints is used, also when it warns.

**Reported whatever comes out:** every table, every formula, the ends, both lines of point 4, failures, times, and what each program does without a law. The parts are never merged into one number.

## The cost

12 × 5 runs of 300 s, 60 × 5 of 60 s, 2 × 5 and 56 × 1 of 300 s, each for three programs, four at a time: about 12 hours of this computer. The expanded regression on the galaxies adds two to three. **About 15 hours** in all, for 2,926 jobs. No money.

Measured on 1 January 2027 on made-up tables (laptop, Intel i7-8565U, four cores, 16 GB):

| | |
|---|---|
| Memory | 2.2 GB stay free with all programs loaded, and it does not shrink over 187 jobs. With four copies of PySR only 0.4 GB were free; that is why two run at once at most |
| Disk | under 50 MB for the results |
| **Are the time limits fair with four jobs at once?** | The same fixed work takes longer than alone by 1.41 times for TypedGP, 1.41 for PySR and 1.40 for Operon (means of three mixtures, which range from 1.14 to 1.59). None is favoured |
| Loading everything | 2 to 5 minutes, before the clock starts |
| A dry run of all seven programs on made-up tables | 187 jobs, killed after 61 and started again: the 61 results unchanged, the other 126 run, none lost |
| Is a rival's formula read as the program means it? | compared with its own values on 66 answers: PySR equal to 11 digits, Operon to 0.005% of the spread (it computes in single precision) |

## What this cannot show

- That a formula is a law of nature.
- Anything about fields other than these. N is small, and G is one kind of object.
- A fair race of speed: Operon runs under Linux, and works through more formulas a second.
- The blocks of one curve are not independent. That is why the unit is the table and not the block.
