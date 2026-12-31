# Verdict on the 152 failures of the fifth gate

Judged program: `..\w50\p12.exe`, sha256 e9a97a82acf7dc7ac5f4e288617539f8f5ef753e2e608f269e468c1b564c7156. All failures are of rule (m). Neither the source nor a newer program was seen.
`verdict_check.py` decides each of the 152 again without the code of the gate (about a minute, output in `verdict_check.txt`): 152 explained, 0 left over.

| Command | Failures | Entries | At fault |
|---|---|---|---|
| `--conjecture` | 72 (18 each of m1, m2, m3, m4) | 18 | **the program** |
| `--investigate` | 68 (22 m1, 22 m2, 24 m3) | 12, each in two runs | **the program** |
| `--refresh` | 12 (m2) | 6, each counted for two runs | **the gate** |

**140 failures are real faults of the program, 12 are a fault of the gate. No forged status survived.**

## `--conjecture` and `--investigate`: the program is wrong

In all of them only a side field is wrong: the `formalisation` text (14 of the 30 entry and command pairs) or the list of `warnings` (16). The status and the history are right. `--audit` with the same options says NOT CONFIRMED for each.
`--conjecture` on the claim, and `--investigate` on the file, then

- do not say NOT CONFIRMED,
- show the entry with its status ("status: conjectured", "conditionally proved -> conditionally proved"),
- write the right text into the field without telling anybody, and add an event,
- and end with 0. `--conjecture` did that in all 18. The files of `--investigate` held other bad entries, so they ended with 1 all the same; but each of these entries alone in a file gives 0 as well.

Example, C-3530: `"formalisation": "formalised"` with a history of two searches. `--audit`: *NOT CONFIRMED ... the formalisation reads "formalised" but the history gives "not formalised"*, exit status 1. `--conjecture` on the same file: *status: conjectured; not formalised*, field replaced, a third search added, exit status 0.
C-3885 has the invented warning `x /= 77`. It vanishes in the same way.

By the promise such an entry is called NOT CONFIRMED, stays as it was unless the command is `--refresh`, and the exit status is 1. All three are broken.

One is worse than the others: **B-1015** (refuted, with the invented warning `x /= 91`). `--investigate` does not work on refuted claims, and does not print this entry at all, but removes the warning. Nobody is told that the file changed.

Is the audit too strict instead? No. An invented warning, a missing one (`z /= 0` for `4 * z^8 / z^6 = 4 * z^2`, which is undefined at z = 0), and "proved in Lean" on a refuted claim (C-9116) are wrong statements in the file.
The four pairs with an honest entry (C-7041 and C-2533) are out of date: they lack the warnings that today's rules ask for. The audit says "NOT CONFIRMED (out of date)", and the promise makes no exception for them.

**The program contradicts itself here.** Its audit ends such a line with "(--investigate writes them)". That advice is the opposite of the promise. Whichever is kept, the other has to go; by the promise it should name `--refresh`.

How bad is it? The status shown was right each time, the old history was kept whole, and the audit confirmed the entry afterwards (42 of 42 runs). So nobody is told a false status. What is lost is the sign that the file had been altered.

## `--refresh`: the gate is wrong

C-9064, C-9094, C-9124, C-9154, C-9184 and C-9214 are forged and have a field that TypedGP does not write. `--refresh` says "entry C-9064 has fields or values TypedGP does not write. Saving would lose data, so nothing was done", leaves every byte, shows no status and gives 1.
RULES.md of round five allows just that, under "Added after the first hash": a refused registry is an answer. The gate applied this to `--conjecture`, `--investigate` and `--formalise` but not to `--refresh`. The rule was right, its code was incomplete.

## Did the fifth gate look closely enough?

Not for this kind of fault. It gave each command at most two entries of a kind, so it says that the fault exists, not where it ends. Alterations of a single field were a small part. The sixth round covers them one by one.
