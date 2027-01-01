# TypedGP, explained in depth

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

TypedGP takes a table of numbers and searches for the formula that produced
them. This document explains what it does, how each part works, why it was
built that way, and where it fails.

Every program output below was captured from a real run (GHC 9.10.3). Outputs
marked *version 1* come from `--engine classic`, the engine before version 2.
The mathematics of version 2 is in [v2-design.md](v2-design.md) and its
measurements are in [v2-results.md](v2-results.md).

**The examples show version 2.** Version 3 adds more on top, and its output differs
in places. [Section 24](#24-what-version-3-adds) explains what it adds;
`--engine v2` gives the older behaviour.

**Contents**

1. [The idea in one minute](#1-the-idea-in-one-minute)
2. [A real run, line by line](#2-a-real-run-line-by-line)
3. [The big picture](#3-the-big-picture)
4. [Formulas are trees](#4-formulas-are-trees)
5. [Evaluation that cannot crash](#5-evaluation-that-cannot-crash)
6. [Randomness you can replay](#6-randomness-you-can-replay)
7. [Generation zero](#7-generation-zero)
8. [Frequency seeding](#8-frequency-seeding)
9. [Fitness: deciding what is good](#9-fitness-deciding-what-is-good)
10. [Selection: choosing parents](#10-selection-choosing-parents)
11. [Breeding: crossover and mutation](#11-breeding-crossover-and-mutation)
12. [Polishing the elites](#12-polishing-the-elites)
13. [The evolution loop](#13-the-evolution-loop)
14. [Doing algebra on the answer](#14-doing-algebra-on-the-answer)
15. [Summation binders](#15-summation-binders)
16. [Is the answer real?](#16-is-the-answer-real)
17. [A realistic example, including the failures](#17-a-realistic-example-including-the-failures)
18. [What the benchmarks say](#18-what-the-benchmarks-say)
19. [Speed](#19-speed)
20. [How to use it well](#20-how-to-use-it-well)
21. [Known limits and bugs](#21-known-limits-and-bugs)
22. [Module map](#22-module-map)
23. [Glossary](#23-glossary)
24. [What version 3 adds](#24-what-version-3-adds)

---

## 1. The idea in one minute

Suppose you have this table and nothing else:

| x | y | target |
|---|---|---|
| 1.0 | 0.0 | 2.000 |
| 2.0 | 1.5 | 4.997 |
| -1.0 | 0.5 | -1.521 |

Ordinary regression asks you for the shape first ("assume it is a line") and
then finds the numbers. TypedGP does not ask. It searches for the shape *and*
the numbers together, and here the answer is `2x + sin(y)`.

This task is called **symbolic regression**. The method TypedGP uses is
**genetic programming**:

1. Invent several hundred random formulas. Almost all are terrible.
2. Score each one against the data.
3. Pick parents, favouring the better ones.
4. Make children by swapping pieces between parents and by random edits.
5. Repeat until a formula fits well or the budget runs out.

What you get back is a formula you can read, differentiate, and reason
about. That is the main difference from a neural network, which gives you
predictions without an expression.

The whole engine is written in Haskell using only the standard `base`
library. The random number generator, the optimiser, the special functions,
the JSON encoder and the test runner are all in this repository.

---

## 2. A real run, line by line

`cabal run typedgp` with no options solves the built-in problem: 60 points
sampled from `2x + sin(y)`. The current engine needs one generation, which
makes a poor demonstration of evolution. So here is the same problem under
`--engine classic`, where you can watch it work (seed 1, `mean` column removed
for width):

```
gen    0 | best   0.707617 | err   0.701617 | size    3 (avg 7.0) | x + x
gen    1 | best   0.707617 | err   0.701617 | size    3 (avg 4.5) | x + x
gen    2 | best   0.707617 | err   0.701617 | size    3 (avg 3.4) | x + x
gen    3 | best   0.707617 | err   0.701617 | size    3 (avg 2.8) | x + x
gen    4 | best   0.581907 | err   0.561907 | size    9 (avg 4.0) | x + x + 0.1168 * (x + y)
gen    5 | best   0.102806 | err   0.088806 | size    7 (avg 3.9) | sin(sin(y)) + (x + x)
gen    6 | best   0.102806 | err   0.088806 | size    7 (avg 3.7) | sin(sin(y)) + (x + x)
gen    7 | best   0.102806 | err   0.088806 | size    7 (avg 3.8) | sin(sin(y)) + (x + x)
gen    8 | best   0.102806 | err   0.088806 | size    7 (avg 4.0) | sin(sin(y)) + (x + x)
gen    9 | best   0.012000 | err   0.000000 | size    6 (avg 4.8) | sin(y) + (x + x)
```

It finished in 0.06 seconds of search. What happened:

- **Generation 0.** Pure luck found `x + x`. That is the linear half of the
  answer. Its error of 0.70 is roughly the size of the missing `sin(y)`.
- **Generations 1–3.** No progress. The average size fell from 7.0 to 2.8
  as copies of the small winner spread through the population.
- **Generation 4.** A child noticed that `y` matters, and added a crude
  linear term.
- **Generation 5.** The breakthrough: a sine of `y`, wrapped once too often.
  `sin(sin(y))` is a close imitation of `sin(y)`, so the error fell to 0.089.
- **Generation 9.** The extra wrapper is gone and the error is zero.

`best` is what the search minimises: the error plus a small charge per node.
Check it on the last line: 6 nodes × 0.002 = 0.012, plus zero error.

Other seeds take other routes. Seed 4 with a holdout went through
`tanh(y) + (x + x)`, then `tanh(tanh(y))`, then `sin(tanh(y))`, and reached
`sin(y) + (x + x)` at generation 14. Each step was a slightly better
imitation of the same curve. That is typical: the search reaches the truth
by way of things that merely resemble it.

---

## 3. The big picture

```mermaid
flowchart TD
    A[Data file or built-in problem] --> B[Dataset]
    B -->|optional split| H[Holdout rows]
    B --> T[Training rows]
    T --> S[Spectral scan for frequencies]
    S --> G0[Generation 0: random formulas]
    T --> G0
    G0 --> F[Score every formula]
    F --> P[Rank and pick parents]
    P --> C[Crossover, mutation, copying]
    F --> E[Keep the elites: simplify, tune constants]
    C --> N[Next generation]
    E --> N
    N -->|target reached or budget spent| R[Best formula ever seen]
    N -->|otherwise| F
    H -.->|scored for the report only| R
    R --> O[Report: text or JSON]
```

Three layers, each unaware of the ones above it:

| Layer | Knows about | Does not know about |
|---|---|---|
| Expression (`Expr`, `Eval`, `Simplify`, `Pretty`) | what a formula is and what it means | randomness, fitness, evolution |
| Search (`Gen`, `Ops`, `Population`, `Evolution`) | how to look for formulas | files, the command line |
| Driver (`app/Main.hs`) | arguments, files, printing | how the search works |

---

## 4. Formulas are trees

`2 * x + sin(y)` is stored as a tree:

```
        Add
       /   \
     Mul    Sin
    /   \     \
Const 2  Var x  Var y
```

It has 6 nodes and depth 2 (depth counts edges). In Haskell:

```haskell
data Expr
  = Const !Double
  | Var !VarName
  | Add Expr Expr | Sub Expr Expr | Mul Expr Expr
  | Div Expr Expr | Pow Expr Expr
  | Sin Expr | Cos Expr | Exp Expr | Log Expr | Sqrt Expr
  | Tanh Expr | Abs Expr | Gamma Expr | Zeta Expr
  | Sum !VarName Expr Expr Expr
```

There is one constructor per operator, with no wrapper type. That is
deliberate. The project compiles with `-Wall -Werror`, so adding an operator
makes the compiler list the places that must handle it, and the build fails
until they do. A few places still need care, because they match on names or
have a catch-all: the operator registry, the checkpoint parser, and the
simplifier.

### Addressing a node

Nodes are numbered in **pre-order**: the parent first, then the left subtree,
then the right. In the tree above, `Add` is 0, `Mul` is 1, `2` is 2, `x` is
3, `Sin` is 4 and `y` is 5.

Two functions do most of the structural work:

- `subtreeAt 4 tree` returns `sin(y)`.
- `replaceAt 4 new tree` returns a new tree with that part swapped out.

Both return `Maybe`, so a bad index is a `Nothing` and not a crash. Trees are
immutable, so "changing" one builds a new one and shares the untouched parts.

### Operator weights

When the generator needs an operator it does not choose uniformly:

| Operators | Weight each |
|---|---|
| `+` `-` `*` `/` | 1.0 |
| `^` | 0.8 |
| `sin` `cos` | 0.6 |
| `exp` `log` `sqrt` `tanh` `abs` | 0.4 |
| `gamma` `zeta` | 0.15 |

The binary operators total 4.8 and the unary ones 3.5, so about 58% of
internal nodes branch. A uniform choice over 5 binary and 9 unary operators
would give about 36%, and random trees would tend towards long chains such
as `sin(exp(abs(...)))`. `gamma` and `zeta` are rarer still because each call
evaluates a numerical series.

---

## 5. Evaluation that cannot crash

The search produces nonsense constantly: divisions by zero, logs of
negatives, `exp(exp(exp(x)))`. If one of those produced `NaN`, the damage
would spread quietly. `NaN < 5` and `NaN > 5` are both false, so a `NaN`
score breaks every comparison that selection makes.

So `eval` is **total**: for any formula and any input it returns an ordinary
finite number.

| Situation | Result |
|---|---|
| `a / b` with `abs(b) < 1e-9` | `1.0` |
| `log(x)` | `log(abs(x))`, and `0` when `x` is about zero |
| `sqrt(x)` | `sqrt(abs(x))` |
| `x ^ p` | `abs(x) ^ p`, and `x ^ 0` is always `1` |
| `gamma` or `zeta` at a pole | `1.0` |
| `NaN` from anywhere | `0` |
| anything beyond ±1e12 | clamped to ±1e12 |
| unknown variable | `0` |

These are called **protected** operators. Dividing by zero returns 1
because 1 is neutral under multiplication, so the rest of the formula keeps
its meaning.

This also explains a strange number in the logs. The `mean` column often
shows values like `9875080279`. A handful of formulas hit the 1e12 clamp and
drag the average up. It is normal, and it says nothing about the best one.

### What `^` means here

`x ^ 3` computes `abs(x) ^ 3`, so `(-2) ^ 3` is `+8`. An earlier version kept
the sign for whole-number exponents, which made the operator jump at every
integer: `(-0.6) ^ y` was `+0.36` at `y = 2` and `-0.216` at `y = 3`. Taking
the magnitude every time makes it smooth.

The true cube is still reachable as `x * x * x`. The printer shows the
absolute value whenever it matters, so you will see `abs(sin(x)) ^ 1.1` in
output and never have to guess.

### Knowing when the number is a fiction

Protection has a cost. `1/x` at zero returns a respectable-looking `1.0`, and
a formula can score well *because* of that. A second evaluator, `evalDomain`,
returns the same number together with a verdict:

```
eval        (1/x) at x = 0    ->  1.0
evalDomain  (1/x) at x = 0    ->  Invalid DividedByZero 1.0
evalDomain  log(x) at x = -5  ->  Invalid LogOfNonPositive 1.6094379124341003
```

The `--domain-penalty` flag charges formulas for the share of points where
this happens. It is off by default. When measured, it did not improve
recovery (pooled z = 0.74, p = 0.46), but the machinery is needed to know
where a derivative is valid.

### Special functions

- **`gamma`** uses the Lanczos approximation, with Euler's reflection formula
  for small and negative arguments. `gamma(5)` gives `23.99999999999997`; the
  exact value is 24.
- **`zeta`** uses Euler–Maclaurin summation, which also gives the values
  outside the region where the series converges. `zeta(2)` gives
  `1.6449340668482264` (π²/6), `zeta(0)` gives `-0.5`, and `zeta(-1)` gives
  `-0.0833...`, which is −1/12.

---

## 6. Randomness you can replay

There is no global random state. Every function that needs randomness takes a
seed and returns a new one:

```haskell
nextDouble :: Seed -> (Double, Seed)
crossover  :: Config -> Expr -> Expr -> Seed -> ((Expr, Expr), Seed)
```

The consequence is exact reproducibility. With the same build, the same
command always finds the same formula by the same path, even when scoring
runs on many cores, because scoring uses no randomness. Two runs can be
compared with a text diff once the elapsed time is ignored.

The generator is **xorshift64\***: three shifts and a multiplication per
number. Your `--seed` is first scrambled with the SplitMix64 mixer. Without
that step, seeds 1 and 2 would differ by a single bit and the runs would
start out correlated.

Reproducibility is also the project's main debugging tool. When an
optimisation is supposed to change only speed, the benchmark must come out
identical. If one digit moves, the change was not what it claimed to be.

---

## 7. Generation zero

The first population should be varied in both size and shape. The standard
technique, **ramped half-and-half**, provides that:

- Depth budgets cycle through 2, 3, 4 (`--init-depth` sets the top).
- The method alternates between two styles:
  - **Full**: every branch goes all the way down, giving bushy trees.
  - **Grow**: each branch may stop early with probability 0.35, giving
    irregular trees.

A leaf is a random constant 30% of the time, drawn from −5 to 5, and
otherwise one of your variables. Six real examples from seed 3, with node
counts:

```
5   (-1.4735) / x * x
8   y / abs(x / (-4.7556)) ^ sin(y)
1   x
4   cos(2.7021 ^ x)
10  (y * y) ^ cos(x) - tanh(abs(y))
13  sin((x * x - sqrt(0.8278)) * (cos(0.9426) - log(0.9272)))
```

None of these looks useful. The point is to stock the population with parts.

---

## 8. Frequency seeding

Some problems cannot be solved by gradual improvement. Take
`2 sin(3x + 0.5)`. A guess of `sin(2x)` is not "nearly right": the waves drift
out of step and the error is about as bad as `sin(x)`. The error has a
separate valley near many frequencies, and a search that walks downhill gets
stuck in the wrong one.

So before generation 0, `Spectral.hs` looks at the data directly:

1. For each input variable, subtract the best straight line from the target.
2. Measure how strongly the rest matches a wave at each of 256 frequencies.
3. If the strongest is at least 3 times the median, keep the top three.
4. When generation builds a `sin` or `cos`, half the time use
   `frequency * x + offset` as its argument.

For `2 sin(3x + 0.5)` the detector really returns:

```
[("x", [2.949, 2.969, 2.930])]
```

That is close to 3 but not equal to it. Closing the gap is the job of the
constant optimiser in section 12. Being in the right valley is what counts.

With and without, 4 seeds each:

| | exact recoveries | what it found |
|---|---|---|
| seeding on | 4 of 4 | `cos(3 * x + (-1.0708)) * 2` |
| seeding off | 0 of 4 | `sin(sin(sin((0.8756 - x) * 2.9993))) * 2.4599` |

The first formula is the exact law written with a cosine, since
0.5 − π/2 = −1.0708. The larger 20-seed measurement gave 35% against 100%
(z = 4.39). It is the biggest single improvement in the project.

**Its limit:** the scan stops at the edge of `--const-range`, which is 5 by
default. For `2 sin(8x + 0.5)` the detector returns nothing at all. If your
data oscillates quickly, rescale the input or widen the range, for example
`--const-range -10:10`.

---

## 9. Fitness: deciding what is good

Every formula gets one number. **Lower is better.**

```
fitness = error + parsimony × node count + domain penalty × invalid share
```

**Error** compares predictions with targets over the training rows:

| `--metric` | Use it when |
|---|---|
| `rmse` (default) | the data is clean |
| `mse` | you want large misses punished even harder |
| `mae` | some rows may be wrong |
| `huber` | some rows may be wrong and you want simpler formulas |

The metric matters more than it looks. With 5% of rows corrupted, recovery on
the benchmark suite was 5.0% with RMSE and 53.3% with MAE, because squaring
makes a few bad rows outweigh everything else.

**Parsimony** charges 0.001 per node (0.002 in version 1). Without it, trees
grow without limit and memorise the noise. This is Occam's razor written as
arithmetic.

### The best line comes free

A formula is not scored as it stands. It is scored through its best straight
line, `a + b × formula`, and `a` and `b` have a closed form. So `v * v * m` is
already a perfect kinetic-energy formula, because the missing `0.5` costs
nothing to work out. Evolution only has to find the shape.

### Units do not matter

The error is divided by the spread of the target before anything else happens.
Measuring in millimetres or in light years gives the same search. In version 1 it
did not: the same law was found 6 times out of 6 at a normal scale and once out
of 6 with the target multiplied by 1000.

---

## 10. Selection: choosing parents

`--selection` picks the strategy.

**`tournament`** (default). Draw 5 formulas at random and take the best. The
tournament size sets the pressure: larger converges faster and loses variety
sooner.

**`roulette`**. Each formula gets a slice of the wheel in proportion to
`1 / (1 + fitness)`.

**`lexicase`**. Do not average at all. Shuffle the data rows, then go through
them one by one, keeping only the formulas that do nearly as well as the best
on each row, until one is left. "Nearly" means within the median absolute
deviation for that row.

An average hides specialists. A formula that is perfect on a third of the
rows and poor elsewhere has probably found a real piece of the answer, and
lexicase keeps it. On `x1*x2 + sin(x3)` it raised recovery from 35% to 95%.
On the other eight benchmark families it made no significant difference. At a
population of 500 it is about 40 times slower.

**`pareto`**. Treat accuracy and size as two separate goals, using the
NSGA-II method. One formula *dominates* another if it is no worse on both and
better on at least one. The undominated ones form a front, and formulas in
less crowded parts of it are preferred. In this mode the headline "Best
formula" is still the lowest error-plus-parsimony; the front below it is the
part to read.

**`age-fitness`**. The two goals are error and age. One new random formula is
injected each generation, and being young protects it while it improves. A
child takes the age of its *older* parent, so an old family line cannot pass
itself off as new. In measurements it was no better than tournament at
recovery (z = 0.32) and several times slower.

---

## 11. Breeding: crossover and mutation

Each breeding event is chosen by one random number:

| Event | Probability | Result |
|---|---|---|
| Crossover | 70% | two children |
| Point mutation | 10% | one child |
| Subtree mutation | 12.5% | one child |
| Hoist mutation | 2.5% | one child |
| Plain copy | 5% | one child |

Crossover yields two children, so it supplies about 82% of the offspring.

**Crossover** picks a random node in each parent and swaps the subtrees:

```
parent A:  x + [x * x]          child 1:  x + [sin(y)]
parent B:  [sin(y)] * 3         child 2:  [x * x] * 3
```

**Point mutation** changes a single node and keeps the shape. A constant
moves by up to ±0.5, a variable becomes another variable, and `sin` might
become `cos`.

**Subtree mutation** replaces a random piece with freshly generated material.
It is how operators that died out get back into the population.

**Hoist mutation** replaces a subtree with a part of itself, so
`sin(sin(y)) + (x + x)` can become `sin(y) + (x + x)` in one move. That is the
trap seen in section 2. The log does not record which operator made each step,
so this run does not prove hoist did it, only that hoist is the operator
built for it.

No child may exceed depth 8. Crossover discards an oversized child and keeps
the parent. Mutation computes the allowed depth in advance.

---

## 12. Polishing the elites

The best formulas survive into the next generation, which means the best score
can never get worse. Two survive normally, and ten different ones every fifth
generation, when they are improved in two steps.

### Simplify

`Simplify.hs` applies rewrite rules until nothing changes:

```
x + 0        ->  x            x - x  ->  0
x * 1        ->  x            x / x  ->  1
x * 0        ->  0            x ^ 0  ->  1
2 * 3        ->  6            x ^ 1  ->  abs(x)
```

The strict rule is that simplifying must not change the value by even one
bit, at any input. That has two surprising consequences:

- `x / x` becomes `1` even at zero, because protected division gives exactly
  1 there.
- `(x + 2) + 3` is **not** turned into `x + 5`. Floating-point addition is
  not associative, and with the ±1e12 clamp the two can differ completely.

### Solve the constants

Evolution is good at shapes and poor at numbers. Finding `3.0` by random nudges
is slow, and most constants need no search at all. In

```
a × sin(w·x + p) + b × x² + c
```

`a`, `b` and `c` can be calculated by ordinary regression. Only `w` and `p` need
an iterative method, and for those the engine uses **Levenberg–Marquardt**,
recalculating `a`, `b` and `c` exactly at every step. Terms that do not earn
their size are dropped.

The result is kept only if its score is better, so this step cannot hurt.
Version 1 used Nelder–Mead on all constants at once, which is still available as
`--solver simplex`.

### Look at what is left over

If a formula is right apart from a missing `sin(y)`, its error *is* `sin(y)`. So,
once at the end of the run, the error is compared with a list of simple terms, and
the best match is tried as an addition. Compare enough candidates with pure noise and one will match, so
a term must match better than luck would explain.

This division of labour matters: **evolution finds the shape, regression finds
the numbers.**

---

## 13. The evolution loop

```
population ← random formulas, scored
repeat until the target is met or the generation limit is reached:
    elites   ← the best, all different: 2, or 10 with constants solved
               every 5th generation
    children ← breed until the population is full again
    score the children, in parallel
    population ← elites + children
finalists ← the best formulas of each size, solved with a larger budget,
            plus some built by regression alone
report the finalist with the shortest description
```

- The finalists include the best of *all* generations, not only the last.
- "Shortest description" weighs the size of a formula against how much data
  supports it. A small extra term needs more evidence when there are few rows.
- The formulas built by regression alone are a safety net. A close fit to a
  cubic can be made of sine waves, and evolution may settle for one.
- Generations form a lazy list, so nothing past the stopping point is ever
  computed. A strict fold consumes it, so old populations are freed.
- The configuration is checked before anything runs, and every problem is
  reported at once.

The defaults are 600 formulas for up to 60 generations.

---

## 14. Doing algebra on the answer

Because the result is an expression, you can operate on it.

**Differentiation** (`TypedGP.Differentiate`) returns a formula, not a
number. After simplification:

| Formula | Derivative |
|---|---|
| `2 * x + sin(y)`, by `y` | `cos(y)` |
| `exp(sin(x * x))`, by `x` | `exp(sin(x * x)) * (cos(x * x) * (x + x))` |
| `abs(x) ^ 3`, by `x` | `3 * (x * abs(x))` |
| `gamma(x)`, by `x` | refused (`Nothing`) |

The last row is intentional. The derivative of `gamma` needs a function this
language does not have, so it says so instead of returning something wrong.

Tests compare the rules with numerical derivatives on 200 random formulas.
Differentiation is a library feature. The search does not use it, and there
is no command-line flag for it.

**Printing** uses the fewest brackets that keep the meaning. The same tree
can also be written in an exact format that reads back perfectly, which
checkpoints and the JSON report use:

```
2 * x + sin(y)
(+ (* #2.0 $x) (sin $y))
```

`#` marks a constant and `$` a variable, so a column named `2` causes no
confusion.

---

## 15. Summation binders

With `--binders`, formulas may contain sums:

```
sum(i=1..10, i * x)      at x = 2 this is 110
```

This is harder than it looks. The name `i` only means something inside the
sum. If crossover lifted `i * x` out of it, `i` would be unknown and would
quietly evaluate to 0. Nothing would crash; the formula would just silently
become a different one.

The solution is to **seal** the whole sum. The genetic operators can copy,
move or delete it as a unit, but they never reach inside. That is safe but
limiting, because the body of a sum never evolves. Only its constants can be
tuned.

A sum evaluates at most 1000 terms. Binders are off by default, and no
benchmark problem contains a summation, so whether they help has not been
measured.

---

## 16. Is the answer real?

A symbolic regression engine always returns a formula, even for pure noise.
TypedGP includes tools for finding out whether to believe it.

**Holdout** (`--holdout 0.3`). Keep 30% of the rows away from the search and
score the final formula on them. Here is a deliberately bad run, with noisy
data, no size penalty and a depth limit of 12:

| generation | training error | holdout error | nodes |
|---|---|---|---|
| 4 | 0.292 | 0.292 | 6 |
| 12 | 0.274 | 0.290 | 32 |
| 21 | 0.255 | 2.717 | 79 |
| 31 | 0.236 | 27.843 | 68 |
| 40 | 0.236 | 3.423 | 68 |

At generation 4 it had already found `sin(y) + x + x`, the correct law. After
that, training error kept improving while the formula became worthless. The
report says:

```
Generalises  : holdout error is far worse than training error - this formula
               very likely fits noise, not signal
```

Without the holdout column that run would look like steady progress.

**Cross-validation** (`--cv-folds 5`). Repeat the search on five different
splits. If the errors vary widely, the search is finding something different
each time.

**Bootstrap** (`--bootstrap 500`). Refit the constants on 500 resampled
copies of the data, to get a 95% interval for each one. This measures
uncertainty in the numbers *given* the shape. It says nothing about whether
the shape is right.

**Consensus** (`--consensus 8`). Search from eight seeds and group the answers
that are the same law. Two things come out: how often each law was found, and
where rivals disagree. Two laws that fit equally well and part company outside
the data are telling you what to measure next. Support is not the probability of
being right: a search with a blind spot is wrong every time.

**Warnings** are printed when there are fewer than 10 rows per input, when
there is no holdout, when the holdout has fewer than 5 rows, or when nothing
penalises size. Two more look at the answer itself: one when the formula takes
the log of a negative number or divides by zero somewhere in your data, and one
when a few rows cause most of the error, which suggests outliers.

---

## 17. A realistic example, including the failures

The built-in problem is easy, so here is a harder one: kinetic energy,
`E = 0.5 × m × v²`, 60 rows, with noise of standard deviation 1.5. The noise alone
produces an error of about 1.5, so no honest formula should do much better.

```bash
cabal run typedgp -- --data examples/kinetic.txt --vars m,v --holdout 0.25 --quiet
```

| seed | version 2 | holdout error |
|---|---|---|
| 1 | `0.4949 * (m * (v * v)) + 0.2937` | 1.78 |
| 2 | `0.4985 * (m * (v * v)) - 0.2453` | 1.69 |
| 3 | `0.4966 * (m * (v * v)) + 0.0648` | 1.55 |

All ten of the first ten seeds gave this law. With `--engine classic` none of
them did. Two of its answers:

| seed | version 1 | holdout error |
|---|---|---|
| 8 | `m * (5.4248 ^ sin(v) + 3.8437 * v + v - 9.1108 - 2.6058)` | 16.78 |
| 10 | `v * (log(sqrt(v) ^ m) * (v - 1.0193 + abs(tanh(abs(sqrt(m)))) ^ cos(v - 1.4508)) / log(...))` | 1.80 |

**Seed 10 is a warning.** Its holdout error is as good as that of the true law, and
it is not the law. **A passing holdout means "not memorised". It does not mean
"true".**

Version 2 has its own way of being wrong. The law `sin(x) + sin(x + x²)`, measured
without any noise on a short interval, came back as

```
1.5541 * sin(2.2219 * x + 0.0454) - 0.5427 * sin(3.2949 * x + 0.5807)
  + 0.0365 * sin(5.052 * x + 1.3245) + 0.192
```

The error is 0.02% of the spread, so nothing in the data gives it away. Outside the
interval it is badly wrong. This happened in 20 runs out of 20.

What to take from this:

1. Run several seeds, or use `--consensus`. One run is one sample.
2. Prefer the formula that is short *and* accurate.
3. Be suspicious of three or more waves with untidy frequencies. They are often an
   imitation of something else.
4. If you can take one more measurement, take it outside the range you have.

---

## 18. What the benchmarks say

`typedgp-bench` runs known laws and compares the results with the truth on fresh,
noise-free data. Two columns matter:

- **within 5%** (`recov`): it *fits*.
- **exact**: the error is under one part in a million. It *is* the law.

The gap between them is the share of runs that only imitated the answer.

The nine core problems, 20 seeds each, version 1 → version 2:

| Problem | Law | Within 5% | Exact | Extrapolation error |
|---|---|---|---|---|
| polynomial | `3x² − 2x + 7` | 75% → 100% | 35% → 100% | 0.1850 → 0.0000 |
| rational | `(2x + 1) / (x + 3)` | 0% → 100% | 0% → 90% | 3.5421 → 0.0000 |
| power-law | `4 x^1.7` | 100% → 100% | 0% → 95% | 0.1944 → 0.0000 |
| exponential | `2 exp(0.7x)` | 80% → 100% | 10% → 100% | 1.0195 → 0.0000 |
| logarithmic | `3 log(x) + 2` | 60% → 100% | 15% → 100% | 4.9096 → 0.0000 |
| trigonometric | `2 sin(3x + 0.5)` | 95% → 100% | 95% → 100% | 0.0000 → 0.0000 |
| mixed | `2x² + exp(−x) + sin(y)` | 20% → 100% | 5% → 55% | 0.4663 → 0.0000 |
| nested | `exp(sin(x²))` | 65% → 100% | 55% → 85% | 0.0000 → 0.0000 |
| interaction | `x1 x2 + sin(x3)` | 85% → 100% | 85% → 100% | 0.0000 → 0.0000 |

These problems were used while building version 2, so they flatter it. On 22
published problems that were not used, it came within 5% in 99% of runs and found
the exact law in 36%. Version 1 managed 66% and 16%.

Three honest readings:

- **Fitting is easier than discovering.** 99% against 36% says it all.
- **Most of the gain comes from two ideas:** calculating the scale and offset of
  every formula, and letting formulas built by plain regression compete at the end.
  Several other parts turned out to make no measurable difference.
- **Extrapolation is much harder.** A formula that looks perfect inside the data
  range can be far off outside it, and a closer imitation can be further off.

The full tables, the parts that did nothing and the problems that got worse are in
[v2-results.md](v2-results.md). The version 1 history is in
[experiments-v1.md](experiments-v1.md).

---

## 19. Speed

Scoring dominates the cost. One generation is roughly:

```
600 formulas × 60 rows × 10 nodes ≈ 360,000 operations
```

Formulas are scored in parallel in groups of 32, using only what ships with
`base`. Breeding and selection still run on one core, so eight cores give less
than twice the speed of one. A default run takes well under a second either way.

Four lessons from the performance work, documented in
[performance-notes.md](performance-notes.md):

- **A clever idea can be worthless.** Compiling each formula into a function
  was exactly correct, was no faster in a full run, and allocated 47% more
  memory. It was removed.
- **A dull one can pay.** Storing the population in an array for tournament
  draws made whole runs about 1.3× faster, with identical results.

- **Change the shape of the work.** Evaluating each formula on all rows at once,
  one operation at a time, was 3.7× faster than going row by row, with
  bit-identical results.
- **Profile.** With a large population, 95% of the time went into ranking
  formulas by accuracy and size at the very end. Nobody suspected it. Fixing it
  turned 28 seconds into 0.7.

---

## 20. How to use it well

### Prepare your data

One example per line, separated by commas or spaces, with the **target
last**:

```
# m v energy
4.7613, 5.2874, 66.92
1.2207, 3.4410, 7.21
```

**What is read by itself.** One small format, and nothing else:

- commas, semicolons or tabs between the values, or exactly one blank if there is no
  header line; the same sign everywhere, and the same number of cells on every line. A blank may follow the commas if it follows all;
- a header line, if there is one, holds words, all different; between blanks every name
  is in quotes;
- decimals have a point. Between semicolons a comma will do, and that is said;
- comments begin with a `#` and stand above the table;
- quotes stand around whole cells. UTF-8 and UTF-16 are both read.

With `m,v,energy` on top, `--vars m,v` takes the columns by name, in whatever order they
stand, and without `--vars` every column but the last is an input. `--target-column NAME`
names the target when it is not the last column. Without a header line the columns go by
their places. The program always says which column it took for what, and shows the first
and the last row with their names. Compare these with your file.

**Every other text table is read when you say what it is.** Nothing is guessed: such a
file is refused with a reason, and these options answer it:

| option | meaning |
|---|---|
| `--separator S` | `comma`, `semicolon`, `tab`, `blank`, one sign such as `\|`, or `blanks` for columns under each other (needs `--names`) |
| `--decimal S` | `point` or `comma` |
| `--skip N` | leave out the first N lines: titles, units, a header line |
| `--names a,b,c` | the names of all columns in the file; then every line is a row |

```bash
# columns under each other, below a line of names and a line of units
cabal run typedgp -- --data table.txt --separator blanks --skip 2 --names t,T,p --vars t,T --target-column p
# decimal commas between tabs
cabal run typedgp -- --data table.txt --separator tab --decimal comma
```

Spreadsheets (`.xlsx`), JSON, Parquet and other files that are no text tables are not
read. Save them as CSV first.

**A missing value** (an empty cell, `NA`, `NaN`, `#N/A`) is refused with its line, or left
out and counted with `--drop-missing`; only the columns in use count.

**Refused, because it can be read in two ways:**

- `1,234` or `12.500` where the sign may mark thousands or decimals, with all columns as
  evidence, and a table that has both decimal commas and decimal points;
- commas with a blank after some and not after others, or with a blank before them or at an
  end of the line and none after: `1,5, 2` may be three values, or two;
- `--decimal comma` where every comma would separate, and a stated separator that leaves
  tabs or semicolons over;
- more than one blank between two values, or one at an end of a line: a cell may be empty;
- a first row `0,1,2` or `1,2,3`, or codes like `00010`, where half or more of the numbers
  below have decimals, or all of one column: names, or a row?
- a table without a header line whose comment speaks of a name in use, unless one comment
  lists the names in the order of the columns, as `# m v energy` does;
- a line below the first one that begins with a `#`;
- `(5)`, which bookkeepers use for −5, `--5`, and text after a closing quote.

**Known fault, not repaired yet:** `12.500` is refused between semicolons only. Between tabs,
single blanks or `|` it is read as 12.5, also where a program with German number format meant
12500. For such a file say `--decimal comma`, which refuses it. Two smaller faults are in the
[register](WEAKNESS_REGISTER.md#open-faults-of-the-table-reader).

**What it cannot see.** Column numbers `1,2,3` above whole numbers are read as a row, and
so is any other line of numbers that was meant as names or units, such as `1,1,1`. A
comment with quite other names than yours is shown and not compared. A line of totals is
a row like the others; if it stands last, the words beside it are shown, and elsewhere
only the most common ones (`Total`, `Mean`). Numbers that stand for a gap, such as `-999`,
are numbers. What you say with the four options is taken as true.

### Commands

Try it:

```bash
cabal run typedgp
```

A sensible first run on your own data:

```bash
cabal run typedgp -- --data mydata.csv --vars m,v --holdout 0.25 --target 0
```

Several seeds at once:

```bash
cabal run typedgp -- --data mydata.csv --vars m,v --consensus 8
```

See the trade-off between accuracy and size:

```bash
cabal run typedgp -- --data mydata.csv --vars m,v --selection pareto --holdout 0.25 --target 0
```

Data that may contain bad rows:

```bash
cabal run typedgp -- --data mydata.csv --vars m,v --metric mae --holdout 0.25
```

Machine-readable output:

```bash
cabal run typedgp -- --data mydata.csv --vars m,v --format json
```

`cabal run typedgp -- --help` lists every flag. The exit code is 0 if the
target was reached and 1 otherwise, so a run with `--target 0` normally exits
with 1 even when it did well.

### When it is not working

| What you see | Try |
|---|---|
| Stops at once with a poor formula | lower `--target` |
| Stuck on the same formula for many generations | more seeds, bigger `--pop`, smaller `--tournament` |
| Huge, unreadable formulas | raise `--parsimony` |
| Tiny formulas that fit badly | lower `--parsimony` |
| Misses an obvious oscillation | widen `--const-range` or rescale the input |
| A few bad rows spoil everything | `--metric mae` |
| Different answers from different seeds | `--consensus 8`, then measure where they disagree |

---

## 21. Known limits and bugs

**No conditionals by default.** Formulas with thresholds can only be approximated,
unless you pass `--pieces on`.

**No units by default.** The search will happily add metres to seconds, unless you
pass `--units`.

**Look-alikes.** Within the range of your data, a cubic and two sine waves can
be impossible to tell apart. The engine prefers the shorter one. That is a
reasonable bet and not a proof.

**Outliers.** The default metric squares errors, so a few bad rows can decide the
formula. Use `--metric mae` if that is possible in your data.

**Quotients of sums** like `(2x + 1) / (x + 3)` have constants inside a
denominator. Those cannot be calculated directly, so they depend on a good
starting point.

**Sums do not evolve** beyond their constants (section 15).

**The scale of the inputs matters** for fast oscillations (section 8). The scale
of the target no longer does.

**Closer is not always safer.** On about a quarter of the wider benchmark problems,
the new engine fits better than version 1 inside the data and worse outside it.

**Fitted constants are never clean on noisy data.** You will see `1.0012 * x`
where the law says `x`. Use `--bootstrap` to see which constants could be 1 or 0.

**It is a random search.** A miss means "not found this time". It does not
mean no such formula exists.

---

## 22. Module map

There are 89 modules in the library.

| Module | Role |
|---|---|
| `Expr` | the formula type, operator registry, tree editing, sealing |
| `Eval` | protected evaluation, domain checking, `gamma` and `zeta` |
| `Simplify` | value-preserving rewrite rules |
| `Differentiate` | symbolic derivatives |
| `Pretty` | readable output |
| `Random` | the random number generator |
| `Config` | every setting, with validation |
| `Data.Dataset` | reading, splitting and resampling data |
| `Spectral` | frequency detection |
| `Gen.Grow` | random formula generation |
| `Fitness` | error metrics and penalties |
| `Ops.Selection` | all five selection strategies |
| `Ops.Crossover` | subtree swapping |
| `Ops.Mutation` | point and subtree mutation, and the choice between them |
| `Ops.Hoist` | hoist mutation |
| `Vector`, `Columns` | evaluating a formula on all rows at once |
| `LeastSquares` | regression and Levenberg–Marquardt |
| `Solve` | solving constants, growing and dropping terms, the final form |
| `Canonical` | one normal form for equal formulas |
| `Consensus` | several searches, grouped by law |
| `LocalSearch` | Nelder–Mead constant tuning (version 1, and the bootstrap) |
| `Population` | parallel scoring and one generation step |
| `Evolution` | the main loop, holdout handling, warnings |
| `Uncertainty` | bootstrap intervals |
| `Checkpoint` | saving and loading a run |
| `Report` | text and JSON reports |
| `Benchmark` | the nine core benchmark problems and their scoring |
| `Problems` | the extended and Livermore benchmark problems |
| `Parallel` | parallel map using only `base` |
| `DomainStats` | counting which domain errors occur |
| `Links` | formulas that are an outer function of a sum, by regression |
| `Constants` | intervals for constants, and which simple values fit as well |
| `Parse` | reading a formula written the way people write them |
| `Equivalence` | deciding whether a formula is the law |
| `Compare` | your formula against the one found |
| `Laws` | the benchmark truths as formulas |
| `Feynman` | the 50 equations of the blind test |
| `Units`, `UnitSearch` | units with exact exponents, and searching with them |
| `Pieces` | laws with a corner or a jump |
| `Dynamics`, `Fields` | ordinary and partial differential equations |
| `Study` | repeating the search under changed conditions, and nested validation |
| `Symmetry`, `Identify` | what leaves a law unchanged; which constants the rows determine |
| `Identities` | trigonometric identities |
| `Optimise` | four ways to fit constants, for comparison |
| `Guide`, `GuideWeights` | an optional neural network and its numbers |
| `Statistics` | comparing two engines |
| `Exact.Term`, `Exact.Poly`, `Exact.Normal`, `Exact.Interval`, `Exact.Decide`, `Exact.Check` | claims with exact numbers; see [MATHEMATICAL_FOUNDATIONS.md](MATHEMATICAL_FOUNDATIONS.md) |
| `Exact.Search`, `Exact.Registry`, `Exact.Json` | counterexample search and the conjecture registry; see [CONJECTURE_PROTOCOL.md](CONJECTURE_PROTOCOL.md) |
| `Exact.Recurrence`, `Exact.Classics`, `Exact.Discover` | recurrences guessed from sequences and their closed forms; the 50 held-out classics and the development set; the identity and inequality search; see [DISCOVERY_METHODOLOGY.md](DISCOVERY_METHODOLOGY.md) |
| `Exact.Prove`, `Exact.Univariate`, `Exact.ProofSet` | the proof search: induction over sums and products, fitted and proved closed forms, cases on `abs`, certificates by exact linear programming; the exact decision for rational inequalities in one variable by Sturm sequences; the fixed set of 100 true and 20 false claims; see [PROOF_SEARCH.md](PROOF_SEARCH.md) |
| `Exact.Ball`, `Exact.Complex`, `Exact.Zeta`, `Exact.ZetaZeros` | rigorous real and complex ball arithmetic on whole numbers; ζ(s) by Euler–Maclaurin with a proven remainder, log Γ, θ and Z(t); zeros enclosed by sign changes and counted by the argument principle; the published table, for comparison only; see [ZETA.md](ZETA.md) |
| `Exact.BallEval`, `Exact.Riemann` | values of terms without variables in ball arithmetic, deciding comparisons too close for doubles; the 18 known results of the Riemann plan, each with its check and what it rests on; see [RIEMANN_RESEARCH_PLAN.md](RIEMANN_RESEARCH_PLAN.md) |
| `Exact.Lean`, `Exact.Textbook` | writing claims as Lean theorems, running Lean, reading its verdict; the 50 textbook claims and 50 false variants; see [FORMAL_VERIFICATION_PROTOCOL.md](FORMAL_VERIFICATION_PROTOCOL.md) |
| `Family` | naming the kind of formula |
| `Grammar` | functions not allowed inside others |
| `Physics`, `Regimes`, `Systems` | problems for the optional parts |

Outside the library: `app/Main.hs` is the `typedgp` command, `bench/Main.hs`
is `typedgp-bench`, and `test/` holds 2428 assertions run by a hand-written
runner.

**Where to start reading:** `Expr.hs`, then `Eval.hs`, then `Population.hs`
from `nextGeneration`. Those three contain the core of the engine.

**The rules the code follows:**

1. No dependencies beyond `base`.
2. The same seed always gives the same result.
3. No function reachable from outside can crash on a valid type.
4. Warnings are errors.
5. Every setting lives in `Config.hs`.
6. Claims about improvement come with sample sizes and significance.

---

## 23. Glossary

| Term | Meaning |
|---|---|
| **Bootstrap** | Refitting on resampled data to see how much a number varies |
| **Crossover** | Making children by swapping subtrees between two parents |
| **Domain error** | A point where the formula has no real mathematical value |
| **Elite** | A top formula carried into the next generation |
| **Fitness** | The score being minimised: error plus penalties |
| **Generation** | One round of scoring, selecting and breeding |
| **Holdout** | Rows hidden from the search and used to check the result |
| **Mutation** | Making a child by randomly editing one parent |
| **Overfitting** | Matching the noise in the data instead of the pattern |
| **Pareto front** | Formulas that no other formula beats on both accuracy and size |
| **Parsimony** | The penalty for size, which favours short formulas |
| **Protected operator** | An operation adjusted so it always returns a finite number |
| **RMSE** | Root mean squared error, in the units of the target |
| **Seed** | The number that determines every random choice in a run |
| **Symbolic regression** | Searching for a formula, and not only for its coefficients |

---

### Further reading in this repository

- [Mathematics and design of version 2](v2-design.md)
- [Version 2 results](v2-results.md)
- [Version 3 results](v3-results.md), measured after this guide was written: its
  worked examples show version 2
- [Version 1 experiments](experiments-v1.md): the earlier measurement history
- [Selection by cases](phase1-lexicase-design.md)
- [Differentiation and sums](phase2-design.md)
- [Frequency detection](phase2-spectral-design.md)
- [Domain validity](phase3-domain-design.md)
- [Age-fitness selection](phase4-age-fitness-design.md)
- [What `^` means](phase5-pow-semantics.md)
- [Summation binders](phase6-binders-design.md)
- [Performance notes](performance-notes.md)

---

## 24. What version 3 adds

### Always on

**Links.** Take `y = 1 / (2 + 3x²)`. No straight-line fit works on y, but `1/y` is
simply `2 + 3x²`. So regression is also run on `1/y`, `y²`, `log y` and a few others,
and the result is turned back into a formula for y. A ratio of two sums becomes
linear after multiplying out: `y (a + bx) = c + dx`. The constants are then refined
on y itself, because transforming y also transforms its noise.

**Skipping the search.** If regression alone fits to rounding error, evolution has
nothing left to explain and is skipped.

**Intervals and simple values.** Each constant gets a 95% interval. If 0.4949 could
be 0.5, the simpler formula is shown next to the fitted one, with the odds. It never
replaces it silently.

### When you ask for it

**`--units`.** A law must hold in any system of units. For the time of a swing, from
length l and gravity g, the only combination that is a time is `sqrt(l/g)`. So the
law must be a number times `sqrt(l/g)`, and a two-variable problem has become a search
for one number. In general y is a scale with the right units times a function of the
combinations that have none.

**`--pieces on`.** Try every threshold with a cheap quadratic on both sides, keep the
best four, find a proper law on each side, and join them. If the two sides meet, the
result is written as a maximum or a minimum.

**`--ode`.** To find `dx/dt = f(x)` you could estimate dx/dt from neighbouring rows, but
that magnifies noise enormously. Instead both sides are integrated:
the change of x over a window equals the integral of f over it. Integrals smooth noise.
The equation is fitted to the first three quarters of the time and must then predict
the rest.

**`--pde`.** The same trick in space and time. Everything is multiplied by a smooth bump
that vanishes at the edge of a window, and each derivative is moved from the noisy
measurements onto the bump, where it is known exactly.

**`--study FILE`.** One result says little about whether you would get it again. The
search is repeated on other rows, resampled rows, noisier values and a cut-off range,
and the report counts how often the same form returns. A method can agree with itself
and be wrong, so the report does not call this a probability. It says how often
results that stable were right on tables with a known answer.

The report also moves each constant while fitting the others again, to see whether
the rows determine it at all, and looks for symmetries. If scaling the inputs leaves
the law unchanged, its derivatives obey a linear relation, and that relation can be
found by regression.

**`--guide on`.** A small neural network looks at how well simple functions explain
the data and shifts the odds with which random formulas use each function. It has
learned something (it ranks laws with a sine above laws without one 82% of the time)
but the search did not get better, so it is off.

How well each of these works, and where it fails, is in the
[structural discovery report](STRUCTURAL_DISCOVERY_REPORT.md).
