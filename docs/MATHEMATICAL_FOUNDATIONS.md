# Mathematical foundations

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

Version 4, phase 1. How TypedGP states a claim, and what it means when it says a claim
is proved, false, or undecided. The plan is in [V4_AUDIT.md](V4_AUDIT.md) and
[V4_ROADMAP.md](V4_ROADMAP.md).

The search for formulas is unchanged: it still works in floating point, and its output
is still identical to the frozen version 3. What is new is a second language beside it,
for **claims**, with exact numbers.

## 1. Writing a claim

```
forall x y : real, n : nat. x > 0, n /= 2 => x^n * y = y x^n
```

- **Types**: `nat` (0, 1, 2, …), `int`, `rat`, `real`. Every variable must be declared.
- **Numbers are exact.** `0.1` is one tenth; `1/3` is one third. `pi` and `e` are symbols.
- **Operations**: `+ - * /`, whole powers `x^3`, `x^-2`, and `sin cos exp log sqrt abs zeta`.
  `zeta(x)` is the Riemann zeta function on the reals, defined for `x ≠ 1` (phase 7,
  [RIEMANN_RESEARCH_PLAN.md](RIEMANN_RESEARCH_PLAN.md)); its exact values at 0 and the negative
  whole numbers, `−B_(n+1)/(n+1)`, are built in, and its other values come from the ball
  arithmetic of [ZETA.md](ZETA.md).
  Other powers are refused; write roots with `sqrt`.
- **Relations**: `= /= < <= > >=`.
- Assumptions come before `=>`, separated by commas. Both parts can be left out.

```bash
cabal run typedgp -- --check "forall x : real. (x^2 - 1)/(x - 1) = x + 1"
```

```
Claim: forall x : real. (x^2 - 1) / (x - 1) = x + 1
Proved (normal form), wherever these hold:
  x - 1 /= 0
```

## 2. What a claim means

For all values of the declared types that satisfy the assumptions, **and at which both
sides are defined in ordinary real arithmetic**, the relation holds.

Definedness is part of the statement, so a proof must say where the sides are defined.
That list is printed, without the conditions that the assumptions already give. Above,
adding the assumption `x /= 1` makes it disappear.

A claim can say nothing: its assumptions can never hold together (`x > 1, x < 0`), or a side is never
defined (`sum(k = 0 .. n, 1/k)`). Such a claim is **not decided**, with that reason. Before anything is
called proved, TypedGP looks for a value the claim speaks of: exactly, for one variable and the four
operations; among 3000 values; and by solving the assumptions backwards, so `exp(x) = 2` gives `log(2)`.
Over the real numbers a root enclosed by a change of sign is enough. If none is found the answer is also
*not decided*, so some true claims stay open (W50 in the [register](WEAKNESS_REGISTER.md)). A sum without terms counts as 0 and a product as 1; a proof that
may rest on this says so.

## 3. The three answers

| Answer | Means | Established by |
|---|---|---|
| **Proved** | true for every allowed value, under the printed conditions, and there is such a value | exact rational arithmetic; the normal form (section 4); for claims without variables, interval arithmetic (section 5) |
| **False** | here are values where the assumptions hold, both sides are defined, and the relation fails | a search of 3000 values (`--budget`), judged in exact arithmetic, or with intervals when π, e or functions are involved; see [CONJECTURE_PROTOCOL.md](CONJECTURE_PROTOCOL.md) |
| **Not decided** | neither, with the reason | |

Two sides that agree to fifteen digits are reported as exactly that, and **not decided**.
`sqrt(8) = 2 sqrt(2)` is true, and the program says it cannot decide it.

These are not formal proofs. Lean checks claims separately:
[FORMAL_VERIFICATION_PROTOCOL.md](FORMAL_VERIFICATION_PROTOCOL.md).

## 4. The normal form

Each side becomes a quotient of two polynomials with rational coefficients. The unknowns
are the variables and one **atom** for each other part: `sin(u)`, `log(u)`, `sqrt(u)`, …,
with `u` itself normalised, and π.

- **Rational functions: decided.** Two quotients `p/q` and `r/s` are equal where defined
  exactly when `p s - r q` is the zero polynomial, and polynomials with sorted terms and
  exact coefficients are equal exactly when they look the same.
