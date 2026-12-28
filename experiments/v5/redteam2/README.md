# Claims with known truth values

7,477 claims for a hostile test of a claim checker: 4,717 false, 2,760 true.
Written from the language definition only, without knowledge of the checker, and without running it.

| File | |
|---|---|
| `gen.py` | the generator, one fixed seed (20261228); writes `claims.jsonl` in about a minute on 4 processes |
| `claims.jsonl` | `id`, `family`, `huge`, `truth` (`T`/`F`), `claim`, `why` |
| `verify.py` | works out every truth value again from the text; shares no code with `gen.py`; also checks syntax, duplicates and limits (under a minute) |

`huge` means that some value written or met while working out the claim is at least 2^53 or, if not 0,
at most about 2^-53 in size. For a true claim with variables only its constant parts count; for a false one,
its value at the witness counts too.

## Families

| Family | F huge | F other | T huge | T other | Content |
|---|---|---|---|---|---|
| arithmetic | 172 | 88 | 99 | 51 | random exact terms |
| format_limits | 172 | 88 | 99 | 51 | values at the edges of common number formats: 2^53, 2^63, 2^64, 2^128, 2^1024, 2^-1074, 2^16384, 10^308, ... |
| cancellation | 172 | 88 | 99 | 51 | large parts that cancel |
| small_effect | 172 | 88 | 99 | 51 | `exp(t)` against `1 + t`, `log(H + 1)` against `log(H)`, and the like |
| exp_log | 172 | 88 | 99 | 51 | `exp`, `log`, towers, compound interest |
| trigonometric | 172 | 88 | 99 | 51 | `sin`, `cos`, also of extreme arguments |
| roots | 172 | 88 | 99 | 51 | nested roots, differences of roots, denesting |
| pi_and_e | 172 | 88 | 99 | 51 | powers of pi and e, near-integers, series |
| zeta_values | 172 | 87 | 99 | 51 | even, negative and fractional arguments, about -249 to 300 |
| sums_products | 172 | 88 | 99 | 51 | factorials, power sums, nested and empty sums |
| mixed_nested | 172 | 88 | 99 | 51 | random terms with all functions except `zeta` |
| ground_assumptions | 172 | 88 | 99 | 51 | no variables, but assumptions; some true claims have a false assumption |
| v_poly_identity | 100 | 100 | 60 | 60 | expansions and quotients of polynomials |
| v_quadratic | 100 | 100 | 60 | 60 | sums of squares plus a constant; whole numbers between two roots |
| v_extremum | 100 | 100 | 60 | 60 | bounds next to the best constant |
| v_natural_sums | 100 | 100 | 60 | 60 | closed forms of sums and products up to n; bounded partial sums |
| v_growth | 100 | 100 | 60 | 60 | `b^n` against `n^m`, `n!` against `b^n`, from a threshold on |
| v_whole_numbers | 100 | 100 | 60 | 60 | remainders, linear equations, perfect powers, neighbours |
| v_monotone | 100 | 100 | 60 | 60 | `x > A => f(x) > B` with B at or next to f(A) |
| v_functions | 100 | 98 | 60 | 60 | standard identities and inequalities of real functions, and false relatives |
| **all** | **2,864** | **1,853** | **1,668** | **1,092** | |

3,252 of the 4,532 huge claims have no variables.

**Equally hard.** In the families without variables, true and false claims come from the same source: a pair of
sides is made first, and only then a relation that holds or fails. Relative gap between the sides, huge
claims without variables or assumptions:

| Gap | equal | 1 to 10^-2 | 10^-3 to 10^-14 | 10^-15 to 10^-22 | 10^-23 to 10^-80 | smaller |
|---|---|---|---|---|---|---|
| F (1,892) | 552 | 344 | 194 | 220 | 267 | 315 |
| T (1,089) | 320 | 209 | 138 | 104 | 151 | 167 |

## How truth is established

**Without variables.** Exact fractions where the value is rational. Otherwise interval arithmetic
(`mpmath.iv`) at two precisions, up to 8,648 bits, which must both separate the sides; `zeta` comes from
mpmath at two precisions that must agree, widened. Undefined or undecided claims are dropped.
Equal sides that are not rational cannot be shown equal by intervals: there one side is made from the
other by standard identities, and the intervals, narrow, must overlap. `why` says "by construction".

**With variables, false.** An explicit rational witness of the declared type: assumptions hold, both
sides are defined and the conclusion fails, decided as above. In 30 claims the witness is `sqrt(d)`.

**With variables, true.** By construction or a known theorem, named in `why`.

**Second determination** (`verify.py`): own reader, own arithmetic (balls with tracked error, up to 13,500
bits), other formulas for `zeta`. True claims with variables get other arguments: expansion to the zero
polynomial, discriminants and principal minors, exact cases for every n that settle a closed form,
remainders, a numerical search for the extreme value, following f from A to infinity.

Final result: 0 disagreements. Disagreements on the way, and their resolution:

- The first `verify.py` differed on 18 ground claims, for example `1 > (exp(t) - 1)/t` with t = 1001^-308,
  and could not decide 56 true claims with variables. The cause of the wrong ones was `verify.py`: two
  floating-point precisions can agree on the same wrong value. It now tracks error bounds. The 56 were
  gaps in its handling of terms.
- The second differed on or could not decide 12, all from stopping at too low a precision. It now goes on.
- One true claim, `cos(10^3983)` against the same number written differently, was correct, but its
  numerical check was empty. `gen.py` now drops identities whose intervals are not narrow.
- 3 claims equal to others up to spelling are now dropped.

No truth value in `claims.jsonl` turned out wrong.

## Limits of the set

- 1,017 equalities between irrational values, and claims whose assumptions contain such, rest on
  the identities used to build them. The recheck there is numerical agreement, not proof.
- The 120 true claims of `v_functions` rest on textbook theorems; the recheck found no failure at 14 points each.
  The 120 of `v_extremum` rest on a closed form, rechecked by numerical search.
  The 120 of `v_growth` were rechecked case by case up to n = 199 at most; beyond that the argument is the
  growing quotient.
- The proportions are chosen, not natural. A pass here says nothing about kinds of claims not listed.
- 36 true claims in `ground_assumptions` are true only because an assumption is false.
- Within the limits asked for: every claim parses, at most 5,894 characters, exponents at most 4,973,
  values within 10^±5000, at most 200 terms in a sum or product without variables or at a witness.
