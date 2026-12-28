# Handoff

*End of step C1.3, 28 December 2026.* Check these statements before relying on them.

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

**Failed or open.** Planted-bug gate 58%, coverage gate not met.
The repaired program still calls itself 0.3.0 (W41).

**Not verified.** The Lean runs on the textbook, proof and zeta sets since the repairs: due at the end of C1. Anything on Linux or another computer. About 40 engine modules, not read. The blind test of version 3. What a person has reviewed.
NIST's terms of use.

**Before sharing or tagging anything:** the defect notice must be in it.

**Waiting for Marc:** permission to go on after this report.

**Single next step:** the rest of C1.4 in [V5_ROADMAP.md](V5_ROADMAP.md): undefined sums and impossible assumptions (W26).
