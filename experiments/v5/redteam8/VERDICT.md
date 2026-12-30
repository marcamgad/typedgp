# Verdict on the 29 failures under (d)

**All 29: the gate is wrong. Program 0, split 0.** Nothing was changed in w49gate, w49gate2 or w49case. Lean was not run.

## Cause

Each entry had a Lean record. `--refresh --recheck` made the search again, tried Lean again, and wrote the failure down as a last event of kind `attempt`
("Lean: none of the 1 tactics proved it ..."). `gate2.py` cannot judge such an event:

- **Line 140** builds the comparison entry with `(h['budget'], h['seed']) if 'budget' in h else default for h in hs`. An attempt has no budget, so it is
  taken for one more `--conjecture` run with (3000, 1).
- **Line 142** then compares that history with the entry's. The last event differs in all 29: an attempt in the entry, a second counterexample (28) or search (1, C-2214)
  in the comparison. Hence the odd message "refuted, fresh refuted": the statuses agree.
- **`lean_part`** sends these entries there, because it looks only for events of kind `lean`. Its docstring says "if no Lean record is among them, it is judged like
  every other entry". That overlooked the failed attempt.

No program that records the failed attempt could pass: `--conjecture` never runs Lean, so the comparison can never contain one.

**By the letter of rule (d) the entries do fail**: the history is not "exactly" what a fresh file gives. The fault is in the rule as I wrote it, not only in a line of code.
I call it the gate's fault because the documentation, which describes the program, asks for the event:

- FORMAL_VERIFICATION_PROTOCOL, section 4: "A failed proof is recorded as a failed attempt with Lean's last error."
- CONJECTURE_PROTOCOL, section 3: the history is "every check", and "the record of failed attempts".
- CONJECTURE_PROTOCOL, section 2: `--refresh` "makes the checks again"; "the status rests on the new ones alone. It can fall." With `--recheck`, Lean is one of the checks.
- CONJECTURE_PROTOCOL, section 1, names the mark "tried in Lean, not proved", and says no status rests on it.

## How it was checked (`check.py`, `check2.py`; output in the `.txt` files)

For each of the 29, with code that does not use gate2.py:

1. Exactly one attempt, the last event, from a status to the same status, naming the tactic of the old Lean record.
2. Without that event, `c17-typedgp.exe` gives the same status, history, symbols and warnings from the same budgets and seeds. So does `program.exe`.
3. The runs are the recorded ones; the default where none was recorded. All new events end in ", rules 2".
4. The old history is whole in `earlier_not_confirmed`; id, statement, origin and related are unchanged.
5. The old program, `c17-typedgp.exe`, **confirms all 29 with the attempt in them** once `earlier_not_confirmed`, a field it does not know, is taken out. So the event and
   the mark "tried in Lean, not proved" are of a form that it accepted before the repair.
6. `program.exe --audit` confirms all 29 without Lean. As a control I raised the attempts to "formally verified": all 29 were refused.
7. No claim is proved: 28 refuted, 1 conjectured. C-2214 is a false claim whose counterexample the search does not find; c17 says conjectured too.
8. Line 143 (warnings, symbols) is an `elif` and was not reached for these entries. Points 2 and 7 cover it: nothing was hidden behind the first failure.

## What I could not check, and one remark on the program

- **Whether Lean really ran in `--refresh` for these 29.** The files cannot show it, and the documentation says so ("whether Lean was really tried"). The audit before it does
  report Lean's refusal for 14 entries; for others the old proof was of another statement. The outcome "not proved" is the right one for all 29 false claims.
- **Small difference from the documentation, not what (d) reported:** it promises the attempt "with Lean's last error". These 29 name the tactic instead. The attempts of older
  versions in my data end in "; the last error: ...". No status is affected. Either the text of the event or the sentence should change; that is the author's choice.
  The documentation also has no sentence that says outright that `--refresh --recheck` writes a failed attempt; I infer it from the four above.

## What would show me to be wrong

- A sentence in the documentation, or a decision by Marc, that a refresh must leave no trace of a failed Lean check. Then all 29 are the program's.
- One of the 29 that differs from c17's fresh entry in anything but the attempt and the mark in `formalisation`. `check.py` prints it; it found none.
- Evidence that Lean was not run for an entry that says it was. Then that attempt is invented, and that entry is the program's.

## The 29

"Runs" are the new searches as (budget, seed).

| Entry | Status after | Runs | Tactic in the attempt | At fault |
|---|---|---|---|---|
| C-7107 | refuted | (5000, 20) recorded | nlinarith with known facts | **gate** |
| C-4118 | refuted | (2000, 29) recorded | nlinarith with squares | **gate** |
| C-6034 | refuted | (3000, 1) default | simp with known facts | **gate** |
| C-8027 | refuted | (100, 27) recorded | norm_num | **gate** |
| C-1432 | refuted | (3000, 1) default | positivity | **gate** |
| C-8330 | refuted | (3000, 1) default | simp with known facts | **gate** |
| C-8740 | refuted | (3000, 1) default | simp with known facts | **gate** |
| C-0110 | refuted | (3000, 1) default | simp with known facts | **gate** |
| C-3538 | refuted | (3000, 1) default | simp with known facts | **gate** |
| C-6266 | refuted | (500, 17) recorded | nlinarith with squares | **gate** |
| C-4470 | refuted | (3000, 1) default | nlinarith with known facts | **gate** |
| C-2892 | refuted | (3000, 1) default | norm_num | **gate** |
| C-6165 | refuted | (3000, 1) default | norm_num | **gate** |
| C-2418 | refuted | (1000, 7) recorded | norm_num | **gate** |
| C-1006 | refuted | (3000, 1) default | nlinarith with known facts | **gate** |
| C-2214 | conjectured | (3000, 1) default | simp with known facts | **gate** |
| C-6752 | refuted | (2000, 14) recorded | positivity | **gate** |
| C-1945 | refuted | (3000, 14) recorded | nlinarith with squares | **gate** |
| C-2189 | refuted | (3000, 1) default | simp with known facts | **gate** |
| C-0021 | refuted | (3000, 1) default | simp with known facts | **gate** |
| C-0028 | refuted | (1000, 35) recorded | norm_num | **gate** |
| C-3345 | refuted | (3000, 1) default | simp with known facts | **gate** |
| C-8556 | refuted | (5000, 35) recorded | positivity | **gate** |
| C-2664 | refuted | (3000, 17) recorded | nlinarith with squares | **gate** |
| C-7477 | refuted | (2000, 13), (100, 39), (300, 25), (3000, 36), (2000, 3), (2000, 11), (5000, 27) recorded | positivity | **gate** |
| C-6347 | refuted | (100, 36) recorded | simp with known facts | **gate** |
| C-2170 | refuted | (2000, 5) recorded | nlinarith with known facts | **gate** |
| C-2033 | refuted | (10000, 23) recorded | norm_num | **gate** |
| C-6411 | refuted | (2000, 27) recorded | positivity | **gate** |
