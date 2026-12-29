# Version 4, phase 0: audit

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

An assessment of TypedGP 0.3.0.0 against the version 4 directive: discovery, conjectures,
proofs and formal verification. **No source code was changed for this document.** Facts
come from the source, the 1095 tests and the measurements in
[experiments/registry.json](../experiments/registry.json). Where something is a judgement,
it says so.

Short version: TypedGP is a careful engine for **finding formulas in tables of real
numbers**. It is not yet a system for **statements**: it cannot write a claim with its
assumptions down, compute exactly, check a claim over all cases, or prove anything. Almost
all of version 4 depends on adding that layer. The Riemann work in particular needs complex
numbers, which TypedGP does not have at all.

## 1. Architecture

56 library modules, about 17,000 lines of Haskell, base only, deterministic given a seed.

| Layer | Modules | What it does |
|---|---|---|
| Language | `Expr` `Parse` `Pretty` | one tree type over `Double`: constants, variables, `+ - * / ^`, `sin cos exp log sqrt tanh abs gamma zeta`, a finite `Sum` |
| Evaluation | `Eval` `Columns` `Vector` `DomainStats` `Fitness` | protected arithmetic for the search; a second pass that knows where ordinary arithmetic is undefined |
| Algebra | `Simplify` `Canonical` `Differentiate` `Identities` `Equivalence` | rewriting, sums of products of powers, exact derivatives, trigonometric identities, levels of equality |
| Numbers | `LeastSquares` `Solve` `LocalSearch` `Optimise` `Links` | regression, variable projection, Levenberg–Marquardt, BFGS, CMA-ES |
| Search | `Gen.Grow` `Ops.*` `Population` `Evolution` `Grammar` `Guide` | genetic programming, Pareto and lexicase selection, grammar rules, optional neural odds |
| Structure | `Units` `UnitSearch` `Pieces` `Dynamics` `Fields` `Symmetry` `Family` | units, thresholds, ODEs, PDEs, conserved quantities, symmetries |
| Judgement | `Constants` `Identify` `Uncertainty` `Consensus` `Compare` `Study` `Statistics` | intervals, profile likelihood, agreement between runs, reports, paired tests |
| Outside | `Config` `Checkpoint` `Report` `Benchmark` `Problems` `Feynman` `Physics` `Regimes` `Systems` `Laws` | settings, files, problem suites |

Strengths worth keeping: totality (no partial functions can be reached), `-Werror`, seeded
determinism including in parallel, a frozen blind benchmark, and the habit of reporting
failures.

## 2. The ten questions

### 2.1 What can TypedGP discover now?

Measured on problems it was not tuned on:

| Kind | Result |
|---|---|
| Formulas from clean data (50 Feynman equations, blind) | exact law in 58.6% of runs, close fit in 76.8% |
| The same with units given | 100% on 16 unseen physics laws, clean |
| Laws with a corner or jump | 94% on 8 unseen, clean; 29% with 5% noise |
| Ordinary differential equations | right terms on 5 of 6 unseen systems, clean and 1% noise |
| Partial differential equations | 3 of 4 unseen fields at 1% noise |
| Conserved quantities | exact ones on clean data; often look-alikes with noise |
| Symmetries of a found law | scaling, shifts, rotations, exchanges, signs (checked at points) |

Everything it discovers is a **function fitted to measurements**. It has never been asked
to find an identity, a recurrence, or an inequality, and has no way to state one.

### 2.2 What can it represent?

Real-valued expressions over named real variables, with the operators listed above, finite
sums with an index, and (outside the tree) piecewise laws with one threshold, ODE and PDE
right-hand sides as sums of library terms, and units as rational exponent vectors. Constants
are `Double`.

### 2.3 What can it not represent?

