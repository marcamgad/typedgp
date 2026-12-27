# The version 2 engine: mathematics and design

What changed between version 1 and version 2, why, and the reasoning behind
each formula and constant. Results, including the changes that did not work,
are in [v2-results.md](v2-results.md). The state of the code before any of this
is in [v2-audit.md](v2-audit.md).

`--engine classic` turns everything here off and reproduces version 1. That was
checked by comparing output with a binary built before the work began.

## The idea

Version 1 asked evolution to find two things at once: the *shape* of a formula
and the *numbers* in it. Evolution is good at the first and poor at the second.
It fitted most benchmark laws to within 5% and wrote few of them down exactly.

Most numbers in a formula do not need searching for. In

```
a * sin(w*x + p) + b * x^2 + c
```

`a`, `b` and `c` enter linearly, so for squared error their best values have a
closed form. Only `w` and `p` are hard, and for those the gradient is a good
guide. Version 2 computes what can be computed and leaves evolution the shape.

## Notation

| Symbol | Meaning |
|---|---|
| `y`, `n` | targets, number of rows |
| `s` | standard deviation of the targets, the *spread* |
| `g` | a formula's column of outputs |
| `N(f)` | number of nodes in a formula |

## 1. Scoring: only the shape matters

### Linear scaling

Every formula `g` is judged by its best line `a + b*g`:

```
b = cov(g, y) / var(g)          a = mean(y) - b * mean(g)
```

The population stores `g`. The line is worked out when needed and written into
the formula shown to the user, so the formula shown has exactly the error the
search scored. This is a tested property over random formulas.

If `var(g)` is below `1e-24` times the squared magnitude of `g`, the column is
constant up to rounding and `b = 0`. Without that test, rounding dust would be
magnified into something that fits noise.

For MAE and Huber, the line minimises absolute error by iteratively reweighted
least squares, with weights `1 / max(e, |r|)`. A least-squares line would let
outliers back in through the slope.

### Relative fitness

```
fitness = error / s + parsimony * N(f)
```

(`s^2` for the squared metrics.) In version 1 the error was in the target's own
units while the size penalty and the stopping threshold were plain numbers, so
the same law succeeded or failed depending on whether it was given in metres or
millimetres. The failing score stays the worst score and is not divided.

### The cancellation limit

Free coefficients open a loophole. This is a parabola to four digits:

```
1.275e6 - 1.275e6 * sin(0.0022*x + 1.57)
```

It scores well and says nothing true: two huge numbers cancel. So a solved term
may be at most 20 times the size of the target:

```
|c_j| * rms(t_j) <= 20 * rms(y)
```

Development began at 100. At that level disguised parabolas still got through.

## 2. Solving: regression inside the search

On refinement generations, the ten best distinct formulas are refitted.

1. **Split into terms.** The formula is expanded into a sum of products (at most
   16 terms), and each term loses its coefficient.
2. **Fit coefficients** by modified Gram–Schmidt with a second pass. The normal
   equations would square the condition number, and columns such as `x`, `x^2`
   and `x^3` are badly conditioned already.
3. **Fit inner constants** by Levenberg–Marquardt with the coefficients
   eliminated at every step (*variable projection*, Golub and Pereyra 1973).
   With `r(q)` the residual after the best linear fit for inner constants `q`,
   each step solves

   ```
   (J'J + lambda * diag(J'J)) d = -J'r
   ```

   A step that does not lower the error, or that breaks the cancellation limit,
   is refused and `lambda` raised. The result can never be worse than the start.
4. **Drop terms** one at a time while the fitness does not get worse.

Two safeguards deserve a mention:

- **Absorbed parameters are frozen.** In `5/(x+1)` the 5 can be absorbed by the
  coefficient. Its true derivative is zero and its computed one is rounding
  noise. Dividing noise by noise sends the parameter anywhere and spoils the
  step for the others.
- **At least three rows per coefficient**, or no regression happens at all.

`J` is computed by forward differences and not by symbolic derivatives. The
protected operators have jumps, and the finite difference describes the function
that is actually evaluated.

### Growing a missing term

A formula that is right apart from a missing `sin(y)` leaves a residual that
*is* `sin(y)`. So the residual is compared with a list of simple terms (powers,
products, quotients, exponentials, logs, and waves at 17 frequencies per input).
For a wave, sine and cosine correlations `rs` and `rc` give both strength and
phase:

```
strength = sqrt(rs^2 + rc^2)        phase = atan2(rc, rs)
```

This happens once, in the final refinement. Doing it at every refinement
(`--grow-during on`) filled the population with patched sums of sine waves. It was
60% slower and no more exact.

Compare enough candidates with pure noise and one will match. With `M`
candidates, a term is considered only if its squared correlation exceeds

```
2 * ln(100 * M) / (n - 2k - 1)
```

which pure noise reaches about once in a hundred times (Bonferroni, two degrees
of freedom, `k` terms already in the model).

## 3. Choosing: which formula to report

At the end, up to eight of the best distinct formulas and up to twelve rungs of
the accuracy-versus-size ladder are refined with five times the budget. The one
with the shortest *description length* is reported:

