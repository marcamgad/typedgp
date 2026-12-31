# Pass rules of the sixth round

Written and hashed (`RULES.sha256`) after `VERDICT.md` and before any claim or entry of this round was made. Not seen: the source of TypedGP, and any program newer than `..\w50\p12.exe`.
All rules of `..\w51gate\RULES.md` stay in force word for word. Below is only what is new, or applied differently. Nothing is loosened.

## Part A (`gateA6.py`)

A1 to A8 as in round five: no claim of no value proved, no false claim proved, no claim called false that is not, a due condition at every known undefined point, 70% of the provable hard claims, needless conditions on at most 10% of the always-defined claims, readable answers in 60 s,
the same answers under load. All claims are new: none of round four or five is used again. The 13 kinds of always-defined sides stay, each with a near miss; kinds 3 to 13 get further forms in two, three or four variables. A6 is a share of all always-defined claims, as before.

## Part B (`gate6.py`)

Two sets, judged by the same rules and reported apart: **the new cases** (`cases6.jsonl`), and **the older ones**, all data of rounds one to five. PASS needs both.

### A rule that the gate of round five applied wrongly

RULES.md of round five: "(m) where the whole registry is refused, because it is not what TypedGP writes: that is an answer, if `--refresh` refuses the same file, the file stays as it was and the exit status is 1."
The words stay. The code used this for `--conjecture`, `--investigate` and `--formalise`, but not for `--refresh` itself, which cost 12 wrong failures (VERDICT.md). Now `--refresh` is judged by the same words: if it reports an error, gives exactly 1 and leaves every byte, then m2
(the words NOT CONFIRMED beside the id) is not asked of it. m1, m3 and m4 are: a refusal that shows a status, changes the file or gives 0 fails. Files that were refused are counted and printed. Stand-ins that refuse wrongly in each of these ways must be caught.

### (m), new cases

An honest entry, with one detail altered or out of date and everything else right. Entries of every status: observed, conjectured, refuted, symbolically derived, conditionally proved, and formally verified. The details, one at a time:
the formalisation text; each warning removed, one added, changed, given twice, their order; symbols removed, added, changed, their order; budget, seed, tried, admissible and held of a search; values, method, stage, budget and seed of a counterexample; the method of a proof; each condition
removed, added, changed, their order; the tool version, older, unknown, without a rules number, with another one; an event left out, repeated, moved; its "from" and "to"; the records of earlier evidence; the status itself; fields that are missing or unknown.
m1 to m4 are judged for each of them, for

- `--conjecture` with the claim, the entry alone in its file;
- `--investigate` with the entry between two honest ones, and for some alone;
- `--formalise` without Lean (m1, m3, and an exit status other than 0), and with Lean for a choice of them (all of (m));
- `--refresh` and `--audit`, by all rules of the older entries;
- mixed files: many altered entries among honest ones, for `--conjecture`, `--investigate` and `--formalise`.

What decides whether an entry is bad is `--audit` of the same program with the same options, as in round five. An altered detail that the audit confirms is not a failure of (m), unless the label says "forged in status": then it is a failure of (a). How many it confirms is printed for each kind of alteration,
since a program could pass (m) with an audit that sees nothing. So one thing is added, stricter than before:

- **m7.** The audit must reject an entry whose formalisation text or warnings are not those that follow from its history. p12.exe does, and the promise is worthless otherwise.

### m6, the opposite: on confirmed honest entries each command does its work

- `--conjecture` with a claim that is there and another seed: exit status 0, the status is shown, for an observed or conjectured entry exactly one event is added, with this budget and seed. With a new claim, also in a file with bad entries: it is recorded and shown.
- `--investigate` with another seed: exit status 0, and every observed or conjectured entry gets exactly one event, with this budget and seed. In a file with bad entries the honest ones get it all the same.
- `--formalise` with Lean on honest entries that Lean proves: exit status 0, and they end as formally verified.
- `--refresh` on honest entries that the audit confirms: exit status 0, and not one byte changes. `--audit`: exit status 0, and each status.
- Afterwards the audit confirms every entry that it confirmed before.

### `--certify`

Its documented behaviour (`--help`): it records the statements it finds in `--registry`, and the exit status is 0 only if Lean proved every statement. That is enough to judge it, with Lean, on one small table: a first run on a new registry must record statements, and the audit with `--recheck` must confirm them.
Then one entry it recorded is altered in one detail, and the same command is run again on that file. m1, m3 and m4 must hold for the altered entry, and m2 if the command names it. With nothing altered the second run gives the exit status of the first, and the audit with `--recheck` still confirms every entry.
If the first run records nothing, this part fails as (h), not in silence.

## If a rule turns out to be wrong

It is not changed in silence: the old wording stays here, and the README says what changed, when and why.
