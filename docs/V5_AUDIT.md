# Version 5 audit: the code and the mathematics

*27 December 2026. Deliverables A and B of the version 5 plan. No source code was changed for it.*

Every finding is marked **VERIFIED** (run or read for this audit), **REPORTED** (taken from the project's own documents) or
**UNVERIFIED**. Which modules were read, and which were not, is in [AUDIT_COVERAGE_LEDGER.md](AUDIT_COVERAGE_LEDGER.md). Scripts and
raw outputs are in [experiments/v5/](../experiments/v5).

## In short

1. **`--check` can call a false claim "Proved".** It happens when a number of more than 308 digits is involved. Critical, W22. *Repaired on 28 December 2026.*
2. **The audit of the registry accepts a forged Lean proof of a false claim.** High, W23. *Repaired on 28 December 2026.*
3. **One damaged byte in a registry file erases it.** The file is read as empty and the next command overwrites it. High, W25. *Repaired on 28 December 2026.*
4. **Lean "proves" a false claim**, because the translation changes the meaning of `n - 1` in the bound of a sum. Critical, W24. *Repaired on 28 December 2026.*
5. **The tests miss 15 of 36 unsound changes** planted in the exact layer. High, W28. *Repaired on 29 December 2026: section 5.*
6. **The advertised chain does not exist.** No public command carries a formula found in data into the exact layer. Critical, W03.
7. The prover, the ball arithmetic and the zeros of ζ held up: 0 of 4,686 false claims proved by `--prove`, 0 misses in 32,997 function
   enclosures, and 100 of 100 zeros agree with mpmath.
8. **Evolution matters more than the project's own records say**: +22 points on clean tables of problems it was not developed on.

## 1. Architecture

31,307 lines of Haskell, 79 library modules, `base` only. VERIFIED by counting and from the import lists.

```mermaid
flowchart LR
  subgraph S["Search engine: 56 modules, frozen, floating point"]
    D[Dataset] --> R[Links and Solve: regression] --> P[pick the shortest description]
    D --> G[Evolution] --> P
    P --> F[formula, warnings, intervals]
  end
  subgraph X["Exact layer: 23 modules"]
    C[Term: claims] --> K[Check: normal form, intervals]
    C --> Q[Search: counterexamples]
    C --> V[Prove: Sturm, certificates, induction]
    C --> L[Lean: translation, judging]
    K --> J[Registry and audit]
    Q --> J
    L --> J
    Z[Ball and Zeta] --> K
  end
  F -. "Term.fromExpr: used only by a test" .-> C
  V -. "not stored in the registry" .-> J
```

The dotted lines are the gaps. VERIFIED: `fromExpr` ([Term.hs:515](../src/TypedGP/Exact/Term.hs)) is called only in `test/ExactSpec.hs`,
and `Registry` does not import `Prove`.

| Dependency fact (VERIFIED from imports) | |
|---|---|
| Engine to exact layer | no import at all |
| Exact layer to engine | two: `Exact.Term` uses `Expr`, `Exact.Search` uses `Random` |
| Code behind `--check` | 13 modules, 3,558 lines |
| Code behind `--prove` | 9 modules, 3,498 lines |
| Code behind the registry audit | 16 modules, 4,744 lines |
| Code behind `--zeta` | 3 modules, 910 lines, no floating point |

## 2. The search engine

| Part | What it does | Checked here | Limits and failure modes |
|---|---|---|---|
| `Eval`, `Columns`, `Vector` | formulas over all rows at once, with protected arithmetic: `x/0 = 1`, `log\|x\|`, `sqrt\|x\|`, results cut at 10¹² | read partly | values that do not exist mathematically take part in the search (W05) |
| `Links` | best-subset regression of y, 1/y, 1/y², log y, y², exp y and ratios on a library of products | read | needs 10 rows; library limited to degree 4 and three inputs per product |
| `Solve`, `LeastSquares` | coefficients by regression, inner constants by variable projection | read | derivatives by finite differences (REPORTED) |
| `Evolution` | the loop; it is **skipped** when a regression formula is already exact (`alreadySolved`), and it picks the final formula by description length | read mostly | leftover constants in noisy answers |
| `Equivalence` | six levels of "same law" | read | uses protected meaning; forgives an added constant and not an added term |

**Time** (VERIFIED, 4 threads, one run each, with other work on the machine):

| Rows × inputs | Seconds | Memory |
|---|---:|---:|
| 100 × 2 | 6 | 20 MB |
| 1,000 × 2 | 94 | 32 MB |
| 10,000 × 2 | over 150, stopped | |
| 100 × 10 | 25 | 27 MB |
| 1,000 × 10 | 36 | 87 MB |

There is no time limit option (W29). The same data gave the same answer on 1, 2 and 8 threads (VERIFIED on one table and one proof).

**What evolution adds** (VERIFIED, [abl.py](../experiments/v5/abl.py)). 50 equations not used in development, one seed, evolution on against
`--gens 0`. The unit is the problem.

| | Off | On | Difference, 95% interval | Better / worse | p |
|---|---:|---:|---|---|---:|
| Right structure, clean | 44% | 66% | +22 (12 to 34) | 11 / 0 | 0.001 |
| Right structure, 5% noise | 18% | 38% | +20 (10 to 32) | 10 / 0 | 0.002 |
| Close fit, clean | 64% | 74% | +10 (2 to 20) | 5 / 0 | 0.06 |
| Close fit, 5% noise | 48% | 66% | +18 (4 to 32) | 11 / 2 | 0.02 |

Earlier the project measured +4 points, on problems used in development. Limits: one seed, one family of laws, and evolution also used twice
the computing time (377 s against 190 s in all), so part of the gain could be bought by any extra search. These problems were already spent, which is
acceptable for explaining the engine and not for claiming an improvement.

## 3. The exact layer, part by part

| Part | Specification | Evidence for it | Coverage¹ | Verdict |
|---|---|---|---:|---|
| `Term` | reads and prints claims | 2,000 random terms read back in the tests; not fuzzed | 90% | sound where tested; no limit on number size |
| `Poly`, `Normal` | equal normal forms mean equal wherever both are defined | 9,952 identities, 0 near-identities; 1,400 near-misses here, 0 accepted | 75%, 84% | sound; conditions inside sums were dropped (F4), since repaired |
| `Interval` | the interval holds the true value | 220,009 random terms over **wide** inputs here, 0 misses; 32,997 function values against mpmath, 0 misses | 85% | was unsound above 2¹⁰²⁴ (F1), repaired |
| `Ball`, `Complex`, `Zeta` | the same with whole numbers only, and proven tails | bounds read line by line, no error found; mpmath agrees | 81–89% | no error found |
| `ZetaZeros`, `Riemann` | zeros enclosed and counted | 100 of 100 zeros agree with mpmath, count complete; 18 of 18 known results repeated | 17%, 64% | no error found, limited to height 237 |
| `Univariate` | decides one-variable rational inequalities by Sturm sequences | read; 700 false inequalities, 0 proved | 88% | no error found |
| `Prove` | certificates, cases, induction | read; 4,686 false claims, 0 proved | 74% | no false proof found; see F5, since repaired |
| `Search`, `Decide` | a counterexample is checked exactly | 4 true claims refuted, all through F1 | 97%, 96% | unsound only through F1 |
| `Check` | turns the above into Proved, False, Undecided | 5 false claims accepted, all through F1 | 56% | unsound only through F1 |
| `Lean` | translates and judges | read; one mismatch of meaning (F3) | 41% | statements can differ from the claim |
| `Registry` | a status follows from replayed evidence | forged Lean record accepted (F2); file lost (F6) | 58% | does not do what the documents say |

¹ Share of expressions run by the test suite, measured with GHC's coverage tool ([coverage.txt](../experiments/v5/coverage.txt)). It is not line
coverage, which the tool does not give. The proposed gate is 90%.

## 4. Mathematical findings

### F1. Critical: a false claim is called proved. VERIFIED
`exact` in [Interval.hs:60](../src/TypedGP/Exact/Interval.hs) turns a rational into an interval of doubles. Above 2¹⁰²⁴ the double is
infinite, `toRational` of infinity is again 2¹⁰²⁴, and the result is `[∞, ∞]`, which does not hold the number.

```bash
typedgp --check "log(1e400) > 1000"      # answers Proved; the true value is 921.03
typedgp --check "log(1e400) < 1000"      # answers False
```
- **Reach:** `--check`, `--conjecture`, the audit and the counterexample search. `--prove` was not affected in 6,100 trials.
- **Published results:** none is known to be affected, since the acceptance sets use numbers of ordinary size. This is a judgement from reading, not a re-run of each.
- **Repaired on 28 December 2026** (step C1.1): when the double is infinite the result is `[largest double, ∞]`, or its mirror image. The same mistake
  was in the bounds of sums, where an infinite bound was rounded to 2¹⁰²⁴. New red team: [RED_TEAM_REPORT.md](RED_TEAM_REPORT.md), section 1b. The results listed
  here were later run again, and only timings changed; Lean was not run again.

### F2. High: the audit accepts a forged Lean proof. VERIFIED
[forged.json](../experiments/v5/forged.json) holds `x^2 >= 1` as *formally verified*. `--audit` accepts it, exits with 0 and says that every
status follows from its evidence. The audit compares only text that anyone can copy. `--recheck`, which runs Lean, is designed to catch it; that was not run here.
The figure "1,194 of 1,194 forged records caught" is true of the forgeries that were tried, and this kind was not among them.

**Repaired in the source on 28 December 2026** (step C1.2). The cause was wider than Lean: the audit believed everything it did not make again. Invented searches passed too, so a
false claim could stand as *conjectured*, as did changed counts, methods and symbol meanings, unknown fields, and an empty or missing registry. Now every check is made again and
must come out the same, and a Lean proof is confirmed only by a new run of Lean. Evidence: [RED_TEAM_REPORT.md](RED_TEAM_REPORT.md), 1d.

### F3. Critical: a false claim is "proved in Lean". VERIFIED
TypedGP reads `sum(k = 0 .. n - 1, 1)` at n = 0 as empty. The Lean text is `Finset.Icc 0 (n - 1)` over the natural numbers, where 0 − 1 is 0, so the
sum has one term. `forall n : nat. sum(k = 0 .. n - 1, 1) >= 1` is false for TypedGP and its Lean version is true.
Lean 4.37.1 was run on the file TypedGP writes for this claim: the first tactic, `norm_num`, proves it with the standard axioms only, which is TypedGP's condition for
"proved in Lean" ([output](../experiments/v5/translation-gap.out)). Lean is right about its statement; the statement is the wrong one. The protocol says "arithmetic
never truncates"; that holds for terms and not for bounds. **Repair:** refuse such bounds, or translate them over the integers.

**Repaired in the source on 28 December 2026** (step C1.4, first part). Limits that can fall below 0 are written in the integers, and limits that may not be whole numbers are
refused. The same mistake, forgetting that a range can be empty, was found in a second place: `1/x` inside an empty sum made the theorem assume `x ≠ 0`. Evidence:
[RED_TEAM_REPORT.md](RED_TEAM_REPORT.md), 1c.

### F4. High: claims about undefined sums, and empty assumptions. VERIFIED
- `sum(k = 0 .. n, 1/k)` is undefined for every n, yet `2 * sum(k = 0 .. n, 1/k) = sum(k = 0 .. n, 1/k) + sum(k = 0 .. n, 1/k)` is "Proved", with no condition
  (`conditionsOf`, [Normal.hs:69](../src/TypedGP/Exact/Normal.hs)).
- `forall x : real. x > 1, x < 0 => x^2 < 0` is "Proved" by `--prove`. That is logically right, since no x qualifies, and useless.
  Nothing warns the reader. (`--check` leaves it undecided and says that no value satisfied the assumptions.)

**Repaired in the source on 28 December 2026** (step C1.4, second part). The cause was one: every way to a proof showed that the relation holds *at* the values a claim speaks of, and none asked whether
there are any, or told the reader which are left out. Now all of them, Lean included, pass one check ([Standing.hs](../src/TypedGP/Exact/Standing.hs)). Evidence: [RED_TEAM_REPORT.md](RED_TEAM_REPORT.md), 1f.

### F5. Medium: a step that is not justified in the code. UNVERIFIED as exploitable
Induction checks that a claim is defined outside its sums and not inside them, and `lowerGoal` may split off a term that does not exist. No false
proof could be built from it here.

**Repaired in the source on 28 December 2026**, since it had the same cause: induction now needs every condition inside a sum to be shown, and so does a term split off below a sum's lower limit.

### F6. High: a damaged registry is erased. VERIFIED
`loadRegistry` in [app/Main.hs](../app/Main.hs) treats every reading error as "no file yet". A registry with one byte that is not valid
UTF-8 is audited as "0 entries; every status follows from its recorded evidence", exit 0, and the next `--conjecture` writes a new file over it. Two entries were
lost this way in the test. Auditing a file that does not exist also succeeds.

**Repaired in the source on 28 December 2026** (step C1.3). The cause: the program wrote over files it had not fully read. So it also dropped fields it did not know, made one entry of two
with the same identifier, destroyed the file if stopped while writing, and lost results when two programs wrote at once. Evidence: [RED_TEAM_REPORT.md](RED_TEAM_REPORT.md), 1e.

### F7. Medium: numbers without a limit. VERIFIED
`2^10000000000 > 1` and `1e9999999999 > 1` were still running after 20 seconds.

**Repaired in the source on 28 December 2026** (step C1.5). The cause: nothing asked how large a result would be before working it out. Now sizes are estimated first, and beyond a limit there is no verdict.
The same step found and repaired a false proof: exponents wrapped round at 2⁶⁴ (W52). Evidence: [RED_TEAM_REPORT.md](RED_TEAM_REPORT.md), 1g.

### F8. An assumption, already stated by the project
Interval `exp`, `log`, `sin` and `cos` trust the system library to err by less than three units in the last place. 0 misses in 24,000 values support it on this
machine only.

## 5. Would the tests notice?

36 changes that make the exact layer unsound were planted, one at a time, in a copy. The 136 exact and zeta tests ran on each
([mut.py](../experiments/v5/mut.py), [results](../experiments/v5/mutation-results.txt)). **21 were caught, 15 were not (58%)**, against a proposed gate of 80%. The changes were chosen by
hand, so the percentage is not a general mutation score, and some survivors could be harmless in practice.

| Not noticed | Why it matters |
|---|---|
| interval products from two corners only | every test uses intervals around single points, where all corners agree. The benchmark with 981,484 intervals has the same gap |
| ζ remainder made 10²⁰ times too small; log-gamma remainder dropped; two ball error terms dropped | the claim "proven error bounds" is not protected by tests |
| Lean's `sorry` ignored; a missing axiom report accepted | the two guards behind "formally verified" |
| recorded proofs not replayed by the audit | the guard behind "every proof still holds" |
| four conditions in the prover dropped | strictness, positive multipliers, range not negative, definedness |
| conditions in sums; a bound at 0; undefined points | where a claim is meant to be true |

The present code has these guards and the audit found them correct by reading. The finding is that a later mistake would pass unseen.

**After step C1.6, 29 December 2026.** 236 tests were added (`GuardNumbers`, `GuardLogic`, `GuardTables`, `ResultsSpec`; 1,732 in all). Of the 15 survivors, 14 are now caught (tried as
17 changes, since one of them stands in three places). One, the strict part of a certificate, seems to change nothing: a line of the equations already forces it.

Then a separate session that had not seen the new tests wrote 60 more bugs, under a [rule](../experiments/v5/planted/gate.py) fixed before. **All 60 count, and 50 were caught (83%; with 60 bugs, the
true share could lie between about 72% and 91%).** The tests of before would have caught 34 of the 60 (57%). The ten that pass are W55. **92.5% of the expressions of the library are run, and 92.8% of
the exact layer.** Before: 80.6% and 80.1%. An expression that is run is not yet checked: many are texts of messages.

## 6. Lean

| Finding | Mark |
|---|---|
| Only the three standard axioms are accepted, and `sorry` is refused | VERIFIED by reading |
| Lean starts through Windows commands (`cd /d`, `2> nul`, `;` in the path), so **it cannot work on Linux or macOS** (W27) | VERIFIED by reading, not run there |
| Continuous integration does not run Lean, the benchmarks or the frozen-engine check | VERIFIED |
| `abs(abs(x))` becomes `\|\|x\|\|`, which Lean cannot read | VERIFIED |
| Of the 129 discoveries Lean did not prove: 101 "unsolved goals", 20 "no progress", 7 out of time, 1 the reading error above | VERIFIED from the registry |
| None of the 129 is shown false. They are 102 inequalities and 27 identities, all elementary | VERIFIED |
| Lean proves the mistranslated false claim of F3 | VERIFIED |
| Lean also proves an identity between two sums of `1/k` from 0, which are never defined (F4), since 1/0 is 0 there. That proof was written by hand | VERIFIED |

Run Lean only on files you trust: it is not sandboxed and has no memory limit.

## 7. Zeta

Read in full. The remainder bounds of Euler–Maclaurin and Stirling, and the counting by the argument principle, are stated and used correctly as far
as this audit can tell. mpmath, an independent program, puts all 100 zeros inside the enclosures. The scale is small: published work has verified the
hypothesis to height 3·10¹² with interval arithmetic (Platt and Trudgian, 2020), against 237 here. This module is a good test of the
arithmetic and not a contribution to number theory.

## 8. Inconsistencies between documents and program

| Document says | Fact |
|---|---|
| README, V4 report: a status edited by hand is caught | not for Lean records (F2). Corrected in both |
| "no false claim was ever proved" | true of the acceptance runs, false in general (F1). Note added |
| evolution adds little | true on development problems, false on the 50 others |
| "it can say that there is nothing there" | true for white noise: 0 of 20 invented a law. On random walks over time it invented one in **20 of 20**, and in 5 of 20 with heavy-tailed noise. Its own reports do say the target was not reached |
| the registry holds every experiment of versions 1 to 4 | it starts at version 3 (W34) |
| engine and problems were frozen before the tests | cannot be checked from outside for version 3: versions 2 to 4 are one commit (W31) |

## 9. Reproduced for this audit

| Result | Outcome |
|---|---|
| 1,231 tests, GHC 9.10.3 and 9.8.4 | all pass |
| Exact layer, conjectures, proofs, sequences, zeros, 18 known results | the same numbers as reported |
| README example | the same formula |
| Phase 8 scores | the frozen judge's table repeats from `answers.csv`; the searches themselves were not run again |
| Blind test of version 3, Lean acceptance runs | not repeated: REPORTED |
