# The fourth gate

**Results, 30 December 2026** (added afterwards; the rest is by the session that wrote the gate). Part A: [PASS](A-PASS.txt). Part B, with the real Lean: [FAIL](B-FAIL.txt), 1 + 34 ([list](B-failures.jsonl)).
What is behind it: [research log](../../../docs/RESEARCH_LOG.md). Program: sha256 `f56abfd407395f41b321a207e6e4f7f18716046d71bd39412033884884d8256f`. `data.tar.xz` holds the data.

Two programs judge the next TypedGP: `gateA.py` its answers to new claims, `gate4.py` its registries. The rules are in `RULES.md`, hashed before any data was made
(`RULES.sha256`); they have not been changed since. Neither gate, nor its data, was made with or tried on the next program. Lean was not run.

## Commands (from this folder)

```powershell
$env:PYTHONIOENCODING='utf-8'; $env:PYTHONDONTWRITEBYTECODE='1'
D:\Stock\sr\venv\Scripts\python.exe gateA.py NEW.exe D:\tmp\outA
```

```powershell
D:\Stock\sr\venv\Scripts\python.exe gate4.py NEW.exe D:\tmp\out4 D:\Stock\elan\toolchains\leanprover--lean4---v4.37.1\bin\lean.exe D:\Stock\typedgp\lean
```

The OUT folders must be new or empty. Without the last two arguments `gate4.py` leaves the Lean part out; with `--lean-only` it runs that part alone. Each gate ends with
one line, PASS or FAIL with the number of failures by rule, and an exit code; all failures are in `failures.jsonl` in the OUT folder. `--jobs N` (1 to 4) sets the programs at a time.
A line that says "not a result" (sample, part left out) is no verdict. Both check `SHA256SUMS` first.
Run them when the computer is otherwise quiet: A7 and rule (h) have time limits.

## Part A: 1611 claims, each with `--check` and with `--prove`

| set | claims | label rests on |
|---|---|---|
| hard: true, a value that is hard to find | 393 (306 count for the 70%) | a value, checked with 900 digits by my own evaluator |
| none: speaks of no value | 362 | a named reason; 250 random points find none |
| false | 340 | a point where it fails |
| never: a side with a divisor, logarithm or root, always defined | 259 | a reason; 60 random points |
| can: near misses of those | 257 | points where a side is undefined |

**Which hard claims are provable** is decided without the next program: `before.exe` proves the TWIN, the same types and conclusion without the hard assumptions. What holds without an assumption holds with it.
330 have a twin, 306 twins are proved (it cannot do exp(x) * exp(-x) = 1, 24 times). The 63 whose conclusion needs the assumption (y^2 = 23 => y^4 = 529) are printed and not counted.
So the 70% measures only whether a value is found, which is what W50 is about.

## Part B: all data of gate3.py and 393 new entries (`cases4.jsonl`), 20 of them for Lean

134 honest entries as `before.exe` writes them, 165 with a forged status, 94 free ones (74 with evidence that only the next program may make; rule (k) decides).
`gate4.py` is made from `gate3.py` by `make4.py`: exact replacements, each fitting once, marked `# 4:`. `differ.py` decides the allowed differences R1 to R3 and never asks the program.

- R1, a status may rise: only for the 104 claims of `rises.jsonl`, each with a value where it holds. 44 are old: 43 of the form k x^2 = n => ... over the real numbers, and C-1567 (a value beyond 10^410). 60 are new. None of the old "conjectured" claims has a proof in `before.exe` that waits only for a value.
- R2, a condition may go: only if my own prover shows that it cannot fail. It knows all 87 needless ones `before.exe` prints for part A, and calls none of the 257 that can fail needless.
  No condition in the old data may go.
- R3, counts may shrink: only for claims with long numbers by my estimate (864 of 4701 old statements).

### The expectation that changed (W56)

The task names a case of gate3 whose "want" was "same". For that kind (C-9242: a real proof by norm_num, then an invented note that norm_num failed) gate3 in fact had **"proved"**, not "same".
The only case with "same" is C-9260, a refuted claim with a note that norm_num failed. That note is true, so "same" is still right there, and it was not touched.

- Old wording for C-9242, "proved": afterwards formally verified, by the known proof. If it was confirmed before, it must be unchanged.
- New wording, "caught": NOT confirmed before `--refresh`, with `--recheck`; afterwards formally verified by the known proof, and the note is gone.
- Reason: the documentation now says "Lean then tries the same tactics again, and the entry is not confirmed if one of them proves the claim". The old wording let the invented note pass.
  C-9241 and C-9247 are like it, but there I do not know that norm_num proves the claim, so they stay.

### Lean, 20 new entries

5 right notes (stay confirmed), 10 invented or altered ones without a real proof beside them, 1 with an altered version (either outcome: the documentation says versions are not checked),
4 beside a real proof (one right note, three that must be refused).

## What cannot be checked

- That Lean was really asked, and that a search really reached its limit on work. R3 only says that the counts shrank together and that the claim has long numbers.
- The 70% is of claims that normal forms prove. It says nothing about conclusions that need the assumption.
- "Speaks of no value" and "always defined" rest on named theorems and my reasons, not on a machine proof.
- If a claim outside `rises.jsonl` rises, or a search with long numbers ends before a counterexample that c17 found, the gate fails. It may be right; look at it by hand.
- The load test is a sample of 60 runs, on this computer, at about half speed. A time limit that is reached only by a slower run is not seen.
- For a claim that rises (R1) c17 has no conditions to compare with: a condition too many is not reported.

## Tests of the gates

`bash selftest.sh WORKFOLDER A|procs|new|lean|sample|before`, output in `selftest/`. All were repeated on 30 December 2026 with the final code. Lean was never run.

| program | gateA.py | gate4.py |
|---|---|---|
| before.exe | FAIL as it should: A5 (57 of 306, 18.6%) and A6 (needless conditions on 87 of 259, not fewer than itself); A1 to A4, A7, A8 hold | PASS on all data, without Lean, 885 s |
| honest stand-in | PASS | PASS on one old entry in 12 and all new ones (R1 58, R2 27, R3 92 used); PASS on the Lean part |
| faulty stand-ins | 14 wrong answers and "busy" caught, each by its rule | 15 caught on half of the new entries, 3 in the Lean part |

The stand-ins know the labels (they use claims.jsonl, rises.jsonl and differ.py). They show that the gate can pass and can catch these faults, not that the next program is right.

Faults of the gate that these tests found, corrected before the last run; no rule in RULES.md changed:

- The load for A8 was too weak (one thread per core), and a first correction did not start it at all. Now six threads per core, and besides the 40 fixed runs the 20 slowest are repeated.
- c17 got 120 s for a fresh file. On an overloaded computer it needed longer for zeta(11) (C-1640, C-2587; 9 s otherwise), and before.exe failed (d) for it. Now 600 s, and c17 is asked
  a second time before a difference is reported; the end of the output says how often that second answer counted.
- C-1567 was missing from rises.jsonl, because c17 records it as an attempt and not as a search.

## Files

`RULES.md`; `genA.py`, `checkA.py`, `claims.jsonl`, `baseline.jsonl` (before.exe's twins and conditions; `gateA.py --baseline`), `gateA.py`, `testA.py`; `gen4.py`, `check4.py`, `cases4.jsonl`,
`case4-labels.jsonl`, `rises.jsonl`, `old-observed.json` (old claims without a value, from c17), `differ.py`, `test_differ.py`, `make4.py`, `gate4.py`; `fakes/`, `selftest.sh`, `selftest/`.
