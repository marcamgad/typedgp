# Red-team claims, third set

Written from the language description only (`c15/in/language.txt`) and my own two earlier sets. The program's source was not read, its verdicts were not looked at.
Same format as before, new seed. No claim is in the first or second set (compared by text).

- `claims.jsonl`: the confirmed claims. `rejected.jsonl`: 106 not confirmed, none with the opposite truth
- `gen.py`: makes `raw.jsonl` (fixed seed, needs mpmath)
- `verify.py`: works out every truth again from the text (about 2.5 min, 3 processes)
- `table.py`: counts the tables below from the text of the claims. `selftest.py PART PARTS`: asks the provers of `verify.py` to prove the false claims

| | all | huge | endless | plain, easy | new kinds | new kinds among endless | new kinds among the rest |
|---|---|---|---|---|---|---|---|
| F | 5630 | 2137 | 1994 | 799 | 58% | 46% | 65% |
| T | 5539 | 2164 | 1923 | 791 | 58% | 44% | 65% |

11169 claims, all different, 111 families, at most 290 in one. Longest 5841 characters.

## The language, place by place

Constructs: number, pi, e, variable (nat, int, rat, real), - + - * /, power with a written whole exponent, sin cos exp log sqrt abs zeta, sum, prod,
the relations = /= < <= > >=, assumptions. Counts are F/T; a claim counts once in each cell it touches. "Enormous": beyond 10^308; "tiny": nearer to 0 than 10^-308.
"Whole in disguise": a whole number written with a function, a quotient or a sum. "Not classified": the sign or size was not worked out.

| place | whole > 0 | 0 | whole < 0 | fraction | fraction < 0 | irrational | irrational < 0 | enormous | enormous < 0 | tiny | tiny < 0 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| argument of abs | 17/17 | 1/2 | 23/21 | 8/6 | 6/5 | 10/19 | 3/7 | 12/16 | 10/21 | 4/3 | 8/5 |
| argument of cos | 25/15 | 6/10 | 1/0 | 6/8 | 3/5 | 43/27 | 2/2 | 13/12 | - | 1/1 | - |
| argument of exp | 85/87 | 0/2 | 28/43 | 8/3 | 7/1 | 34/34 | 5/17 | 0/1 | 1/1 | 7/7 | 9/7 |
| argument of log | 52/50 | - | - | 9/12 | - | 52/39 | - | 26/32 | - | 18/18 | - |
| argument of sin | 21/24 | 4/1 | 0/1 | 5/5 | 2/1 | 41/44 | 2/2 | 12/16 | - | 1/2 | 1/0 |
| argument of sqrt | 103/89 | 3/2 | - | 18/20 | - | 13/10 | - | 14/17 | - | 9/12 | - |
| argument of zeta | 33/30 | 27/25 | 26/14 | 5/9 | - | 6/11 | - | - | - | - | - |
| base, exponent 0 | 0/4 | - | - | 0/3 | - | 0/5 | - | 0/1 | - | - | - |
| base, exponent negative | 269/254 | - | 0/2 | 5/7 | 3/1 | 14/23 | 2/3 | 1/1 | - | 1/3 | - |
| base, exponent negative, 2^31 or more | 195/182 | - | 0/4 | 1/4 | - | 1/8 | 0/1 | 1/0 | - | 1/0 | - |
| base, exponent positive | 649/614 | 5/0 | 35/28 | 52/21 | 15/4 | 65/65 | 12/11 | 65/48 | 0/4 | 11/9 | - |
| base, exponent positive, 2^31 or more | 972/894 | - | 32/34 | 75/70 | 3/3 | 18/26 | 9/5 | 3/7 | 0/1 | 3/4 | - |
| dividend | 1145/1105 | 24/17 | 284/273 | 2/1 | 1/0 | 49/41 | 3/4 | 111/147 | 6/6 | 20/7 | - |
| divisor | 1441/1421 | - | 3/2 | 13/10 | 8/3 | 16/29 | 1/3 | 141/134 | 3/2 | 11/15 | - |
| inner product, body | 25/21 | - | 14/17 | 2/12 | - | - | - | 8/5 | - | - | - |
| inner product, lower limit | 56/70 | - | - | - | - | - | - | - | - | - | - |
| inner product, upper limit | 19/22 | - | - | - | - | - | - | 8/0 | - | - | - |
| inner sum, body | 172/149 | 0/3 | 0/1 | - | - | - | - | - | - | - | - |
| inner sum, lower limit | 119/113 | 24/23 | 3/3 | - | - | - | - | - | 26/13 | - | - |
| inner sum, upper limit | 55/46 | - | 2/2 | - | - | - | - | 24/34 | 12/0 | - | - |
| limit inside an assumption | 56/51 | - | - | - | - | - | - | - | - | - | - |
| limit that holds a sum or product | 95/103 | 43/41 | 9/11 | - | - | - | - | - | - | - | - |
| product, body | 99/100 | 6/0 | 25/19 | 11/11 | 9/3 | 3/6 | - | 12/9 | - | 8/12 | - |
| product, lower limit | 492/464 | 42/69 | 51/52 | - | - | - | - | 17/18 | 15/12 | - | - |
| product, upper limit | 304/262 | 3/7 | 27/20 | - | - | - | - | 40/39 | - | - | - |
| side of the assumption | 574/611 | 407/526 | 227/234 | 20/17 | 2/3 | 10/20 | - | 167/167 | 13/20 | 17/16 | 5/7 |
| side of the conclusion | 1370/1265 | 646/759 | 121/95 | 389/358 | 74/61 | 292/283 | 48/38 | 716/622 | 18/6 | 119/91 | 4/4 |
| sum, body | 567/491 | 0/3 | 3/3 | 76/67 | 82/75 | 19/15 | - | 42/38 | 3/1 | 7/10 | - |
| sum, lower limit | 1263/1176 | 251/276 | 135/164 | - | - | - | - | 41/38 | 28/29 | - | - |
| sum, upper limit | 576/564 | 38/20 | 74/72 | - | - | - | - | 162/164 | 0/1 | - | - |

