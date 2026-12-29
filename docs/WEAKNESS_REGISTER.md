# Weakness register

*27 December 2026. Deliverable I.* A weakness closes only when its exit test passes. The owner of every entry is Marc Youssef until someone else takes it. Marks: **V** verified, **R** reported by the project,
**U** unverified. Evidence is in [V5_AUDIT.md](V5_AUDIT.md) (F1 to F8) and [RED_TEAM_REPORT.md](RED_TEAM_REPORT.md). Steps are those of [V5_ROADMAP.md](V5_ROADMAP.md).

## From the plan, checked

| ID | Severity | Decision | Evidence | Fix | Exit test | Status |
|---|---|---|---|---|---|---|
| W01 | Critical | **Confirmed**: no measured data anywhere | V | [REAL_DATA_STUDY.md](REAL_DATA_STUDY.md) | 20 data sets, 3 domains, published | open, step B |
| W02 | High | **Corrected**: PySR and gplearn are done, with a second judge; **Operon is not** | V | add Operon, SRBench | tables for each problem published | partly closed |
| W03 | Critical | **Confirmed, worse than written**: the converter from formulas to claims is used only by a test, and proofs are not stored in the registry | V | the thin chain | one command from table to Lean-verified statement | open, step D |
| W04 | Critical | **Confirmed**: the base is now [written down](TRUSTED_BASE.md); the gates fail | V | repair W22 to W28 | gates in TRUSTED_BASE.md | open, step C |
| W05 | High | **Confirmed**, lowered from Critical: final formulas undefined on their data are avoided (0.2% of runs, R), but the search itself uses invented values | V, R | a mode valid by construction | measured comparison on new problems | open |
| W06 | High | **Confirmed** by the project's records | R | new engine version | error under 10⁻⁶, no slow case | open |
| W07 | Medium | **Rejected as stated.** On 50 equations not used in development evolution adds +22 points (clean) and +20 (noise) | V | second benchmark, equal computing time | §10A rule applied to two benchmarks | open, reworded |
| W08 | High | **Confirmed**: 16 of 50 | R | compose links | gain on new problems | open |
| W09 | High | **Confirmed** | R | noise-aware versions | better at several noise levels | open |
| W10 | High | **Confirmed**: claims and prover have one author | R | an outside proof set | frozen set by someone else | open |
| W11 | High | **Confirmed**: 42 of 96 | R | replay certificates in Lean | all replayed, or labelled | open, step F |
| W12 | High | **Confirmed**: 41% to 97% of expressions run; 15 of 36 planted bugs missed | V | W28 | 90% and 80% | **met**, 29 December 2026: 92.5% of expressions run, 50 of 60 new bugs caught. 20 modules are still below 90% |
| W13 | High | **Confirmed** | V | [REPRODUCTION.md](REPRODUCTION.md) | another person's run | open, step E |
| W14 | High | **Confirmed**: no release exists | V | build and publish downloads | 3 strangers, 15 minutes | open, step D |
| W15 | Medium | **Confirmed**: the summary mixes two measures and two seed counts, and says so | V | one judge for all | one table | open |
| W16 | Medium | **Closed**: 101 unsolved goals, 20 no progress, 7 out of time, 1 translation error; none shown false | V | | breakdown published | **closed** |
| W17 | Medium | **Confirmed**: they are textbook facts | V | filter for interest | an outside mathematician's rating | open, low priority |
| W18 | Medium | **Closed for a first version**: [STATE_OF_THE_ART_COMPARISON.md](STATE_OF_THE_ART_COMPARISON.md) | V | | reviewed by an expert | open for review |
| W19 | Medium | **Confirmed**: five options with no measured gain are still in the engine | R | archive | removed, results kept | open |
| W20 | Medium | **Confirmed**: every physicist knows these equations, and the project says so | R | generated laws | sealed set by someone else | open |
| W21 | Medium | **Confirmed**: about 41,500 added lines in one commit | V | [AI_ASSISTANCE_DISCLOSURE.md](AI_ASSISTANCE_DISCLOSURE.md) | a list of what a person reviewed | open |

## Found by this audit

