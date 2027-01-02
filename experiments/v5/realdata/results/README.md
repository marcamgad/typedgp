# What came out, 2 January 2027

| File | |
|---|---|
| [report.md](report.md) | **the result**: verdicts, every table, every formula. Made by the published `report.py` and not touched since |
| [POST_HOC.md](POST_HOC.md) | the report to the author, with what was noticed after the result was known. It changes nothing in it |
| [run.log](run.log) | the log of the run: 1 January 18:55 to 2 January 07:44, 2,926 of 2,926 jobs, no restart, no failure |
| [jobs.tar.xz](jobs.tar.xz) | 2,386 of the 2,926 result files, unchanged |
| [WITHHELD.txt](WITHHELD.txt) | the names of the other 540 |
| [SHA256SUMS](SHA256SUMS) | the hash of every result file, the withheld ones included, and of report.md and run.log |
| [posthoc.py](posthoc.py) | the checks made afterwards |

**Why 540 files are missing.** NIST reserves its copyright, so nothing that holds its data, or comes close to it, is in this repository. For the 48 tables made from NIST's (12 measured, 36 shuffled) the files of PySR, Operon, the regression, the boosting, the mean and the accepted law hold lists of predicted values. On the 12 measured tables, nearly half of the values of PySR and Operon are within 1% of the measured one. The files of TypedGP hold no such list and are all here. What the rules promise, the formula, error, size and time of every program on every block, is in report.md for NIST, too.

**What this costs a reader:** `report.py` needs every file, so it cannot be run again from this repository alone. It can after a run of one's own.

SPARC: Lelli, McGaugh and Schombert (2016), doi:10.5281/zenodo.16284118, CC BY 4.0. The files hold predictions made from it, not the tables.
