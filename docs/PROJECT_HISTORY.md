# TypedGP from version 1 to today: everything built, why, and what came of it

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

*Written on 27 December 2026, after phase 8 of version 4.*

This is the full story of the project. For every part it gives four things: **what** was built,
**why**, the **result** that was measured, and what it **led to**. Parts that did not work are
included, because they explain many later decisions. Numbers come from the project's own records,
which are linked at the end of each chapter.

## Contents

1. [The project in one page](#1-the-project-in-one-page)
2. [Words used here](#2-words-used-here)
3. [Version 1: evolve formulas](#3-version-1-evolve-formulas)
4. [Version 2: solve the numbers, evolve the shape](#4-version-2-solve-the-numbers-evolve-the-shape)
5. [Version 3: find the law, not just a close fit](#5-version-3-find-the-law-not-just-a-close-fit)
6. [Version 4: from formulas to proofs](#6-version-4-from-formulas-to-proofs)
7. [All results side by side](#7-all-results-side-by-side)
8. [What did not work](#8-what-did-not-work)
9. [Mistakes that taught something](#9-mistakes-that-taught-something)
10. [Where this leads](#10-where-this-leads)
11. [What may and may not be claimed](#11-what-may-and-may-not-be-claimed)

---

## 1. The project in one page

You give TypedGP a table of numbers, and it gives you the formula that made them. That is called
*symbolic regression*. Since version 4 it can also state mathematical claims exactly, look for
counterexamples, prove claims, and have an independent program check the proofs.

| Version | The question it answered | The key idea | Headline result |
|---|---|---|---|
| **1** | Can evolution find a formula? | breed and mutate formula trees | close fit in 64% of runs on 9 basic problems, the exact law in 33% |
| **2** | Why are the numbers in it wrong? | calculate the numbers, evolve only the shape | exact law 33% → **92%** on the same problems; 16% → **36%** on 22 problems it was not developed on; about 3 times faster |
| **3** | Is it the law, or a look-alike? | regression through outer functions, and levels of equality | on 50 physics equations never run before: law found 45% → **59%** |
| **4** | Can we *know* something is true? | exact statements, counterexamples, proofs, Lean | 96 of 100 claims proved, 0 of 20 false ones; 148 machine-found statements verified by Lean; the first 100 zeros of ζ proved complete. Against other programs: far better than gplearn, faster than PySR, not shown to be better than it |

| Size | Version 1 | Version 2 | Version 3 | Version 4 now |
|---|---:|---:|---:|---:|
| Library modules | 23 | 31 | 56 | **79** |
| Test assertions | 786 | 904 | 1,095 | **1,231** |

**Rules that never changed:**

| Rule | Why |
|---|---|
| Only Haskell's `base` library, no other dependency | anyone can build it, and it will still build in ten years |
| Same seed, same answer, on any number of cores | a result that cannot be repeated cannot be checked |
| No crash can be reached (no partial functions), warnings are errors | a search tries strange formulas all day |
| Every claimed improvement is measured, and failures are published | otherwise it is guessing |

---

## 2. Words used here

| Word | Meaning |
|---|---|
| **Close fit**, *recovery* | the error on fresh, noise-free data is under 5% of the target's spread |
| **Exact** (versions 1, 2) | error under one in a million: in practice, the law itself |
| **Finds the law** (version 3 on) | equal to the true formula, by algebra or in value inside and outside the data's range |
| **Right structure** | equal to the law once its constants are refitted: the fair measure with noise |
| **Blind test** | problems written down in advance and run once, after the program is frozen |
| **p** | how likely a difference this large would be by luck alone; under 0.05 is the usual bar, and lower when many things are compared |
| **Null result** | measured, and no effect was seen |

---

## 3. Version 1: evolve formulas

*August to September 2026.* The aim: a complete, readable engine for evolving formulas, and an honest
way to measure it.

### 3.1 The foundation

**Formulas as trees.** Numbers, variables, `+ − × ÷ ^`, and `sin cos exp log sqrt tanh abs gamma
zeta`.
- *Why:* a tree can be cut, joined and simplified, and the compiler checks that every operator is
  handled almost everywhere.
- *Led to:* everything. Version 4's claims are deliberately a **second** language, because this one
  holds approximate numbers.

**Protected arithmetic.** Dividing by zero gives 1, `log` uses the size of its input, and results
stay within ±10¹².
- *Why:* random formulas break the rules constantly, and one crash or infinity would end the search.
- *Cost:* the search can no longer tell a real value from a rescued one.
- *Led to:* the domain checks (3.5), and in the end exact arithmetic in version 4.

**The evolution loop.** 500 random formulas compete; the winners are combined, mutated and trimmed
for 80 generations. Longer formulas pay a small penalty.

**Its own test suite and benchmark.** Nine families of laws, with clean, noisy, irrelevant-column and
corrupted versions.
- *Why:* the first demo, `2x + sin(y)`, was solved 10 times out of 10 by luck in the first
  generation. It measured the starting population, not the search.
- *Result:* the first honest picture. Power laws 100%, but `(2x+1)/(x+3)` only 5%.
- *Lesson:* **use 20 seeds, not 3.** Three seeds were wrong by 20 to 30 points.

### 3.2 Tuning the constants

**What:** the best formulas get their numbers adjusted (Nelder–Mead) every five generations.
**Why:** evolution found the shape of `4x^1.7` but never the numbers.

| | Without | With |
|---|---|---|
| Close fits, all problems | 55.0% | 58.9% (could be luck, p = 0.46) |
| Error on the polynomial | 0.0174 | **0.0045** |
| Its error outside the data | 0.1439 | **0.0080** |

**Led to:** the main idea of version 2. If adjusting numbers helps, *calculating* them should help more.

### 3.3 Finding rhythms first

**What:** before the search starts, a frequency analysis of the data suggests multipliers for `sin` and
`cos`. **Why:** a wrong frequency cannot be repaired step by step, because every nearby frequency looks
worse.

| Problem | Off | On |
|---|---|---|
| `2 sin(3x + 0.5)` | 35% | **100%** (p = 0.00001) |
| three problems without a clear rhythm | | no significant change, as it should be |

**The clearest single success of version 1**, still on by default. A prediction written beforehand was
half wrong: on one problem it "found" a rhythm that was not there, without measurable harm.

### 3.4 Other ways to choose parents

| Built | Idea | Result | Decision |
|---|---|---|---|
| **Lexicase selection** | judge a formula case by case, so specialists survive | 35% → **95%** on `x1·x2 + sin(x3)`; nothing overall (p = 0.33); up to 40 times slower | option, off |
| Lexicase for the elite as well | make the two consistent | nothing (p = 0.85) | off |
| **Age-fitness** | protect young formulas from old ones | nothing overall (p = 0.75), 3 to 13 times slower | option, off |
| **Pareto selection** | keep the best formula of every size | basis for the "accuracy against size" list | option |
| **Hoist mutation** | replace a formula by a part of itself | 41% → 54%, not settled (p = 0.11) | on, at 10% |

**Led to:** the discovery in 3.7.

### 3.5 Knowing when a formula breaks the rules

**What:** a second evaluator that reports where ordinary mathematics has no value. **Why:** 75% of the
values behind the best formulas for one problem came from rescued arithmetic. Punishing this during the
search did nothing (p = 0.46), so the penalty is off. **Led to:** warnings in version 2, formulas valid
by construction in version 3, and definedness conditions on every proof in version 4.

### 3.6 Meaning of powers, derivatives, sums

- **Powers.** `(−0.6)^y` used to jump at every whole `y`. Now `x^p` always means `|x|^p`. The
  prediction that no result would change was **wrong** (single results moved, the total did not:
  p = 0.89), and the old tables are labelled.
- **Exact derivatives** of any formula, as formulas, checked against numerical ones. It answers
  "I cannot" for `gamma` and `zeta` rather than guess.
- **Finite sums** inside formulas (`Σ`), off by default.
- *Led to:* derivative checks in the audits, and sums as provable objects in version 4.

### 3.7 The most important finding of version 1

Three experiments showed better formulas and an unchanged success rate. The reason: **the success rate
counted look-alikes.** On `exp(sin(x²))`, both methods "succeeded" 14 times of 20. One had found the law
14 times. The other had found it 10 times and produced 4 long imitations.

An `exact` column was added. It shaped everything after it: version 2 was built to raise it, and
version 3 to define properly what "the law" means.

### 3.8 Robust errors, and speed

- With 5% corrupted rows, the usual squared error gives 5% success, absolute error **53%**, Huber 52%.
  Absolute error had been there all along; nobody had measured it.
- Parallel scoring had not been parallel at all: the work was thrown away before other cores reached it.
  Fixed. A faster way to draw parents gave 1.3 times. Compiling formulas to closures was correct, not
  faster, and removed.

**Where version 1 stood:** close in 64% of runs, exact in 33%, 786 tests.

*Records: [experiments-v1.md](experiments-v1.md), [performance-notes.md](performance-notes.md), and the seven `phase…` design notes.*

---

## 4. Version 2: solve the numbers, evolve the shape

*24 and 25 December 2026.* The work began with an audit, which found 10 confirmed defects (two more turned
up later) and one main weakness: **evolution was searching for numbers that can simply be calculated.**

### 4.1 Defects fixed first

| Defect | Why it mattered |
|---|---|
| One invalid number in the target made *every* formula look perfect | the program reported "solved" for nonsense |
| Resuming a run trained on the rows kept for testing | the honest error was no longer honest |
| The same law succeeded or failed depending on metres or millimetres | results depended on units |
| The two protected formulas were nearly always the same one | wasted work |
| Winners could rely on the logarithm of negative numbers, silently | anyone copying the formula would get errors |

All 12 were fixed, or, in the last case, are now reported. Resumed runs now end exactly like unbroken ones.

### 4.2 The new engine, part by part

| Part | What it does | Why | Measured effect when switched off |
|---|---|---|---|
| **Linear scaling** | the best scale and offset of every formula are calculated directly | only the shape is worth searching | exact on core 91.7% → **77.8%**: real |
| **Stepwise rival** | a few formulas built by regression alone join the finalists | sine waves imitated plain polynomials | exact on Livermore 36.4% → **26.6%**: real |
| **Final polish** | the best formulas of every size are refined once more | the winner used to be whatever won last | 36.4% → **25.9%**: real, mostly the stepwise rival |
| **Description length** | a longer formula wins only if the data pay for its length | a fixed size penalty ignores how much data there is | 36.4% → 30.5%: suggestive |
| **Regression inside the search** | coefficients by least squares, inner constants by Levenberg–Marquardt | replaces trial and error | no change in accuracy, but **half the time** |
| **Relative error** | error measured in units of the target's spread | fixes the units defect | small, not significant |
| **Cancellation limit** | refuses formulas such as `1.275e6 − 1.275e6·sin(…)` | they fit and say nothing | none; kept for readable answers |
| **Growing a missing term** | looks for the term that explains what is left over | a formula may lack just one piece | none |
| **Distinct elites** | never keep two copies | fixes a defect | none |

Two of these parts are proved useful, one is suggestive, and several showed no effect. All of that was
published.

### 4.3 Around the engine

- **Column-wise evaluation:** a formula is computed for all rows at once. **3.7 times faster on one core,
  with bit-identical results.** The best front of formulas is found by sorting: 28.5 s → 0.7 s with 4,000
  formulas.
- **Canonical form:** `x(x+2) − x` and `x + x²` are recognised as the same. *Led to* version 3's levels of
  equality and version 4's exact normal form.
- **Consensus** (`--consensus K`): search K times, group equal laws, and show where rivals disagree.
  *Why:* one run says nothing about the next. *Led to* version 3's trust study; version 4's comparison uses
  it for the longer time limits.
- **`--engine classic`** still gives version 1.

### 4.4 Results

20 seeds each, version 1 → version 2, clean data:

| Problems | Close fit | Exact law |
|---|---|---|
| Core, 9 (used in development) | 64% → 100% | 33% → **92%** |
| Extended, 28 (partly seen) | 31% → 77% | 11% → **38%** |
| Livermore, 22 (**run once, on the final engine**) | 66% → 99% | 16% → **36%** |

| Core problems with | Close fit |
|---|---|
| 5% noise | 64% → 99% |
| useless extra columns | 54% → 100% |
| 5% corrupted rows and absolute error | 54% → 93% |

**What it led to.** On Livermore the formula was *close* in 99% of runs and *right* in 36%. Closing that
gap became version 3.

*Records: [v2-audit.md](v2-audit.md), [v2-design.md](v2-design.md), [v2-results.md](v2-results.md).*

---

## 5. Version 3: find the law, not just a close fit

*25 December 2026.* A second audit found the pattern in the misses. Most were laws with **one outer function
around a simple sum**: a reciprocal, a root, an exponential. It also found that no unseen test problems were
left. So 50 physics equations from a published list were written down **before** any code, with targets.

### 5.1 The five changes to the engine

| Change | What | Why | Result |
|---|---|---|---|
| **Levels of equality** | identical, same form, equal as fractions, equal by trigonometry, equal in value, same structure, different | without it nobody could tell a law from a look-alike | every later number is stated this way |
| **Links** | regression on `1/y`, `y²`, `log y` and ratios, then undone | reaches laws hidden inside one outer function | **the gain of version 3**: without it, 66% → 38% |
| **Valid by construction** | reported formulas should be defined on their own data | version 2 reported `6·log(x)` for negative `x` | 5 violations in 1,960 runs; the target was none |
| **Constants with evidence** | an interval for each, and which simple values fit | is `1.0012` really 1? | shown in the report, never replaced silently |
| **Rival explanations** | formulas the data cannot tell apart, and where to measure next | a law can be undecided | shown in the report |

An uncomfortable finding: on the extended problems, switching evolution **off** changed little (66% → 62%). (The version 5
audit corrects this: on 50 other equations, evolution added 22 points.)
Regression now does most of the work.

### 5.2 The blind test

Run once, after freezing the engine, 10 seeds each:

| 50 unseen physics equations | Version 2 | Version 3 |
|---|---|---|
| Finds the law | 44.6% | **58.6%** (+14.0; 95% interval 6.4 to 22.8; p = 0.001) |
| Right structure, 5% noise | 41.8% | **49.4%** |
| Close fit | 61% | **77%** |

- **The target was +20 points, so it was missed**, and reported as missed.
- 16 of the 50 laws were never found, among them most with `√(1 − v²/c²)` inside something larger.
- On problems seen in development the gain looked like 28 and 42 points. *That difference is the reason for
  blind tests.*
- On pure noise, version 2 always invented a formula (40 of 40). Version 3 never did (**0 of 40**).

**After this the default engine was frozen.** Everything since is a separate option, so these numbers stay
true.

### 5.3 New kinds of laws (options)

| Built | What it does | On unseen problems | Limit |
|---|---|---|---|
| **Units** (`--units`) | only laws with correct physical units can win | clean: 64% → **100%** on 16 laws (p = 0.004) | no significant gain with noise, and fewer close fits |
| **Corners and jumps** (`--pieces`) | tax brackets, thresholds, limits | clean: 0% → **94%** (p = 0.008) | 29% with noise |
| **Differential equations** (`--ode`) | the rule of change behind a time series | right terms in 100% of runs at 0 and 1% noise, 72% at 5% | terms outside its library cannot be found |
| **Fields** (`--pde`) | the same in space and time | 100% at 1% noise, 83% at 5% | 50% on exact data: tiny false terms |
| **Conserved quantities** | what stays constant over time | right on most exact data | with noise, often an imitation |

*Why:* many real laws are not one smooth formula of the inputs.

### 5.4 How far to trust an answer

- **`--study`** repeats the search about 36 times on changed data and writes a report. When the same form came
  back at least 90% of the time, it was right in **21 of 23** cases. Below 50%, in 12 of 34.
- **`--nested-cv`** also tests the choice of settings.
- **Mathematical audit:** 197,220 checks of the simplifier with no failure, and 70,090 of the derivatives
  with no failure. One known inaccuracy, `zeta` between −7 and −4, was left in place on purpose, because
  fixing it would change the measured engine.

### 5.5 Four popular ideas that did not help

Adaptive operators, keeping the best of every kind (MAP-Elites), semantic crossover, and a neural network that
guides the search. The network was written in plain Haskell and trained on 12,000 random formulas. In two runs
it scored 40.4% → 46.5% and then, with new seeds, 40.6% → 40.9%: **the first gain was luck.** All are off.

**What it led to.** The audit for version 4 found the ceiling of all this work. Even when TypedGP says "equal in
value", that is a check on some points. Its algebra accepted 9,080 of 9,713 statements that were slightly
false. It could fit, but it could not *know*.

*Records: [V3_AUDIT.md](V3_AUDIT.md), [V3_ROADMAP.md](V3_ROADMAP.md), [v3-results.md](v3-results.md), [STRUCTURAL_DISCOVERY_REPORT.md](STRUCTURAL_DISCOVERY_REPORT.md), [MATHEMATICAL_CORRECTNESS_REPORT.md](MATHEMATICAL_CORRECTNESS_REPORT.md).*

---

## 6. Version 4: from formulas to proofs

*25 December 2026 to now.* A second system beside the frozen search, 23 modules in `src/TypedGP/Exact/`. After
every phase, the search was checked to give identical output. [V4_REPORT.md](V4_REPORT.md) covers this version in
more detail.

```
 phase 1        phase 2            phase 3          phase 4            phase 5
 say it    ──>  try to break  ──>  let Lean   ──>   find new     ──>   prove it
 exactly        it                 judge            statements         ourselves
                                                                          │
 phase 8                           phase 7                             phase 6
 compare with          <──         known results    <──                ζ with proven
 other programs                    about ζ, primes                     error bounds
```

### Phase 0: audit
Ten questions about version 3, no code. **Finding:** no exact numbers, no statements, no proofs, no complex
numbers. **Led to:** a plan with a written target for each phase.

### Phase 1: exact claims
- **What:** a language for claims such as `forall x : real. x /= 1 => (x^2 − 1)/(x − 1) = x + 1`, with exact
  fractions, types and assumptions; one normal form for equal expressions; and intervals that always contain the
  true value.
- **Why:** 1/3 stored as 0.3333 cannot support a proof. A proof must also say where both sides exist.
- **Result:** 9,952 of 9,952 true identities proved; **0 of 9,713** near-misses accepted; 981,484 of 981,484
  intervals correct.
- **Led to:** every later phase.

### Phase 2: conjectures and counterexamples
- **What:** a registry of claims with all their evidence, and a search for values that break a claim.
- **Why:** trying hard to refute a claim is the cheapest honest test. And a status should be *earned*: nobody can
  type "proved" into the file, because an audit replays the evidence.
- **Result:** 200 of 200 false claims broken within 1,000 values; 0 of 200 true ones; 1,194 of 1,194 forged records
  caught.
- **Led to:** the filter for phase 4's discoveries.

### Phase 3: Lean as an independent judge
- **What:** claims are translated into Lean 4, a proof checker used by mathematicians, with its library Mathlib.
- **Why:** nobody should have to trust TypedGP's own word.
- **Result:** 50 of 50 textbook claims proved, 0 of 50 false ones. The tactics were improved on these same claims (44,
  49, then 50), so this is a fit and not a blind result. On unseen statements they prove 53%.
- **Led to:** the status *formally verified*.

### Phase 4: finding statements
- **What:** guess the rule behind a sequence of numbers, and search small expressions for identities and
  inequalities.
- **Why:** up to here, a person had to supply every claim.
- **Result:** the rule found for **40 of 40** held-out sequences, and nothing invented for the 10 that have none. Of
  3,267 candidate statements, 277 survived all filters and Lean verified **148**. They are textbook facts, not new
  ones.
- **Led to:** a supply of open claims, and the need for stronger proofs.

### Phase 5: proof search
- **What:** TypedGP writes proofs itself: exact decisions in one variable, cases, certificates that are multiplied out
  again before they are believed, induction for sums and products, and closed forms that are guessed and then proved.
- **Why:** Lean's fixed tactics fail on most statements with sums.
- **Result:** **96 of 100** claims in 1.5 s, **0 of 20** false ones. Lean alone proves 54 of the same 100. One author
  wrote both the claims and the methods, so the set is not blind.
- **Led to:** an open task: turning the other 42 proofs into Lean proofs.

### Phase 6: the zeta function with proven errors
- **What:** complex numbers with guaranteed error bounds, using whole numbers only; ζ(s) at any point; and its zeros,
  found and counted.
- **Why:** ζ is the function of the Riemann Hypothesis and a hard test: here an unproven digit is worth nothing.
- **Result:** the first **100 zeros** enclosed to 12 digits. A separate count proves that there are no others up to
  height 236.89. All 100 agree with the published table. 48 seconds.
- **Led to:** phase 7.

### Phase 7: known results about ζ and the primes
- **What:** 18 known results, listed before the code, each checked and labelled with what the check rests on. `zeta`
  joined the claim language and the Lean translation.
- **Why:** before looking for anything unknown, a tool must get the known right.
- **Result:** 18 of 18 passed. Lean confirmed 14 of 14 general statements and proved 10 of 12 ζ claims, 0 of 5 false
  ones. Two bugs in the generated Lean text were fixed between two runs.
- **Led to:** a trusted base for work on ζ. **It says nothing about whether the Riemann Hypothesis is true.**

### Phase 8: comparison with other programs
- **What:** TypedGP against **PySR** 2.7.3 and **gplearn** 0.4.3, two established Python programs.
- **Why:** every number so far compares TypedGP with *itself*. That is a weak standard.
- **How it was kept fair:**
  - 50 physics equations TypedGP had never been run on: the second half of the published list, in its order.
  - The same tables, one core each, and the same 5, 30 or 300 seconds.
  - The default settings of each program, and the settings its authors recommend.
  - One judge for all. The rules and the scoring were fixed, with checksums, before any program saw the problems.
- **Result:** the right structure, clean and noisy tables together, recommended settings:

  | Time per table | TypedGP | PySR | gplearn |
  |---|---:|---:|---:|
  | 5 s | **67%** | 40.5% | 4% |
  | 30 s | **70%** | 65% | 16% |
  | 300 s | **75%** | 59% | 27% |

- **The catch:** the lead over PySR at 300 seconds depends on the judge. It forgives a leftover constant, which is
  TypedGP's usual flaw, and not a leftover small term, which is PySR's. Forgiving both, the lead falls from 16 to 7 points
  and could be chance. Forgiving neither, PySR leads by 14.
- **So:** TypedGP is quicker to an answer on clean tables (a second judge does not confirm it with noise), and it is **not** shown to be better than PySR.
- **Found on the way:** one TypedGP search normally takes 3 seconds, but in rare cases 2 minutes, when `zeta` gets into
  the formulas.
- **Leads to:** three clear repairs for a next version: the leftover constant, more digits, and no `zeta` unless asked for.

---

## 7. All results side by side

**Finding formulas**

| Test | Version 1 | Version 2 | Version 3 |
|---|---|---|---|
| Core, 9 problems, law | 33% | 92% | 98% |
| Extended, 28 problems, law | 11% | 38% | 66% |
| Livermore, 22 problems, law | 16% | 36% | 77% |
| **50 unseen physics equations, law** | not run | 45% | **59%** |
| the same with 5% noise, right structure | not run | 42% | **49%** |
| Pure noise, invents a formula | not run | 40 of 40 | **0 of 40** |

Version 1 and 2 use the "exact" measure and 20 seeds; version 3, and the unseen equations for version 2, use
"finds the law" and 10 seeds. The first three rows were seen during development of version 3 and flatter it.
The bold rows are the fair ones.

**Statements and proofs (version 4)**

| Test | Right | Wrong |
|---|---|---|
| Exact identities (phase 1) | 9,952 of 9,952 | 0 of 9,713 |
| Refuting false claims (phase 2) | 200 of 200 | 0 of 200 true ones refuted |
| Lean, textbook claims (phase 3) | 50 of 50 | 0 of 50 |
| Rules of sequences (phase 4) | 40 of 40 | 0 of 10 |
| Found statements that Lean verified (phase 4) | 148 of 277 | |
| Proof search (phase 5) | 96 of 100 | 0 of 20 |
| Zeros of ζ (phase 6) | 100 of 100, complete | |
| Known results (phase 7) | 18 of 18 | |

**Against other programs (version 4, phase 8):** see [phase 8](#phase-8-comparison-with-other-programs).

About the version 4 table:

"Wrong" counts false statements accepted, unless the cell says otherwise. In the acceptance runs, **no false claim was ever proved and no
true one refuted.** Later the version 5 audit found false claims with huge numbers that `--check` accepts: [V5_AUDIT.md](V5_AUDIT.md).

---

## 8. What did not work

| Idea | Version | What happened |
|---|---|---|
| Penalty for undefined values | 1 | no effect |
| Lexicase for the elite; age-fitness | 1 | no effect, and age-fitness is much slower |
| Compiling formulas to closures | 1 | correct, not faster, removed |
| Islands of separate populations | 2 | not more accurate, removed |
| Growing terms at every step | 2 | 60% slower, no gain |
| Adaptive operators, MAP-Elites, semantic crossover | 3 | no gain; together slightly worse |
| Neural guide | 3 | first gain was luck |
| Units on noisy data | 3 | planned improvement failed |
| PySR's `turbo` option in the comparison | 4 | takes minutes to compile here, left out |

**The pattern:** clever changes to *evolution* rarely helped. What helped was *calculating* what can be calculated
(constants, scales, outer functions, frequencies) and *defining* success properly.

---

## 9. Mistakes that taught something

1. **Three seeds are not evidence** (version 1). Results were wrong by up to 30 points. Since then the main tests use 10 to 20 seeds
   (phase 8 has only 1 or 2, but 50 problems), and statistics are done by problem.
2. **A success rate can hide the truth** (version 1). It counted imitations as discoveries.
3. **A convincing explanation can be wrong** (version 1). "Lexicase hurts nested formulas" was really an effect of the
   elite, found by switching the elite off.
4. **"It only runs once" is not "it is cheap"** (version 2). One step took 95% of large runs.
5. **Development numbers flatter** (version 3). They promised 28 to 42 points; the blind test gave 14.
6. **The checker needs checking** (version 4). Lean silently stopped after 29 claims, and only counting its messages
   showed it.
7. **A judge can favour its author without anyone intending it** (version 4). Reading the other program's misses by hand
   showed that the lead over PySR rests on one rule.
8. **Read the code before believing the test** (version 4). A step in the induction was not valid in every case. It
   was found by reading, before the acceptance run.

---

## 10. Where this leads

### Next
| Step | Why |
|---|---|
| Phase 9: someone else repeats the results | the author's own word is not enough |
| Phase 10: release, with its remaining documents | something others can use and cite |

### Improvements the results point to
| Weakness found | Likely next work |
|---|---|
| 16 blind laws never found, such as roots inside larger formulas | combine links: an outer function around a product |
| A useless constant at the end of noisy answers, and only four digits printed | drop it when the data do not support it; print more digits |
| The judge treats two similar flaws differently | write a fairer one before the next comparison |
| Noise removes most of the gain from units and corners | build the noise into those methods |
| `zeta` can slow a search 40 times, and is inaccurate between −7 and −4 | repair both, then measure on new problems |
| 42 proofs rest on TypedGP alone | translate its certificates into Lean, since they already list the exact numbers needed |
| Lean's fixed tactics miss easy facts | more lemmas, tested on new claims |
| Every test set is now used up | write new ones before changing the engine |

### The long direction
The two halves can be joined. The search finds a formula in data, the exact layer states what it implies, the
counterexample search attacks it, and Lean confirms what survives. That is a small version of how a scientist works:
**observe, guess, try to break it, prove it.** Each link exists now. The chain from a data table to a verified statement
has not been built.

**What it could be useful for:** laws from measurements in physics and engineering, checking formulas in papers,
teaching what separates a fit from a proof, and testing other symbolic regression programs with the same judge.

**What it will not do:** prove the Riemann Hypothesis or replace mathematicians. Nothing measured here points that way.

---

## 11. What may and may not be claimed

| You may say | You may not say |
|---|---|
| It finds the law in 59% of runs on 50 physics equations it had not been run on | it finds 59% of all laws |
| It is much better than its own earlier versions | it is better than PySR |
| It is far better than gplearn, and better than PySR when each has 5 seconds, on 50 physics equations | it is the best symbolic regression program |
| It proved 96 of 100 claims in a fixed set and no false one | it can prove 96% of mathematics |
| Lean verified 148 statements that it found | it discovered new mathematics |
| It proved that the first 100 zeros of ζ are complete up to height 236.89 | it made progress on the Riemann Hypothesis |

Most test problems were chosen by the author of the program, and everything ran on one laptop. No independent person has
repeated the results yet.

*Commands to repeat every result: [REPRODUCE.md](REPRODUCE.md). Every experiment with its settings:
[experiments/registry.json](../experiments/registry.json).*
