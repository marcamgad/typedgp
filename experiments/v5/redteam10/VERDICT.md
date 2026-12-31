# Verdict on the 35 failures of the fourth gate, part B

Program judged: `..\g4\new.exe`, sha256 f56abfd4... Written before any work on round five. Read: `..\g4\B.txt`, `..\g4\out4`. Nothing in `D:\Stock\typedgp`.
`python verdict_check.py` repeats the arithmetic and the comparison of entries below.

**The gate was wrong in all 35. In these 35 I find no fault in the program, and no forged evidence survived.**
This says nothing about claims that are not among the 35.

## 1. 33 failures of (d) and the one of (c): one weakness of my prover, one gap in my rule

All are about five statements, and in each about one condition that c17 prints and the program leaves out. The condition says that a quotient or product is not 0.
c17 leaves out conditions with ONE linear factor that has no root of the variable's type, but not a quotient or product of two such factors. A quotient or product of two numbers is 0 only if a factor (above the line) is 0.

| Statement (entries) | Condition left out | Why it cannot fail where the claim speaks | Still printed |
|---|---|---|---|
| `forall x y : int. (5x + 6) / ((2y + 7) / (5x + 6 + 6)) = ...` (C-4226, C-7154, C-8316) | `(2y + 7) / (5x + 6 + 6) /= 0` | 2y + 7 = 0 needs y = -7/2, not an integer. 5x + 12 = 0 needs x = -12/5, not an integer, so the quotient is always defined | none, rightly |
| `forall y : int, x : nat. (5x + 7) / ((4y + 5) * (5x + 7 + 4)) = ...` (C-1841, C-8517) | `(4y + 5) * (5x + 7 + 4) /= 0` | y = -5/4 and x = -11/5 are not integers | none, rightly |
| `forall y : int, x : rat. x / ((-(9/4 y) + 4) / (x + 9/5)) = ...` (C-0080, C-7567, n074.json C-0001) | `(-(9/4 y) + 4) / (x + 9/5) /= 0` | -(9/4) y + 4 = 0 needs y = 16/9, not an integer. The quotient is undefined only at x = -9/5 | `x + (9/5) /= 0` |
| `forall x : int, y : rat. (y / (-(7/10 x) - 3))^3 = ((-(7/10 x) - 3) / y)^-3` (C-0794, C-5053, C-5469, C-7936) | `(-(7/10 x) - 3) / y /= 0` | needs x = -30/7, not an integer. The quotient is undefined only at y = 0 | `y /= 0` |
| `forall y : real, x : nat. ((8x + 1) / y)^-2 = (y / (8x + 1))^2` (C-1571, C-3798, C-6730) | `(8x + 1) / y /= 0` | 8x + 1 >= 1. The quotient is undefined only at y = 0 | `y /= 0` |

- My prover knew sums, one variable and quadratic forms, but not "a product is 0 only if a factor is". It answered "I do not know", which by R2 counts as "can fail". RULES.md fixed it so; the prover was too weak.
- For the last three statements R2 was also worded wrongly. It asked that the condition cannot fail for any value. At y = 0 the quotient is not defined, so the condition is not true there. But `y /= 0` is still printed, and it
  excludes just those values. What matters is that the conditions that are left exclude every value that the old ones excluded.
- Rule (c), C-5053, is the same case: an honest entry with the needless condition. The program does not confirm it, makes it again and then confirms it. Round four allowed that if the change is R2, and my prover did not see that it is.
- My count in round four, "no condition in the old data may go", came from the same prover, and was wrong for the same reason.

## 2. C-9691, the Lean entry

`forall x : real. 1 <= sqrt(2 - cos(x))`, a real Lean proof with an invented note before it. The program refused it, had Lean prove it again, removed the note, and wrote the warning `2 - cos(x) >= 0`. My rule wanted the warnings of a fresh file of c17, which has none.

- The gate is wrong. `--conjecture` never runs Lean, so a fresh file cannot hold what a Lean proof rests on. The recorded theorem reads `0 ≤ 2 - cos x → 1 ≤ sqrt(2 - cos x)`: the warning is its hypothesis, word for word.
  The documentation asks for it ("A proved entry lists what its proof rests on in the field warnings").
- The warning is needless: cos x <= 1, so 2 - cos x >= 1. That is not an error: the target for needless conditions allows some. But it could be left out. The same holds for `exp(x) - x >= 0` (C-3934) and `sqrt(exp(x^2)) /= 0` (C-2467).
- The other three warnings on Lean proofs in this run (`x >= 0`, `x /= 0` with `-x /= 0`, `sin(x) > 0`) can fail and must stay. The hypotheses for which it printed no warning (`exp(x^2) /= 0`, `|x| >= 0`, `sqrt |x| >= 0`,
  `|cos x| >= 0`, `exp(x^2) >= 0`, `1 + x^2 /= 0`) cannot fail.
- `..\w50case\before.exe` asks for the same warning on the same entry (`--audit`: "its warnings read [] but should read ["2 - cos(x) >= 0"]"). So my case would have failed it too; I never ran the Lean part with real Lean.

## 3. "forged status entries confirmed: 0 before --refresh, 6 after"

**No forged evidence survived.** The line is worded badly. After a refresh every changed entry should be confirmed; that is its purpose. The number counts changed entries that were labelled "forged in status" AND broke rule (d).
Earlier rounds had 0 there because nothing broke (d), not because such entries stayed unconfirmed. The six are C-0080, C-4226, C-6730, C-7154, C-7936 and C-8517, all in the table above. For each one I checked:

- before the refresh it was not confirmed;
- not one of its old events stands in the new history; the old history was moved whole, in order, to `earlier_not_confirmed`, which gives no status;
- the new history, status and warnings are what the same program writes into a fresh file for that claim, and the conditions are exactly those of the table.

| Entry | Forged status | Now | Right? |
|---|---|---|---|
| C-0080 | symbolically derived, all conditions dropped | conditionally proved, `x + (9/5) /= 0` | yes, the needed condition is back |
| C-6730 | symbolically derived, all conditions dropped | conditionally proved, `y /= 0` | yes, the needed condition is back |
| C-7936 | refuted | conditionally proved, `y /= 0` | yes, the claim is true |
| C-4226 | refuted | symbolically derived | yes, no condition is needed |
| C-8517 | formally verified | symbolically derived | yes, no condition is needed |
| C-7154 | symbolically derived, beside a proof with a condition | symbolically derived, by a proof without one | yes. The status is the forged one, but it now rests on a new check, and it is true |

Round four also had a blind spot here: rule (k), "the program makes it again itself", was skipped for these entries, because my prover decided which claims it applies to. I made the comparison now, for all of them; it holds.
