# Version 5: what is missing, and the plan

*27 December 2026. Deliverables F and G. **Waiting for approval: no code has been changed.*** W numbers are in [WEAKNESS_REGISTER.md](WEAKNESS_REGISTER.md).

## 0. Where this stands, 2 January 2027

**The search is frozen, for good.** The real-data study (B3) reached the stop rule fixed before it: on SPARC a plain linear regression with extra terms was more than 5% better on **31 of 60** galaxies, and the limit was 31. Marc Youssef accepted it on the same day.

| Verdict ([result](../experiments/v5/realdata/results/README.md)) | NIST | SPARC |
|---|---|---|
| S1, median error against the better rival at most 1.10 | met, 1.018 | met, 0.939 |
| Stop rule against the regression | not reached, 0 of 11 | **reached, 31 of 60** |
| PySR, Operon | no difference shown | no difference shown |

| Verdict | Result |
|---|---|
| **S2**, silent without a law | **not met**: 46 of 56, needed 51 |
| **S3**, not silent for no reason | **not met**: 8 of 60, at most 6 |

**What may not be claimed:** that TypedGP is as good as, or better than, PySR or Operon; that it beats a simple regression on real data; that it found a law; that its silence or its warning can be relied on; anything about its formulas beyond the range of the data. NIST is never used to soften SPARC.

