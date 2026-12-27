# Mathematical correctness

What the program's algebra guarantees, what is only checked numerically, and
what is known to be wrong. Measured on 2026-12-25, GHC 9.10.3.

## 1. Two kinds of arithmetic

The search needs a number for every formula on every row. So the operators are
*protected*, and differ from mathematics in a few places:

| Written | Computed | Differs from mathematics when |
|---|---|---|
| `a / b` | 1 if b is (nearly) 0 | b = 0 |
| `log x`, `sqrt x` | of the magnitude of x | x < 0 |
| `x ^ p` | of the magnitude of x | x < 0 |
| everything | limited to ±10¹², never NaN | overflow |

A second evaluator, `evalDomain`, knows where ordinary mathematics has no value.
It is what "undefined on its own data" means in every report. Final formulas are
written with explicit `abs(...)` where the protection was used.

A formula you type in is read with ordinary meaning: `x^3` is `x*x*x` and stays
negative for negative x.

## 2. What was measured

16,435 random formulas in two variables, each at 12 points, 197,220 pairs in all.

| Claim | Holds | Fails |
|---|---:|---:|
| `simplify` never changes a value, not by one bit | 197,220 | 0 |
| Evaluation is always finite | 197,220 | 0 |
| Canonical form agrees to 10⁻⁶ where the formula is defined | 176,012 | 15 |
| Written as a fraction it agrees to 10⁻⁶ (denominator not tiny) | 60,000 | 0 |
| Symbolic derivative agrees with finite differences to 10⁻³ | 70,090 | 0 |
| Printed and read back, it agrees | 9,942 | 58 |

**The 15.** Two are `exp(a + b)` split into `exp(a) exp(b)` where one part runs
into the ±10¹² limit. About three are extremely steep formulas in which a rounding
error in the twelfth digit is visible in the fifth. Nearly all the others
contain `zeta` of a negative number: see section 4. This is why no caller trusts a
canonical form without comparing it with the original on the data.

**The 58.** Formulas are printed with four significant digits. In something like
`cos(abs(a) ^ exp(x))` four digits are not enough. The 22 looked at were all of
this kind. For full precision use the JSON output.

## 3. When are two formulas "the same"?

From the strongest claim to the weakest. The report always says which one.

| Level | Meaning | Proof? |
|---|---|---|
| identical | the same tree | yes |
| same canonical form | equal by rearranging, for real numbers | yes, where both are defined, up to rounding of constants |
| equal as fractions | equal after multiplying out | same |
| equal by trigonometry | sums and multiples of angles, and sin² + cos² = 1 | yes, up to rounding of the constants |
| equal values | agree on hundreds of points inside and outside the data's range | **no, a numerical check** |
| same structure | equal once the constants are refitted | no: it is a claim about the form |
| different | none of these | could be wrong for forms the algebra cannot compare |

"Finds the law" in every table means one of the first four. A close fit never counts.

## 4. Known defects

- **`zeta` between −7 and −4 loses digits.** The series used there cancels. The
  largest relative error found is 10⁻⁶ between −4 and −3, 5·10⁻⁴ between −6 and
  −5, and **0.9% between −7 and −6**. Below −7 another formula takes over and is
  accurate again. The repair is one number in `Eval.hs`: raise
  `zetaContinuationFloor` to −1. It has **not** been made, because it changes the
  engine whose results were measured. No benchmark law uses `zeta`.
- **Constants in a canonical form can overflow the limit**, as described above.
- **No proof of equality for transcendental formulas.** `sin(x)^2 + cos(x)^2` and 1
  are found equal by value only.

## 5. Newer parts

- **Units** use exact fractions, so no unit check depends on rounding.
- **Corners and jumps** need no new operator: `max(a, b) = (a + b + |a − b|) / 2`,
  and a step at c is `(1 + (x − c)/|x − c|) / 2`. A step is undefined at c itself,
  so the threshold is kept away from every row. The data only fix it to within the
  gap between two rows, and the program prints that gap.
- **Conserved quantities** are checked along the data and along simulated paths.
  That is evidence, not a proof.
- **Differential equations** come with standard errors that assume the terms are
  right. Checked on 960 coefficients: the nominal 95% intervals held the true value
  in 83% to 98% of cases, 92% on average. They are somewhat too narrow, and the
  program says so.
- **No constant is rounded without saying so.** Simple values are offered next to
  the fitted ones, with the odds, and never replace them.

The test suite holds 1150 assertions, most of them properties like the ones above.
