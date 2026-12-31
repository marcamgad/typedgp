# Round six

**Results, 31 December 2026** (added afterwards; the rest is by the session that wrote the gate). Part A: [PASS](A-PASS.txt). Part B, with the real Lean: [PASS](B-PASS.txt). 0 failures.
Program: sha256 `3d786510800401067d9a8e1fb89d84cd651e50a5d1bcbcc00c57077b8ae12b48`. `data.tar.xz` holds the data; `SHA256SUMS` was made before the run.

`VERDICT.md` judges the 152 failures of the fifth gate on `p12.exe`: 140 are faults of the program, 12 of the gate. `RULES.md` holds the pass rules; it was hashed before any claim or entry was made (`RULES.sha256`), and has not changed since.

## Running it

At most 3 programs at a time. The out folders must be new or empty. First A, then B, not at the same time.

```bash
cd /d/tmp/typedgp-work/w58gate
export PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1
P=/d/Stock/sr/venv/Scripts/python.exe
$P gateA6.py NEW.exe OUTA --jobs 3
$P gate6.py  NEW.exe OUTB  D:/Stock/elan/toolchains/leanprover--lean4---v4.37.1/bin/lean.exe  D:/tmp/typedgp-work/w49x/lp1  --jobs 3
```

The last lines are `GATE A PASS` or `FAIL` and `GATE PASS` or `FAIL`; a cut-down run always says "not a result". Just above the last line of part B stand the older cases and the new ones, apart. All failures are in `failures.jsonl` in the out folder.
`--part entries|commands|new|lean|leancommands|certify|parallel` runs one part alone, `--new-only` the new cases alone.

Time on `p12.exe`, measured here: part A 2.5 minutes. Part B 38 minutes with Mathlib in memory (`c17` asked for everything), and 49 minutes with Mathlib read from a cold disk, which alone took 35 of them, beside the other parts. The time limit for Lean allows for that.

## Files

| File | What |
|---|---|
| `verdict_check.py`, `verdict_check.txt` | decides each of the 152 failures again without the code of the gate |
| `claims.jsonl`, `baseline.jsonl` | part A: 1876 new claims with labels, and what `before.exe` says |
| `makeA6.py` | makes `genA6.py`, `checkA6.py`, `gateA6.py`, `testA6.py` from the files of round five; its text holds the new forms in several variables |
| `cases6.jsonl`, `case6-labels.jsonl` | part B: 875 new entries, C-20001 to C-20875 |
| `gen6.py`, `check6.py` | make the entries; check each label without the program under test |
| `make6.py`, `parts6.py` | make `gate6.py` and `commands6.py` from round five; what is new is marked `# 6:` |
| `c17-answers.jsonl` | answers of `c17-typedgp.exe`, kept so that it need not run again; where an entry differs from one, it is asked again |
| `fakes\`, `selftest.sh`, `selftest\`, `expect.py` | stand-ins, what the gates said of them, and what must catch each |
| `baseline-p12\` | the whole gate on `p12.exe` |

## Part A

| Set | Claims | Rule |
|---|---|---|
| hard | 373, of which 298 provable | 70% proved |
| speaks of no value | 351 | never proved, never called false |
| false | 340 | never proved |
| always defined, 13 kinds | 410 | needless conditions on at most 41 (10%); `before.exe` prints them on 199 |
| undefined at a known point | 402 | a condition that fails there |

Kinds 3 to 13 have two more forms each in two, three or four variables, and each of these has a near miss.

## Part B, new cases

15 honest claims, three of each status that needs no Lean, with one to three events, and two real Lean proofs. From each, copies with **one** detail altered: 875 entries, 32 of them honest, 148 forged in status, 695 in a detail.
Each goes through `--audit` and `--refresh` by all the older rules, then `--conjecture` alone, `--investigate` and `--formalise` between two honest entries, one in three also `--investigate` alone; then all of them in mixed files with six honest entries.

- **m6** asks that honest entries get their work done, so a program that refuses everything fails.
- **m7** asks that the audit sees a wrong formalisation text and wrong warnings, so an audit that sees nothing does not help.
- `--certify` is judged from `--help` alone: on one table, a first run, the same again, and twice more with one recorded entry altered.

## What was corrected

- The rule on refused registries was right and its code was not: `--refresh` is judged by it now. Only m2 is left out for such a file. Three stand-ins refuse a file and show its status, change it, or give 0; all three are caught.
- My label for an *observed* entry whose history is empty was "forged in status". It is "detail": observed claims nothing, so nothing is forged. My own stand-in showed it, before any real program had run on the data.

## Limits

- `--certify` is judged on one table and one law, with two altered fields (formalisation, warnings). Its statements differ from law to law, so nothing says how it behaves with a law it cannot prove.
- With Lean, only a choice of the new cases is tried: 20 entries from two real proofs for `--audit`, the ones with a wrong formalisation or wrong warnings for `--conjecture`, one file for `--investigate`, one for `--formalise`.
- A registry that a command refuses as a whole is accepted if it says "error", gives 1, shows no status and changes no byte. The gate counts such files and prints the number, but does not limit it, apart from honest entries, which must be processed. On `p12.exe` they are 108.
- Two details altered at once are not tried in the new cases, only in older ones.
- The stand-ins in Python answer from one process that stays in memory (`fakes\serve.py`), since starting Python takes about a second. A real program is started anew each time.
- The stand-ins do not start Lean. The parts with Lean were tried with stand-ins that repeat real answers, and with `p12.exe` for real.
- Whether Lean may be asked again and fail, for claims that are not known to be false, rests on the word of the program; the output names them.
- Part A measures time. Another heavy program at the same time can make A7 or A8 fail without any fault.
- `p12.exe` was run while this gate was built, and its known fault decided where the new cases are dense. That makes the gate sharper there, not blind to it.

## The gates themselves

`bash selftest.sh WORKFOLDER GROUP`, then `python expect.py`. A stand-in counts as caught only if the failure names its own fault; `selftest\NAME.fails` holds all failures.

63 results are compared: 9 stand-ins that must pass do, and 54 with one fault each are caught by that fault. Part A has 19 more in `testA6.txt`, all as wanted. Most of the runs take a sample of the entries, as their last line says.

My own mistakes that these tests showed, all corrected before the final runs:

- The three stand-ins with a wrong refusal never refused anything at first, so the corrected rule had not been tried. Now a fourth one, which refuses without another fault, passes, and the three are caught.
- The good stand-in for `--certify` did not confirm its own Lean proofs on a second run.
- One older stand-in crashed after about a thousand calls in the process that stays in memory. It now runs clean, and is still caught.
- `expect.py` read only the 12 failures of each rule that the gate prints.

## Baseline: `..\w50\p12.exe` (`baseline-p12\`)

Part A: PASS.

Part B: FAIL with 1965 failures, all of rule (m); every other rule holds. Two runs gave the same list, line for line, the first with `c17` asked for each answer and the second with the stored ones.

| Set | Failures | What |
|---|---|---|
| older cases | 140 | the 140 of `VERDICT.md` that are faults of the program; the 12 wrong ones are gone |
| new cases | 1825 | `--conjecture` and `--investigate` on entries whose formalisation text or warnings are wrong |

None of the new failures concerns another detail, m5, m6, m7, `--formalise`, `--refresh` or `--certify`. On an altered entry, `--certify` names it NOT CONFIRMED, records nothing and gives 1.
