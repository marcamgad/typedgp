# Version 3 roadmap

Updated as work proceeds. The reasons are in [V3_AUDIT.md](V3_AUDIT.md).

## The test, fixed in advance

- **Development**: core, extended and Livermore. All have been seen, so results
  on them are evidence of progress, not of quality. Choices are made on seeds
  101 and up.
- **Blind test**: `feynman`, the first 50 equations of Table IV of Udrescu and
  Tegmark (2020), in `src/TypedGP/Feynman.hs`. Transcribed on 2026-12-25 before
  any version 3 code. Versions 2 and 3 are both run on it once, after the freeze.
  **Not fully blind**: whoever builds version 3 has read the list. No result on
  it has been seen, and nothing may be added because an equation needs it.

## Targets, fixed on 2026-12-25

| | Version 2 | Target |
|---|---|---|
| Blind suite, exact | not yet run | at least 20 points above version 2 |
| Extended, exact | 38% | 60% |
| Livermore, exact | 36% | 60% |
| Core, exact | 92% | no lower |
| Core with 5% noise, right structure | not measurable | 70% |
| Reported formulas undefined on their own rows | not counted | none |
| Pure noise: a formula with a term in it | not counted | no more than version 2 |
| Time per run | 1 | at most 1.5 |

One target was set too low. Version 2 had never been measured for structure under
noise, and turned out to have it in 82% of runs, so 70% proves nothing.

## The final test, written down before it is run

One program, two engines (`--engine v2` and `--engine v3`), the same data for the
same seed, default settings otherwise.

| Suite | Seeds | Role |
|---|---|---|
| Feynman, 50 problems, clean | 1 to 10 | **blind**: the headline |
| Feynman, 5% noise | 1 to 10 | blind |
| Core, extended, Livermore, clean | 1 to 10 | seen before, so not evidence of quality |
| Core and extended, 5% noise | 1 to 10 | same |

- **Main measure**: the reported formula *is the law*, that is, equal to it in
  value inside and outside the range of the data. Under noise: the right
  structure, and separately whether the simplest form offered is the law.
- Two of the 50 truths cannot be written in this language (they need arcsin).
  They stay in the count as failures.
- **Test**: the unit is the problem, not the run, since seeds repeat the same
  difficulty. For each problem, the difference in the number of successes;
  then a sign test over the problems that differ, and a bootstrap interval over
  problems for the difference in rate.
- Run once. If a fault in the *engine* shows up it is reported, not fixed and
  rerun. A fault in the *measurement* may be fixed, for both engines, and is
  reported.

## Outcome

Frozen and run once on 2026-12-25. The law is found in 58.6% of blind runs against
44.6%: **14 points, so the target of 20 was missed**. Five runs in 1960 still
reported a formula undefined on its own rows, so that target was missed too. The
others were met. Details in [v3-results.md](v3-results.md).

## After the blind test

The first release of version 3 left out much of the plan. What was added since is
switched on by flags; the default engine is still the frozen one, so the blind
numbers still describe it.

| Phase | Content | State |
|---|---|---|
| 0 | Audit, blind suite, targets | done: [audit](V3_AUDIT.md) |
| 1 | Mathematical correctness | done: [report](MATHEMATICAL_CORRECTNESS_REPORT.md). One known defect in `zeta`, left in place on purpose |
| 2 | Structure: levels of equality, formula families, comparison | done: [report](STRUCTURAL_DISCOVERY_REPORT.md) |
| 3 | Richer language: units, corners, jumps, `min`, `max`, grammar rules | done; weak with noise |
| 4 | Better search: adaptive operators, diversity, semantic crossover | built and measured; **none helped**, all off |
| 5 | Constants with evidence, profile likelihood, four optimisers compared | done |
| 6 | Validation: repeated and nested cross-validation, resampling, added noise, ends of the range | done, and checked against known laws: stable results are usually right |
| 7 | Differential equations, fields, conserved quantities | done; conserved quantities are often imitations when there is noise |
| 7 | Neural guidance (optional) | built in plain Haskell and measured; **no benefit**, off |
| 8 | Comparison with other systems | **not run**: [protocol and tools are ready](SOTA_COMPARISON_REPORT.md) |
| 9 | Registry, reproduction, paper draft | done: [registry](../experiments/registry.json), [how to reproduce](REPRODUCE.md), [draft](PAPER_DRAFT.md) |

## Next

1. The comparison with other systems, on problems chosen by someone else.
2. A new blind set before any change to the default engine. Then turn on `--pieces`
   and repair `zeta`.
3. Noise: units, corners and conserved quantities all lose most of their advantage.
4. Repeat the check of `--study` on problems that were not seen in development.
