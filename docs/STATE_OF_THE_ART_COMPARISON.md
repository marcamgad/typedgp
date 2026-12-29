# TypedGP and published work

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

*27 December 2026. Deliverable C.* Each source marked "opened" was opened for this comparison: papers by their arXiv page, tools by their own page. Numbers
from different papers are **not comparable**: problems, time limits and judges differ. What could not be opened is listed at the end and nothing is claimed from it.

## In short

- **Finding formulas:** the methods here are known. Against PySR under equal time, a second judge finds an advantage only on clean tables at 5 seconds, and **no reliable advantage** at 30 or 300 seconds.
- **From data to proof:** this has been done, in other forms, by AI-Descartes and AI Hilbert. Neither ends in Lean. One extended web search found no published system that joins
  symbolic regression to Lean, which means "none found" and not "none exists".
- **Proofs, conjectures and ζ:** each part has far stronger specialists.

## 1. Finding formulas

| System | Source, date | What it does | TypedGP beside it |
|---|---|---|---|
| **PySR** | arXiv 2305.01582, May 2023; version 2.7.3 run here | evolution in Julia, many settings, real-world benchmark of 9 laws | compared in section 2 |
| **Operon** | its repository | evolution in C++ with least squares for constants | **not run: the largest gap in the comparison** |
| **eggp** | arXiv 2501.17848, v2 April 2025 | equality graphs stop repeated work; built on Haskell's `srtree`. Mean rank 2.50 on 12 data sets, Operon 2.83, PySR 3.17 | closest neighbour in language and in the problem of equal formulas; TypedGP has a normal form and no equality graph |
| **GP-GOMEA** | arXiv 1904.02050 | learns which parts of formulas belong together | no counterpart |
| **RILS-ROLS** | its repository, 2023 | local search plus least squares | close to TypedGP's regression core |
| **SINDy**, PySINDy | arXiv 1509.03580 | sparse regression for equations of motion | TypedGP's `--ode` and `--pde` follow the same idea; never compared |
| **AI Feynman** | arXiv 1905.11481 | splits a problem using units and symmetry; source of the 100 equations | units are an option here |
| **HybridSR** | arXiv 2612.12051, 7 December 2026 | several strategies together; its abstract reports 91.3% on SRBench | the direction the field is taking |
| Independent study | arXiv 2603.22429, v2 November 2026 | exact recovery on 120 Feynman equations: Operon 39.8%, PySR 36.2%, with unequal time limits | no comparison possible |
| **SRBench** | arXiv 2107.14351; repository | 252 data sets, 14 methods; the 2025 edition has 25 methods on 24 data sets and more | TypedGP has not been run on it |
| LLM-SRBench, SRSD | arXiv 2504.10415, 2206.10540 | problems made to resist memorised formulas, and realistic ranges | not run |

"Regression over a library of terms, wrapped in 1/y, log y or y²" and "description length decides" are combinations of known ideas. TypedGP's own measurement shows that the outer
functions carry most of the gain of version 3 (66% → 38% without them, on development problems: REPORTED).

## 2. The comparison with PySR and gplearn, judged again

The frozen judge was written by TypedGP's author. All 2,100 saved answers were therefore scored again with SymPy, by rules
[written and hashed first](../experiments/v5/judge-rules.md), following SRBench's definition: right up to one added constant or one factor. VERIFIED.

Share right, recommended settings, TypedGP / PySR / gplearn:

| | Frozen judge (primary) | SRBench definition | the same, checked by values | Exact constants |
|---|---|---|---|---|
| Clean, 5 s | 70 / 44 / 4 | 65 / 43 / 3 | 71 / 46 / 3 | 69 / 46 / 3 |
| Clean, 30 s | 74 / 64 / 14 | 70 / 68 / 10 | 76 / 70 / 10 | 74 / 70 / 10 |
| Clean, 300 s | 80 / 68 / 28 | 76 / 66 / 26 | 84 / 80 / 28 | 82 / 80 / 28 |
| 5% noise, 5 s | 64 / 37 / 4 | 22 / 27 / 3 | 25 / 28 / 3 | 19 / 26 / 2 |
| 5% noise, 30 s | 66 / 66 / 18 | 28 / 44 / 12 | 32 / 50 / 12 | 26 / 42 / 10 |
| 5% noise, 300 s | 70 / 50 / 26 | 26 / 28 / 20 | 30 / 32 / 24 | 24 / 26 / 22 |

TypedGP minus PySR by the SRBench definition, by problem, p not corrected:

| | Difference | p |
|---|---|---:|
| Clean, 5 s | **+22** (+13 to +32) | < 0.0001 |
| Clean, 30 s | +2 (−4 to +10) | 1.0 |
| Clean, 300 s | +10 (+2 to +20) | 0.06; by values +4, p = 0.69 |
| Noise, 5 s | −5 (−18 to +8) | 0.66 |
| Noise, 30 s | **−16** (−30 to −2) | 0.06; by values −18, p = 0.04 |
| Noise, 300 s | −2 | 1.0 |

