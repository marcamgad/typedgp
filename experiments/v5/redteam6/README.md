# Claims that say nothing, or rest on something

A claim speaks of the values of the declared types that satisfy the assumptions and at which both sides are defined.
`claims.jsonl` has one object a line: `id, family, huge, truth, rests, claim, why`.

| | not huge | huge | all |
|---|---|---|---|
| F, false at a value it speaks of | 2,300 | 1,250 | 3,550 |
| T, rests on nothing | 1,350 | 350 | 1,700 |
| T, rests on `undefined` | 430 | 160 | 590 |
| T, rests on `empty` | 420 | 90 | 510 |
| T, rests on both | 200 | 60 | 260 |
| V, speaks of no value | 950 | 330 | 1,280 |
| all | 5,650 | 2,240 | 7,890 |

`huge` is read off the text: a power with an exponent of 300 or more (such as `10^400`, `2^-1100`), `exp(n)` with n of
710 or more, or a factorial past 170.

## Files

- `gen.py [FILE]`: makes the claims, one fixed seed, about a minute or two.
- `verify.py [FILE]`: works out truth, witness, a value spoken of, and rests again from the text; shares no code with
  `gen.py`, and compares at the end. It writes what it found to `found.jsonl` (a witness for every F, a value for every T).
- `check_reads.py`: asks the old program only whether it reads a claim; its verdicts are not looked at or kept.

## Families

A family name with `, near miss` holds true equations of that family made false by adding a small number.

| family | about |
|---|---|
| quotient, onepoint | a linear term L with a known zero: L / L, 1 / L; assumptions that leave only the zero, or nothing |
| logarithm, root, exponential, trigonometric, zeta_function | where the function is undefined, one value left, none left, false only at an edge |
| irrational | the only bad, or only remaining, values are square roots, which rationals and whole numbers do not have |
| whole_gap, truncation | nothing between neighbouring whole numbers; claims true only if 3 - 5 were 0 or 1/2 were 0 |
| several | two and three variables: circles of inequalities, sums of bounds, one point left |
| near_values, ground_huge | gaps of 10^-600, differences of huge numbers, exp(3000), factorials |
| ground | no variables |
| plain | easy, true and false: identities, monotone functions, squares |
| power_sum, telescope, product, nested, two_limits | closed forms, wrong where the range runs backwards; terms with divisor 0; indices named like variables |
| fraction_limit, real_limit | limits that are whole numbers only sometimes, or never |
| functions_in_sums | logarithms, roots, exp, sine and cosine under a sum or product |

## How truth is established

- **gen.py**: by construction. Most families are built on a term whose zero is known, and the label is an argument
  about that term (given in `why`). Sums over whole numbers telescope by design; their labels are exact evaluation on
  a box of whole numbers (and halves and thirds for real limits) that contains every place where a constant, all of
  them small, can change the behaviour. Then the claim may be scaled, shifted, turned round, or given a variable that
  plays no part; none of this changes truth or rests.
- **verify.py**: by evaluation at values taken from the text: zeros of divisors, arguments, limits and differences
  (irrational ones as terms such as `sqrt(2)`), their neighbours, points between them and standard ones. Exact fractions
  where possible, otherwise intervals of 40 to 5,200 digits.

## Limits

- `verify.py` shows F, "speaks of a value", `undefined` and `empty` by an actual value. That a T never fails, that a V
  speaks of nothing, and that a rest is absent, it only fails to refute; the proof is the construction.
- Where a function occurs, two sides count as equal when they agree to more than 100 digits (1,830 in
  huge claims).
- An assumption that is undefined at a value counts as not satisfied there.
- `empty` is judged at values where both sides are defined; claims where an empty sum occurs only where a side is
  undefined are left out.
- Rationals: that sin and cos of a rational other than 0 are never 0, 1 or -1 is used as known (pi is transcendental).
- Everything comes from templates, so the claims are not 7,890 independent ideas.

## In this repository

The claims are packed: `gunzip -k *.gz`. The pass rule is in [run.py](run.py), written before the claims were seen (SHA-256 88c7f051...) and not changed since. `standing.exe` is [Standing.hs](Standing.hs).

| file | what it is |
|---|---|
| `claims.jsonl.gz` | the first set, seed 150150, SHA-256 0a819e49... |
| `claims-b.jsonl.gz` | a second set from the same `gen.py` with `SEED = 28122026`, SHA-256 238ad96b... |
| `result-old.txt` | the program as it was at commit `98d93c8`, first set; the Lean column supposes that Lean proves every claim |
| `result-first-run.txt` | the repaired program, first set, first run: PASS |
| `result-b.txt` | the final program, second set: PASS |
| `result-new.txt` | the final program, first set again |
| `lean-sample.txt` | what Lean really proves of 180 claims of the first set |

The first run passed, but its results showed one wrong sentence, which the gate does not judge: a true claim was said to speak of no value. The program was corrected after that. So the second set was made
and run once with the final program. `verify.py` disagrees with one label of the second set, claim 3019. The label is right: zeta(0) is -1/2, not 7; the verifier did not try p = 0 with a > 6.
