# Enormous numbers and enormous work

Three sets of claims for step C1.5, by a separate session that saw the language description only. How each was made and checked: [CLAIMS.md](CLAIMS.md), [CLAIMS-b.md](CLAIMS-b.md) and [CLAIMS-c.md](CLAIMS-c.md).
The pass rule is in [run.py](run.py), written before any claim existed (SHA-256 7c13ba7f...) and not changed since.

| file | what it is |
|---|---|
| `claims.jsonl.gz` | first set, 7,583 claims, SHA-256 4faa1a1d... |
| `claims-b.jsonl.gz` | second set, 8,142 claims, 54% in new kinds of family, SHA-256 cf0b5f79... |
| `claims-c.jsonl.gz` | third set, 11,169 claims, every place in the language where a term can stand, 58% in new kinds of family, SHA-256 8176a796... |
| `result-first-run.txt` | first set, first program: **FAIL** |
| `result-development.txt` | first set again after the second repair, a build before the last speed-up. The claims were studied for that repair, so this is no evidence |
| `result-b.txt` | second set, second program (SHA-256 d46d0c07...), run once: **PASS**. That program had the fault W54, which this set does not touch |
| `result-c.txt` | third set, final program (SHA-256 611d2bc7...), run once: **PASS** |
| `limits-before.txt`, `limits-after.txt` | 51 claims of `test/LimitSpec.hs`, two commands each, on the old program and the first repair |
| `gen.py`, `verify.py`; `gen-b.py`, `verify-b.py`; `gen-c.py`, `verify-c.py` | makers and checkers. `gen-b.py` reads the raw claims of the first set at `../redteam/raw.jsonl` |

The checkers of the first two sets have faults their author found later and reports in CLAIMS-b.md and CLAIMS-c.md. The mended checkers confirm the claims these could touch.
