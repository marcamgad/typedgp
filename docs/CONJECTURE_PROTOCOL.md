# Conjecture protocol

<!-- defect-notice -->
> **Defect notice, 28 December 2026.** Version 0.3.0, the only version that checks claims, can call a **false claim proved**:
> 1. **Repaired in the source on 28 December 2026.** `--check` could give a wrong *Proved* or *False* when a number passed about 10³⁰⁸ (`log(1e400) > 1000` was "Proved"). `--conjecture`, `--audit` and the counterexample search use the same code. Every copy up to and including commit `98d93c8` has this defect, and the version number has not changed yet.
> 2. **Repaired in the source on 28 December 2026.** Nested powers whose exponent reached 2⁶⁴ wrapped round, so x^(2^66) = x^(2^67), written with nested powers, was "Proved" by `--check` and `--prove`. Every copy up to and including commit `98d93c8` has this defect too.
> 3. **Repaired in the source on 28 December 2026.** `--lean` mistranslated the limits of sums and products, such as `sum(k = 0 .. n - 1, ...)`, so Lean could prove a different statement. Every copy up to and including commit `98d93c8` has this defect too.
> 4. **Repaired in the source on 28 December 2026.** Claims that say nothing, because a sum in them is never defined or their assumptions can never hold, could be "Proved" without a warning. Now they never are, and a proof names the undefined places and empty sums it rests on. Every copy up to and including commit `98d93c8` has this defect too.
> 5. **Repaired in the source on 28 December 2026.** `--audit` accepted a forged Lean proof, invented searches and other text it had not checked. It now makes every check again, and a Lean proof counts only with `--audit --recheck`. Every copy up to and including commit `98d93c8` has this defect too.
> 6. **Repaired in the source on 28 December 2026.** Not a wrong proof, but lost work: a registry file that was damaged, or being written when the program was stopped, or written by two programs at once, could lose its entries. Every copy up to and including commit `98d93c8` has this defect too.
>
> "No false claim was proved" is true only of the test sets it is said about. [Details](V5_AUDIT.md).
<!-- /defect-notice -->

Version 4, phase 2. How a claim is recorded, what is done to it, and what its status may
say. The claim language is in [MATHEMATICAL_FOUNDATIONS.md](MATHEMATICAL_FOUNDATIONS.md).

## 1. The rule

**A status is never written; it is earned.** Every entry starts as *observed*. Its status
changes only when TypedGP runs a check, and the check's evidence is stored next to the
change it caused. `typedgp --audit` makes every search, counterexample and proof again from
its recorded budget and seed, and fails unless each comes out the same to the letter and every
status follows. A Lean proof can be made again only by Lean: without `--recheck` an entry with
one is listed as *not confirmed*, and the audit fails.

**What an audit cannot see:** entries or checks that were left out; the origin, related results
and version names; and when Lean was really tried on an entry marked "tried in Lean, not
proved". No status rests on any of these.

**Notes that Lean failed** ("Lean: none of the 8 tactics proved it") are checked only with `--recheck`. Lean then
tries the same tactics again, and the entry is not confirmed if one of them proves the claim. Without `--recheck` the
audit says how many such notes it did not check, and does not refuse the entry for them, since a note gives no
status. In both cases a note must have a form TypedGP writes. What it says of versions and of Lean's last error
is not checked (weakness W56).

An experimentally supported claim is called *conjectured*, never proved.

## 2. Using it

```bash
typedgp --conjecture "forall x y : real. x >= 0, y >= 0 => (x + y)/2 >= sqrt(x y)" \
        --origin "classical" --related "inequality of arithmetic and geometric means"
```

```
C-0001  forall x y : real. x >= 0, y >= 0 => (x + y) / 2 >= sqrt(x * y)
  status: conjectured; not formalised
  origin: classical
  related: inequality of arithmetic and geometric means
  1. searched 3000 values (budget 3000, seed 1): held at 3000 of 3000 admissible  [observed -> conjectured]
```

| Option | Does |
|---|---|
| `--conjecture CLAIM` | records the claim, or finds it if it is already there, and investigates it. An entry that the audit would not confirm is left as it is and shown as NOT CONFIRMED, exit status 1 |
| `--registry FILE` | which file; default `conjectures.json` |
| `--origin TEXT`, `--related TEXT` | where the claim came from; known results it relates to (repeatable) |
| `--budget N`, `--seed S` | how many values the search tries, and which |
| `--investigate` | investigates again every entry that is not proved or refuted; says NOT CONFIRMED as above. Entries with a Lean proof need `--recheck` for that |
| `--audit` | makes every check again; exit status 1 on any problem, on a missing file, and if there are Lean proofs; a registry without entries has nothing to check and passes |
| `--audit --recheck` | the same, and runs Lean again on every recorded Lean proof and every note that Lean failed |
| `--refresh` | for every entry the audit does not confirm, makes the checks again; the status follows from the new ones alone; exit status 1 if any entry is still not confirmed |
| `--refresh --recheck` | the same, also for entries with a Lean proof, which are otherwise left as they are |

Investigating the same claim again with another seed or a larger budget adds to its history.
The repository's own registry is [experiments/conjectures.json](../experiments/conjectures.json).

### Registries made by an older version

When the rules of the exact layer change, the same check can give other evidence, and an honest old entry no longer agrees. The audit has a word for that:

| The audit says | Meaning | Exit status |
|---|---|---|
| a status | every check was made again, with the same result | 0 if all entries have one |
| `NOT CONFIRMED (out of date)` | **not confirmed.** The evidence differs from today's only in ways the rules have changed, and today's gives at least the same status. The entry may be old, or altered | 1 |
| `NOT CONFIRMED` | anything else | 1 |