| Missing | Consequence for version 4 |
|---|---|
| **Complex numbers** | ζ(s) off the real line cannot even be evaluated. Nothing about zeros, the critical line or the functional equation can be computed. |
| Integers, rationals, exact constants | `1/3` is stored as 0.333…; no claim about whole numbers or exact coefficients can be made |
| Statements: `=`, `≤`, quantifiers, assumptions | no conjecture, inequality or theorem can be written down |
| Domains (`x > 0`, `n ∈ ℕ`) | rewrites cannot say where they hold |
| Sequences, recurrences, infinite sums and products, limits, integrals | no number theory or analysis beyond finite sums |
| Vectors, matrices, sets, distributions | no algebra or probability |
| Typed expressions | `log` of a negative is ruled out at evaluation, not by construction |

### 2.4 Which transformations are sound?

| Transformation | Status |
|---|---|
| `Differentiate` | sound rules; checked against finite differences on 70,090 cases, 0 failures |
| `Simplify` | checked at 197,220 point pairs, 0 failures. **Tested, not proved** |
| `Canonical` | sound wherever both sides are defined, with `|u|` kept where powers need it; 15 numerical disagreements in 176,012 checks, from overflow, rounding and the inaccurate `zeta` |
| `Identities` (trigonometry) | sound expansions; a different result proves nothing |
| Units | exact, in rational arithmetic |

Two weaknesses matter for version 4:

1. **Coefficients are floating point, and cancellation is relative.** `Canonical` drops a term
   whose total is below 10⁻¹² of the largest part. Two expressions that differ by a genuinely
   tiny exact amount can therefore be declared equal. For fitted formulas that is a feature;
   for identities it is a false proof.
2. **No rewrite records its side conditions.** `(x²)^½ = |x|` is handled, but in general
   `log(ab) = log a + log b` style rules carry no "where a, b > 0".

### 2.5 Which numerical approximations could mislead?

| Source | Effect |
|---|---|
| Protected division (`|b| < 10⁻⁹` → 1), protected `log`, `sqrt` of `|x|` | the search sees finite values where mathematics has none; a second evaluator marks these, but only for the final formula |
| `SameValues` level | 6 digits on sample points is evidence, not proof |
| `zeta` | real argument only; errors up to 0.9% between −7 and −6; 24 terms plus corrections; no error bound |
| `gamma` | `Double` Lanczos-type approximation, no bound |
| Overflow | saturates; reported in domain statistics, not to the user of a single value |
| Conserved quantities with noise | variations under 0.1% that are still not the law |
| `--study` stability | right 21 of 23 times when stable, so a stable answer can still be wrong |

None of these carries a stated error bound. That is acceptable for regression and
unacceptable for any claim that something holds.

### 2.6 How reliable is structural recovery?

On the blind test, when the program reports a formula equal to the truth by one of the
symbolic levels, that is correct up to rounding of constants. The **right form** with noise
is found in about half the cases. Recovery depends heavily on noise: units and thresholds
lose most of their advantage at 5% noise. Problem sets were written by the author of the
engine, and no other system has been run for comparison, so absolute numbers should be read
as internal.

### 2.7 What prevents it from discovering identities?

1. No exact arithmetic: an identity needs exact coefficients, and `Double` cannot hold `1/3`.
2. No statement type: the search target is always "predict y", never "find f, g with f = g".
3. Equivalence is decided at most up to rounding of constants, and otherwise numerically.
4. No integer or sequence domain, where most discoverable identities live.
5. The search rewards fit and size, which is the wrong score for an identity: an identity
   must hold exactly, and should be **interesting**, which nothing measures.

### 2.8 What prevents it from generating and proving conjectures?

Everything after "fit a formula" is missing: a language for claims with assumptions, a
registry, a counterexample search with exact or interval arithmetic, any proof procedure,
and any connection to a proof checker. The closest existing pieces are the levels of
equality, the symmetry checks and the conserved-quantity checks, which already distinguish
"seen numerically" from "shown symbolically", and the experiment registry.

### 2.9 What is required for formal verification?

1. **Lean 4 and Mathlib on this machine.** Not installed. Mathlib's prebuilt cache is several
   gigabytes; the C: drive is nearly full, so it would go on D:. This needs your permission.
