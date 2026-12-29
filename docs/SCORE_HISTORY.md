# Score history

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

Scale and caps: [RESEARCH_CONTRIBUTION_REPORT.md](RESEARCH_CONTRIBUTION_REPORT.md). A score changes only with evidence, never because time has passed.

| Date | Event | Research | Tool | Why |
|---|---|---:|---:|---|
| 27 Dec 2026 | Review of the project's history, code not read | 3.5 | 2.5 | starting point of the version 5 plan |
| 27 Dec 2026 | After phase 8 | about 4 | 2.5 | an outside comparison exists |
| 27 Dec 2026 | **Version 5 audit** | **3.5** | **2** | a checker defect, no advantage under a second judge; a first user meets refused files and a registry that can be erased |

## The areas of the starting scorecard

| Area | Before | After the audit | Reason |
|---|---:|---:|---|
| Experimental method | 7 | 6 | freezing before version 3's blind test cannot be checked from outside; the main judge suited its author's program |
| Honesty and documentation | 8.5 | 8 | misses are published; two sentences about the audit were too strong |
| Software engineering | 7 | 5 | 15 of 36 planted bugs pass; a file can be lost |
| Reproducibility | 6 | 6 (cap) | numbers repeat here; nobody else has tried |
| Exact arithmetic and claims | 7 | 3 (cap) | W22 |
| Search engine design | 4.5 | 5 | evolution shown to matter on other problems |
| Law-recovery evidence | 4.5 | 4.5 | two judges, still one family |
| Performance and scaling | 3.5 | 2.5 | 1,000 rows took 94 s; no time limit |
| Noise and real data | 2 | 2 (cap) | none |
| Comparison with other programs | about 4.5 | 4.5 | second judge added; no Operon |
| Scientific novelty | 3 | 2.5 | no new method; Lean replay of certificates already published by others |
| Proof search | 4 | 3 | no false proof in 4,686, but the tests are the author's own and miss dropped conditions |
| Lean integration | 4 | 2.5 | W23, W24 (both repaired), Windows only |
| Finding new statements | 2.5 | 2 | textbook facts, no filter |
| Zeta and primes | 3 | 3 | confirmed by mpmath; tiny scale |
| Usability | 2.5 | 2 | see above |
| Focus | 3.5 | 3 | the two halves are joined only in a test |