The audit changes nothing. `--refresh` does: it makes the checks again, with their budgets and seeds, and the status rests on the new ones alone. It can fall. The old history
moves into the field `earlier_not_confirmed`. It is there to be read, is never checked, and gives no status. An entry whose claim is not written in standard form, or that would not be confirmed after that either, is left as it was, and the reason is printed.

New evidence names the number of the rules it was made by, at the end of `tool`. The number explains a difference and never excuses one: anyone can write it.

**The file is never written over in place.** The new version is written beside it and then takes its name, so a program
stopped at any moment leaves the old file or the new one, sometimes with a leftover file ending in `.new` or `.lock`, which can be deleted.
TypedGP refuses to update a file, and leaves it as it is, if

- it cannot be read, or is not a registry (a missing file is a new registry for `--conjecture` and `--discover`, and an error for the other commands);
- it holds anything TypedGP would not write back, such as a note added by hand, a field given twice, or two entries with one identifier;
- another program changed it in the meantime. The result is then kept in a new file, named in the message.

Checkpoints and the reports of `--study` are replaced in the same way. Not covered: a power cut. Tried on Windows only.

## 3. An entry

| Field | Content |
|---|---|
| `id` | `C-0001`, `C-0002`, … |
| `statement` | the claim, in the standard form TypedGP writes it, with every variable's type and every assumption |
| `symbols` | what each variable, constant and function means, filled in automatically |
| `origin` | where the claim came from |
| `related` | known results it relates to |
| `status` | one of the six below |
| `formalisation` | `not formalised`, or the Lean statement and proof |
| `history` | every check: the evidence, the status before and after, and the version of TypedGP |

The history is the counterexample search history and the record of failed attempts.

## 4. Statuses and their evidence

| Status | Needs | Can become |
|---|---|---|
| observed | nothing; or a search where no value satisfied the assumptions | any |
| conjectured | a search with at least one admissible value and no counterexample | conditionally proved, symbolically derived, refuted |
| conditionally proved | a proof valid where listed conditions hold | symbolically derived |
| symbolically derived | a proof with no conditions left over, of a claim that speaks of some value | formally verified |
| formally verified | a Lean proof with standard axioms only ([protocol](FORMAL_VERIFICATION_PROTOCOL.md)) | |
| refuted | a counterexample | nothing |

A counterexample for a proved claim, or a proof for a refuted one, would mean TypedGP is wrong.
It leaves the status alone and is recorded as a contradiction, which the audit reports.

**Warnings.** A proved entry lists what its proof rests on in the field `warnings`: places where a side is not defined, and sums that may have no terms. The field is there only if there is something to
list; the audit compares it with what the statement calls for. `--refresh` adds it to files made before 28 December 2026. A claim for which no value is known that satisfies its assumptions, with both
sides defined, is never recorded as proved, also not when Lean proves its statement.

## 5. The counterexample search

Values come in three stages; each is judged rigorously, and only *admissible* values count:
the assumptions hold and both sides are defined.

1. **Simple:** small integers and fractions, every combination, smallest first.
2. **Boundary:** read off the claim. Each constant with its neighbours (1, 1/2, 10⁻³, 10⁻⁶
   away), midpoints between constants, their ratios (where a factor like `3x - 7` vanishes),
   all variables equal, multiples of π/2 when there are sines or cosines, and 10^±3 … 10^±12.
3. **Random:** integers and fractions of every size from 1 to 10¹², from the seed, moved
   inside any bounds the assumptions state (`x >= 0`, `n > 10`).

Values outside such bounds are skipped without being counted. Values always have the declared
type. A counterexample is then made as simple as possible: smaller numerators and denominators,
one variable at a time, as long as it stays a counterexample.

What it cannot do:
- find a counterexample at an irrational point only, such as a claim about reals that fails only
  at √2;
- find a counterexample in a region narrower than the values it tries;
- decide a value where intervals are too wide, such as `sin` of 10⁶, which then counts as
  admissible but undecided.

## 6. Measured

`typedgp-bench --conjectures`, about 6 seconds, 200 false claims each false at a known point,
200 true ones:

| False claims, family | refuted within 10 | 100 | 1000 | 10,000 values |
|---|---|---|---|---|
| identity with one coefficient off by 10⁻³…10⁻¹² | 40 | 40 | 40 | 40 of 40 |
| `(qx - p)^2 (1 + y^2) >= 10^-k`: a root written nowhere | 0 | 0 | 40 | 40 of 40 |
| `x^2 - (r+s)x + rs >= 0`: negative between roots not written | 9 | 40 | 40 | 40 of 40 |
| `n > L => n^2 < Kn + M` over the naturals, K up to 10¹² | 39 | 40 | 40 | 40 of 40 |
| Taylor bounds just past the truth; random terms with a planted point | 36 | 40 | 40 | 40 of 40 |
| **all** | **124** | **160** | **200** | **200 of 200** |

**True claims refuted: 0 of 200 at every budget.** These were sums of squares, scaled AM-GM,
`exp(t) >= 1 + t`, `|sin t| <= |t|`, `log t <= t - 1`, `cos t >= 1 - t²/2` for random terms t,
squares over the naturals, and claims that hold with equality, such as
`sin(t)^2 + cos(t)^2 <= 1`. The search judged 1,939,520 admissible values for them: 1,736,040
were shown to hold and the other 203,480 could not be decided, almost all of them sines and
cosines of large arguments.

Registry: all 400 entries pass the audit. 1194 forged entries, each with its status changed or
one piece of evidence swapped for evidence it does not have, were all caught. The file is read
back exactly as written.

The false families are of kinds the search was designed for. A false claim of another kind may
need more values, or may not be refuted at all.
