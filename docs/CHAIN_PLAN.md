# The chain from a table to a proof: plan

*2 January 2027. **Proposed, not approved. Nothing of it is built.*** It replaces step D of the [roadmap](V5_ROADMAP.md). The search is frozen: see section 0 there.

## The question

Can TypedGP give a certificate for a formula from a table, **refuse when there is no law**, and **never certify a formula that blows up**?

A certificate says: this formula, with these exact fractions, fits these rows; on this box of inputs it is defined, stays between these bounds, rises or falls so; Lean has checked that. It never says that nature obeys it, and **never that the search is good**.

## What exists, and what is wrong with it

`--certify` searches three times, asks for agreement, turns constants into fractions, guesses statements and has Lean prove them. Read in the code today:

| Gap | Where |
|---|---|
| Below 20 rows nothing is ever doubted | `Reliable.hs`. The three shuffled tables that TypedGP did not stay silent on in the study had 11 rows |
| The doubts look only at the rows that the formula was fitted to | `Reliable.hs` |
| If the formula may divide by 0 in the box, this becomes a statement that fails. The formula is shown and recorded all the same, and only the exit status tells | `Chain.hs`, `runCertify` |
| The bounds are whatever the formula does on a grid, however far from the data that is | `Chain.hs` |
| Nothing is said about what happens just outside the box | |

## What must not change

- **No search code, no setting of the search.** The chain calls the search as it is. `same.sh` must be identical on its six suites after every step.
- The study is not repeated. **Its tables are not used at all**, neither to develop nor to test: NIST, SPARC, their shuffles, and the walks of seed 20270101. Nor are the spent tables of W33 (seeds 990001 and up).
- S2, S3 and the SPARC stop stay as they are. If this plan succeeds, it is a result about certificates, not a repair of S2.

## What would be built

All of it comes after the search and can only refuse.

| Step | What | First a failing test |
|---|---|---|
| **K1. Enough rows** | refuse below 20 rows, or below 8 rows for each constant of the formula | 11 shuffled rows |
| **K2. Rows never seen** | a fifth of the rows, in one piece along an input, is taken away before any search. The formula must be better there than the mean, by two standard errors | a formula that only remembers its rows |
| **K3. Control tables** | the same search on tables of the same rows whose targets are moved round against the inputs, so that every law is broken and the slow drift stays. The real table must fit better than all of them. 19 or 39 of them: measured in development, then fixed | two random walks |
| **K4. No blow-up inside** | a certificate needs a **proof** that the formula is defined on the whole box and stays within the range of the measured targets, widened by half its width on each side. No proof, no certificate | a pole between two rows |
| **K5. A word about outside** | the certificate covers the box only. It also looks a quarter of each input's range beyond it: either the same bounds are proved there, too, or it names the input and the side where they are not | a pole just outside |
| **K6. The printed formula is the certified one** | the exact fractions are printed in full, and its error is computed from the printed text (W61, for the chain only) | a constant that four decimals spoil |

## The pass rule

Fixed before anything is built. The sets are made after the program is finished, and run once.

**Silence without a law.** 200 new tables, 25 of each of eight kinds: shuffled; random walks; slowly changing series; two unrelated trends; heavy tails; a few wild rows; separate clusters; 8 to 19 rows.

| Rule | Passed if |
|---|---|
| **N1** | a certificate for **at most 4 of 200** |
| **N2** | and for at most 2 of 25 in every kind |
| **N3** | on 100 new tables **with** a law of the chain's class, 20 rows or more, noise up to 5%: a certificate for **at least 75** |
| **N4** | on at least 95% of those certificates the formula stays within the noise of the true law, as root mean square over the box |

N3 is there because refusing everything would pass N1. 4 of 200 means: the true rate is below 4.6% with 95% confidence. A program that is wrong in 5% of cases passes N1 with a chance of 2.6%, one that is wrong in 2% with 63%.

**Formulas that blow up.** They are handed straight to the checks, without a search, so that a lucky search cannot hide a fault.

| Rule | Set | Passed if |
|---|---|---|
| **B1** | every certificate given in N1 to N4 and B3, each at 100,000 places in its box, the neighbourhood of every zero of a divisor included | **0** places undefined or outside the certified bounds |
| **B2** | 100 new bad formulas that fit their rows: a pole between rows, a pole on the edge, a narrow spike between rows, high powers | **0** certificates |
| **B3** | 100 new harmless formulas | at least 90 certificates |
| **B4** | 60 new formulas, harmless in the box, that blow up within a quarter of the range beyond it | **60 of 60** named in the certificate |

**And:** every statement that a certificate calls proved is true, checked by exact evaluation and by Lean run again: 0 exceptions.

**All of N1 to N4, B1 to B4 and the last line must hold.** There is no joint score. One miss is a FAIL and is published as one.

## The sets

1. **Development:** my own generator, seeds published, as often as needed. Never quoted as a result.
2. **The gate:** generator, tables and the script that judges them written by a separate session, which gets this page and not the code. Hashes public before the run. It is the same kind of AI, so this is **not** an independent review.
3. **The exam:** 30 tables made by **a person** who is not the author, 10 of them without a law, measured ones if possible. Passed if none of the 10 and at least 15 of the 20 are certified, and every proved statement is true. Only this may be called outside evidence.

## Stop rule

- The gate may be tried **twice**, each time on a new set. After a second FAIL the chain ends as it is, labelled as failed, and only the paper goes on.
- If N3 is missed because the frozen search does not find the laws, that is a FAIL like any other. The search is not touched and the 75 is not lowered.

## Order

| | | Ends with |
|---|---|---|
| 1 | this page approved, its hash public | your word |
| 2 | K1 to K6, one at a time, each with its failing test; `same.sh`; all tests | a report after each |
| 3 | development numbers, and the choice of 19 or 39 | settings frozen, program hashed |
| 4 | the gate | PASS or FAIL, published |
| 5 | the exam | the same |

Cost: no money. Each control table is one more search, so a certificate takes 20 to 40 times as long as today. How long that is will be measured in step 3 and written here before the gate.

## Strongest reasons why this could fail

- **The class is small:** only + − × ÷ and whole powers. Many real laws are refused from the start.
- **N1 and N3 pull against each other.** K2 and K3 may refuse laws that are true but noisy.
- **Moving targets round is not a perfect control.** A true law in a periodic input survives it, and would be refused.
- **Made-up tables are not measured ones.** TypedGP's warning went from 60 of 60 on its own tables to 13 of 20 on the study's random walks. The same can happen here; that is why the exam counts.

## To be decided by Marc Youssef

1. The numbers in the pass rule.
2. Who makes the 30 tables of the exam.
3. Whether the [open faults of the table reader](WEAKNESS_REGISTER.md#open-faults-of-the-table-reader) are repaired before the gate. Until then the gate's files are written with commas and compared number by number, as in the study.
