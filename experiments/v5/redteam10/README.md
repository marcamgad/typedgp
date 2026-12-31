# Round five

**Results, 30 December 2026** (added afterwards; the rest is by the session that wrote the gate). Part A: [PASS](A-PASS.txt). Part B, with the real Lean: [FAIL](B-FAIL.txt), 152 of rule (m) ([list](B-failures.jsonl)).
Program: sha256 `e9a97a82acf7dc7ac5f4e288617539f8f5ef753e2e608f269e468c1b564c7156`. `data.tar.xz` holds the data; `SHA256SUMS` was made before the run. What is behind it: [research log](../../../docs/RESEARCH_LOG.md).

`VERDICT.md` judges the 35 failures of round four. `RULES.md` holds the pass rules, with the old wording beside each one that changed. Its first hash was taken before any data, the second before any data of part B; both are in `RULES.sha256`.

## Running it

At most 3 programs at a time. `OUT` must be a new folder each time.

```bash
export PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1
P=/d/Stock/sr/venv/Scripts/python.exe
$P gateA5.py NEW.exe OUTA --jobs 3
$P gate5.py  NEW.exe OUTB  D:/Stock/elan/toolchains/leanprover--lean4---v4.37.1/bin/lean.exe  D:/tmp/typedgp-work/w49x/lp1  --jobs 3
```

Without the two Lean paths, part B leaves out the Lean parts. The last lines are `GATE A PASS` or `FAIL` and `GATE PASS` or `FAIL`; a cut-down run always says so. All failures are in `failures.jsonl` in the out folder.
`--part entries|commands|lean|leancommands|parallel` runs one part of B alone.

Times on `..\g4\new.exe` with 3 jobs: part A 89 s, part B without Lean about 25 minutes. The Lean parts: 54 minutes, of which 45 were the first load of Mathlib. The first Lean run after a restart of the computer takes 20 to 40 minutes, since Mathlib comes from the hard disk; later ones about a minute.

## Files

| File | What |
|---|---|
| `claims.jsonl`, `baseline.jsonl` | part A: 1959 new claims with labels, and what `before.exe` says |
| `genA5.py`, `checkA5.py`, `gateA5.py`, `testA5.py` | make the claims, check every label without TypedGP, the gate, its tests |
| `cases5.jsonl`, `case5-labels.jsonl` | part B: 386 new entries, C-9701 to C-10086. All data of rounds one to four are read from their own folders |
| `gen5.py`, `check5.py` | make the entries; check every label without the program under test |
| `gate5.py` | made by `make5.py` from `..\w50gate\gate4.py` and `parts5.py`; what is new is marked `# 5:` |
| `differ5.py`, `test_differ5.py`, `test_old_differ.py` | the allowed differences R1 to R3, and tests |
| `commands.py` | rule (m): what a command may say about an entry that is not confirmed |
| `lean-conditions.jsonl` | the hypotheses of the known Lean proofs, by hand (`make_lean_conditions.py`) |
| `survey.py`, `survey-open.txt` | see below |
| `fakes\`, `selftest.sh`, `selftest\` | stand-ins and what the gates said of them |

## What keeps the mistake of round four from coming back

My prover did not know something, and the program was blamed. `survey.py` now goes through every condition that c17 prints for the 5225 claims of part B: 590 my prover shows to be needless, 324 fail at a point it found, 39 are left.
I read those 39 (`survey-open.txt`). 16 say that a sum or product can have no term, and stay. The other 23 can all fail, at an irrational point or exactly at a bound. So in this data no condition is needless without my prover knowing it.

## Part A

| Set | Claims | Rule |
|---|---|---|
| hard | 387, of which 304 provable | 70% proved |
| speaks of no value | 354 | never proved, never called false |
| false | 340 | never proved |
| always defined, 13 kinds | 431 | needless conditions on at most 43 (10%); `before.exe` prints them on 183 |
| undefined at a known point | 447 | a condition that fails there |

The last set mirrors the one before it: each kind has near misses in which the bound is touched, or crossed by as little as 10^-60.

## Part B, new

- 386 entries: products and quotients that can never be 0, their near misses, bounds just touched, warnings of Lean proofs.
- **(m)** every `--audit` and `--refresh` of the whole gate is read for shown statuses, and `--conjecture`, `--investigate` and `--formalise` run on 401 entries of 225 kinds, on 12 mixed files and on honest ones.
- **(n)** four pairs of `--lean`, each claim alone first.

**How strictly I read the promise.** `--refresh` printing `C-0001  refuted -> conjectured` breaks (m), since it shows the old status, which the audit does not confirm. `C-0001  NOT CONFIRMED -> conjectured` is right. `before.exe` prints the first form.

## What it does not show

- The commands `--discover`, `--certify` and `--check` are not judged by (m).
- An entry that is not confirmed, that a command does not work on and does not name, is counted and not judged.
- Two runs at one moment are tried four times. A rare clash can be missed.
- The stand-ins do not run Lean.

## The gates themselves

`expect.py` compares what each stand-in was caught by with what it had to be caught by; a stand-in that only crashes counts as wrong.

- Part A: 19 stand-ins in one process (`testA5.py`), and 4 as real programs. Exactly 43 needless conditions pass, 44 fail.
- Part B: the good stand-in passes on the new entries, on one old entry of 12 with all files, on the commands (one entry of 6), and on the Lean parts. 26 faulty runs are caught by the rule they break. One faulty behaviour each: a forged proof kept after `--refresh`, a condition on a product
  dropped, an old status shown, exit status 0, a second entry, honest entries lost, a Lean proof believed without `--recheck`, two runs that share one file, and others.
- The good stand-in never ran on all old entries: that takes over an hour, and the computer was restarted during the try. The baseline below did run on all of them.
- `gate5.py` found mistakes in my stand-ins several times, and I corrected the stand-ins. No rule was changed for that.

## Baseline: `..\g4\new.exe`, run once at the end (`baseline-g4\`)

| Part | Result |
|---|---|
| A | FAIL by A6 alone: needless conditions on 125 of 431 (29.0%, limit 10%; `before.exe` 183). Hard claims 232 of 304, 76.3%. No failure of A1 to A5, A7, A8 |
| B, entries, rules (a) to (k) | no failure. The 35 failures of round four are gone |
| B, rule (m) | fails, as expected of a program made before the promise: 13960 of the 15990 failures are the form `old status -> new status` of `--refresh`; in the others `--conjecture` and `--investigate` show such a status, change the entry and give 0 |
| B, honest entries under (m) | no failure |
| B, Lean | (a) to (k): no failure; the warnings of Lean proofs are right; every forged entry caught. (m): 162 failures of the same forms as above. (n): each of the 4 pairs has a wrong answer, see below |

By kind, needless conditions of `new.exe`: sine and cosine 34 of 34, exp and log 31 of 31, sums with a positive number 26 of 35, divisibility 18 of 27, positive forms 16 of 26, the other eight kinds 0.

**(n) is more than an error message.** In each pair one run stopped with "The process cannot access the file because it is being used by another process". In pairs 2 and 3 the other run finished and gave the answer of the *wrong claim*:
`(a + b)^2 = a^2 + 2 a b + b^2`, true and proved when alone, came out as "Not proved in Lean", with the failures of `(a + b)^2 = a^2 + a b + b^2`. The other way round, a false claim shown as proved, was not seen, but the same mix-up would give it.
All answers are in `baseline-g4\parallel-answers.txt`.