- **Conclusion:** at 30 and 300 seconds there is no reliable advantage over PySR, and with noise at 30 seconds PySR is ahead. TypedGP leads at 5 seconds on clean tables, and only there.
- **66 / 66 and "PySR is ahead" are both right, under different judges.** With 5% noise at 30 seconds each program has 33 of 50 under the frozen judge; under the SRBench
  definition TypedGP has 14 and PySR 22. Rows: `experiments/v5/judge2.csv`, `budget` 30, `setting` tuned, `variant` noisy; columns `frozen` and `A`; lines 1603 to 1701 (PySR) and 1703 to 1801 (TypedGP).
- "Second" or "independent" judge means other code and a published definition. It was still written in this project, not by an outsider.
- **Start-up was not counted, which helped PySR.** The 5-second limit began after PySR was loaded and compiled. Here loading took 8 to 45 seconds, and the first
  search with a 5-second limit took 17 to 18 seconds against 5.3 for the second. A fresh PySR process cannot answer in 5 seconds on this machine; in a long session the cost is paid once.
- **The success rule decides the ranking.** Under noise TypedGP falls from 66% to 28% at 30 seconds by changing only the judge, PySR from 66% to 44%. This is worth studying in its own right.
- gplearn is a weak opponent. Beating it proves little.
- These 50 equations are used up. They cannot show that a later change is an improvement.

## 3. From data to a proof

| System | Source | Ends with | Difference |
|---|---|---|---|
| **AI-Descartes** | arXiv 2109.01634, Nature Communications 2023; code and three measured data sets under MIT | formulas checked against background theory with the prover KeYmaera X; Kepler, time dilation, Langmuir | asks "does theory imply this formula?" TypedGP would ask "what follows from this formula, and where?" |
| **AI Hilbert** | arXiv 2308.09474, v3 April 2024, Nature Communications 15:5922 | polynomial laws from data **and** axioms, with certificates from an optimisation solver | the closest prior work. Its certificates are not checked by a proof assistant |
| **NSPI** | arXiv 2605.15445, May 2026 | sum-of-squares certificates turned into Lean proofs | **already does** what TypedGP plans for its 42 unverified proofs |

What may still be open: a table goes in, and out come a formula with exact constants, its domain, consequences checked by Lean, and an honest refusal when the data do not support any. It is an
integration, not a new method. It would need to be shown useful.

## 4. Conjectures and proofs

| System | Source | Beside TypedGP |
|---|---|---|
| Ramanujan Machine | arXiv 1907.00205, Nature 2021 | conjectures about constants that were new. TypedGP's 148 verified statements are textbook facts |
| TxGraffiti, SCALAR | arXiv 2409.19379, 2605.10327 | conjectures from data, with filters for interest. TypedGP has no such filter |
| Lean provers | arXiv 2610.38174, October 2026: 669 of 672 PutnamBench problems reported | TypedGP: 96 of 100 easy claims of its own author's choosing. Not in the same class |

## 5. Certified numbers and ζ

FLINT with Arb (arXiv 1611.02831) provides ball arithmetic for a very large set of functions and is widely used. TypedGP's `Ball` covers what ζ needs, with no dependency. No feature here goes beyond Arb. For ζ,
Platt and Trudgian (arXiv 2004.09765) reach height 3·10¹², and TypedGP 237.

## Not opened, so nothing is claimed

uDSR's rate on SRBench (only shown in a figure), the text of Melquiond 2008 on intervals in Coq, the site of CoqInterval, and LeanConjecturer (seen in search results only). TxGraffiti 2, OEIS and the Mathlib tactics
were not compared by running them.

## Sources

[PySR](https://arxiv.org/abs/2305.01582) · [eggp](https://arxiv.org/abs/2501.17848) · [GP-GOMEA](https://arxiv.org/abs/1904.02050) · [SINDy](https://arxiv.org/abs/1509.03580) ·
[AI Feynman](https://arxiv.org/abs/1905.11481) · [HybridSR](https://arxiv.org/abs/2612.12051) · [2603.22429](https://arxiv.org/abs/2603.22429) · [SRBench](https://arxiv.org/abs/2107.14351) ·
[LLM-SRBench](https://arxiv.org/abs/2504.10415) · [SRSD](https://arxiv.org/abs/2206.10540) · [AI-Descartes](https://arxiv.org/abs/2109.01634) · [AI Hilbert](https://arxiv.org/abs/2308.09474) ·
[NSPI](https://arxiv.org/abs/2605.15445) · [Ramanujan Machine](https://arxiv.org/abs/1907.00205) · [TxGraffiti](https://arxiv.org/abs/2409.19379) · [SCALAR](https://arxiv.org/abs/2605.10327) ·
[EasyProver](https://arxiv.org/abs/2610.38174) · [Arb](https://arxiv.org/abs/1611.02831) · [Platt and Trudgian](https://arxiv.org/abs/2004.09765)
