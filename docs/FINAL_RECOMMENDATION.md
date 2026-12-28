# Final recommendation

*27 December 2026. Deliverable H.*

**Repair the soundness defects first, then test on real data, then build the chain from a table to a Lean-checked statement. Stop adding features until those three are done.**

| Question | Answer |
|---|---|
| **Is TypedGP competitive today?** | Only in finding formulas in small tables. By the second judge: ahead of PySR on clean tables at 5 seconds (65% against 43%), about level on clean tables at 30 and 300, and with noise level at 5 and 300 and behind at 30 (28% against 44%). The frozen judge, written by TypedGP's author, is kinder: 66% each with noise at 30 seconds. Elsewhere, no. Operon and real data are untested |
| **Is it genuinely different?** | In packaging, yes: search, exact claims, counterexamples, proofs and certified ζ in one program with no dependencies. In methods, no: nothing here is new |
| **Strongest research contribution** | its experimental record: targets fixed in advance, misses and null results published, and a measured gap between development gains (28 and 42 points) and the blind gain (14) |
| **Weakest subsystem** | by function, the chain, which does not exist. By trust, the registry's audit, which said "every status follows from its evidence" about a forged proof (repaired on 28 December 2026) |
| **What next?** | step C1 of the [plan](V5_ROADMAP.md) |
| **What not to build?** | more ζ, more conjectures, neural guides, new evolutionary operators |
| **Route to a publication** | paper 1, on what improved the engine and how the success rule changes the ranking. It needs one new sealed problem set, Operon, and real data. The chain is paper 2, after someone else has run it |
| **What would make a researcher choose it?** | a result no other tool gives: a formula together with its domain and a machine-checked consequence, or a clear refusal. And a download that works in 15 minutes |
| **Evidence needed before "state of the art"** | Operon and PySR under rules frozen in public; SRBench; 20 real data sets; three or more seeds; repeated by someone else |

## The three strongest reasons to reject it today

1. **Its checker has called false claims proved**, a mistranslated false claim passes in Lean, its audit accepts a forged proof, and its tests would miss 15 of 36 such bugs. The first three were repaired on 28 December 2026. A tool that sells certainty is judged by this first.
2. **Only one advantage over PySR survives the second judge: clean tables at 5 seconds.** The leads at 300 seconds, and all leads with noise, came from a rule written by TypedGP's author. Times between 5 and 30 seconds were not tested. There is no real data, and Operon is missing.
3. **The main idea is not built.** The two halves are not connected, and nobody else has run any of it.

## Does genetic programming earn its place?

**Yes, on the present evidence, which corrects the project's own view.** On 50 equations not used in development, evolution adds 22 points on clean tables (12 to 34) and 20 with noise (10 to 32). The figure of 4 points came from
problems used in development. Two reservations: one seed on one family of laws, and evolution had twice the computing time. The rule in §10A asks for a second benchmark, so this is not final.

Regression still comes first: it solves 44% of the clean tables alone. "Regression first, evolution second" is a fair description.

## What to delete or archive

| Archive, keeping the results | Why |
|---|---|
| adaptive operators, MAP-Elites, semantic crossover, neural guide with its weights, age-fitness | no measured gain |
| growth of ζ and prime checks | keep as a test of the arithmetic, stop extending |
| `zeta` and `gamma` in the default search | slow, inaccurate and rarely useful: off by default in the next version |

Nothing should be deleted from the record of experiments.

## The flagship claim

Proposed, slightly narrower than the plan's:

> For tables produced by rational laws with rational constants, TypedGP returns the formula, the region where it is defined, and consequences of it checked by Lean, and it abstains when the data do not support a law.

**What would disprove it**, on tables prepared by someone else:
- one Lean-checked statement that is false, or that does not say what the report says;
- an accepted law on any of 10 tables without one;
- fewer than 15 of 20 lawful tables completed.

It must never say that the data prove a law of nature.
