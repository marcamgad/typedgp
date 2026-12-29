# ζ(s) with proven error bounds, and the first 100 zeros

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

Version 4, phase 6. TypedGP can now evaluate the Riemann zeta function at any complex point and
return a range that is proven to contain the true value. It can also find the zeros of ζ on the
critical line and prove, by counting, that it has found all of them up to a given height. It uses
nothing but whole-number arithmetic from `base`: no floating point, no C library, and no
published table during the search.

```
typedgp --zeta "1/2, 14.134725"
typedgp --zeros 100
typedgp-bench --zeros-check
```

Modules: `TypedGP.Exact.Ball` (real balls), `TypedGP.Exact.Complex` (complex balls),
`TypedGP.Exact.Zeta` (ζ, log Γ, θ, Z, zeros, counting), `TypedGP.Exact.ZetaZeros` (the published
table, used only for comparison).

## 1. Ball arithmetic

A ball is a midpoint and a radius, `m ± r`, scaled by `2^e`, with `m`, `r` and `e` whole numbers.
It stands for the interval `[(m − r)·2^e, (m + r)·2^e]`. Every operation returns a ball that
contains the exact result for every choice of points in its inputs:

- **Rounding.** Midpoints keep at most `p` bits. Rounding to the nearest unit moves the midpoint
  by at most half a unit; the radius is rounded up and one unit is added.
- **Division and square roots** are computed from the two ends of the interval, rounded outward
  with exact integer division and an integer square root.
- **Elementary functions** are summed from their series, and a bound on the omitted tail is
  added to the radius. Each function reduces its argument until every term from the first
  omitted one on is at most half the previous term, so the tail is at most twice the first
  omitted term:

| Function | Reduction | Ratio of terms |
|---|---|---|
| exp | `exp(x) = exp(x/2^s)^(2^s)`, with `|x/2^s| < 1/2` | at most 1/2 |
| log | `x = y·2^j`, `3/4 ≤ y < 3/2`, `log y = 2 atanh((y−1)/(y+1))` | at most 1/25 |
| cos, sin | subtract a whole multiple of 2π, so `|y| < 4`; at least 8 terms | at most 4/9 |
| atan | `atan x = 2 atan(x / (1 + √(1+x²)))` up to four times, so `|x| < 1/4` | at most 1/16 |
| π | `16 atan(1/5) − 4 atan(1/239)` (Machin) | at most 1/25 |
| log 2 | `2 atanh(1/3)` | at most 1/9 |

The older `TypedGP.Exact.Interval` relies on correctly rounded `Double` operations and on the
system's `exp`, `log`, `sin` and `cos` being accurate to three units in the last place. This
module relies on neither.

## 2. ζ(s)

Euler–Maclaurin summation with `N` terms and `M` Bernoulli corrections, valid for `Re s > −2M`:

```
ζ(s) = Σ_{n<N} n^−s + N^(1−s)/(s−1) + N^−s/2
       + Σ_{k=1..M} B_2k/(2k)! · s(s+1)…(s+2k−2) · N^(−s−2k+1) + R
```

**The remainder bound, derived here.** With `f(x) = x^−s` and `p = 2M+1`, the remainder is
`±∫_N^∞ f^(p)(x) B̃_p(x)/p! dx`, where `B̃_p` is the periodic Bernoulli function. Its Fourier
series, `B̃_p(x) = −p!/(2πi)^p Σ_{k≠0} e^(2πikx)/k^p`, gives `|B̃_p(x)| ≤ 2·p!·ζ(p)/(2π)^p`. Since
`f^(p)(x) = −s(s+1)…(s+2M)·x^(−s−2M−1)`, integrating gives

```
|R| ≤ 2 ζ(2M+1)/(2π)^(2M+1) · |s(s+1)…(s+2M)| · N^(−σ−2M)/(σ+2M),   σ = Re s.
```

The code uses `ζ(2M+1) ≤ 1.21` (true for `2M+1 ≥ 3`) and `2π > 6.28`, and adds this bound to the
radius of both the real and the imaginary part. The choice of `N` and `M` only affects how
narrow the result is, never whether it is correct. `s` may itself be a ball; the bound then uses
the smallest `σ` and the largest `|s(s+1)…|` over the ball.

Values, at 96 bits:

| s | Enclosure (midpoint ± radius) | Known value |
|---|---|---|
| 2 | 1.6449340668482264364724152 ± 4e-26 | π²/6 = 1.64493406684822643647241516… |
| 3 | 1.2020569031595942853997382 ± 4e-26 | 1.20205690315959428539973816… |
| 1/2 | −1.4603545088095868128894992 ± 5e-26 | −1.46035450880958681288949915… |
| 0 | −0.5000000000000000000000000 ± 3e-29 | −1/2 |
| −1 | −0.0833333333333333333333333 ± 4e-26 | −1/12 |
| −2 | 0.0000000000000000000000000 ± 2e-29 | 0 |

Each takes well under a second. The tests check further that `ζ(4)` overlaps `π⁴/90`, that
`ζ(s̄)` is the conjugate of `ζ(s)`, and that the functional equation
`ζ(s) = 2^s π^(s−1) sin(πs/2) Γ(1−s) ζ(1−s)` holds at `s = −1/2 + 3i` to within the enclosures.

## 3. log Γ, θ(t) and Z(t)

