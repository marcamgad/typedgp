# Red-team claims: enormous numbers, enormous work

Written from the language description only; the program's source was not read and its verdicts were not looked at.

- `claims.jsonl`: the confirmed claims. Fields: `id, family, huge, endless, truth, claim, why`
- `gen.py`: makes `raw.jsonl` (fixed seed, 2 s, needs mpmath)
- `verify.py`: works out every truth again from the text and writes `claims.jsonl` and `rejected.jsonl` (about 1 min, 4 processes)
- `selftest.py PART PARTS`: asks the prover inside `verify.py` to prove every false claim that has variables

| | all | huge | endless | plain, easy |
|---|---|---|---|---|
| F | 3814 | 1951 | 2038 | 574 |
| T | 3769 | 2100 | 2042 | 587 |

7583 claims, all different, 53 families, at most 300 in one. Longest 5841 characters, median 53.

## Families (F/T)

plain_arith 123/156, plain_poly 98/67, plain_ineq 112/115, plain_sum 125/91, plain_fun 50/76, plain_int 66/82, alias_exp 85/85, alias_closed 85/84, alias_nested 97/49, tower 84/84, neg_exp 83/86, exp_diff 73/96, parity 74/88, closed_eq 127/167, closed_near 117/87, sci 72/73, underover 96/65, tiny_beside 85/82, frac_near 41/45, last_digit 97/73, long_literal 42/62, big_fraction 59/51, around200 89/75, huge_range_sum 86/84, range_ends 55/68, empty_range 49/47, one_index 100/79, huge_product 63/82, nested_sums 60/55, telescoping 26/33, capture 19/26, few_values 75/84, huge_bounds 105/75, late_counter 104/4, pell 68/11, residues 24/60, mono_order 86/104, bernoulli 52/53, sum_power 81/88, square_power 44/39, factor_chain 61/42, sparse_poly 64/106, giant_coef 55/71, many_vars 47/67, needle 25/25, fun_huge 59/82, log_sqrt 66/85, trig_huge 93/74, fun_vars 80/98, zeta 33/31, constants 50/28, deep_nest 52/51, power_products 52/78

## How the truth was checked

`verify.py` shares no code with `gen.py` and does not use the `truth` label while it works. It reads from `why` the point `[at x = ...]`
and, for some T, a hint (`L-R = ...`, a telescoping step, Bernoulli's u and n). Every hint is checked again.

- F with variables: the point has the declared types, satisfies the assumptions, both sides are defined there, and the relation is false there.
- Closed claims: exact rationals; residues modulo a random 1500-bit prime; intervals with outward rounding (up to 2500 bits, unlimited exponents);
  a normal form that cancels giant powers exactly.
- T with variables: rational identities at random points modulo the prime; intervals over the ranges of the variables; normal form after shifting
  or scaling to a bound; ratio of monomials; sums of assumptions; minimum of a quadratic; residues; irrational roots; Bernoulli; every value of a finite range.
- Every T also has a named point at which it speaks and holds.
- Tests of the checker: each proved T with variables was evaluated at up to 6 further points (none false; fewer when few points satisfy the assumptions), and `selftest.py`
  tried 2109 false claims (none proved).

## Doubtful or not confirmed

- One claim was removed, `log_sqrt-141`: `sqrt(3^2000 + 1) = 3^1000` (F by construction; the checker could not settle it). It is in `rejected.jsonl`.
- Equalities confirmed modulo the prime (T) are certain up to a negligible probability, not by a formal proof.
- mpmath's functions are trusted to the precision asked for, with widened ends.
- `huge` is recomputed by `verify.py` from the literals and the values met at the point. `endless` is the author's judgement and is not checked.
- Truth is the mathematical one. Sums over 200 terms and values over 4096 bits have a truth here, although the language file says the
  program does not compute them, so "not decided" is a fair answer there.
- Reading by the old `typedgp.exe` was tried on a sample of 159 claims, at least 2 per family: no syntax error. The rest was not tried.
- Some equalities would be undefined, not false, at a point where 0^0 appears if 0^0 has no value (the language file gives 1). No truth depends on it.
- `late_counter` (104/4) and `pell` (68/11) are mostly F.
