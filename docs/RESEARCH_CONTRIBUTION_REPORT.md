# What TypedGP contributes to research today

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

*27 December 2026. Deliverable D.* Scores follow the fixed scale of the version 5 plan: 0 absent, 2 prototype, 4 works on the author's own tests, 5 credible on a public benchmark, 6 competitive under
fixed rules, 8 repeated by others and better, 10 best published. **Caps in force:** nobody independent has repeated anything (6), no outside program run on that task (3), no real data (2), the author wrote the
test (4), an open soundness defect (3 on every row that depends on it).

| Area | Score / 10 | Evidence | Novelty | Limitation |
|---|---:|---|---|---|
| Symbolic regression | 4.5 | 50 published equations, equal time, two judges: level with PySR at 30 and 300 s | known parts, combined | one family of laws; Operon not run |
| Physics-informed discovery | 2.5 | units: 64% → 100% on 16 clean laws (REPORTED) | known (AI Feynman) | not compared with anyone; gain gone with noise |
| Structural recovery | 4 | 59% on the blind test (REPORTED); 66% to 84% on clean tables at 300 s, by judge | none in method; levels of equality are carefully done | the author's judge favours the author's program |
| Mathematical representation | 3 | claims with types, domains and exact numbers | known | formulas and claims are two languages, joined only in a test |
| Exact symbolic reasoning | 3 (cap) | 9,952 identities, 0 near-misses | known methods | W22 is open |
| Conjecture generation | 2 | 277 found, 148 verified by Lean | none: textbook facts | no filter for interest; W23 |
| Counterexample search | 3 (cap) | 200 of 200; here 4,381 of 4,686 false claims refuted | known | tries rational points only; W22 |
| Automated proof construction | 3 | 96 of 100 own claims; 0 of 4,686 false ones | known methods | author's own test; no outside set |
| Lean integration | 2.5 | 148 statements | known (certificates to Lean: NSPI, 2026) | W23, W24 (both repaired); Windows only |
| Rigorous numerical analysis | 3 (cap) | 0 misses in 32,997 values and 220,009 terms | none beyond Arb | W22; not compared with Arb |
| Complex analysis and zeta | 3 (cap) | 100 zeros agree with mpmath | none | height 237 against 3·10¹² |
| Scientific equation discovery | 2 (cap) | made-up series only | known (SINDy) | no measured data |
| Complete discovery-to-proof workflow | 1 | the parts exist | possible, as an integration | **the parts are not joined** |
| Reproducible experimentation | 5 | same numbers repeated here; one-command script; failures published | none needed | one machine; versions 2 to 4 are one commit |
| **Overall** | **3.5** | | | |

**Overall is a judgement, not an average.** The comparison pulls it up from the plan's starting 3.5 towards 4; the soundness defect and the independent judge pull it back.

## The questions behind the table

- **Known already?** Yes, for every method. This audit found no algorithm here that is new.
- **Technically better?** Not shown for any part.
- **A capability others lack?** One small one: exact claims, counterexamples, proofs and certified ζ in a single program with no dependency. That is convenience, not science.
- **What could become a contribution:**
  1. *What makes a symbolic regression engine better, measured honestly*: controlled ablations, null results, development gains (28 and 42 points) against the blind gain (14), and evolution adding 4 points on
     familiar problems and 22 on others.
  2. *How the success rule decides the ranking*: the same 2,100 answers under several judges.
  3. *The data-to-verified-statement chain*, once it exists.
- **Not proven:** that any advantage holds on real data, with another person running it, or against Operon.