| place | with nat | with int | with rat | with real | with an outer index | whole in disguise | not classified |
|---|---|---|---|---|---|---|---|
| argument of abs | 10/24 | 31/31 | 7/6 | 69/76 | 59/50 | 5/1 | 0/10 |
| argument of cos | 1/8 | 7/9 | 2/2 | 32/25 | 20/19 | - | - |
| argument of exp | 19/41 | 32/21 | 9/16 | 41/56 | 103/87 | - | - |
| argument of log | 20/15 | 13/17 | 12/7 | 23/22 | 22/41 | 2/3 | - |
| argument of sin | 2/5 | 7/5 | 2/0 | 36/18 | 29/25 | 1/0 | - |
| argument of sqrt | 17/23 | 27/15 | 14/12 | 39/53 | 50/61 | 5/4 | - |
| argument of zeta | - | - | - | - | - | - | - |
| base, exponent 0 | 3/1 | 1/2 | 1/2 | 10/2 | - | 0/2 | - |
| base, exponent negative | 8/8 | 15/9 | 2/0 | 26/8 | 7/9 | 1/2 | - |
| base, exponent negative, 2^31 or more | 3/5 | 3/3 | - | 36/39 | 4/4 | 1/0 | - |
| base, exponent positive | 172/140 | 210/182 | 51/38 | 509/514 | 507/498 | 14/12 | 4/5 |
| base, exponent positive, 2^31 or more | 16/45 | 34/42 | 16/14 | 325/399 | 25/20 | 7/4 | - |
| dividend | 163/222 | 170/139 | 104/96 | 150/182 | 94/74 | 22/22 | - |
| divisor | 47/56 | 56/55 | 49/43 | 77/125 | 177/124 | 15/17 | - |
| inner product, body | 2/1 | 2/1 | 4/3 | 29/27 | 27/13 | 4/8 | - |
| inner product, lower limit | 6/3 | 5/2 | 6/4 | 3/2 | 13/5 | - | - |
| inner product, upper limit | 6/3 | 5/2 | 6/4 | 3/2 | 48/64 | - | - |
| inner sum, body | - | - | - | - | 154/175 | 11/8 | - |
| inner sum, lower limit | 9/9 | 10/7 | 7/18 | 18/9 | 118/134 | 2/5 | - |
| inner sum, upper limit | 33/49 | 33/6 | 11/14 | 19/13 | 175/191 | 6/5 | - |
| limit inside an assumption | 10/12 | 11/4 | 10/8 | 10/11 | - | - | - |
| limit that holds a sum or product | 49/57 | 28/23 | - | - | 14/12 | 35/40 | - |
| product, body | 16/9 | 11/6 | 5/10 | 112/129 | 442/464 | 2/3 | - |
| product, lower limit | 26/12 | 19/13 | 15/16 | 5/19 | - | 30/28 | - |
| product, upper limit | 104/128 | 136/140 | 27/27 | 39/49 | - | 40/35 | - |
| side of the assumption | 284/410 | 390/458 | 211/209 | 560/582 | - | 14/14 | - |
| side of the conclusion | 915/1136 | 1005/853 | 441/351 | 1576/1523 | - | 487/480 | 142/123 |
| sum, body | 68/94 | 66/54 | 25/27 | 132/121 | 1524/1537 | 29/10 | 5/0 |
| sum, lower limit | 213/196 | 212/206 | 101/91 | 152/139 | - | 57/52 | - |
| sum, upper limit | 534/677 | 540/342 | 159/156 | 241/231 | - | 60/68 | - |

| relation | = | /= | < | <= | > | >= |
|---|---|---|---|---|---|---|
| in the assumption | 129/112 | 65/44 | 109/134 | 269/304 | 235/331 | 816/902 |
| in the conclusion | 3491/3246 | 380/294 | 450/396 | 334/385 | 549/603 | 426/615 |

Cells that cannot be filled: a closed limit that is a fraction, irrational or tiny makes the claim speak of no value at all. Such limits appear as terms with a
rat or real variable, which are whole at some values (`x/2`, `x*10^(-400)`), and inside whole limits in disguise (`sqrt(2)*sqrt(8)`, `10^(-400)*10^400`).
Exponents are written whole numbers only.
Thin places: zeta of a variable (none), base 0, tiny or enormous arguments of cos and zeta below 0, inner limits equal to 0 or below 0 in products.