2. A **translation** from TypedGP statements to Lean, with a written specification of what each
   construct means, so that a reader can check that the Lean statement says what was meant.
3. An **exact** internal form: Lean proofs of identities need rational coefficients, not
   decimals. `ring`, `field_simp`, `norm_num`, `positivity` and `nlinarith` then cover
   polynomial and rational identities and many inequalities.
4. A runner that calls `lake build`, records success, failure, the Lean and Mathlib versions,
   and lists every axiom used (`#print axioms`), rejecting `sorry`.
5. Keeping Lean optional: TypedGP must still build with GHC alone. Lean is a separate checker
   behind a file interface, so the core stays dependency-free.

### 2.10 What is the most valuable next step?

**An exact, typed statement layer with a counterexample search, and Lean export for the
statements it can already decide.** Concretely: rational numbers and integers, expressions
with declared domains, statements `lhs = rhs` and `lhs ≤ rhs` with assumptions, exact
normalisation of polynomial and rational expressions, a registry of conjectures, and export
of the decided ones to Lean, where `ring` or `field_simp` must accept them. This is small
enough to finish and test, and every later part of version 4 needs it. It also produces the
first results that are **verified** rather than measured.

## 3. The ten highest-impact improvements

Scores from 1 (low) to 5 (high). Difficulty: 5 is hardest. Judgement, not measurement.

| # | Improvement | Significance | Novelty potential | Difficulty | Validation burden | Impact |
|---|---|---:|---:|---:|---:|---:|
| 1 | Exact arithmetic and typed statements with domains | 5 | 2 | 3 | 2 | 5 |
| 2 | Exact polynomial and rational normal form, with side conditions | 5 | 2 | 3 | 2 | 5 |
| 3 | Lean 4 export and checking for decided statements | 5 | 3 | 3 | 3 | 5 |
| 4 | Conjecture registry and counterexample search (exact and interval) | 5 | 4 | 3 | 3 | 5 |
| 5 | Interval arithmetic with outward rounding | 4 | 2 | 3 | 2 | 4 |
| 6 | Complex numbers and a rigorous ζ(s) | 4 | 2 | 4 | 4 | 4 |
| 7 | Integer sequence and recurrence discovery | 4 | 4 | 3 | 3 | 4 |
| 8 | Identity and inequality search between known functions | 4 | 4 | 4 | 4 | 4 |
| 9 | Proof search: rewriting, induction, cases, with Lean as the judge | 5 | 4 | 5 | 5 | 4 |
| 10 | Fair comparison with PySR, Operon, gplearn, AI Feynman, SINDy | 3 | 1 | 2 | 3 | 3 |

### 1. Exact arithmetic and typed statements

- **Problem.** All numbers are `Double`; nothing can be stated.
- **Motivation.** An identity, a recurrence or a theorem is a claim about exact values over a
  stated domain.
- **Implementation.** A new language beside `Expr`: integers, rationals, and named exact
  constants (π, e) as atoms; variables with a declared type (ℕ, ℤ, ℚ, ℝ, later ℂ) and
  assumptions (`x > 0`); statements `=`, `≤`, `<` with free variables read as universally
  quantified under the assumptions. A total conversion to `Expr` for numerical work. `Rational`
  from base is enough.
- **Benefit.** Every later part needs it.
- **Risks.** Two expression languages. Mitigation: the existing `Expr` stays the search
  language; the new one is the language of claims, with one conversion in each direction and
  round-trip tests.
- **Acceptance.** Parser and printer round-trip on random statements; conversion preserves
  values at random rational points exactly; checkpoint and existing output unchanged.
- **Experiments.** None beyond tests; it is infrastructure.

### 2. Exact normal forms with side conditions

- **Problem.** `Canonical` uses floating coefficients and relative cancellation.
- **Motivation.** Polynomial identity over ℚ is decidable by normal forms; rational-function
  identity too, away from zeros of denominators, which must be recorded as conditions.
