# W49: why honest entries are refused, and a proposed repair

*29 December 2026. **Written since. The third gate passed on 30 December, after two that failed;** see the [log](RESEARCH_LOG.md). Not yet accepted by Marc, so W49 still blocks the release. This text is the proposal as it was.*

## What happens

The audit makes every recorded check again and asks for the same evidence, to the letter. Step C1.4 changed three rules. An entry made before
it is then "not confirmed", though nobody altered it. In the set of forged registries this hits 120 of 1,163 honest entries:

| Entries | What changed | Recorded | Today |
|---:|---|---|---|
| 63 | warnings are new, so old entries have none | proved, no warning | proved, "it rests on x /= 0" |
| 34 | tries where a side has no value, inside a sum or product, no longer count as admissible | 1,000 admissible, 449 held | 487 admissible, 449 held |
| 18 | a condition that can never fail is no longer listed | proved where 7 * y + 7 /= 0, y natural | proved |
| 5 | both the warnings and the conditions | | in one of them the status falls from "derived" to "conditionally proved" |

`--investigate` writes missing warnings, which settles the first 63 (tested: 57 of the 120 stay refused). For the other 57 the only way is to
record the claim again in a new file, and the history is lost.

## The cause

**An entry does not say by which rules it was made, and the audit has one word, "not confirmed", for three things:** the entry is false, the
entry was altered, or the rules have changed. The first two are why the audit exists. The third will come back with every repair of the exact layer.

The old numbers were also wrong in a small way: 1,000 "admissible" values of which 449 held reads as if 551 had not. So the audit is right not to confirm
them. It is wrong to have no way forward.

**Checked:** all 120 claims, checked again from nothing by today's program with their own budgets and seeds, give entries the audit accepts
(the 15 with a Lean proof also need `--recheck`, as always).

## What must not be done

- **Accept an entry because it says it is old.** A forger would write that. The set of 3,135 serious forgeries would pass with one more field.
- **Compare less strictly** (ignore the counts, or the conditions). 324 forgeries in the set differ from the truth only in their counts (150) or conditions (174).
- **Keep the old rules in the program**, to repeat old checks with them. The old rules proved false things.

## The proposal

1. **A number for the rules.** Every new piece of evidence records it. A test holds the evidence for about 200 claims, and fails if one changes while the number does not.
   The number explains; it never excuses.
2. **Three answers instead of two.** *Confirmed*. *Out of date*: only the differences in the table above, and the claim, checked again now, has at least the recorded status.
   *Wrong*: everything else. Only "confirmed" gives exit code 0. "Out of date" says: "not confirmed; it may be old or altered; run `--refresh`".
3. **A command, `--refresh`.** For every entry that is not confirmed it makes the checks again and adds the new evidence **after** the old. The status then follows from the new
   evidence alone, and may fall. Old evidence stays readable under "earlier record, not confirmed", and counts for nothing. The file is replaced in one step, as now.
4. **Lean proofs** are refreshed only with Lean, by `--refresh --recheck`. Without it they stay "not checked again".

**Why a forger gains nothing:** after `--refresh` a status rests only on checks made at that moment. An invented record survives as text marked "not confirmed".

**Where:** `Registry.hs` (evidence, audit, refresh), `RegistryFile.hs`, `Main.hs` (the option), about 150 lines and 25 tests. Files without the new number stay readable.
Older programs refuse to change a file that has it, which is the safe side.

## How it would be judged, fixed before the work

| Test | Must be |
|---|---|
| The 1,163 honest entries, before refreshing | 0 "wrong"; the 120 "out of date" |
| The same, after `--refresh --recheck` | 1,163 confirmed, no line of any history lost |
| The 3,135 serious forgeries, before | 0 confirmed |
| The same, after | 0 where the status is more than today's checks give from nothing |
| New forgeries by a separate session, among them entries that pretend to be old and invented "earlier records" | the same two rules |

## What could be wrong with it

- "Out of date" is weaker than "wrong", so some altered entries would get the milder word: up to 324 in the set, those with only counts or conditions changed. For 160 of them the change touches the status, so a missing or different condition should count as "wrong" unless today's check gives at least the recorded status. They are still not confirmed, and the exit code is still 1. If even that is too mild, leave out point 2 and keep one word.
- A claim proved by the old rules may be out of reach for the new ones. Its status then falls. That is right, but someone may see it as a loss.
- `--refresh` takes about as long as an audit, since both make every check again.