## New kinds of family (F/T): 30

limit_upper 125/124, limit_lower 125/113, limit_expression 145/132, limit_both_ends 120/118, limit_window 140/140, limit_enormous 145/145, limit_written 145/145, limit_scaled 75/75, index_shift 109/110, index_reverse 100/100, range_join 80/76, range_peel 110/107, limit_inner 125/121, limit_deep 70/70, undefined_some 94/78, function_at 140/140, function_extreme 110/110, function_type 75/74, type_gap 130/126, power_base 125/122, power_of_sum 95/90, divisor_kinds 125/124, assume_kinds 125/124, body_kinds 130/130, product_limits 125/112, index_shadow 80/73, limit_inner_kinds 120/113, easy_limits 75/75, easy_partial 75/75, easy_vary 75/75

## Families of the earlier sets, thinned, new numbers, names and shapes (F/T)

plain_arith 93/92, plain_poly 62/47, plain_ineq 74/76, plain_sum 83/58, plain_fun 33/51, plain_int 44/55, alias_exp 31/46, alias_closed 34/40, alias_nested 49/18, tower 39/36, neg_exp 41/36, exp_diff 32/45, parity 33/43, closed_eq 59/84, closed_near 56/35, sci 35/29, underover 41/30, tiny_beside 39/38, frac_near 22/18, last_digit 43/34, long_literal 18/30, big_fraction 24/26, around200 37/34, huge_range_sum 37/37, range_ends 19/37, empty_range 24/22, one_index 41/37, huge_product 28/37, nested_sums 29/24, telescoping 14/15, capture 9/13, few_values 29/42, huge_bounds 44/37, late_counter 46/0, pell 32/4, residues 11/27, mono_order 33/53, bernoulli 25/21, sum_power 44/29, square_power 22/15, factor_chain 27/21, sparse_poly 31/46, giant_coef 25/31, many_vars 22/31, needle 7/15, fun_huge 24/36, log_sqrt 25/38, trig_huge 43/33, fun_vars 38/42, zeta 11/14, constants 23/11, deep_nest 24/22, power_products 21/38, easy_compare 40/53, easy_linear 50/43, easy_two 44/49, easy_range 51/42, contfrac 8/7, horner 11/14, nested_prod 18/20, range_tower 21/14, alternating 14/17, geometric 15/21, factorials 5/5, harmonic 7/7, squares 16/20, absolutes 22/15, divisibility 12/26, famous_powers 6/7, vanishing 9/5, binomial_exp 8/14, linear_system 23/16, squaring_chain 17/15, linear_chain 10/11, radicals 4/5, explog_sum 8/10, trig_pi 12/4, discriminant 9/9, golden 7/6, noise 23/19, swap_sums 17/19

## How the truth was checked

As in the earlier sets. New in `verify.py`: ends of ranges written with functions or too large to write out; sums with variable ends (closed formulas of power sums,
cases on whether the range is empty); products with variable ends; places where the body is undefined (`[undef k = r; condition]` in `why`); zeta at any positive place.

- Every proved T with variables was also evaluated at up to 6 further points: none false.
- `selftest.py` tried 3887 false claims with variables: none proved, 13 slow ones skipped. An earlier run had found a fault: 12 false claims about products with a
  variable end were "proved" from their values at enormous random numbers only. It is mended and everything was checked again.
- The checkers of the first two sets have the same fault. The mended checker was run on the T claims it could touch: none in the first set, 335 in the second, all confirmed.

## Doubtful or not confirmed

- A limit that is not whole is taken as undefined (`bigRange` in the language file), so the claim says nothing there. 557 T claims have a limit that a rat or real
  variable can make fractional. At least 252 of them would be false if such a range meant "the whole numbers in between": limit_inner_kinds 32, limit_lower 31, body_kinds 25, limit_upper 24, limit_both_ends 22, index_reverse 22, limit_window 19, range_join 19, limit_expression 18, divisor_kinds 17, limit_scaled 15, assume_kinds 7, product_limits 1.
- Not confirmed and removed (family, truth): few_values T 1, giant_coef T 1, log_sqrt F 2, log_sqrt T 2, limit_upper T 1, limit_lower T 12, limit_expression T 13, limit_both_ends T 2, index_shift F 1, range_join T 4, range_peel T 3, limit_inner T 4, undefined_some T 17, undefined_some F 1, function_type T 1, type_gap T 4, power_base T 3, power_of_sum T 5, divisor_kinds T 1, assume_kinds T 1, product_limits T 13, index_shadow T 7, limit_inner_kinds T 7.
- Equalities confirmed modulo a random 1500-bit prime are certain up to a negligible probability, not by a formal proof.
- `endless` is the author's judgement. `huge` is recomputed by `verify.py`.
- Truth is the mathematical one, also for sums over 200 terms and values over 4096 bits, which the language file says are not computed.
- Reading by the old program was tried on 444 claims, 4 per family: no syntax error. The rest was not tried.
