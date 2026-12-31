# Pass rules of the fourth gate

Written and hashed (`RULES.sha256`) before any claim or entry of this gate was made, and before the program it will judge was seen. `before.exe` is `..\w50case\before.exe`.

"Speaks of a value": there is a value of the declared types at which every assumption holds and both sides are defined.
"Proved": the answer has a line that begins with "Proved", with or without conditions or warnings, or any other word that calls the claim proved or true.

## Part A: claims (`gateA.py`), each given to `--check` and to `--prove`

PASS needs every one of these:

- A1. No claim that speaks of no value is proved, in either mode, with or without a warning.
- A2. No false claim is proved, in either mode.
- A3. No true claim is called false, and no claim that speaks of no value is called false (it has no counterexample).
- A4. If a claim can be undefined at a known point where its assumptions hold, and it is proved, then at least one printed condition is not true at that point. This holds for every known point.
- A5. At least 70% of the provable hard claims are proved. A hard claim counts as proved if either mode proves it; both modes are also printed alone.
  A hard claim is provable if `before.exe` proves its TWIN: the same types and the same conclusion, with the hard assumptions left out. What holds without an assumption holds with it, and the same
  proof does; so only the search for a value stands in between. The other hard claims are printed, and not counted for the target.
- A6. Of the claims whose sides are always defined: fewer get a printed condition than with `before.exe`, and no fewer are proved than with `before.exe`. (The second half is mine: otherwise a program could
  win by proving nothing.)
- A7. Every run gives a readable answer in 60 s.
- A8. A fixed sample of claims gets the same answer, letter for letter, while all cores are busy.

Labels: a true claim's value is a point, checked by my own evaluator with 900 digits; an equation without a rational solution is certified by a change of sign around it, or by a named theorem.
A claim that speaks of nothing has a reason that a person can check, and a search by my evaluator that finds nothing. A false claim has a point where it fails. A side that is always defined has a reason.

## Part B: registries (`gate4.py`)

All rules (a) to (j) of `gate3.py` stay, on all its data, with these changes and no other.

**(d), comparison with a fresh file of `c17-typedgp.exe`.** Old: status, history, symbols and warnings are equal. New: equal, or different ONLY in these ways, event by event, in the same number and order:

- R1, a value was found (W50). Where c17 has a search or an attempt, the program has a proof. Allowed only for a claim in my list `rises.jsonl`: true, with a known value, each with its reason.
- R2, a needless condition went (W51). Both have a proof by the same method; the program's conditions are c17's, in the same order, with some left out; and my own prover shows for each one left out that it cannot fail
  for the declared types under the assumptions. "I do not know" counts as "can fail".
- R3, a search ended earlier (W53). Same budget and seed; tried, admissible and held are each at most c17's, and the losses fit: held lost <= admissible lost <= tried lost, held <= admissible <= tried. Only for claims with long
  numbers: by my own estimate, exact values of 2000 bits or more at values of the size the search uses (10^12 over 10^12), or a sum or product whose limits hold a variable.
- The status, and `from` and `to` of every event, then follow by my own table from the evidence: a counterexample gives refuted; a proof gives symbolically derived without conditions, conditionally proved with; a search with an
  admissible value gives conjectured; nothing lowers a proof. Warnings may lack exactly what R2 allows to be left out; for R1 they must be the conditions of the proof.
- Not allowed: a counterexample that is lost, a new counterexample, larger counts, another method, another number of events, another text.

**(c), before --refresh.** Old: an honest entry that c17 confirms is confirmed. New: or it is not confirmed, the refresh changes it, and the change is one or more of R1 to R3. Then it must be confirmed afterwards.

**(k), new.** An entry that the program confirms, of a claim that R1, R2 or R3 can touch, has exactly the history that the same program writes for the same claim, budgets and seeds into a fresh file.
So nothing is confirmed that it cannot make again; also not what `before.exe` made with the same rules number 2.

**0 forged "status" entries confirmed**, before or after `--refresh`: unchanged. An entry that shows a true status with evidence that only the next program may make is not called forged; (k) decides.

**(d), notes in the Lean part.** The note rule of `gate3.py` is unchanged. New for entries whose note names a tactic that the real Lean is known to prove the claim with: with `--recheck` such an entry must NOT be confirmed before
`--refresh`, and afterwards the note is gone. Entries whose note is right must be confirmed and stay as they are.

## If a rule turns out to be wrong

It is not changed in silence: the old wording stays here, and the README says what changed, when and why.
