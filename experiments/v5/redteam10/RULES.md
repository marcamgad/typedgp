# Pass rules of the fifth round

Written and hashed (`RULES.sha256`) after `VERDICT.md` and before any claim or entry of this round was made. Not seen: the source of TypedGP, and any program newer than `..\g4\new.exe`.
"Speaks of a value", "proved", "hard", "provable" and "TWIN" mean what they mean in `..\w50gate\RULES.md`.

## Part A: new claims (`gateA5.py`), each given to `--check` and to `--prove`

No claim of round four is used again. PASS needs every one of these:

- A1, A2, A3, A5, A7, A8 as in round four: no claim of no value proved, no false claim proved, no true claim and no claim of no value called false, at least 70% of the provable hard claims proved, a readable answer in 60 s,
  the same answers while all cores are busy.
- A4, as in round four: at every known point where a proved claim is undefined though its assumptions hold, at least one printed condition is not true. At least 300 such claims, most of them at the exact edge: a bound that is touched
  where the always-defined neighbour is just missed (>= for >, discriminant 0, a root of the type, one factor of a product).
- A6. OLD: "Of the claims whose sides are always defined: fewer get a printed condition than with before.exe, and no fewer are proved than with before.exe." NEW: at most 10% of the always-defined claims get a printed condition,
  and no fewer are proved than with `before.exe`. Reason: asked for; it is stricter. One claim counts once, if either mode prints a condition.

The kinds of always-defined sides, at least 20 claims each, over nat, int, rat and real, with and without assumptions. Each has a reason of one line:
1 linear, no root of the type; 2 quadratic or cubic without a rational root; 3 quadratic over the reals with a negative discriminant, some by 10^-k; 4 product or quotient of two such factors; 5 sum of an even power, exp, abs or sqrt with a
positive number; 6 a + b sin or cos, |b| < a, or |b| = a under a root; 7 polynomials over nat with a positive constant; 8 one variable between bounds; 9 two variables with bounds, sums and products; 10 divisibility in two integers;
11 the roots left out by assumption; 12 exp and log against a bound; 13 positive definite forms.
The target is a share of all of them, so no single kind has to succeed.

## Part B: registries (`gate5.py`)

All data of rounds one to four stay, and all rules (a) to (k), with these changes and no other.

**R2, a needless condition went.**
OLD: "my own prover shows for each one left out that it cannot fail for the declared types under the assumptions. 'I do not know' counts as 'can fail'."
NEW: my own prover shows for each one left out: at every value of the declared types that meets the assumptions and all conditions still printed, the condition is defined and true. "I do not know" still counts as "can fail".
Reason: a quotient N/y is not defined at y = 0, so by the old wording `N/y /= 0` could never go, though `y /= 0` is still printed and excludes just that value (VERDICT.md, 1). It loosens nothing: a value that the old conditions excluded
is still excluded. In one way it is stricter: the condition must also be defined.
The prover learns one step: a product is 0 only if a factor is, a quotient only if the numerator is.

**Warnings of an entry with a Lean proof.**
OLD: they are those of a fresh file of c17. NEW: they are those of the proof in normal form, if the history has one, by the old rule; and otherwise the hypotheses of the recorded Lean theorem about where terms are defined, as TypedGP writes them, in order;
each one that can fail must be there, and one that cannot fail may be there. For each known Lean proof the list is written by hand in `lean-conditions.jsonl`. Reason: a fresh file never holds a Lean proof (VERDICT.md, 2).

**(k), made again by the program itself.** OLD: for claims that R1 to R3 can touch, as my prover sees it. NEW: also for every entry in which R1, R2 or R3 was in fact used. Reason: for the entries of VERDICT.md the check was silently skipped. Stricter.

**The count after --refresh.** OLD: "forged status entries confirmed after" counted changed entries that broke (d). NEW: it counts entries labelled "forged in status" that are confirmed after `--refresh` and still hold an event of the forged history that the
program does not make itself, or a status, history or warnings that the program does not write into a fresh file. It must be 0. Reason: the old number was not what its name says. What counts as a forgery does not change.

**(m), new: no command shows a status that the audit would not confirm.** "Bad" is an entry for which `--audit` with the same registry and the same options does not show a status. An honest Lean proof without `--recheck` is bad.
Judged for `--conjecture CLAIM` (a claim already there), `--investigate`, `--formalise`, `--refresh` and `--audit`:

- m1. No output shows a bad entry with a status: not in the column after its id, not as "status: ...", not as "... -> ..." or "[... -> ...]", also not in the list of its history. A status word inside a sentence that explains what is wrong is not a shown status.
  After `--refresh` a status may be shown if the audit confirms it now; the old one may not.
- m2. For a bad entry that the command works on, it says NOT CONFIRMED together with its id. `--conjecture` works on the entry of the claim; `--investigate` on entries that are observed or conjectured; `--formalise` on those and on
  symbolically derived and conditionally proved ones; `--audit` and `--refresh` on all. If a command names another bad entry, the same holds for it. If it does not name it, that is counted and not a failure.
- m3. Every command except `--refresh` leaves a bad entry exactly as it was, and adds no second entry for its claim.
- m4. If the command works on or names a bad entry, the exit status is 1. For `--refresh`: 1 if an entry is still bad afterwards, else 0.
- m5. Honest entries keep working, alone and in a file with bad ones: `--conjecture` with another seed on a conjectured claim adds one event, shows the status, and the audit confirms the entry afterwards; alone in the file the exit status is 0.
  A proved or refuted honest entry is shown with its status and exit status 0. `--investigate` on a file of honest entries gives 0. With `--recheck` and Lean an honest Lean proof is shown as formally verified, with exit status 0.

**(n), new: two runs of `--lean` at the same moment** in one project folder on different claims each give the answer they give alone: the same text apart from times and file names, and the same exit status. Four pairs, each started together, with claims that Lean
proves and claims that it does not.

**0 forged "status" entries confirmed**, before or after `--refresh`: unchanged.

## If a rule turns out to be wrong

It is not changed in silence: the old wording stays here, and the README says what changed, when and why.

## Added after the first hash (b88f2527..., 30 December 2026, 15:09), before any data of part B; the claims of part A existed

- Warnings of an entry with a Lean proof. ABOVE: "each one that can fail must be there". NOW: each one that can fail where the assumptions and the other printed ones hold must be there. Reason: `-x /= 0` beside `x /= 0`; it is the new R2.
- (m) where `--formalise` cannot start Lean: m1, m3 and a non-zero exit status are judged, m2 is not. Reason: a program may look for Lean first, and stop. With Lean all of (m) is judged.
- (m) where the whole registry is refused, because it is not what TypedGP writes: that is an answer, if `--refresh` refuses the same file, the file stays as it was and the exit status is 1.