`log Γ(z)` for `Re z > 0` uses Stirling's series with `K` terms, after shifting `z` to the right
with `log Γ(z) = log Γ(z+m) − Σ_{j<m} log(z+j)`. That identity holds for the principal branches
throughout `Re z > 0`, because both sides are analytic there and agree on the positive reals.
DLMF §5.11(ii) bounds the remainder by `sec^(2n)(½ ph z)` times the first omitted term, where `n`
is that term's index (here `K+1`). For `Re z > 0`, `sec²(½ ph z) ≤ 2`, so the code uses the factor
`2^(K+1)`.

`θ(t) = Im log Γ(1/4 + it/2) − (t/2) log π` and `Z(t) = e^(iθ(t)) ζ(1/2 + it)`. Z is real for
real `t`, so `Z(t)` is the real part of that product. The imaginary part is returned as well,
and the tests check that it contains 0, which catches errors in θ.

## 4. Finding the zeros and proving there are no others

1. **Sign changes.** Z is evaluated on a grid starting at `t = 1`, with spacing a quarter of the
   average gap between zeros near `t`. A grid point is kept only if the enclosure of `Z` there
   excludes 0; if it does not, the point is moved slightly. Each change of sign encloses a zero
   of ζ on the critical line.
2. **Narrowing.** Each bracket is narrowed with the Illinois variant of regula falsi, to a width
   of `2^−40 ≈ 9·10^−13`. The secant only chooses the next point; every sign that is kept is
   proven.
3. **Counting.** For `T` above the k-th sign change, where `Z(T) ≠ 0` is proven,
   `N(T) = θ(T)/π + 1 + Δ/π`. Here `N(T)` is the number of zeros with `0 < Im s < T` anywhere in the
   critical strip, and `Δ` is the change in the argument of ζ along the segments from 2 to
   `2 + iT` and then to `1/2 + iT`.
   - **First segment.** On `Re s = 2`, `|ζ(s) − 1| ≤ ζ(2) − 1 < 1`, so ζ stays in the right
     half-plane and the argument at `2 + iT` is the principal one.
   - **Second segment.** It is covered by pieces. ζ is evaluated on each whole piece, as a
     ball. If the resulting rectangle lies in an open half-plane, the argument changes along
     the piece by exactly the difference of its values at the two ends, on the branch belonging
     to that half-plane. A piece whose rectangle may meet 0 is split, up to 20 times.
   - **The count.** `N(T)` is a whole number, so a ball narrower than 1 determines it.
4. **Conclusion.** If the count equals the number of sign changes below `T`:
   - every zero below `T` is simple and lies on the critical line;
   - every such zero lies in one of the enclosures, and each enclosure holds exactly one.

   If the count is larger, the grid is refined and the search repeated, up to three times.

## 5. Acceptance

From `docs/V4_AUDIT.md`, fixed before this phase: *the first 100 nontrivial zeros enclosed and
matching published values; ζ(2), ζ(4) enclosed around π²/6, π⁴/90; the existing `zeta` replaced
only in the claim layer, not in the frozen search.*

`typedgp-bench --zeros-check`, run once for acceptance:

| Measure | Result |
|---|---|
| Zeros enclosed | 100 of 100 |
| Widest enclosure | 9.0·10⁻¹³ |
| N(T) at T = 236.888671 | [99.999999, 100.000001], so exactly 100 |
| Complete (count equals enclosures) | yes, after the first grid |
| Agreement with A. Odlyzko's table (stated accuracy 3·10⁻⁹) | 100 of 100 |
| Largest distance from a published value to the middle of an enclosure | 5.0·10⁻¹⁰, the table's rounding to 9 decimals |
| ζ evaluations | 1398 |
| Time | 48 s on one core |

Before the bench run, the same search had been run from the command line for 10 zeros and then
for 100. No parameter was changed after either run, and the published values played no part in
the search. The first 10 are also a unit test.

## 6. What this does not do

- **It proves nothing about the Riemann Hypothesis.** It confirms, rigorously, what has been known
  since the 1930s for zeros far higher than these: the first 100 zeros lie on the line. Checking
  more zeros cannot prove RH.
- **The code is not formally verified.** The bounds are proven on paper here, and the arithmetic
  is exact, but a bug in the Haskell would make an enclosure wrong. The safeguards are
  independent checks: published digits of π, e, log 2, ζ(3) and ζ(1/2); identities such as
  `exp(log x) = x`, `cos² + sin² = 1` and the functional equation; the reality of Z; agreement
  between low and high precision; and the published zeros.
- **One cited bound.** The Stirling remainder bound is taken from DLMF §5.11(ii), not derived
  here.
- **It slows down with height.** Euler–Maclaurin needs about `|t|/π` terms. The Riemann–Siegel
  formula needs about `√(t/2π)`, but its rigorous error bounds (Gabcke) are much harder to
  implement correctly. Heights up to a few thousand are practical; Odlyzko's heights are not.
- **It uses neither Turing's method nor Gram points.** Counting by the argument principle is
  simpler to justify and enough at this height.
- **ζ entered the claim language later**, in phase 7, together with the connection to Mathlib's
  `riemannZeta`: see [RIEMANN_RESEARCH_PLAN.md](RIEMANN_RESEARCH_PLAN.md). The search's
  floating-point `zeta`, which is frozen, is unchanged.
- **The directive lists other domains for this phase: algebra, differential equations and
  mathematical physics.** They are not started. The audit gave this phase to the gate for the
  Riemann module, and that is what was done.