- **Implementation.** Sparse multivariate polynomials with `Rational` coefficients; rational
  functions as reduced pairs (polynomial GCD); each transformation returns its result and the
  conditions it needed (`b ≠ 0`, `x > 0`).
- **Benefit.** True identity checking for that class; a new equality level that is a real proof
  for it.
- **Risks.** GCD of multivariate polynomials is slow on large inputs; cap sizes and say
  "undecided" rather than guess.
- **Acceptance.** Agreement with the floating canonical form on all existing tests where both
  apply; 10,000 random identities confirmed and 10,000 random near-identities (differing by a
  tiny exact amount) **rejected**, which the current code cannot do.
- **Experiments.** Timing on growing degree; comparison with the current `Canonical` on the
  algebra audit set.

### 3. Lean 4 export

- **Problem.** No formal verification.
- **Motivation.** A kernel-checked proof is the only acceptable meaning of "proved" here.
- **Implementation.** Export a statement as a Lean theorem over ℚ or ℝ with its hypotheses,
  try a fixed list of tactics (`ring`, `field_simp; ring`, `norm_num`, `positivity`,
  `nlinarith`, `polyrith` is out because it needs a network), compile, record the outcome,
  Lean and Mathlib versions, and `#print axioms`. Reject anything using `sorry` or axioms beyond
  the standard three. A written table of what each construct translates to.
- **Benefit.** First verified results.
- **Risks.** Mistranslation: a correct Lean proof of the wrong statement. Mitigation: the
  translation table, a printed Lean statement in every report for a human to read, and tests
  that known-false statements fail to compile.
- **Acceptance.** 50 textbook identities and inequalities proved; 50 false variants all
  rejected; reproducible on a clean checkout with a pinned toolchain.
- **Experiments.** Success rate and time for each tactic on the 100.

### 4. Conjecture registry and counterexample search

- **Problem.** No place to record a claim, its evidence and its status.
- **Implementation.** A registry file, one entry per claim, with every field the directive lists
  and a status from: observed, conjectured, refuted, symbolically derived, conditionally proved,
  formally verified. Counterexample search over exact rationals and integers, random and
  boundary values, and later with intervals. Status can only rise by a check that is recorded.
- **Acceptance.** Planted false statements refuted with an exact witness; true ones never refuted;
  no status change without its evidence attached.
- **Experiments.** Refutation rate on 200 random false statements against search budget.

### 5. Interval arithmetic

- **Problem.** No numerical result carries a bound.
- **Implementation.** Intervals of `Double` with outward rounding emulated by moving each bound
  one unit in the last place outward (base has no rounding-mode control); later rational
  intervals where speed allows. Extend each operator with an enclosure.
- **Acceptance.** For 10⁶ random expressions and boxes, the exact value (computed in rationals
  where possible, or at high precision) is always inside.
- **Risks.** Bounds that are correct but uselessly wide. Report width.

### 6. Complex numbers and rigorous ζ

- **Problem.** ζ is real-only and has no error bound.
- **Implementation.** Complex values in the claim language; ζ(s) by Euler–Maclaurin with an
  explicit remainder bound, evaluated in interval arithmetic; the functional equation and
  Riemann–Siegel Z(t) for the critical line. Arb would be the obvious choice but is a C library;
  the directive allows it, the zero-dependency rule does not. A pure Haskell version is slower
  and enough for checking known zeros to modest height.
- **Acceptance.** First 100 nontrivial zeros enclosed and matching published values; ζ(2), ζ(4)
  enclosed around π²/6, π⁴/90; existing `zeta` replaced only in the claim layer, not in the frozen
  search.
- **Risks.** This is a large piece of careful numerics; it is the gate for all RH work.

### 7. Sequences and recurrences

- **Problem.** No integer domain.
- **Implementation.** Find linear recurrences with polynomial coefficients from exact terms
  (exact linear algebra over ℚ), closed forms by the existing search over integer `n`, and check
  every proposal on terms not used to find it.
