# Real data and outside programs: the plan

*Draft of 27 December 2026. Deliverable K. **Not frozen:** it becomes binding when approved, hashed and committed, before any download is opened by a program.*

## Question

On measured data, how often does each program give a formula that predicts rows it has not seen, stays the same when the rows change, and is absent when there is no law?

## Data

| Group | Sets | Source and licence | Checked |
|---|---|---|---|
| Measured curves with an accepted model | **18** from NIST's nonlinear regression collection: Misra1a, Misra1b, Misra1c, Misra1d, Chwirut1, Chwirut2, DanWood, Kirby2, Hahn1, Nelson, Roszman1, ENSO, Thurber, BoxBOD, Rat42, Rat43, Eckerle4, Bennett5 | [NIST StRD](https://www.itl.nist.gov/div898/strd/nls/nls_main.shtml), which marks them "Observed". **Copyright is reserved** ([NIST](https://www.nist.gov/open/license), read on 30 December 2026: standard reference data; this collection is number 140). Use here, but do not put the files in the repository | page opened |
| Measured physics with theory | **3**: Kepler's third law, relativistic time dilation, Langmuir adsorption | [AI-Descartes](https://github.com/IBM/AI-Descartes), MIT | page opened |
| Engineering, no simple law expected | **2**: Concrete strength (1,030 rows), Combined cycle power plant (9,568 rows) | [UCI 165](https://archive.ics.uci.edu/dataset/165/concrete+compressive+strength), [UCI 294](https://archive.ics.uci.edu/dataset/294/combined+cycle+power+plant), CC BY 4.0 | page opened |
| Debated laws | galaxy rotation curves (SPARC); metabolic rate against body mass | SPARC: [Zenodo](https://zenodo.org/records/16284118), CC BY 4.0, page opened on 30 December 2026 | body mass **not confirmed**: source not chosen. Added only if source and licence are confirmed before freezing |
| SRBench black-box | its 2025 selection of 24 sets | [SRBench](https://github.com/cavalab/srbench) (GPL-3.0), data from [PMLB](https://github.com/EpistasisLab/pmlb) (MIT) | pages opened; list to be copied |
| **No law** | each of the 23 sets above with its target column shuffled, 3 shuffles; 20 random walks | made by a script with a fixed seed | |

23 confirmed sets, over the minimum of 20. Fields such as materials, electronics, biology, climate, astronomy and engineering are covered by NIST and the others; the field of each is copied from its file header at download, not from memory.
For every file: address, date, licence and SHA-256.

## Programs

| Program | Setting |
|---|---|
| TypedGP | the version tagged after step C1, defaults without `zeta` and `gamma` |
| PySR | its author's recommended settings, as in phase 8 |
| Operon (PyOperon 0.6.2, MIT) | recommended settings of its documentation. No Windows version: it needs Linux, and its times are then not measured on the same system |
| Linear regression on products, powers, logarithms and roots, with cross-validated penalty | scikit-learn |
| Gradient boosting | scikit-learn, defaults; an upper bound without a formula |
| Predict the mean | the floor |
| Accepted model of NIST, refitted | the reference, where one exists |

300 seconds and one core each, four at a time. Loading and compiling are reported inside **and** outside the limit. Late or missing answers are failures. No setting is changed after a result is seen.

## Splits

- Rows of one curve depend on each other, so they are **never split at random**: five contiguous blocks, each held out once.
- **Extrapolation:** the top fifth of the main input held out.
- Kepler and Langmuir: by body or by experiment. Tables without groups or order (concrete, power plant, SRBench): random, 5 folds.
- Repeated measurements at the same input always stay together.

## Scores

| Measure | Definition |
|---|---|
| **Primary: held-out R²**, median over folds, ranked by data set | higher is better; below 0 counts as 0 |
| Extrapolation | the same on the top fifth |
| Stability | share of folds that give the same form, by the second judge |
| Size | number of symbols, counted by one parser for all |
| Accepted form | where one exists: same form by the symmetric judge frozen in step B1 |
| **Abstention** | on data without a law: right if the program abstains or gives a constant; wrong otherwise. On data with one: abstaining scores as predicting the mean |

Only TypedGP can say "no reliable law" by itself. The others get the same chance by one outside rule: a formula counts as given only if its cross-validated error inside the training rows beats the mean by two standard errors. TypedGP is scored with
its own rule and with this one.

## Statistics and success

- The unit is the data set. Mean rank, bootstrap intervals over data sets, sign test against PySR and against Operon, Holm's correction over these two.
- With 23 sets the test can only see large differences: a sign test needs about 17 wins of 23. Smaller differences will be reported as undecided.
- **Good enough to continue:** not worse than PySR by more than one mean rank, and at least 90% abstention on data without a law.
- **Stop rule:** worse than penalised linear regression on more than half the sets.

## Cost

23 sets × 6 fits (5 folds and 1 extrapolation) × 3 programs × 300 s, plus 89 tables without a law × 3 × 300 s: about 57 hours one at a time, **about 14 hours with four at a time**. SRBench adds 24 × 6 × 3 × 300 s, about 9 hours.
Disk under 1 GB (an estimate). No money.

## To do before freezing

1. Confirm NIST's terms and the number of rows in each file.
2. Settle the two debated sets, or drop them.
3. Write the symmetric judge and try it on typical flaws of every program, on spent problems.
4. Permission to download the data and to install PyOperon.