```
L(f) = 2n * ln(max(1e-7, error/s)) + 2*ln(9) * N(f) + K(f) * ln(n)
```

`K` is the number of constants. The first term is the cost of the data given the
formula, the others the cost of the formula: one symbol out of about nine per
node, and half the log of the row count per constant, doubled as in BIC.

The search penalty charges the same for a node whether there are thirty noisy
rows or three thousand clean ones. That is fine for steering a search and wrong
for deciding whether a term is real. Here a term must earn its place in
proportion to the evidence.

Errors below `1e-7` of the spread count as zero, so exact formulas compete on
simplicity and not on rounding.

This formula is a heuristic. It assumes Gaussian errors and one code for all
symbols. It is not a posterior probability.

### The stepwise rival

A cubic on a short interval can be matched to four digits by two or three sine
waves. Once the population holds such a sum, evolution has no reason to leave it.

So a few formulas are built with no evolution at all and join the finalists. This is
forward selection: start from the mean, then repeatedly add the candidate that
lowers the squared error most *after refitting every coefficient jointly*, at most
ten times. Scoring a candidate by its correlation with the residual is cheaper but
wrong for terms that overlap, as `x` and `x^3` do.

It runs twice: once with every candidate from the growth list, and once with
algebraic terms only (`x`, `x^2`, `x^3`, `1/x`, products and quotients). In both, a
chosen term times an input is also a candidate, which is how higher powers are
reached. A term must beat the same luck threshold as above.

The results get no special treatment. They win only on description length. They are
left out of consensus runs, because they do not depend on the seed and would agree
with themselves every time.

This favours laws that are sums of simple terms, and many benchmark laws are.

### Canonical form

`x*(x + 2) - x` and `x + x^2` are the same law. The canonical form collects like
terms, combines powers and merges exponentials. Some of these steps can change
values where protected arithmetic is involved (`x/x` at zero, for example), so
the tidied form is used only if it agrees with the original on every training
row to `1e-9` and is at most two nodes longer.

Constants are then rounded to the fewest digits that cost less than `1e-7` of
the spread. On exact data that turns `1.7000000002` into `1.7`. On noisy data
nothing qualifies, which is right, because there the digits are estimates.

## 4. Trusting: more than one run

### Consensus

`--consensus K` repeats the search from `K` seeds on the same training split and
groups results that are the same law, with the constants allowed to differ
slightly. It reports how often each law came back, how much its constants moved,
and where rival laws disagree, both on the data and on inputs stretched to 1.5
times their range.

Support is a property of the search and not the probability of being right. A
search with a blind spot is consistently wrong. The useful part is often the
disagreement: where two laws fit equally well and part company, the data cannot
decide, and that is where to measure next.

### Warnings

- **The formula leaves its domain.** Protected arithmetic lets a formula take
  the log of a negative number and carry on. Anyone copying it into another
  program will not get that protection.
- **A few rows dominate the error.** This suggests outliers and `--metric mae`.

## 5. Speed

- **Columns.** A formula is evaluated one operation at a time over all rows, on
  unboxed arrays built from `GHC.Exts`, and not one row at a time. Results are
  bit-identical to `eval`, a tested property.
- **Pareto ranks by sweep.** Ranking `P` formulas compared all `P^2` pairs. With
  two objectives, sorting by the first and sweeping gives the same ranks: a
  point belongs to the first front whose smallest second objective so far is
  above its own. That is `P log P + P * F` for `F` fronts. The pairwise version
  is kept for three or more objectives and as the reference in the tests.

## 6. What each part is allowed to assume

| Part | Guarantee | Not guaranteed |
|---|---|---|
| `solveConstants` | never a worse fitness than its input | the global optimum |
| `canonicalise` | equal in ordinary arithmetic | equal under protected arithmetic, hence the check |
| `present` | same error as the search scored | |
| `predictions` | bit-identical to `eval` | |
| whole run | same seed, same result, on any number of cores | same result across GHC or libm versions |

## 7. Tried and dropped, or considered and not built

- **Islands** (separate sub-populations with migration) were built, measured and
  removed: 15% faster at a population of 4000, no more accurate.
- **Growing terms on only half of the islands**: same outcome.
- **CMA-ES and BFGS**: once the linear coefficients are gone, few parameters
  remain and the problem is a least-squares one.
- **Geometric semantic crossover**: offspring grow without bound, which conflicts
  with readable formulas.
- **Conditionals, comparisons, physical units**: extensions of the language and
  not of the engine. They remain open.

## References

- Keijzer, M. (2003). *Improving symbolic regression with interval arithmetic
  and linear scaling.* EuroGP.
- Golub, G. and Pereyra, V. (1973). *The differentiation of pseudo-inverses and
  nonlinear least squares problems whose variables separate.* SIAM J. Numer.
  Anal. 10.
- Marquardt, D. (1963). *An algorithm for least-squares estimation of nonlinear
  parameters.* J. SIAM 11.
- Rissanen, J. (1978). *Modeling by shortest data description.* Automatica 14.
- Deb, K. et al. (2002). *A fast and elitist multiobjective genetic algorithm:
  NSGA-II.* IEEE Trans. Evol. Comput. 6.