- **With atoms: sound, not complete.** Treating each atom as an unknown proves equality for
  every value it could take, so for the real one. A few rules that always hold are applied:
  `sqrt(u)^2 = u` (where defined), `abs(u)^2 = u^2`, `cos(u)^2 = 1 - sin(u)^2`, `sin(-u) =
  -sin(u)`, `cos(-u) = cos(u)`, `abs(-u) = abs(u)`, values at 0, `log(1) = 0`, roots of
  rational squares. Anything else is not known: `log(x y) = log(x) + log(y)` for positive x,
  y is **not decided**, `cos(2x) = 1 - 2 sin(x)^2` neither.
- Polynomials with more than 4000 terms are given up on, not guessed.
- `x^0` is 1 for every x, 0 included, as in most algebra systems; it adds no condition.

## 5. Intervals

An interval is a pair of floating-point numbers that is guaranteed to contain the true
value. Each operation rounds its lower end down and its upper end up.

- **Rigorous** for `+ - * /` and `sqrt`, which IEEE 754 requires to be correctly rounded:
  the result moves one unit in the last place outward.
- **Assumed** for `exp`, `log`, `sin` and `cos`: the result moves four units outward, which is
  enough if the system's mathematical library errs by less than three. Most do, but that is
  not guaranteed by any standard. **Claims decided this way rest on that assumption.**
- A number beyond the largest double (about 1.8 · 10³⁰⁸) becomes the range from that double to infinity. Up to
  28 December 2026 it became "infinity" alone, which let false claims pass ([V5_AUDIT.md](V5_AUDIT.md), F1).
- `sin` and `cos` beyond ±10,000, or over a range of 7 or more, give [-1, 1].
- An interval is computed only where the term is defined everywhere in it: no division by an
  interval containing 0, no root of something that may be negative.

## 6. Measured

`typedgp-bench --exact` runs this in about 3 seconds:

| Test | Result |
|---|---|
| `(a + b)^2 = a^2 + 2ab + b^2` for 9,952 random rational terms a, b | **all proved** |
| the same with `2 + 10^-13` in place of 2 | **none accepted** (except the 239 where `ab` is identically 0, so the claim is true) |
| the same, judged by the floating-point canonical form of version 3 | **9,080 called equal** |
| random rational terms at random rational points: interval contains the exact value | **981,484 of 981,484** |

And in the tests: every one of 2000 random terms is read back exactly as written, every found
formula that claims can express keeps its values exactly, and whatever is proved equal agrees
at every point checked.

## 7. Limits

- Claims are about real numbers. Complex numbers exist only in the ζ module ([ZETA.md](ZETA.md)).
- Sizes and work have limits, all in `src/TypedGP/Exact/Limits.hs`: values up to 32,768 bits are worked out exactly, longer ones only enclosed. Beyond a limit there is no verdict.
- Finite sums and products came in phase 5. There are no limits, integrals or infinite sums.
- `--check` only refutes inequalities with variables, and does not prove them unless the two sides
  differ by a constant. `--prove` does more: [PROOF_SEARCH.md](PROOF_SEARCH.md).
- The counterexample search tries rational values only, so a claim about reals that fails only
  at irrational points is not refuted. See [CONJECTURE_PROTOCOL.md](CONJECTURE_PROTOCOL.md).
- Conditions are discharged only in plain cases: an assumption that states them, also for a
  difference (`x /= 1` gives `x - 1 /= 0`), a bound by a constant, and terms that cannot be
  negative.

## 8. The modules

| Module | Job |
|---|---|
| `Exact.Term` | claims: reading, writing, exact values, conversion to and from the search language |
| `Exact.Poly` | polynomials with rational coefficients |
| `Exact.Normal` | normal forms, atoms, conditions for being defined |
| `Exact.Interval` | intervals with outward rounding |
| `Exact.Decide` | a claim at one point: admissible, holds, fails, or unclear |
| `Exact.Check` | the three answers |
| `Exact.Search`, `Exact.Registry`, `Exact.Json` | phase 2: [CONJECTURE_PROTOCOL.md](CONJECTURE_PROTOCOL.md) |
