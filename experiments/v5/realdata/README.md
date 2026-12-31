# Real data: what was downloaded and installed, 31 December 2026

The data are **not in this repository**. NIST reserves its copyright. SPARC is CC BY 4.0: Lelli, McGaugh and Schombert (2016), doi:10.5281/zenodo.16284118.

| What | From | Version | Hashes |
|---|---|---|---|
| NIST StRD, nonlinear regression, 27 files | `https://www.itl.nist.gov/div898/strd/nls/data/LINKS/DATA/NAME.dat` | as served on that day | [SHA256SUMS](SHA256SUMS) |
| SPARC, 4 files | Zenodo record 16284118 | as served; equal to the MD5 sums of Zenodo | [SHA256SUMS](SHA256SUMS) |
| PyOperon (MIT) | PyPI | 0.6.2, Python 3.10.12, Ubuntu under WSL 2 | [every package](operon-freeze.txt) |

The rules: [REAL_DATA_STUDY.md](../../../docs/REAL_DATA_STUDY.md). `splits.py` and `judge.py` are part of them; `selftest.py` tries them on made-up tables.
**Nothing has been run on the data.** Only headers, row counts, galaxy names and fingerprints were read.