- **Acceptance.** Rediscover recurrences for 50 classical sequences (Fibonacci, Catalan, Motzkin,
  central binomials, Bell numbers fail on purpose since they are not holonomic) without seeing
  them during development.
- **Novelty.** Low for known sequences; the value is the pipeline.

### 8. Identity and inequality search

- **Problem.** Search is always "fit y".
- **Implementation.** Search for pairs or combinations of known functions that are equal or
  ordered on a domain, rank by simplicity and surprise, refute with item 4, decide with item 2,
  verify with item 3.
- **Risks.** Floods of trivial identities. Measure: share of outputs that survive refutation and
  are not consequences of earlier ones by normalisation.

### 9. Proof search

- **Problem.** No reasoning.
- **Implementation.** Start with what is decidable or nearly so: normal forms, induction for
  sums (`∑_{k≤n}` statements reduce to a polynomial identity in the step), case splits on signs,
  and Lean tactics as the final judge. Lemma generation from failed attempts later.
- **Risks.** The hardest item. An LLM may suggest steps, but nothing it writes counts until Lean
  accepts it.
- **Acceptance.** Proof completion rate on a fixed set of 100 summation identities and
  inequalities, written down before work starts.

### 10. Comparison with other systems

Still not done; tools are ready (`--export`, `--judge`). Needs Python, Julia and the packages,
with your permission. Lower here because version 4's new value is in statements, not in fitting.

## 4. The Riemann Hypothesis

What can honestly be built: tools to evaluate ζ and Z(t) with proven error bounds, to enclose
and count zeros up to a modest height (Turing's method), to check known identities and
equivalent forms numerically and, where Mathlib supports it, formally (Mathlib already has the
definition of ζ, its continuation and the functional equation, which should be reused rather than
re-proved). None of that approaches a proof of RH, and no amount of checked zeros could. RH is
best used as a demanding test of the numerical and formal layers, starting with results that are
already known.

Before any of this, item 6 is required: today TypedGP cannot compute ζ at a single complex point.

## 5. Phased plan

Each phase ends with its acceptance criteria met, tests at least as many as before, the frozen
search output unchanged, and an entry in the registry.

| Phase | Content | Acceptance, in short |
|---|---|---|
| 0 | This audit | **your review** |
| 1 | Items 1, 2, 5: exact numbers, typed statements with assumptions, exact normal forms, intervals | round trips; near-identities rejected; enclosures always hold |
| 2 | Item 4: registry and counterexample search; statuses and evidence | planted false claims refuted, true ones never |
| 3 | Item 3: Lean export and checking, axiom audit | 50 true proved, 50 false rejected, reproducible on a clean machine |
| 4 | Item 7, then 8: sequences, recurrences, identity and inequality search, feeding phases 2 and 3 | rediscovery on held-out classics; share of non-trivial verified outputs reported |
| 5 | Item 9: proof search for sums, induction, cases | completion rate on a fixed set |
| 6 | Item 6: complex numbers, rigorous ζ and Z(t) | first 100 zeros enclosed |
| 7 | Riemann module on known results, Mathlib reuse | listed known results checked |
| 8 | Item 10 and comparison with theorem-proving baselines | protocol in `SOTA_COMPARISON_REPORT.md` |
| 9–10 | Independent reproduction, documents the directive lists, release | someone else reproduces it |

The twelve documents in section 21 of the directive will be created as their phases start,
not all at once, so that none of them describes something that does not exist yet.

## 6. Risks

| Risk | Guard |
|---|---|
| Version 4 code changes the frozen search | new modules only; output compared with the frozen program after every phase |
| A Lean proof of the wrong statement | translation table; Lean statement shown to the reader; false variants must fail |
| Many trivial "discoveries" | count only what survives refutation and normalisation; report the rest as such |
| Dependencies creep in | Lean, Python and CAS stay outside, behind files; the Haskell core keeps base only |
| Claims of novelty | the status "potentially novel" only after a recorded literature search; never "novel" without outside review |
| Scope | phases 1 to 3 are a complete, useful result on their own |
