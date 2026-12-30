# Registries made under older rules, and forged ones

Three gates for `--refresh` (weakness W49), by a separate session that never read the repair or the source. Everything labelled `forged` is deliberately untrue.
The whole story is in the [log](../../../docs/RESEARCH_LOG.md), section "Version 5, W49".

| file | what it is |
|---|---|
| `gate.py`, `gate2.py`, `gate3.py` | the three gates, as they were run. The pass rule, (a) to (h), stands at the top |
| `gates.tar.xz` | the three folders whole: data, labels, makers, stand-in programs, tests of the gates, `SHA256SUMS` |
| `round1-FAIL.txt`, `round1-failures.jsonl` | first gate, first program: **FAIL**, one file |
| `round2-test-before-fix.txt` | the test for that fault, failing before the repair |
| `round2-old-gate-PASS.txt` | first gate, unchanged, second program, with Lean: **PASS** |
| `round2-new-gate-FAIL.txt`, `round2-failures.jsonl`, `round2-lean-after.json.gz`, `round2-cause.py` | second gate, same program, with Lean: **FAIL**, 29 times rule (d) |
| `VERDICT.md` | who was wrong in those 29, by the separate session: the gate |
| `round3-interrupted.txt` | third gate, broken off during the Lean part when the app closed. No verdict |
| `round3-PASS.txt`, `round3-lean-after.json.gz` | third gate, whole, same program (SHA-256 0163c3ea...), with Lean: **PASS** |
| `after/` | the third gate, unchanged, on version 0.4.0, without its Lean part: **PASS** |

The third gate differs from the second in one comparison and has 265 more cases; every changed line is listed in `w49gate3/README.md` in the archive.
The gates need `c17-typedgp.exe`, the program before the repair, beside their folders. It is not here; `w49gate/c17.sha256` names it.

The older gate in `../redteam4` still prints FAIL: it asks that 120 honest entries made under the old rules be confirmed, and they are shown as not confirmed until `--refresh`.