| ID | Severity | Weakness | Evidence | Fix | Exit test |
|---|---|---|---|---|---|
| **W22** | **Critical** | false claims "Proved" when a number passes 2¹⁰²⁴ (F1) | V | **repaired**, 28 December 2026 | met: 0 of 4,717 new false claims, 0 of 2,760 true ones refuted ([report](RED_TEAM_REPORT.md)) |
| **W23** | High | the audit accepts a forged Lean record (F2) | V | say "not checked again" for Lean records; fail without `--recheck`. **Repaired**, 28 December 2026, with every other text the audit had believed | met: forged.json refused, 0 of 3,135 new forgeries accepted ([report](RED_TEAM_REPORT.md), 1d) |
| **W24** | **Critical** | a false claim is "proved in Lean": `n - 1` in a sum's bound changes meaning (F3) | V | **repaired**, 28 December 2026: integers, or refused | bounds: met, 0 wrong statements among 3,706 evaluated by Lean ([report](RED_TEAM_REPORT.md), 1c). Other differences: W26, W37 |
| **W25** | High | a damaged registry is erased (F6) | V | stop on any error except "no such file"; write to a new file, then rename. **Repaired**, 28 December 2026, with stopped programs, programs at once and fields TypedGP does not know | met: 0 of 4,075 damaged files lost anything, 1,046 before ([report](RED_TEAM_REPORT.md), 1e) |
| **W26** | High | identities of undefined sums, and impossible assumptions, "Proved" without a warning (F4) | V | **repaired**, 28 December 2026: no proof without a value the claim speaks of; what a proof rests on is named; also for Lean | met: 0 of 1,280 claims that say nothing and 0 of 1,360 that rest on something plainly "Proved", 299 and 348 before; same on a second set ([report](RED_TEAM_REPORT.md), 1f) |
| **W27** | High | Lean can be started only on Windows | V by reading | build the command for each system | CI on Linux proves one claim |
| **W28** | High | tests miss 15 of 36 planted bugs; interval tests use points only | V | **repaired**, 29 December 2026: 236 more tests | met: 50 of 60 new bugs (83%); the ten that pass are W55 |
| **W29** | High | no time limit; 1,000 rows took 94 s, 10,000 over 150 s | V | a limit that is always kept; sample rows during search | 10,000 rows inside the limit |
| **W30** | Medium | a short claim can run for ever (F7), or use up the memory: `exp` of an enormous number stopped four test programs on 28 December 2026 | V | limit on size, then "undecided". **Repaired**, 29 December 2026: sizes are estimated before anything is worked out, and work is counted | met in the third round: both examples 0.1 s, 0 of 22,338 runs without an answer ([report](RED_TEAM_REPORT.md), 1g) |
| **W31** | High | nobody outside can check that version 3 was frozen before its blind test: versions 2 to 4 are one commit | V | commit protocols before runs, with a date a third party holds | next protocol public before its results |
| **W32** | Medium | a CSV with a header line is refused | V | read headers, separators, missing values | five common files load |
| **W33** | Medium | invents a law on random walks (20 of 20) and with heavy tails (5 of 20); the README mentions only pure noise | V | test for dependent rows; an explicit "no reliable law" | abstains in 90% of such cases, with no loss on laws |
| **W34** | Medium | the experiment registry starts at version 3 | V | add versions 1 and 2, or say so | |
| **W35** | High | the ranking against PySR depends on a judge written by TypedGP's author, which forgives TypedGP's usual flaw | V | one symmetric rule, frozen before the next comparison | rule tested on typical flaws of every program |
| **W36** | Medium | CI does not run Lean, the exact benchmarks or the frozen-engine check, and tests other compilers than the local ones | V | add `reproduce.sh quick` | green in CI |
| **W37** | Low | `abs(abs(x))` cannot be read by Lean | V | **repaired**, 28 December 2026, with `log(e)` and `sqrt(e)`, which had the same fault | met: Lean proves `abs(abs(x)) = abs(x)` and `log(e) = 1` |
| **W38** | Medium | induction does not check that the inside of a sum is defined (F5) | V in code, U as exploitable | **repaired**, 28 December 2026, with W26 | tests on sums with undefined terms; the planted bug itself is due with W28 |
| **W39** | Medium | about 40 engine modules were not read by this audit | V | continue | [ledger](AUDIT_COVERAGE_LEDGER.md) complete |
| **W40** | Low | `Discover.evalDouble` turns constants beyond the range of doubles into infinity, so a candidate can be sorted wrongly. Candidates are checked exactly afterwards, so no verdict depends on it | V by reading | skip such constants | a test with such a constant |
| **W41** | High | the repaired program still calls itself 0.3.0, like the defective one | V | raise the version before anything is shared | `--version` differs |
| **W42** | Medium | `--check` leaves 93% of true claims with variables open on the second red-team set, `--prove` most of them too | V | say so in the README; stronger proofs later | measured again |
| **W43** | High | the gate program of step C1.1 ([run.py](../experiments/v5/redteam2/run.py)) counts a program that does not start as "nothing wrong" and prints PASS. Seen on 28 December 2026 with a wrong path. The recorded results of C1.1 are real verdicts: no errors, 5 timeouts | V | **repaired**, 28 December 2026, there and in `red.py`, `redteam3/run.py` and `reproduce.sh` | met: a missing program gives FAIL, the real one PASS |
| **W44** | Low | the Lean translation refuses limits with division, `abs` or an inner sum, even when their value is always whole: with real and rational limits, 1,119 of 4,831 red-team claims (23%) | V | translate the safe cases | share falls, still 0 wrong |
| **W45** | Medium | the audit makes a recorded search again whatever its budget, so a registry with an enormous budget keeps it busy without end; nothing false is accepted (belongs with W30) | V by reading | a limit, then "not confirmed". **Repaired**, 28 December 2026: at most 100,000 values are tried again | met by tests |
| **W46** | Low | outside the audit, a status is shown as the file gives it: `--conjecture` on a claim that is already in a forged registry prints the forged status | V by reading | point to the audit | the line names it |
| **W47** | High | an older answer file could be read as Lean's answer: when the answer file cannot be written, or the shell reads the folder's name otherwise (a name holding `%OS%`). Shown on 28 December 2026: `x > x + 1` counted as proved. Rated Low until it was shown | V | **repaired**, 28 December 2026: the old answers are removed first, and Lean is not run if one stays | met: four of five new tests failed before ([record](../experiments/v5/w47/tests-before.txt)), all pass now |
| **W48** | Low | two TypedGP runs that use Lean in one project folder at the same moment write the same files, so one can read the other's question or answer | V by reading, never seen | a folder of its own for each run | two runs at once give their own answers |
| **W49** | High, **blocks the release** (Marc, 29 December 2026) | the audit refuses entries recorded before step C1.4, though nothing in them is false: 120 of 1,163 honest entries of the forged-registry set. 68 lack warnings, which `--investigate` adds. 57 hold search counts or conditions made under the old rules, and nothing brings those up to date except recording the claim again. The two registries of this project are up to date | V | proposed, not written: [W49_PROPOSAL.md](W49_PROPOSAL.md) | an old registry can be brought up to date without losing its history |
| **W50** | Medium | a true claim whose assumptions hold only at values TypedGP cannot find, such as `exp(x) = 2` or `y^2 = 23` with a second variable, is now left undecided | V | find such values by bracketing roots | share of true claims lost falls |
| **W51** | Low | some warnings are needless: `c^2 - 37 /= 0` for a rational c, or `cos(38 x + 4) /= 0`, which never fail | V | recognise more cases | fewer than 13 of 1,700 |
| **W52** | **Critical** | false claims "Proved" when nested powers reach an exponent of 2⁶⁴ or more, since exponents wrapped round: x^(2^66) = x^(2^67) | V | **repaired**, 28 December 2026: exponents without a limit | met: 0 of 13,487 new false claims |
| **W53** | Low | the last limit on work also uses the clock (30 s), so on a slow or busy computer a claim, or a registry entry in the audit, can end "not decided" or "not confirmed" instead of proved. Never the other way | V: 7 of 22,338 runs | count all work instead | no run ended by the clock |
| **W54** | High | made by the repair of W30: the work of a sum whose limits are not whole numbers is estimated by counting from numerator to numerator, which can be endless; searches on such claims stop far too early, so counterexamples can be missed. No wrong verdict seen | V, 29 December 2026 | **repaired**, 29 December 2026: the estimate uses the same function as the calculation | met: no slow claim among the 7,890 of the second set of 1f; new gate passed |
| **W55** | Medium | the tests still miss 10 of the 60 new planted bugs. The present code is right in all ten places. Eight would give a wrong verdict or drop a condition: equations and strict inequalities whose sides only touch (`BallEval`, `Decide`), a sum with exactly one term, an assumption with a negative denominator, an upper bound read as a lower one in induction, a product with one factor not whole, a negative value for a natural number, a natural number given by an assumption. The others: log 0 in the search for identities, and every second old file not removed | V, 29 December 2026 | one test for each | each of the ten caught; a new list before any new claim about the share |

**Open and Critical: W01, W03, W04.**
