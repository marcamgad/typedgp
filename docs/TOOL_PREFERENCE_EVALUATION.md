# Would a stranger choose TypedGP today?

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

*27 December 2026. Deliverable E.* Same scale and caps as [the research scores](RESEARCH_CONTRIBUTION_REPORT.md). Also: nothing is released, which caps the overall score at 3. Judgements about rival tools rest on
their own pages and general knowledge; only PySR, gplearn, SymPy, mpmath and Lean were run.

| Task | Score / 10 | Best use | Strongest competitor | Why TypedGP | Why not |
|---|---:|---|---|---|---|
| Symbolic regression | 3.5 | a quick answer on a small clean table | PySR | 2 seconds against a 20-second start; same answer every time | Haskell needed; no Python; 1,000 rows took 94 s |
| Physics equation discovery | 3 | exact data with known units | PySR, AI Feynman | units can rule out wrong laws | gain vanishes with noise |
| Noisy scientific data | 2 (cap) | none yet | PySR, Operon | says when the target was not reached | behind PySR at 30 s by the second judge, level by the frozen one; never tried on real data |
| Structural recovery | 3.5 | one outer function around a sum | PySR | finds ratios PySR missed | loses on noisy tables |
| ODE and PDE discovery | 2 | teaching | PySINDy | one command | never compared; small library of terms |
| Exact identities | 3 | rational identities with their domain | SymPy, Mathematica | prints the conditions; refuses to guess | W22; no trigonometric or logarithm rules |
| Counterexample search | 3 | a quick test of an inequality | Mathematica, or a short script | exact, one line | rational points only; W22 |
| Conjecture generation | 1.5 | none | Ramanujan Machine, TxGraffiti | | finds textbook facts |
| Automated proving | 2.5 | sums and one-variable inequalities, with readable proofs | Lean with Mathlib | proves some sums Lean's fixed tactics do not | tiny range |
| Formal verification | 1.5 | none | Lean itself | | needs Lean anyway; Windows only; W23, W24 (both repaired) |
| Rigorous numbers | 2.5 | certified ζ values without installing anything | Arb in FLINT, mpmath | no dependency | far fewer functions |
| Computational number theory | 1.5 | checking a few known results | PARI/GP, Arb | | very small scale |
| Complete discovery workflow | 1 | none | a scientist with PySR and SymPy | | the chain does not exist |
| **Overall** | **2** | | | | |

**Overall is lower than the starting 2.5**, because of what a first user meets:
- a normal CSV file is refused, since its header line is "not a number";
- a damaged registry is silently replaced (W25; repaired on 28 December 2026);
- a claim with a huge number can come back "Proved" and be false (W22).

**One group might prefer it now:** someone who already has GHC, has small clean tables, and needs the same answer every time with no dependencies.

## What would change a stranger's mind

| Change | For whom |
|---|---|
| A download that runs, reads CSV with headers and gives a formula within 15 minutes | everybody |
| A small Python wrapper | almost every user of PySR |
| A time limit that is always kept, and 10,000 rows | anyone with real data |
| The finished chain: formula, domain, and a consequence checked by Lean | the only reason nobody else offers |