| Step | Now |
|---|---|
| A | as below |
| B1, B3 | done. The study is not repeated, with another seed or otherwise |
| B2, B4 | **dropped**: they measure the search |
| C1 | as below; the release still waits for the [table reader](WEAKNESS_REGISTER.md#open-faults-of-the-table-reader) |
| **D, the chain** | the only building work left. New plan: [CHAIN_PLAN.md](CHAIN_PLAN.md), **proposed, not approved** |
| E | after D |
| F | **dropped**: it repairs the search |
| G | paper 1 with the SPARC stop, S2 and S3 in its summary; then the chain, if it passes |

*The rest of this page is the plan as it was before the study.*

## 1. Missing capabilities, in order

Mathematical importance, research impact, difficulty, risk reduction and benefit: H high, M medium, L low.

| # | Missing | Severity | Math. | Research | Difficulty | Risk reduction | Benefit |
|---:|---|---|---|---|---|---|---|
| 1 | A checker and a translation that never prove something false (W22, W24, W26) | Critical | H | H | L | H | H |
| 2 | An audit that cannot be fooled, and does not lose files (W23, W25) | Critical | M | H | L | H | H |
| 3 | Tests that notice unsound changes (W28) | High | M | M | M | H | M |
| 4 | Evidence on measured data (W01) | Critical | L | H | M | H | H |
| 5 | One command from a table to a Lean-verified statement (W03) | Critical | M | H | M | M | H |
| 6 | Operon, SRBench, and a fair judge (W02, W35) | High | L | H | M | H | M |
| 7 | "No reliable law" as an answer (W33) | High | M | H | M | H | H |
| 8 | A download, CSV headers, a time limit, a Python wrapper (W14, W29, W32) | High | L | M | M | M | H |
| 9 | Another person's repetition (W13) | High | L | H | L here, depends on others | H | H |
| 10 | Lean on Linux and macOS (W27) | High | L | M | L | M | M |
| 11 | Clean constants: no useless offset, more digits | Medium | L | M | L | L | M |
| 12 | Lean replay of the 42 internal proofs (W11) | High | H | M | H | H | M |
| 13 | Composed outer functions (W08) | High | M | M | H | L | M |
| 14 | A filter for interesting conjectures (W17) | Medium | M | L | H | L | L |

## 2. The plan

One research question and one engineering task at a time. **A step that misses its exit test twice is stopped**, and the reason is written down. "Compute" is for this laptop. Nothing here needs paid services.

### Step A. Finish the audit
Nearly done. Left: about 40 engine modules to read (W39). **Exit:** ledger complete.

### Step C1. Soundness repairs *(first, before the external tests)*
The plan of record puts step B before step C. **Swapped, approved on 28 December 2026**, because the repairs are small, are independent of the search, and every exact-layer score is capped at 3 until they are done.

| Task | Change | Acceptance test |
|---|---|---|
| C1.1 | `Interval.exact` outside the range of doubles | red team with a **new** generator, 3,000 or more false claims, a third with huge numbers: 0 accepted, 0 true ones refuted. **Done, 28 December 2026: met in the first round** |
| C1.2 | the audit marks Lean records "not checked again" and fails on them without `--recheck` | `forged.json` refused; new kinds of forgery, written by someone else. **Done, 28 December 2026** ([report](RED_TEAM_REPORT.md), 1d) |
| C1.3 | registry: stop on any reading error, write safely | damaged file unchanged, exit 1. **Done, 28 December 2026** ([report](RED_TEAM_REPORT.md), 1e) |
| C1.4 | bounds with subtraction; conditions inside sums; impossible assumptions labelled | F3, F4 examples; a table of every difference between Lean's functions and TypedGP's, one test each. **Bounds: repaired on 28 December 2026** ([report](RED_TEAM_REPORT.md), 1c). **The rest: repaired on 28 December 2026** (1f) |
| C1.5 | limits on the size of numbers | F7 examples answered in 1 s. **Done, 29 December 2026: met in the third round.** The first failed; after the second an older gate showed a fault of the repair (W54) ([report](RED_TEAM_REPORT.md), 1g) |
| C1.6 | tests for the 15 surviving bugs | 80% or more of a **new** list of bugs caught; 90% of expressions run. **Done, 29 December 2026: met in the first round**, 50 of 60 (83%) and 92.5% ([audit](V5_AUDIT.md), section 5) |
| W49 | registries made under older rules | 0 forgeries accepted, before or after `--refresh`. **Met on 30 December 2026, in the third round**, after two gates that failed ([report](RED_TEAM_REPORT.md), 1h). Committed |
| W50, W51, W53 | values that are hard to find; needless conditions; no clock | the targets in the [log](RESEARCH_LOG.md). Met on claims, but for the 60 seconds on a busy computer. **The fourth gate failed on registries**, 30 December 2026: not settled |
| W51 again, W46, W48, W40 | needless conditions on new claims; commands and altered entries; two Lean runs; huge constants | Met. The fifth gate failed part B by W46; after the repair **the sixth gate passed both parts** on 31 December 2026 ([log](RESEARCH_LOG.md)) |
| W27, W29, W33, W03 | Lean on Linux; `--time-limit`; NO RELIABLE LAW; `--certify` | written on 30 December 2026, results in the [log](RESEARCH_LOG.md). Lean on Linux never run; no table by someone else tried with `--certify` |

**Must not change:** the frozen search (`same.sh` identical on six suites). Published numbers may change: after C1 every proof, Lean, refutation and zeta result is run again and
reported old against new.
**Version:** 0.4.0, with 0.3.0 tagged as it is, and a public note about the defect.
**Compute:** under one hour. **Not done:** new mathematics.
**Stop rule:** if a second round of new false claims still finds an accepted one, remove interval proofs from `--check` and keep only normal forms and ball arithmetic.

### Step B. Outside evidence
| Task | Exit test |
|---|---|
| B1. Freeze the judge: one rule for added constants and small terms, tried on typical flaws of every program | published before any run |
| B2. Operon on the 50 spent equations, as a labelled later arm *(dropped)* | table published |
| B3. [Real-data study](REAL_DATA_STUDY.md) | results for each data set, losses included |
| B4. Evolution on and off, at equal computing time, on a second new set *(dropped)* | §10A rule applied |

**Compute:** about 23 hours for B3 with four runs at a time, 5 to 6 for B2 and B4 together. **Needs from you:** permission to install Operon and download the data, and someone else to seal one problem set.
**Stop rule:** if TypedGP loses to linear regression with extra features on most data sets, stop work on the search and keep only the chain and the paper. **Reached on 2 January 2027** (section 0).

### Step D. The chain, thin and complete
One command: table → formula with exact constants → claim with its domain → counterexample search → Lean → report.

| Decision | Proposal |
|---|---|
| Class of laws | rational functions with rational constants, on a stated box of inputs |
| Statements | the formula is defined on the box; bounds; increasing or decreasing in an input; a conserved quantity when one is claimed |
| Constants | the simplest fraction inside the 95% interval, with the interval printed |
| Refusal | when repeated searches disagree, or rows are dependent, or the error is not explained by noise |
| The report must say | "Lean checked this consequence of the fitted formula. The data do not prove that nature obeys the formula." |

**Exit:** 30 tables prepared by someone else, 10 of them without a law. All Lean-checked statements true, none of the 10 accepted, and 15 or more of the 20 completed.
**Depends on:** C1, W27. **Stop rule:** two misses, and the project falls back to paper 1.
**With it:** CSV headers, a time limit, a download for Windows and Linux, a small Python wrapper.

### Step E. Someone else runs it
[REPRODUCTION.md](REPRODUCTION.md) on another machine, and three strangers for at most one hour each. **Exit:** the same numbers, and a first formula within 15 minutes.

### Step F. Repair what the measurements show to be weak *(dropped on 2 January 2027)*
Candidates: useless offsets and digits; roots around products; noise. Each on new problems, each with an ablation.

### Step G. Release and papers

```mermaid
flowchart LR
  A[A audit] --> C[C1 soundness] --> D[D chain] --> E[E other people] --> G[G release, paper 2]
  C --> B[B outside evidence] --> F[F repairs] --> G
  B --> P[paper 1]
```

## 3. Not now

More work on ζ or the Riemann Hypothesis; more conjectures; neural or language-model guidance; new evolutionary operators; equality graphs before `eggp` has been compared; more functions in the claim language.
