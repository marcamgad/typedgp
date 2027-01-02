# TypedGP

[![CI](https://github.com/marcamgad/typedgp/actions/workflows/ci.yml/badge.svg)](https://github.com/marcamgad/typedgp/actions/workflows/ci.yml)
[![License: BSD-3-Clause](https://img.shields.io/badge/license-BSD--3--Clause-blue.svg)](LICENSE)

**Give it a table of numbers. It looks for the formula that made them.**

Here are 60 noisy measurements of mass, speed and energy. Nobody tells the
program anything about physics:

```bash
cabal run typedgp -- --data examples/kinetic.txt --vars m,v --holdout 0.25 --quiet
```

```
Best formula : 0.4949 * (m * (v * v)) + 0.2937
Training err : 1.564410   (45 examples)
Holdout err  : 1.784542   (15 examples held out)
```

That is `E = ½mv²`, with an error the size of the noise. And it says so itself,
a few lines further down:

```
Constants, with 95% intervals (they hold only if the formula has the right shape):
        0.4949   [0.4893, 0.5004]
        0.2937   [-0.4256, 1.013]

Simpler, and as likely on these data:
  0.5 * (m * (v * v))
```

No dependencies, and no black box in the answer. The whole engine is Haskell on top of
`base`: the evolutionary search, the regression solver, the random numbers, even
the test runner.

## Why you might want it

- **It looks for the law and not just a fit.** On 50 physics equations it was
  never tuned on, it finds the law itself in **59%** of runs and a close fit in
  **77%**. [All results](docs/v3-results.md), including the problems it fails on.
- **It can say that there is nothing there, but not reliably.** Where the rows depend
  on each other, as in a random walk, or a few wild values carry the formula, it says
  **NO RELIABLE LAW**, and why. On its own made-up tables it did so 60 times out of 60.
  In the [study on real data](#on-real-measurements) it **failed** the test set for this:
  silent on 46 of 56 tables without a law, where 51 were needed.
- **You can test your own idea.** `--compare "0.5 m v^2"` says whether the data
  prefer your formula or the one it found, and where to measure next.
- **It tells you when not to believe it.** Holdout error, confidence intervals,
  warnings when a formula divides by zero on your data or when a few rows decide
  everything, and a consensus mode that shows where rival formulas disagree.
- **It is deterministic.** The same command gives the same answer, on one core
  or eight. Two runs can be compared, and a difference means something.
- **It builds in one step.** `build-depends: base` and nothing else.
- **You can read it.** 89 modules, each explaining why it is the way it is.
  [How it works, in depth](docs/HOW-IT-WORKS.md) assumes no background.

## Try it

```bash
git clone https://github.com/marcamgad/typedgp.git
cd typedgp
cabal run typedgp
```

On your own data, saved from a spreadsheet as CSV. The names in the header line choose
the columns; the last column, or `--target-column NAME`, is what to explain:

```bash
cabal run typedgp -- --data mydata.csv --vars x,y --holdout 0.25
```

`cabal run typedgp -- --help` lists every flag.

## More than one kind of law

**Equations of motion.** Give it populations over time and it finds the dynamics:

```bash
cabal run typedgp -- --ode --vars t,prey,pred --data examples/population.txt
```

```
  dprey/dt = 0.9897 * prey + (-0.4952) * (prey * pred)
  dpred/dt = (-0.7521) * pred + 0.2505 * (prey * pred)

Forecast of the 50 rows that were kept back, starting from the last fitted one:
  prey is off by 10.44% of its spread (assuming no change: 161.56%)
```

These are the predator and prey equations; the true numbers are 1, −0.5, −0.75 and
0.25. It also looks for quantities that stay constant along the way.

**Waves and diffusion.** `--pde --data examples/wave.txt` turns a noisy field into
`du/dt = -0.4985 d(u^2)/dx + 0.2008 d2(u)/dx2`. The truth is −0.5 and 0.2.

**Units.** With `--units "m=kg, v=m/s" --target-units J` only formulas with the right
units can win. On accurate data for 16 laws of physics it had not seen, that raised
the success rate from 64% to **100%**.

**Rules with a threshold.** `--pieces on` finds corners and jumps, such as a surcharge
above 5 kg, and shows them as *if … otherwise*. On 8 unseen laws: from 0% to **94%**.

These work best on accurate data. With 5% noise most of the advantage is gone:
[all numbers, including the failures](docs/STRUCTURAL_DISCOVERY_REPORT.md).

**A limit on time.** `--time-limit 30` ends within 30 seconds with the best law so
far, also on 100,000 rows. It searches a few rows first and judges on all of them.

**From a table to a Lean proof.** `--certify` finds a law, gives it exact fractions,
and has Lean prove what follows from it: where it is defined, its bounds, in which
inputs it rises. It refuses when the law is not reliable. What Lean checks is the
formula; no proof can say that nature obeys it.

**A full report.** `--study report.md` repeats the search about 36 times, on other
rows, with more noise and outside the range, and writes down how often the same law
came back, which rivals remain, whether your rows can pin down each constant, and
what leaves the law unchanged ("multiply v by s and m by s^-2 and the result is the
same"). On 66 noisy tables with a known answer, laws that came back at least 90% of
the time had the right form **21 times out of 23**; those below 50%, 12 out of 34.

## Check a claim exactly

<!-- defect-notice -->
> **Defect notice, 28 December 2026.** Version 0.3.0, the only version that checks claims, can call a **false claim proved**:
> 1. **Repaired in the source on 28 December 2026.** `--check` could give a wrong *Proved* or *False* when a number passed about 10³⁰⁸ (`log(1e400) > 1000` was "Proved"). `--conjecture`, `--audit` and the counterexample search use the same code. Every copy up to and including commit `98d93c8` has this defect, and the version number has not changed yet.
> 2. **Repaired in the source on 28 December 2026.** Nested powers whose exponent reached 2⁶⁴ wrapped round, so x^(2^66) = x^(2^67), written with nested powers, was "Proved" by `--check` and `--prove`. Every copy up to and including commit `98d93c8` has this defect too.
> 3. **Repaired in the source on 28 December 2026.** `--lean` mistranslated the limits of sums and products, such as `sum(k = 0 .. n - 1, ...)`, so Lean could prove a different statement. Every copy up to and including commit `98d93c8` has this defect too.
> 4. **Repaired in the source on 28 December 2026.** Claims that say nothing, because a sum in them is never defined or their assumptions can never hold, could be "Proved" without a warning. Now they never are, and a proof names the undefined places and empty sums it rests on. Every copy up to and including commit `98d93c8` has this defect too.
> 5. **Repaired in the source on 28 December 2026.** `--audit` accepted a forged Lean proof, invented searches and other text it had not checked. It now makes every check again, and a Lean proof counts only with `--audit --recheck`. Every copy up to and including commit `98d93c8` has this defect too.
> 6. **Repaired in the source on 28 December 2026.** Not a wrong proof, but lost work: a registry file that was damaged, or being written when the program was stopped, or written by two programs at once, could lose its entries. Every copy up to and including commit `98d93c8` has this defect too.
>
> "No false claim was proved" is true only of the test sets it is said about. [Details](docs/V5_AUDIT.md).
<!-- /defect-notice -->

```bash
cabal run typedgp -- --check "forall x : real. (x^2 - 1)/(x - 1) = x + 1"
```

```
Proved (normal form), wherever these hold:
  x - 1 /= 0
```

Numbers in claims are exact, so `0.1 + 0.2 = 0.3` is true and `1/3 = 0.333333333333` is
false. A false claim comes with values where it fails. When the program cannot decide,
it says so, even when both sides agree to fifteen digits.
[What "proved" means here](docs/MATHEMATICAL_FOUNDATIONS.md).

Keep the claims you care about in a registry, where a status is only ever earned:

```bash
cabal run typedgp -- --conjecture "forall x : real. exp(x) >= 1 + x"
cabal run typedgp -- --audit
```

Each entry keeps every check made on it. A claim that survives a search is *conjectured*,
never proved, and `--audit` makes every check again and compares. A recorded Lean proof counts only
with `--audit --recheck`, which runs Lean. A registry from an older version is brought up to date with `--refresh`: its statuses
then rest on new checks, and its old history stays, marked as not confirmed.
In the acceptance test, 200 planted false claims were all refuted with exact values and
200 true ones never were. [The protocol](docs/CONJECTURE_PROTOCOL.md).

## Find the rule behind a sequence

```bash
cabal run typedgp -- --sequence "1, 3, 10, 35, 126, 462, 1716, 6435, 24310, 92378, 352716, 1352078, 5200300, 20058300, 77558760, 300540195, 1166803110, 4537567650, 17672631900, 68923264410"
```

```
Recurrence, order 1, degree 1:
  (n + 2) a(n+1) - (4n + 6) a(n) = 0
Found from 6 equations and checked on 13 more. It is a guess about the terms not given.
Closed form, checked on every term: a(n) = 4^n (3/2)_n / (2)_n
```

It finds linear recurrences with polynomial coefficients by exact linear algebra, and shows one
only if it holds on terms that were not used to find it. On 50 classical sequences fixed before
it was written, it found the recurrence of all 40 that have one (Apéry's among them) and nothing
for the 10 that have none, such as the primes and the Bell numbers.

## Let it look for identities

```bash
cabal run typedgp -- --discover --registry discoveries.json
```

It builds every small expression in `x`, pairs those that agree or are ordered at sample points,
and then tries to destroy each pair: a counterexample search, the exact layer, and rewriting with
the identities it has already kept. Of 3,267 candidates, 277 survive and are recorded as
conjectures; Lean then proved 149 of them. [How it decides what is new](docs/DISCOVERY_METHODOLOGY.md).

## Let it prove things itself

```bash
cabal run typedgp -- --prove "forall n : nat. prod(j = 1 .. n, 3) >= 2 n + 1"
```

```
Proved, with a warning:
  a product from 1 to n can have no term, and then counts as 1
Induction on n from 0.
  At n = 0:
    Both sides have the same normal form.
  From n to n + 1, assuming the claim at n:
    The last terms of sums and products taken off, to write them through those at smaller bounds.
    Write @1 for prod(j = 1 .. n, 3).
    A certificate, checked exactly:
      [-3 + -2 n + 3 @1] =
      + 4 * [n]
      + 3 * [-1 + -2 n + @1]
```

Claims can now contain `sum(k = a .. b, ...)` and `prod(k = a .. b, ...)`. The prover uses:
- induction over sums and products;
- closed forms it fits and then proves;
- an exact decision for any rational inequality in one variable (Sturm sequences);
- case splits on `abs`;
- certificates found by exact linear programming, checked again and printed, so you can verify
  them by hand.

On 100 identities and inequalities written before the prover existed, it proved 96 in 1.5
seconds. Of 20 false variants it proved none. [How, and the four it cannot do](docs/PROOF_SEARCH.md).

## Find the zeros of ζ, with proof

```bash
cabal run typedgp -- --zeros 100
```

```
    1  [14.134725141734, 14.134725141735]
    2  [21.022039638771, 21.022039638772]
  ...
  100  [236.524229665816, 236.524229665817]
N(T) for T = 236.888671875000: [99.999999, 100.000001]
Complete: Z(t) changes sign in each interval and the argument principle counts exactly 100
zeros below T, so these are all of them, simple and on the critical line.
```

The Riemann zeta function, at any complex point, with a range that is proven to contain the true
value: `--zeta "1/2, 14.134725"`. Everything is computed with whole numbers, with no floating
point, and every rounding and every omitted tail of a series is added to the error bound. The
first 100 zeros take 48 seconds, and all 100 agree with the published table. The search never
reads that table. [The bounds, how they are proved, and what this does not prove](docs/ZETA.md).

## Check what is known about ζ and the primes

```bash
cabal run typedgp-bench -- --riemann
cabal run typedgp -- --check "zeta(3) < 1.2020569032"
```

18 known results, fixed in advance, each checked in a way that says what it shows and what it rests on:
- values of ζ at even and negative whole numbers, and the trivial zeros;
- the functional equation, the Euler product and the Dirichlet series;
- the pole at 1;
- the 100 zeros, and Trudgian's bound on S(T);
- Bertrand's postulate and the Rosser–Schoenfeld bounds up to 100,000;
- Lagarias's inequality, which is equivalent to the Riemann Hypothesis, up to n = 10,000.

All 18 pass, in about a minute. `zeta` is now part of the claim language, and Lean checks
the general statements against Mathlib's own theorems. None of this is evidence of a kind
that could prove RH, and the documents say so. [The plan, the list and its sources](docs/RIEMANN_RESEARCH_PLAN.md).

## Prove it in Lean

When a claim deserves more than a search, TypedGP writes it as a Lean 4 theorem over the
real numbers, with every condition it needs as a hypothesis, and asks Lean to prove it:

```bash
cabal run typedgp -- --lean "forall a b : real. a^2 + b^2 >= 2 * a * b" --lean-bin <lean> --lean-project lean
cabal run typedgp -- --formalise      # every open claim in the registry
```

A proof is kept only if Lean accepts it with nothing but the three standard axioms, and the
registry stores the exact Lean statement, so a reader can see what was proved. On 50 textbook
identities and inequalities Lean proved all 50; on 50 false variants, none. Lean and Mathlib are
optional: without them TypedGP builds and runs exactly as before.
[What a Lean proof does and does not establish](docs/FORMAL_VERIFICATION_PROTOCOL.md).

## Ask it several times

One search returns one formula, and nothing shows whether another run would have
said something else. So ask eight times:

```bash
cabal run typedgp -- --data examples/decay.txt --vars x --consensus 8 --quiet
```

```
Consensus of 8 independent searches: 2 distinct law(s)

  1. 1.0089 / (exp(x) + 0.062) + 0.0001107
     support 0/8 and regression   training error 0.007856   size 8
  2. 0.9647 * exp((-0.9732) * x) - 0.001922
     support 8/8   training error 0.007864   size 8
     constants agree to within 1.5% across runs
     differs from 1 by 0.2101% on the data, 2.9% beyond it
     to tell them apart, measure at x = 0.5287: 1 predicts 0.5738, 2 predicts 0.5748
```

All eight searches found the decay law. Regression alone found a rival that fits
these noisy data just as well, and the program says so instead of picking one in
silence. It also names the measurement that would separate them best.

## On real measurements

In January 2027 TypedGP was tried on measured data for the first time: 11 studies of
NIST and the rotation of 60 galaxies (SPARC), with whole stretches of each curve held
out. The [rules](docs/REAL_DATA_STUDY.md), the judge and the thresholds were public
before the run, and were not changed after it.

| | NIST, 11 studies | SPARC, 60 galaxies |
|---|---|---|
| Error, against the better of PySR and Operon | 1.018 times: passed | 0.939 times: passed |
| Against PySR and against Operon | no difference shown | no difference shown |
| **Against a plain regression with extra terms** | lost 0 of 11 | **lost 31 of 60: the limit for stopping was 31** |

| Its own warning, NO RELIABLE LAW | Result | Needed |
|---|---|---|
| **Silent where there is no law** | **failed**: 46 of 56 | 51 |
| **Not silent where there is one** (NIST) | **failed**: 8 of 60 warned | at most 6 |

**So work on the search has ended.** That was the rule, fixed before. The search stays in
the program as it is, frozen. What goes on is the way from a table to a
[checked proof](#more-than-one-kind-of-law).

What these results do **not** allow anyone to say:
- that TypedGP is as good as, or better than, PySR or Operon. No difference was shown, and that is all;
- that it beats a simple regression on real data. On the galaxies it did not;
- that it found a law of nature. In 55 tries on NIST's curves it never found the accepted form; nor did the two others;
- that its silence, or its warning, can be relied on;
- anything about a formula outside the range of your data. One of its formulas missed there by a factor beyond 10²⁰.

[Every table, every formula, every failure](experiments/v5/realdata/results/README.md).

## How good is it on made-up tables?

The fair test is a set of problems the engine had never seen: 50 physics
equations, ten seeds each, run once after the code was frozen.

| Never seen before | Version 2 | Now |
|---|---|---|
| Finds the law | 45% | **59%** |
| Close fit | 61% | **77%** |
| Right structure, with 5% noise | 42% | **49%** |

*Finds the law* means equal to the true formula, not just close to it. *Close fit*
means an error on fresh data under 5% of the target's spread.

These suites were used while building it, so they flatter it:

| Seen during development | Version 2, finds the law | Now |
|---|---|---|
| Core, 9 problems | 91% | **98%** |
| Extended, 28 harder problems | 38% | **66%** |
| Livermore, 22 published problems | 35% | **77%** |

`--engine v2` and `--engine classic` still run the older engines.

Five things worth knowing before you rely on it:

- **On real data it failed two of its three tests** and reached its stop rule. [See above](#on-real-measurements).
- **It is not solved.** It never found 16 of the 50 blind laws, among them most
  with `sqrt(1 - v²/c²)` inside something larger, and it approximates sharp steps.
- **A close fit is not the law.** On the harder problems it is often a different
  formula that happens to agree on your data, and it will be wrong outside it.
- **Noise blurs constants.** You will see `1.0012 * x` where the law says `x`.
  The report gives an interval for each constant and offers a simpler form when
  the data allow one.
- **Outliers need `--metric mae`.** With 5% corrupted rows, the default metric
  gets close in about 30% of runs and absolute error in 86%. The program often
  warns you, but its silence proves nothing.

**Against established tools**, on 50 more physics equations it had never been run on, half of the tables noisy, with one
core and the same time for each. The share of runs with the right structure:

| Time per table | TypedGP | PySR | gplearn |
|---|---:|---:|---:|
| 5 s | **67%** | 40.5% | 4% |
| 30 s | **70%** | 65% | 16% |
| 300 s | **75%** | 59% | 27% |

TypedGP is quick: it needed a median of 2 seconds in the first row. **These shares come from a rule written by TypedGP's author.** A second judge,
following a published definition, confirms the lead over PySR only at 5 seconds on clean tables (65% against 43%). It finds none with noise,
and none that is reliable at 30 or 300 seconds; with noise at 30 seconds PySR is ahead (44% against 28%). PySR also gets more constants exact. [Everything, including where TypedGP loses](docs/SOTA_COMPARISON_REPORT.md).

The other numbers here come from this repository's own benchmark and are not comparable with published results.

## How it works

Evolution is good at finding the *shape* of a formula and poor at finding the
*numbers* in it. Regression is the opposite. So each does its own job:

1. Several hundred random formulas compete, breed and mutate.
2. Each is judged by its best possible scale and offset, which have a closed
   form, so only its shape matters.
3. The best are taken apart into terms. Coefficients come from least squares,
   constants inside functions from Levenberg–Marquardt, and terms that do not
   earn their place are dropped.
4. Regression also tries outer functions of a sum, such as `1/(...)`,
   `sqrt(...)` and `exp(...)`. Most of the gain over version 2 comes from this.
5. At the end the finalists compete on *description length*: a longer formula
   wins only if the data supports the extra length.

The mathematics, with the reason for every constant, is in
[docs/v2-design.md](docs/v2-design.md).

## Building

Requires GHC and cabal. If you do not have them, install
[GHCup](https://www.haskell.org/ghcup/) — on Windows:

```powershell
Set-ExecutionPolicy Bypass -Scope Process -Force; [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072; try { Invoke-Command -ScriptBlock ([ScriptBlock]::Create((Invoke-WebRequest https://www.haskell.org/ghcup/sh/bootstrap-haskell.ps1 -UseBasicParsing))) } catch { Write-Error $_ }
```

Then:

```bash
cabal build
```

```bash
cabal test
```

```bash
cabal run typedgp
```

Everything compiles with `-Wall -Werror`.

## Before you trust a result

Symbolic regression will *always* hand you a formula. It has no way to
decline. Most of the work of telling a discovery from a coincidence is
procedural rather than computational, so it is written down here once instead
of being re-derived on each project.

Work through this in order. Each step is cheap; skipping them is how a fitted
curve becomes a believed mechanism.

1. **Check the holdout error, not the training error.**
   Run with `--holdout 0.3`. The output prints both, plus a plain-language
   verdict on the gap. Training error alone cannot distinguish a discovered
   relationship from a memorised sample — a formula with enough nodes can fit
   any finite dataset exactly. If holdout error is much worse than training
   error, you have found noise.

2. **Check the cross-validation spread, not just its mean.**
   Run with `--cv-folds 5`. A low mean with a *wide* spread means the search
   found something different on each fold, and the average of five unrelated
   answers is not an answer. The output reports the standard deviation as a
   fraction of the mean and interprets it.

3. **Do not ignore the input-to-example warning.**
   Below roughly 10 examples per input variable the search can usually fit the
   sample exactly while learning nothing generalisable, and the run says so.
   You may have a good reason to proceed — the warning does not stop the run —
   but it should change how you describe the result.

4. **Check the coefficient intervals, not just the coefficients.**
   Run with `--bootstrap 500`. `0.2984` and `0.30 ± 0.25` are different claims,
   and only one of them is worth acting on. Intervals that are wide relative to
   the coefficient mean the data does not pin that number down, whatever the
   error metric says.

5. **If outliers are plausible, do not use the default metric.**
   Squared error under 5% contamination costs most of the recovery on
   this project's own benchmark: about 30% of runs come within 5% of the truth,
   against 86% with `--metric mae`. Contaminated data does not announce itself, so the
   question to ask is whether your collection process *could* produce a bad
   reading, not whether you have spotted one.

6. **Sanity-check the formula against domain knowledge.**
   Does it have the right sign? The right units, if your inputs have units?
   Does it behave sensibly outside the range of the training data — and do you
   need it to? This step cannot be automated and is the one most often skipped.

7. **Prefer the simplest formula on the Pareto front that is accurate enough.**
   Every run prints it: a ladder of formulas at increasing size, each more accurate
   than the last. The simplest rung that meets your accuracy requirement is almost
   always the better scientific claim.

A formula that survives all seven is worth investigating further. One that has
only been fitted is not a finding.

## Architecture

```
src/TypedGP/
  Expr.hs             the formula tree
  Eval.hs             protected evaluation, and the check for real validity
  Vector.hs           unboxed arrays, from GHC.Exts
  Columns.hs          evaluating a formula on all rows at once
  Canonical.hs        one normal form for equal formulas
  Simplify.hs         rewrites that never change a value
  Differentiate.hs    symbolic derivatives
  Pretty.hs           readable output
  Random.hs           xorshift64* generator, explicit state
  Spectral.hs         finds frequencies in the data
  Gen/Grow.hs         random formulas
  Ops/                crossover, mutation, hoist, five selection strategies
  Fitness.hs          errors, penalties, linear scaling, description length
  LeastSquares.hs     regression and Levenberg-Marquardt
  Solve.hs            solves, grows, prunes and rounds formulas
  LocalSearch.hs      Nelder-Mead (version 1, and the bootstrap)
  Population.hs       one generation
  Evolution.hs        the run, the finalists, the warnings
  Consensus.hs        several searches, grouped by law
  Links.hs            outer functions of a sum, by regression
  Constants.hs        intervals, and which simple values fit as well
  Parse.hs            reads formulas as people write them
  Equivalence.hs      is this formula that law?
  Compare.hs          your formula against the one found
  Units.hs, UnitSearch.hs   units, and searching with them
  Pieces.hs           laws with a corner or a jump
  Dynamics.hs         equations of motion, conserved quantities
  Fields.hs           partial differential equations
  Symmetry.hs         scaling, shifts, rotations, exchanged inputs
  Identify.hs         can these rows determine the constants?
  Identities.hs       trigonometric identities
  Optimise.hs         four ways to fit constants, for comparison
  Guide.hs            a small optional neural network that shifts the odds
  Statistics.hs       intervals, sign tests, Holm's correction
  Exact/              claims with exact numbers, normal forms, intervals,
                      counterexample search, the conjecture registry,
                      Lean export, recurrences, identity search,
                      sums and products, proof search, ζ with proven
                      error bounds and its zeros, the Riemann module
  Study.hs            the search repeated under changed conditions
  Family.hs           what kind of formula it is
  Grammar.hs          functions not allowed inside others
  Uncertainty.hs      bootstrap intervals
  Checkpoint.hs       save and resume
  Report.hs           text and JSON
  Config.hs           every setting, in one record
  Benchmark.hs        the nine core problems
  Problems.hs         the extended and Livermore problems
  Feynman.hs          the 50 physics equations
  Physics.hs, Regimes.hs, Systems.hs   problems for the optional parts
  Laws.hs             the benchmark truths as formulas
app/Main.hs           the command line
bench/Main.hs         the benchmark
test/                 2428 assertions, no test framework
```

Four properties hold throughout, and are the reason the code is shaped this way:

**Determinism.** Every stochastic function has the form `... -> Seed -> (a, Seed)`.
There is no global mutable seed anywhere. A whole run is reproducible from one
64-bit number, which is what makes `--trials` a meaningful measurement and a
failing generation reproducible in isolation.

**No partial functions in public APIs.** No `head`, `!!`, `fromJust`, or
incomplete matches are reachable from outside a module. Where an internal helper
relies on a prior check to make a case impossible, there is a comment saying so.

**Protected arithmetic.** `eval` is total and always returns a finite `Double`.
Division by (near) zero yields `1.0`; `NaN` collapses to `0`; results are clamped
to ±1e12. This matters more than it looks: a single `NaN` in a fitness score
poisons every comparison it takes part in — `NaN < x` and `NaN > x` are both
`False` — silently corrupting selection for the rest of the run.

**One place for hyperparameters.** No tunable number appears outside
`Config.hs`. Adding a knob means adding a field and a CLI flag, not hunting
through loop bodies.

### The operator set

Arithmetic (`+ - * / ^`), trigonometry (`sin cos`), and the special functions
`exp log sqrt tanh abs gamma zeta`.

Everything is protected: `eval` is total and always returns a finite `Double`.
Division by near-zero gives `1.0`; `log` and `sqrt` take magnitudes; `x ^ p` means `abs(x) ^ p`; `gamma`
returns the same `1.0` sentinel at its poles (the non-positive integers) and
`zeta` at its single pole (`s = 1`); results clamp to ±1e12.

`gamma` uses the Lanczos approximation (`g = 7`, 9 coefficients) with Euler
reflection below `z = 0.5`. `zeta` uses Euler–Maclaurin summation, which is not
just a fast series but the *analytic continuation* — so `zeta(0) = -1/2` and
`zeta(-1) = -1/12` fall straight out of the same formula, with no special
casing, and the trivial zeros at negative even integers come out of the
reflection branch's `sin` factor. All of these are checked against closed forms
in `ExprSpec`.

### Adding an operator

Three steps, two of which the compiler drives:

1. Add the constructor to `Expr`.
2. Add it to `binaryOps` or `unaryOps` in the same file, **with a weight** — the
   one manual step, which is why those lists live next to the type.
3. Compile. `-Wall -Werror` reports every pattern match that needs updating
   (`eval`, `evalChecked`, `childrenOf`, `mapChildren`, `opName`, `replaceAt`,
   the pretty-printer, the point-mutation dispatcher, and the constant
   traversals in `Uncertainty`). That error is the refactoring safety net; never
   disable it.

Two warnings from having done this once:

- **The weight is not a formality.** Operators are picked in proportion to
  weight, so adding one at weight 1.0 takes probability from every other
  operator. Nine unary operators picked uniformly alongside four binary ones
  would make ~70% of internal nodes unary and generated trees would be chains
  rather than structures. `gamma` and `zeta` are deliberately down-weighted
  further, because they are the only operators whose evaluation is a numerical
  series rather than a machine instruction, and fitness evaluation is the entire
  inner loop.
- **One site is *not* compiler-checked**: `Checkpoint`'s parser dispatches on
  operator *names*, so a new operator compiles fine and then fails at run time
  when a checkpoint containing it cannot be reloaded. `CheckpointSpec` closes
  that hole by round-tripping whatever is in the registries, rather than a
  hand-listed set.

`Expr.hs` carries a design note on the intended GADT upgrade path (a typed
`Expr a` with `Bool` and `Double` variants, unlocking `If` and comparisons),
including the part that is actually hard — making crossover type-aware so a
`Expr Bool` subtree is only ever swapped with another `Expr Bool`.

## Testing

```bash
cabal test
```

2428 hand-written assertions, with no test framework, because the
zero-dependency rule applies to the tests too. They check properties rather than
examples wherever possible: column evaluation is bit-identical to the
interpreter, solving never makes a formula worse, the formula shown has the error
the search scored, an interrupted run ends exactly where an unbroken one does.

## Benchmark

```bash
cabal run typedgp-bench -- --quick
```

```bash
cabal run typedgp-bench -- --seeds 20
```

`--problems` takes `core`, `extended`, `livermore`, `feynman`, `all` (which
leaves out `feynman`) or names. `--variants`
adds noise, irrelevant columns or outliers. Every mechanism has its own switch,
so you can check any claim made here by turning it off.

## Documentation

| | |
|---|---|
| [How it works, in depth](docs/HOW-IT-WORKS.md) | from zero, with real runs |
| [From version 1 to today](docs/PROJECT_HISTORY.md) | everything built, why, what came of it, and where it leads |
| [Version 4 in full](docs/V4_REPORT.md) | exact claims, proofs, zeta, and the comparison with other programs |
| [Version 3 results](docs/v3-results.md) | the blind test, missed targets, limits |
| [Mathematical foundations](docs/MATHEMATICAL_FOUNDATIONS.md) | exact claims and what "proved" means; [version 4 plan](docs/V4_ROADMAP.md) |
| [Conjecture protocol](docs/CONJECTURE_PROTOCOL.md) | the registry, its statuses and the counterexample search |
| [Proof search](docs/PROOF_SEARCH.md) | induction, certificates, the exact decision in one variable, and the fixed set of 100 |
| [ζ and its zeros](docs/ZETA.md) | ball arithmetic on whole numbers, the error bounds, and the first 100 zeros proven complete |
| [Riemann research plan](docs/RIEMANN_RESEARCH_PLAN.md) | the 18 known results, how each is checked, and what none of it can show |
| [Structural discovery](docs/STRUCTURAL_DISCOVERY_REPORT.md) | units, thresholds, differential equations, and what did not help |
| [Mathematical correctness](docs/MATHEMATICAL_CORRECTNESS_REPORT.md) | what is proved, what is checked, what is wrong |
| [Reproduce it](docs/REPRODUCE.md) and [every experiment](experiments/registry.json) | commands, seeds, conclusions |
| [Paper draft](docs/PAPER_DRAFT.md) | the whole project in a few pages |
| [Version 3 audit](docs/V3_AUDIT.md) and [roadmap](docs/V3_ROADMAP.md) | what was wrong, and the plan fixed in advance |
| [Version 2 design](docs/v2-design.md) | the mathematics and the reasons |
| [Version 2 results](docs/v2-results.md) | benchmarks, ablations, null results, limits |
| [Audit](docs/v2-audit.md) | what was wrong before version 2 |
| [Version 1 experiments](docs/experiments-v1.md) | the earlier measurement log |
| [Design notes](docs/) | one per feature, written before the code |

Contributions are welcome. A change to the engine needs a measurement: at least
20 seeds, before and after, including the ones that got worse.

## License

BSD-3-Clause. See [LICENSE](LICENSE).
