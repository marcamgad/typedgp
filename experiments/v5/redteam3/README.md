# Exact rational claims, with points of known status

4,831 claims (3,226 false, 1,605 true) and 19,933 points, for testing whether a claim keeps its meaning
when it is translated into another formal language. Written from the language definition only, without
knowledge of the checker or of any translation. Rational arithmetic, `abs`, `sum` and `prod` only.

| File | |
|---|---|
| `gen.py` | the generator, one fixed seed (14091973), about a minute on 4 processes |
| `claims.jsonl` | `id`, `family`, `truth`, `claim`, `points` (`at`, `status`), `why` |
| `verify.py` | works out every point again from the text of the claim; no code shared with `gen.py` (about 20 seconds) |

## The meaning used

From the header of `Term.hs`, `exactValue` and `bigRange`:

- **excluded:** an assumption is false, or some side (assumptions included) is undefined: division by 0, a
  negative power of 0, or such a term in a sum or product for an index in its range. One undefined
  term makes the whole sum or product undefined, also next to a factor 0. In an empty range the terms do not occur.
- An empty range (`hi < lo`) gives 0 for `sum` and 1 for `prod`.
- `0^0` is 1, as `exactValue` computes it. It occurs at 109 points, in 70 claims.
- Limits are read outside the index's scope: in `sum(k = 1 .. k, k)` the limit is the outer `k`.
- **A limit that is not whole** has no value in `exactValue`. No such point is listed. Where a true claim admits
  one (29 claims with a rational or real variable in a limit), the claim is chosen to hold also if the range is
  read as all whole k with lo <= k <= hi.

## Families

| Family | F | T | holds | fails | excluded | Content |
|---|---|---|---|---|---|---|
| power_sums | 184 | 92 | 629 | 361 | 229 | closed forms, valid from `hi = lo - 1` on |
| telescoping | 184 | 92 | 642 | 334 | 257 | sums and products that collapse to their ends |
| geometric | 184 | 92 | 650 | 342 | 210 | geometric sums, powers written as products |
| split_ranges | 184 | 92 | 637 | 334 | 282 | a range cut in two, or its terms paired |
| reindexed | 184 | 92 | 807 | 353 | 42 | index shifted, negated or reversed |
| end_terms | 184 | 92 | 600 | 346 | 251 | first or last term taken off |
| empty_and_single | 183 | 91 | 639 | 344 | 117 | empty ranges, one or two terms, -n to n |
| nested | 184 | 92 | 746 | 355 | 110 | inner limits that use the outer index, order exchanged |
| range_algebra | 184 | 92 | 763 | 345 | 104 | linearity, number of terms, products of products |
| range_inequalities | 183 | 91 | 656 | 280 | 246 | Cauchy, Bernoulli, `n!` against `2^n`, ... |
| typed_limits | 184 | 91 | 596 | 334 | 292 | rational and real variables in limits |
| same_name | 183 | 90 | 658 | 345 | 137 | an index named like a variable or an outer index |
| ground_ranges | 184 | 92 | 92 | 184 | 0 | no variables; limits written as calculations |
| quotients | 170 | 85 | 589 | 311 | 194 | division |
| whole_powers | 167 | 83 | 560 | 315 | 183 | negative powers and power 0 |
| absolute_values | 170 | 85 | 635 | 286 | 132 | `abs` |
| whole_numbers | 163 | 77 | 616 | 263 | 113 | whole-number variables in real arithmetic |
| assumption_chains | 167 | 84 | 496 | 276 | 315 | several assumptions together |
| **all** | **3,226** | **1,605** | **11,011** | **5,708** | **3,214** | |

3,580 claims (74%) contain `sum` or `prod`; 2,191 have assumptions; 276 have no variables; 2,410 have a point
with a negative value. 1,079 points are excluded because a side is undefined, 2,135 because an assumption is false.
Claims with a listed point that has an empty range 2,759, a range of one term 2,462, `hi = lo - 1` 2,305,
`hi < lo - 1` 1,856, a negative limit 2,186.

**Equally hard.** Outside `ground_ranges`, each false claim is a true claim of the same family with one small change:
a number or power moved by 1, a limit moved by 1, a relation or an assumption made weaker or stricter, an assumption
left out, or a variable given a wider type. `why` names the change. Changes that fail at few points were
preferred. The true claim it came from is usually, not always, in the set too.

## How truth is established

- **False:** the first point is a witness, worked out with exact fractions.
- **True:** the claim is an instance of an identity or inequality, named in `why`. It was tried by `gen.py`
  on up to 180 points, and by `verify.py` on up to 250 others chosen differently, small, large, negative and
  fractional: no failure in 268,262 admissible points.
- **Points:** `verify.py` has its own reader and works with pairs of integers. 0 disagreements at 19,933 points,
  from the first full comparison on.

## Limits of the set

- True claims rest on the named identities plus those trials, not on a formal proof. For 3 true claims `verify.py`'s
  grid found fewer than 5 admissible points; their listed points were all recomputed.
- One author wrote both programs, so a shared misreading of `Term.hs` would not show.
- False claims are near relatives of true ones. Wildly wrong claims are not represented.
- At every listed point: at most 196 terms in one range, 2,485 terms in all, numerators and denominators
  below 10^60. The longest claim has 245 characters. Other points of a claim can exceed these sizes.
- A claim without variables has one point; other true claims have 4 to 8, at least 3 of them "holds".
