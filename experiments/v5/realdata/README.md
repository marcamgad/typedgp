# The real-data study

The rules, the judge and the thresholds: [REAL_DATA_STUDY.md](../../../docs/REAL_DATA_STUDY.md). **Run once, on 1 and 2 January 2027. [What came out](results/README.md): the stop rule was reached on SPARC; S2 and S3 were not met.** It is not run again.

| File | |
|---|---|
| `judge.py`, `splits.py` | the judge and the held-out rows; `selftest.py` tries them |
| `tables.py` | builds the 130 tables from the downloaded files |
| `programs.py` | the seven programs and baselines, with all settings |
| `run.py` | the run. `python run.py real` starts it, or goes on after an interruption |
| `report.py` | the whole result: `python report.py real RESULTS`. Refuses to work on an unfinished run |
| `check.py`, `check.txt` | every number compared with its source, and the outcome |
| `madeup.py`, `test_run.py`, `test_run.txt` | made-up tables, the tests of the run, and their outcome |
| `dry-run-report.md`, `dry-run.log` | a dry run of everything on made-up tables, killed once on purpose. Its numbers mean nothing |
| `RUN_HASHES.txt` | SHA-256 of all code, data and programs. An entry ending in `/*` is one hash over all files of a folder (`tree` in `run.py`) |
| `RULES_SHA256` | the same for the rules |

`typedgp.exe` was built from commit `144349e` with GHC 9.10.3 on Windows. Later changes to TypedGP do not touch it.

Folders and programs are named as they stand on the author's computer, at the top of `run.py`. To repeat the study elsewhere, change them there; the results will then differ a little, because the time limits depend on the computer.

## What was downloaded and installed, 31 December 2026

The data are **not in this repository**. NIST reserves its copyright. SPARC is CC BY 4.0: Lelli, McGaugh and Schombert (2016), doi:10.5281/zenodo.16284118.

| What | From | Version | Hashes |
|---|---|---|---|
| NIST StRD, nonlinear regression, 27 files | `https://www.itl.nist.gov/div898/strd/nls/data/LINKS/DATA/NAME.dat` | as served on that day | [SHA256SUMS](SHA256SUMS) |
| SPARC, 4 files | Zenodo record 16284118 | as served; equal to the MD5 sums of Zenodo | [SHA256SUMS](SHA256SUMS) |
| PyOperon (MIT) | PyPI | 0.6.2, Python 3.10.12, Ubuntu under WSL 2 | [every package](operon-freeze.txt) |

