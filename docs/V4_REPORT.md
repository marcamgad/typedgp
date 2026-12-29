# TypedGP version 4: what was built, what happened, and the results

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

*Phases 0 to 8, 25 to 27 December 2026.* This is the whole story in one place. Each section
links to the document with the full detail, and every number comes from a run recorded in
[experiments/registry.json](../experiments/registry.json).

**Contents:** [1 In short](#1-in-short) · [2 The idea](#2-the-idea) · [3 The rules](#3-the-rules-we-worked-by) ·
[4 The parts](#4-the-parts) · [5 Phase by phase](#5-phase-by-phase) ·
[6 Comparison with PySR and gplearn](#6-phase-8-comparison-with-pysr-and-gplearn) ·
[7 Everything that went wrong](#7-everything-that-went-wrong) · [8 Limits](#8-limits-what-you-may-not-claim) ·
[9 What is not done](#9-what-is-not-done) · [10 Commands](#10-every-command) · [11 Files](#11-every-file)

## 1. In short

Up to version 3, TypedGP did one thing: give it a table of numbers, and it finds a formula.
Version 4 adds a second half that works with **statements** such as "for every n, this sum
equals that polynomial". It can write them exactly, try to break them, prove them, have an
independent program check the proof, and look for new ones.

| Phase | Built | Main result |
|---|---|---|
| 0 | Audit of version 3 | It had no exact numbers, no statements, no proofs, no complex numbers |
| 1 | Exact claims, normal forms, intervals | 9,952 of 9,952 identities proved; 0 of 9,713 near-misses accepted (version 3's check accepted 9,080) |
| 2 | Conjecture registry, counterexample search | 200 of 200 false claims refuted, 0 of 200 true ones; 1,194 of 1,194 forged records caught |
| 3 | Lean 4 as an independent judge | 50 of 50 textbook claims proved, 0 of 50 false ones |
| 4 | Finding recurrences, identities, inequalities | 40 of 40 recurrences on held-out sequences; 277 statements found, 148 verified by Lean |
| 5 | Proof search | 96 of 100 claims proved in 1.5 s, 0 of 20 false ones |
| 6 | ζ(s) with proven error bounds | the first 100 zeros of ζ enclosed, and proved to be all of them up to height 236.89 |
| 7 | Known results about ζ and primes | 18 of 18 checked; 14 of 14 statements confirmed in Lean; 10 of 12 ζ claims proved there |
| 8 | Comparison with PySR and gplearn | far better than gplearn; better than PySR with 5 seconds, level with it at 30; at 300 seconds the order depends on how strictly the answers are judged |

Size: 23 new modules, about 6,400 lines of Haskell; the package has 79 modules and 1,231 test
assertions, passing on GHC 9.10.3 and 9.8.4. It still depends on nothing but `base`. **The
formula search did not change**: its output is identical to the frozen version 3 on all six
check suites, tested after every phase.

What version 4 is **not**: it did not discover new mathematics, and nothing in it is a step
towards proving the Riemann Hypothesis.

## 2. The idea

A formula search works with approximate numbers, and "very close" is good enough. For a
mathematical statement, "very close" means nothing: `(a+b)² = a² + 2.0000000000001ab + b²` is
false. So version 4 is a separate layer beside the search, in which numbers are exact and every
answer says how it was reached:

```
            table of numbers ──> formula search (version 3, frozen)

  you, or the search for           ┌─ counterexample ──> REFUTED
  recurrences and identities ──> claim ─ exact proof ──> SYMBOLICALLY DERIVED
                                   └─ Lean proof ─────> FORMALLY VERIFIED
                                        nothing found ─> CONJECTURED
```

Five different things are never mixed up: a formula that **fits**, a claim that **survived a
search**, a claim **proved by TypedGP's exact arithmetic**, a claim **proved in Lean**, and a
statement that **says what you meant**. Only a person can judge the last one.

## 3. The rules we worked by

1. The target of each phase was written down before its code ([V4_AUDIT.md](V4_AUDIT.md), section 3).
2. Test sets were written before the method they test, and any leak is disclosed.
3. A false claim that gets proved, or a true one that gets refuted, fails the phase.
4. The frozen search must give identical output after every phase.
5. Failures are reported with the results.
6. No dependencies: Lean, PySR and gplearn stay outside, and TypedGP builds and tests without them.

## 4. The parts

All in `src/TypedGP/Exact/`.

| Module | Lines | Phase | Job |
|---|---:|---|---|
| `Term` | 531 | 1 | the language of claims: reading, writing, exact values |
| `Poly` | 145 | 1 | polynomials with exact fractions as coefficients |
| `Normal` | 289 | 1 | one standard form for equal expressions, and where they are defined |
| `Interval` | 175 | 1 | number ranges that contain the true value |
| `Check` | 152 | 1 | proved, false, or not decided |
| `Decide` | 78 | 2 | a claim at a single point |
| `Search` | 283 | 2 | looks for counterexamples |
| `Registry` | 469 | 2 | claims, their status, and the evidence |
| `Json` | 138 | 2 | the registry's file format |
| `Lean` | 579 | 3 | claims as Lean theorems, and running Lean |
| `Textbook` | 125 | 3 | the 50 true and 50 false test claims |
| `Recurrence` | 360 | 4 | guesses the rule of a sequence |
| `Classics` | 230 | 4 | the 50 test sequences |
| `Discover` | 372 | 4 | searches for identities and inequalities |
| `Prove` | 737 | 5 | the proof search |
| `Univariate` | 258 | 5 | exact decisions in one variable (Sturm sequences) |
| `ProofSet` | 175 | 5 | the 100 true and 20 false test claims |
| `Ball` | 442 | 6 | real numbers with error bounds, on whole numbers only |
| `Complex` | 126 | 6 | the same for complex numbers |
| `Zeta` | 342 | 6 | ζ, log Γ, θ, Z, zeros and counting them |
| `ZetaZeros` | 42 | 6 | the published zeros, for comparison only |
| `BallEval` | 92 | 7 | decides comparisons too close for ordinary numbers |
| `Riemann` | 257 | 7 | the 18 known results and their checks |

## 5. Phase by phase

### Phase 0: audit

[V4_AUDIT.md](V4_AUDIT.md) answered ten questions about version 3 and changed no code. The main
finding: TypedGP fits formulas to approximate numbers. It could not hold 1/3 exactly, write a
statement, prove anything, or compute ζ at a single complex point. The audit ranked ten
improvements and fixed the target of every phase.

### Phase 1: exact claims

[MATHEMATICAL_FOUNDATIONS.md](MATHEMATICAL_FOUNDATIONS.md)

A claim has variables with types (`nat`, `int`, `rat`, `real`), assumptions, and a relation.
Numbers are exact fractions. Each answer is *proved*, *false* or *not decided*, and a proof lists
where the two sides must be defined:

```
typedgp --check "forall x : real. (x^2 - 1)/(x - 1) = x + 1"
Proved (normal form), wherever these hold:
  x - 1 /= 0
```

Two expressions are equal exactly when their cross-multiplied polynomials are the same.
Functions such as `sin(u)` are treated as unknowns with a few safe rules, so the method is never
wrong but does not decide everything.

| Test | Result |
|---|---|
| Random identities proved | 9,952 of 9,952 |
| Near-identities, wrong in the 13th digit, accepted | **0 of 9,713** |
| The same, judged by version 3's floating-point check | 9,080 called equal |
| Ranges that contain the exact value | 981,484 of 981,484 |
| Random terms read back exactly as written | 2,000 of 2,000 |
| Tests after the phase | 1,128 |

### Phase 2: conjectures and counterexamples

[CONJECTURE_PROTOCOL.md](CONJECTURE_PROTOCOL.md)

A registry keeps every claim with its history. A status is
whatever replaying the stored evidence gives, and `--audit` replays TypedGP's own part of it. *Corrected on 27 December 2026: a
Lean record written by hand passes `--audit`; only `--recheck` runs Lean again. See [V5_AUDIT.md](V5_AUDIT.md).* The counterexample
search tries simple values, then values read off the claim itself (constants, their neighbours and
ratios), then random ones, and judges each exactly.

| Values tried | 10 | 30 | 100 | 300 | 1,000 | 3,000 | 10,000 |
|---|---|---|---|---|---|---|---|
| False claims refuted, of 200 | 124 | 133 | 160 | 160 | **200** | 200 | 200 |
| True claims refuted, of 200 | 0 | 0 | 0 | 0 | 0 | 0 | **0** |

All 400 entries passed the audit, and all 1,194 forged ones were caught. Tests: 1,150.
Limit: the false claims are of kinds the search was designed for.

### Phase 3: Lean

[FORMAL_VERIFICATION_PROTOCOL.md](FORMAL_VERIFICATION_PROTOCOL.md)

Lean 4 is an independent proof checker, and Mathlib is its library of mathematics. TypedGP
translates a claim into a Lean theorem and asks Lean to prove it with a fixed list of 8 tactics.
A proof counts only if it uses no axioms beyond Lean's three standard ones. Every place where a
side could be undefined becomes a hypothesis, because Lean defines `x/0 = 0`.

| Tactic | True, of 50 | False, of 50 |
|---|---|---|
| `norm_num` | 12 | 0 |
| `ring` | 14 | 0 |
| `field_simp`, `ring` | 16 | 0 |
| `positivity` | 2 | 0 |
| `nlinarith` with squares | 21 | 0 |
| `simp` with known facts | 45 | 0 |
| `nlinarith` with known facts | 30 | 0 |
| facts from the hypotheses | 42 | 0 |
| **any of them** | **50** | **0** |

**Read this result with care.** The list proved 44, then 49, then 50, and was improved after each
look at the failures, so 50 of 50 is a fit to these claims. On statements it had not seen
(phase 4), the same list proved 53%.

In the example registry, 7 of 10 claims are formally verified, 2 are refuted, and 1 is open:
`|sin x| ≤ |x|`, which is true but which the tactics do not prove.

### Phase 4: finding statements

[DISCOVERY_METHODOLOGY.md](DISCOVERY_METHODOLOGY.md)

**Sequences.** Given the first terms, TypedGP looks for a rule linking neighbouring terms, and
reports it only if it holds on at least 10 equations that were not used to find it.

| 50 classical sequences, written down before the method | Result |
|---|---|
| Has such a rule: found | **40 of 40**, each checked on 84 to 95 unused equations |
| Has none (Bell numbers, primes, …): nothing found | **10 of 10** |
| Closed forms found as well | 16 |
| Time for all 50 | 7.4 s |

It found Apéry's recurrence for ζ(3) exactly as he wrote it. Two of the 50 (Catalan numbers, primes)
had been typed in by hand before the test; without them it is 39 of 39 and 9 of 9.

**Identities and inequalities.** Every small expression in `x` is compared with every other.

| | Identities | Inequalities |
|---|---:|---:|
| Candidates | 891 | 2,376 |
| Sides defined in different places, set aside | 500 | 1,044 |
| False | 8 | 29 |
| Follow from earlier ones | 333 | 1,076 |
| **Survivors** | **50** | **227** |
| of which Lean proved | 23 | 125 |

So 148 of 277 survivors are formally verified, 4.5% of all 3,267 candidates. They are textbook
facts, such as `log(√x) = log(x)/2` and `cos x ≤ cos(sin x)`, and the count includes weaker
versions of the same fact. **None is claimed as new.** Tests: 1,176.

### Phase 5: proof search

[PROOF_SEARCH.md](PROOF_SEARCH.md)

TypedGP now writes its own proofs, step by step:

- the exact standard form;
- an exact decision for any rational inequality in one variable;
- cases for absolute values;
- certificates: the goal written as a sum of things known to be nonnegative, multiplied out
  again exactly before it is believed;
- induction for finite sums and products;
- closed forms that it guesses and then proves.

| Group | Proved |
|---|---|
| Polynomial sums | 30 of 30 |
| Telescoping and rational sums | 12 of 12 |
| Products | 13 of 13 |
| Inequalities with sums and products | 11 of 15 |
| Inequalities in one real variable | 15 of 15 |
| Absolute values | 15 of 15 |
| **All true claims** | **96 of 100**, in 1.5 s |
| **False claims** | **0 of 20** |

Lean, working alone with fixed scripts, proved 54 of the 100, all among TypedGP's 96, and none of
the false ones. The other 42 rest on TypedGP's exact arithmetic only. The four misses:

- `Σ 1/k² ≤ 2 − 1/n` needs a multiplier that the certificates do not try;
- `Σ 1/k² < 2` needs a stronger statement to be invented first;
- `n! ≤ nⁿ` has the induction variable inside the product;
- the Wallis bound contains a square root.

The claims were written before the prover, but by the same author, who then chose the methods
knowing them. So this set is not blind. Tests: 1,189.

### Phase 6: the zeta function, with proof

[ZETA.md](ZETA.md)

TypedGP can evaluate ζ(s) at any complex point and return a range **proven** to contain the true
value. It uses whole-number arithmetic only: a number is a midpoint and a radius, and every
rounding and every omitted tail of a series is added to the radius. ζ comes from Euler–Maclaurin
summation, with an error bound derived in the document. One bound is cited rather than derived:
the one for Stirling's series, from the NIST DLMF.

A zero on the critical line shows as a sign change of Z(t). To prove none was missed, the zeros in
the whole critical strip are counted separately, with the argument principle.

| First 100 zeros | Result |
|---|---|
| Enclosed | 100 of 100, each within 9·10⁻¹³ |
| Counted below T = 236.888671 | between 99.999999 and 100.000001, so exactly 100 |
| Agree with Odlyzko's published table | 100 of 100; largest difference 5·10⁻¹⁰, the table's own rounding |
| Work | 1,398 evaluations of ζ, 48 s on one core |

So those 100 are all the zeros up to that height, all simple and all on the line. This has been
known for about a century; here it is a test of the arithmetic. Tests: 1,219.

### Phase 7: known results about ζ and the primes

[RIEMANN_RESEARCH_PLAN.md](RIEMANN_RESEARCH_PLAN.md)

18 known results were listed before the code, each with how it would be checked. All 18 passed,
in 58 s:

| | Result | Checked |
|---|---|---|
| R01, R02 | ζ(2) = π²/6 and ζ(4) = π⁴/90 | enclosures contain the value |
| R03 | ζ(2k) through Bernoulli numbers | k = 1 to 10 |
| R04 | ζ at 0 and the negative integers | 21 values |
| R05 | trivial zeros | 20 |
| R06 | functional equation | 12 complex points |
| R07, R08 | Euler product; Dirichlet series | 4 and 3 points |
| R09 | no zeros right of Re s = 1 | 44 points |
| R10 | residue 1 at s = 1 | 13 points |
| R11 | ζ(s̄) is the conjugate of ζ(s) | 10 points |
| R12, R13 | sign of ζ on the real line | 6 and 5 points |
| R14 | the first 100 zeros, complete | 100 |
| R15 | Trudgian's bound on S(T) | 100 gaps; largest 0.313, allowed at least 2.51 |
| R16 | Bertrand's postulate | 9,593 cases, covering n ≤ 100,000 |
| R17 | Rosser–Schoenfeld bounds on primes | x ≤ 100,000 |
| R18 | Lagarias's inequality, equivalent to RH | n ≤ 10,000 |

`zeta` also joined the claim language, so `typedgp --check "zeta(3) < 1.2020569032"` is proved.

| Lean with Mathlib | First run | Second run |
|---|---|---|
| General statements confirmed as theorems of Mathlib | 13 of 14 | **14 of 14** |
| True ζ claims proved through the translation | 1 of 12 | **10 of 12** |
| False ζ claims proved | 0 of 5 | **0 of 5** |

Between the runs, two bugs in the generated Lean text were fixed (section 7). Not proved:
`zeta(-1) = -1/12` and `zeta(4) < zeta(2)`. The 14 general proofs are Mathlib's, not TypedGP's.
Tests: 1,231.

## 6. Phase 8: comparison with PySR and gplearn

**Why.** Every earlier number compared TypedGP with itself.

**How.** 50 physics equations TypedGP had never been run on, clean and with 5% noise. One core and the same time for
each program, and one judge for all. The rules, the scorer, the programs and the tables were fixed with checksums
before any program saw the problems. 2,100 runs in 5.6 hours, and no answer was unreadable.

**Result.** Right structure, clean and noisy tables together, with recommended settings:

| Time per table | TypedGP | PySR | gplearn |
|---|---:|---:|---:|
| 5 s | **67%** | 40.5% | 4% |
| 30 s | **70%** | 65% | 16% |
| 300 s | **75%** | 59% | 27% |

- **gplearn:** TypedGP is far better at every limit (at 300 s better on 29 problems, worse on 1).
- **PySR, 5 s:** TypedGP is clearly better (better on 26, worse on none).
- **PySR, 30 s:** no significant difference (+5 points, p = 0.29).
- **PySR, 300 s:** +16 points under the fixed rules, **but see the next table.**
- **Exact constants:** PySR is ahead at 30 and 300 s (64% against 54% and 58% on clean tables), because TypedGP often
  prints only four digits.

**The catch.** PySR got worse with noise when it had more time, so all the misses were read by hand. Both programs add
something meaningless to correct laws: TypedGP a constant such as `+ 0.0095`, PySR a small wiggle. The judge forgives
the first and not the second. The author of TypedGP wrote that judge, and the rule suits TypedGP. Two other
readings, made after the results were known:

| Reading of the 300 s answers | TypedGP minus PySR |
|---|---|
| The rules fixed in advance | **+16 points** (p = 0.004; 0.009 corrected) |
| Also accept the law plus tiny extra terms, PySR's usual flaw | +7 (p = 0.23) |
| Also reject a leftover constant, TypedGP's usual flaw | **−14** (p = 0.02) |

**Conclusion.** TypedGP is quicker to an answer on clean tables; a second judge does not confirm this with noise. **It cannot be said to be better than PySR.** The comparison also
showed what to repair: the leftover constant, the four digits, and `zeta`.

**The slow searches.** One search takes about 3 seconds, but in rare cases 2 minutes. The cause is `zeta` in evolved
formulas, which is expensive while constants are tuned. It is in the frozen engine and was not changed.
`--weights "zeta=0, gamma=0"` avoids it.

Everything, with limits: [SOTA_COMPARISON_REPORT.md](SOTA_COMPARISON_REPORT.md).

## 7. Everything that went wrong

| Phase | What happened | What was done |
|---|---|---|
| 1 | Random terms that divide by zero made true identities look false | terms without a value are skipped |
| 2 | The first forgery test used a "forged" counterexample that was a real one | the test was wrong and was fixed; the audit had been right |
| 2 | Only 835 of 3,000 tried values met the assumptions | values are moved inside stated bounds: 3,000 of 3,000 |
| 3 | Lean silently stopped after 29 claims, at its limit of 100 errors | found by counting the messages; limit raised |
| 3 | Loading Mathlib took 38 minutes on the hard disk, with antivirus reading every file | exclusions, one file for all claims, and calling `lean` directly |
| 4 | The identity search was flooded three times with trivial statements | three filters; identities fell from 171 to 50 |
| 4 | Two held-out sequences were tried by hand before the test | disclosed; the result is also given without them |
| 5 | One check spent over 9 minutes multiplying huge fractions | limits on the number of terms and on size |
| 5 | **A soundness bug**: taking terms off a sum was allowed in a case where it is invalid | found by reading the code, fixed before the acceptance run |
| 7 | A layout error in the generated Lean text meant no fact about ζ was ever set up; one statement lacked `open scoped ComplexOrder` | both fixed; Lean run a second time |
| 8 | A single TypedGP search can take 2 minutes instead of 3 seconds (section 6) | documented, not fixed: it is in the frozen engine |
| 8 | Installing PySR's optional `turbo` package from four processes at once left it broken, and it then took minutes to compile | reinstalled; `turbo` not used |
| 8 | **The judge suited our own program**: it forgives a leftover constant and not a leftover small term | found by reading the misses after the run; the fixed result is reported together with two other readings |

## 8. Limits: what you may not claim

- **Not free of error.** The version 5 audit found that `--check` can call a false claim proved when a number has more than 308
  digits. The results in this report use ordinary numbers and are not known to be affected. [V5_AUDIT.md](V5_AUDIT.md)
- **No new mathematics.** Everything found or proved here is known. No literature search for
  novelty was made.
- **Nothing about the Riemann Hypothesis.** Checking 100 zeros, or 10,000 cases of an equivalent
  inequality, proves nothing about the rest.
- **Two levels of proof.** "Formally verified" means Lean checked it. "Symbolically derived" means
  TypedGP's own exact arithmetic did, and a bug in TypedGP could make that wrong. The ζ enclosures
  are of the second kind.
- **Tests by the same author.** One author wrote the claims and the methods in phases 2, 3 and 5.
  Only the 50 sequences of phase 4 and the problems of phase 8 come close to a blind test.
- **Small world.** Discovery covers one real variable and tiny expressions. There are no limits,
  integrals or infinite sums in claims, and proofs by induction handle finite sums and products only.
- **Not better than PySR.** The lead at 300 seconds depends on the judge's rules (section 6).
- **Used-up tests.** The claim sets, the 50 sequences and all 100 Feynman equations have now been
  seen. A future improvement needs new ones.

## 9. What is not done

- Phase 8: Operon, AI Feynman and SINDy were not run, and no theorem prover was compared.
- Phase 6: algebra, differential equations and mathematical physics, which the directive also
  lists for that phase, were not started.
- Phase 9, independent reproduction, needs a second person.
- Phase 10, release: `V4_ARCHITECTURE`, `EXPERIMENT_REGISTRY`, `LIMITATIONS` and
  `RELEASE_CRITERIA` are not written as separate documents. Sections 4, 8 and 9 here cover part of
  them.
- Turning the 42 proofs that only TypedGP has into Lean proofs.

## 10. Every command

With `cabal run typedgp --` in front:

| Command | Does |
|---|---|
| `--check "CLAIM"` | decides a claim exactly, or says why not |
| `--prove "CLAIM"` | searches for a proof and prints it |
| `--conjecture "CLAIM"` | records a claim and tries to break it |
| `--investigate`, `--audit` | tries every open claim again; replays all the evidence |
| `--lean "CLAIM"`, `--formalise` | asks Lean about one claim, or about every open one |
| `--sequence "1, 1, 2, 5, 14, …"` | guesses the rule of a sequence |
| `--discover` | searches for identities and inequalities |
| `--zeta "1/2, 14.13"` | ζ at a complex point, with a proven error |
| `--zeros 100` | the first zeros, proved complete |

With `cabal run typedgp-bench --` in front, to repeat each result:

| Command | Phase | Time |
|---|---|---|
| `--exact` | 1 | 5 s |
| `--conjectures` | 2 | 6 s |
| `--lean-acceptance` | 3 | 22 to 75 min |
| `--sequences acceptance`, `--discover` | 4 | 8 s, 40 s |
| `--proofs acceptance`, `--proofs-lean` | 5 | 2 s, 50 min |
| `--zeros-check` | 6 | 50 s |
| `--riemann`, `--riemann-lean` | 7 | 1 min, 40 min |
| `compare/run.py`, `compare/score.py` | 8 | 5.6 h, 5 min |

The Lean commands need `--lean-bin` and `--lean-project`; see [REPRODUCE.md](REPRODUCE.md). All
times are from a laptop with an Intel i7-8565U, 16 GB of memory and a hard disk.

## 11. Every file

| File | Content |
|---|---|
| [V4_AUDIT.md](V4_AUDIT.md), [V4_ROADMAP.md](V4_ROADMAP.md) | the starting point; the phases and their acceptance tables |
| [MATHEMATICAL_FOUNDATIONS.md](MATHEMATICAL_FOUNDATIONS.md) | phase 1 |
| [CONJECTURE_PROTOCOL.md](CONJECTURE_PROTOCOL.md) | phase 2 |
| [FORMAL_VERIFICATION_PROTOCOL.md](FORMAL_VERIFICATION_PROTOCOL.md) | phase 3 |
| [DISCOVERY_METHODOLOGY.md](DISCOVERY_METHODOLOGY.md) | phase 4 |
| [PROOF_SEARCH.md](PROOF_SEARCH.md) | phase 5 |
| [ZETA.md](ZETA.md) | phase 6 |
| [RIEMANN_RESEARCH_PLAN.md](RIEMANN_RESEARCH_PLAN.md) | phase 7 |
| [BENCHMARK_PROTOCOL.md](BENCHMARK_PROTOCOL.md), [SOTA_COMPARISON_REPORT.md](SOTA_COMPARISON_REPORT.md) | phase 8: the plan, then the results |
| [RESEARCH_LOG.md](RESEARCH_LOG.md) | decisions and mistakes, day by day |
| [REPRODUCE.md](REPRODUCE.md) | commands and times |
| `experiments/registry.json` | every experiment; V4-01 to V4-08 are version 4 |
| `experiments/conjectures.json`, `discoveries.json` | the 10 example claims; the 277 statements found |
| `lean/` | the pinned Lean project |
| `compare/` | phase 8: the runner, the scorer, the check of the judge, and every answer |
