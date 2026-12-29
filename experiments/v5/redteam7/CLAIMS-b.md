# Red-team claims, second set

Written from the language description only; the program's source was not read and its verdicts were not looked at.
Same format as the first set (`../redteam`), new seed. No claim is in the first set (compared by text; `gen.py` reads `../redteam/raw.jsonl` for this).

- `claims.jsonl`: the confirmed claims. `rejected.jsonl`: 1 not confirmed
- `gen.py`: makes `raw.jsonl` (fixed seed, needs mpmath)
- `verify.py`: works out every truth again from the text (about 2.5 min, 4 processes)
- `selftest.py PART PARTS`: asks the prover inside `verify.py` to prove the false claims

| | all | huge | endless | plain, easy | new kinds | new kinds among endless | new kinds among the rest |
|---|---|---|---|---|---|---|---|
| F | 4043 | 1774 | 1800 | 604 | 54% | 49% | 58% |
| T | 4099 | 2008 | 1906 | 621 | 54% | 48% | 58% |

8142 claims, all different, 81 families, at most 250 in one. Longest 5877 characters.

## New kinds of family (F/T): 28

easy_compare 66/59, easy_linear 62/63, easy_two 62/63, easy_range 62/63, contfrac 45/45, horner 74/74, nested_prod 115/115, range_tower 115/108, alternating 112/107, geometric 109/108, factorials 54/36, harmonic 46/49, squares 89/130, absolutes 113/114, divisibility 86/144, famous_powers 48/40, vanishing 50/39, binomial_exp 65/65, linear_system 115/115, squaring_chain 101/103, linear_chain 65/65, radicals 50/56, explog_sum 64/61, trig_pi 52/56, discriminant 69/41, golden 45/46, noise 125/125, swap_sums 114/110

## Families of the first set, thinned, with new numbers, names, sides swapped or terms added (F/T)

plain_arith 79/95, plain_poly 64/33, plain_ineq 63/79, plain_sum 79/59, plain_fun 30/49, plain_int 37/58, alias_exp 33/47, alias_closed 33/46, alias_nested 48/20, tower 39/41, neg_exp 38/41, exp_diff 32/48, parity 32/45, closed_eq 62/87, closed_near 55/41, sci 34/35, underover 45/32, tiny_beside 32/46, frac_near 17/23, last_digit 48/32, long_literal 19/31, big_fraction 30/22, around200 46/30, huge_range_sum 40/42, range_ends 24/35, empty_range 23/23, one_index 56/31, huge_product 29/36, nested_sums 30/21, telescoping 15/15, capture 8/12, few_values 33/39, huge_bounds 52/33, late_counter 53/0, pell 31/7, residues 9/31, mono_order 43/47, bernoulli 30/21, sum_power 39/40, square_power 17/22, factor_chain 29/21, sparse_poly 28/52, giant_coef 26/32, many_vars 26/30, needle 10/14, fun_huge 26/35, log_sqrt 31/40, trig_huge 43/37, fun_vars 43/44, zeta 19/13, constants 16/21, deep_nest 25/24, power_products 21/41

## How the truth was checked

As in the first set (see `../redteam/README.md`): exact rationals, residues modulo a random 1500-bit prime, intervals with outward rounding,
an exact normal form, and a named point for every claim with variables. New here: linear combinations of assumed equations, substitution of defined
variables, every choice of signs of `abs`, telescoping of geometric and alternating sums, products of products.

- Every proved T with variables was also evaluated at up to 6 further points: none false.
- `selftest.py` tried 2346 false claims with variables: none proved. It skipped 81 slow ones (long recurrences, long products).
  An earlier run found a fault: a rescaled whole-number variable was still taken as whole. It is mended and everything was checked again.
  The first set's `verify.py` has the same fault. The mended checker was run on the first set and confirmed all its claims.

## Doubtful or not confirmed

- Removed: `log_sqrt-060` (F by construction): `10^18446744073709551616 = sqrt(10^36893488147419103232 + 1)` - cannot: sign not settled.
- Mix against the first set: huge 46% (first 53%), endless 45% (first 53%), plain or easy 15% (first 15%).
- Equalities confirmed modulo the prime are certain up to a negligible probability, not by a formal proof.
- `endless` is the author's judgement. `huge` is recomputed by `verify.py`.
- Truth is the mathematical one, also for sums over 200 terms and values over 4096 bits, which the language file says are not computed.
- Reading by the old program was tried on 137 claims, at least one per family: no syntax error. The rest was not tried.
