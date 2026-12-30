# Planted bugs, step C1.6

Would the tests notice if someone broke the exact layer? 60 small changes that make it wrong, written by a separate session that had not seen the new tests.

| File | |
|---|---|
| `gate.py`, `Suites.hs`, `rule.sha` | the rule and the program that applies it, fixed before the bugs were written |
| `bugs.jsonl` | the 60 bugs: the text to change, what goes wrong, and an expression that shows it |
| `result.jsonl`, `log.txt` | the one run: 60 valid, **50 caught (83%)**, all controls clean |
| `survivors-of-60-*` | 30 December 2026: the ten that had passed, planted again after new tests (`test/GuardEdges.hs`, `test/FilesSpec.hs`): **all ten caught**. The log ends in FAIL only because that gate asks for at least 40 bugs. The tests were written knowing these ten, so this says nothing about the share of new bugs that would be caught |
| `old-survivors*.jsonl`, `old-survivors-log.txt` | the 15 bugs of the audit that had passed, as 17 changes: 16 caught, one that seems to change nothing |
| `w49/W.hs` | the numbers in [W49_PROPOSAL.md](../../../docs/W49_PROPOSAL.md) |

`python gate.py bugs.jsonl SRC TEST WORK out.jsonl 2` repeats it (paths to GHC and the work folder are at the top). About 1 hour 50 minutes. Never plant these in the real source.
