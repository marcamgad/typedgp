# Handoff

*End of step C1.6, 29 December 2026.* Check these statements before relying on them.

**Decided by Marc on 28 December 2026:** the V5 plan; step C1 before step B; the flagship claim as worded; PyOperon and data downloads for step B, but only after every licence (NIST's included) is
listed and Marc confirms; published numbers may change. Rules: a failing test first, nothing outside the current sub-step, the frozen search untouched, stop and report after each sub-step.

**Done in C1.1.** `src/TypedGP/Exact/Interval.hs`: numbers and sum bounds beyond the range of doubles. `test/HugeSpec.hs`: 23 tests. `experiments/v5/redteam2/`: the independent claims, the gate and its
results. Defect notices in 21 documents. The two contradictions about PySR resolved. Gate met: 0 of 4,717 false claims accepted, 0 of 2,760 true ones refuted.

**Done in C1.4, first part.** `src/TypedGP/Exact/Lean.hs`, `Normal.hs`: limits of sums and conditions inside them. `test/LeanSpec.hs`: 15 tests. `experiments/v5/redteam3/`: claims, gate, results.
0 wrong statements among 3,706; the gate program prints FAIL for 6 texts Lean cannot read (W37).

**Done in C1.2, with W37 and W43.** `src/TypedGP/Exact/Registry.hs`, `app/Main.hs`: the audit makes every check again; Lean proofs count only with `--recheck`. `test/AuditSpec.hs`: 23 tests.
`experiments/v5/redteam4/`: forged registries, gate, results. 0 of 3,135 serious forgeries accepted, 0 of 1,163 honest entries refused. All 155 published Lean proofs proved again.

**Done in C1.3.** `src/TypedGP/Files.hs`, `src/TypedGP/Exact/RegistryFile.hs`, `Json.hs`, `app/Main.hs`: a registry is updated only if it was read completely, and replaced in one step.
`test/FilesSpec.hs`: 21 tests. `experiments/v5/redteam5/`: damaged files, gate, results. Gate passed. The audit accepts a registry without entries.

**Done as W47.** `src/TypedGP/Exact/Lean.hs`, `Files.hs`: an old answer of Lean is never read as a new one. `test/FilesSpec.hs`: 5 tests.

**Done in C1.4, second part.** `src/TypedGP/Exact/Standing.hs` (new), `Normal.hs`, `Decide.hs`, `Prove.hs`, `Check.hs`, `Registry.hs`: no proof of a claim that says nothing, and warnings. `test/MeaningSpec.hs`:
70 tests. `experiments/v5/redteam6/`: two sets of claims, gate, results. Gate passed on both.

**Failed or open.** The forged-registry gate prints FAIL since C1.4: 120 honest entries follow the old rules. `--refresh` brings such entries up to date (W49).
The program calls itself 0.4.0; nothing is released.

**Not verified.** The Lean runs on the textbook, proof and zeta sets since the repairs: due at the end of C1. Anything on Linux or another computer. About 40 engine modules, not read. The blind test of version 3. What a person has reviewed.
NIST's terms of use.

**Before sharing or tagging anything:** the defect notice must be in it.

**Waiting for Marc:** permission to go on after this report.

**Done in C1.5.** `src/TypedGP/Exact/Limits.hs` (new) holds every limit; `Term.hs`, `Poly.hs`, `Normal.hs`, `Interval.hs`, `Ball.hs`, `BallEval.hs`, `Decide.hs`, `Search.hs`, `Standing.hs`, `Univariate.hs`, `Prove.hs`,
`Registry.hs`, `app/Main.hs`. `test/LimitSpec.hs`: 106 tests. `experiments/v5/redteam7/`: three sets of claims, gate, results. The first round failed, the third passed on the final program.
Also repaired: false proofs through exponents of 2^64 and more (W52, in the defect notices), and a fault of the repair itself (W54). Open: W53, the clock as last limit.

**Done in C1.6.** `test/Known.hs`, `GuardNumbers.hs`, `GuardLogic.hs`, `GuardTables.hs`, `ResultsSpec.hs`: 236 tests. `src/TypedGP/Exact/Zeta.hs`: two functions more, same results. `experiments/v5/planted/`: bugs, gate, results.
Gate met: 50 of 60 new bugs caught, 92.5% of expressions run. Open: the ten bugs that pass (W55).

**Written for W49.** `src/TypedGP/Exact/Registry.hs`, `app/Main.hs`: evidence names its rules, "NOT CONFIRMED (out of date)", `--refresh`. `test/RefreshSpec.hs`, `RulesSpec.hs`, `RulesText.hs`. `experiments/v5/redteam8/`: three gates, results.
The third gate passed, Lean included, after two that failed. The gate of `redteam4` keeps printing FAIL for the 120 old entries. Committed as `a546498`, not pushed.

**Small defects, 30 December.** W55, W56, W57, W41, half of W53; see the [log](RESEARCH_LOG.md). `test/GuardEdges.hs`. Committed in `a546498`.

**30 December, second part.** W50, W51, W53 (`src/TypedGP/Exact/Witness.hs` new, `Standing.hs`, `Term.hs`, `Limits.hs`), W27 (`Lean.hs`, a CI job), W29 (`src/TypedGP/Timed.hs`), W33 (`Reliable.hs`), W03 (`Chain.hs`, `--certify`).
`experiments/v5/redteam9/`, `w33/`, `w03/`. Not committed. **Not verified:** a real Lean on Linux. **Open:** W46, C-0008 in `experiments/discoveries.json` (out of date), W51 on new kinds of claims.

**The fourth gate: part A passed, part B FAILED** (1 + 34, five old claims and C-9691; [log](RESEARCH_LOG.md)). Neither gate nor program was changed after it.

**30 December, evening. W51, W46, W48, W40, C-0008** (`src/TypedGP/Exact/Range.hs` new). **The fifth gate** (`experiments/v5/redteam10/`): part A passed, **part B FAILED**, 152 of the new rule (m). Cause: `runConjecture` and `runInvestigate` in `app/Main.hs` call `doubted` on the entry they have just made again, not on the one in the file. Nothing was changed after the gate. **Next:** a failing test, then ask about the old entry first, in both; then a new round. Not committed. The data of the fifth gate are spent.

**31 December.** That is repaired (`runConjecture`, `runInvestigate`), and **the sixth gate passed both parts** (`experiments/v5/redteam11/`, data spent). Not committed. Still never run: a real Lean on Linux.

**Single next step:** Marc decides who judges the 35 failures. Then a new round, then release 0.4.0. Only when Marc says so. Then step B, real data.
