*The report as it was given on 2 January 2027, minutes after the run, by the AI agent that ran the study. Word for word; only its link points to this folder, and a last part about other programs on the author's computer is left out. Every number of the verdict comes from [report.md](report.md), which the published script made. Sections 4 to 6 were written when the result was known.*

# Real-data study: the stop rule was reached on SPARC

All 2,926 jobs finished at 07:44 on 2 January with no crashes, late answers or restarts. I changed nothing. Separate code of mine gives the same stop-rule counts (0 of 11, 31 of 60).

## 1. Verdict

| | NIST | SPARC |
|---|---|---|
| **S1**, good enough to go on | **Met**: median error 1.018 times Operon's, the better rival (limit 1.10) | **Met**: 0.939 times Operon's |
| **Stop rule**, against the regression | **Not reached**: 0 of 11 lost (limit 6) | **Reached: 31 of 60 lost (limit 31)** |

| | Result | Needed |
|---|---|---|
| **S2**, silent without a law | **Not met**: 46 of 56 | 51 |
| **S3**, not silent for no reason (NIST blocks only) | **Not met**: 8 of 60 | at most 6 |

One of the two studies is enough, so **work on the search stops**.

## 2. Every table
The [full report](report.md) has every error, formula, size, time and failure. It was made by the published script. No program failed to answer on any table. The only blanks are the accepted law on the mass table, which has none.

## 3. Wins, losses and ties

| TypedGP against | NIST: wins / losses / ties | SPARC: wins / losses / ties |
|---|---|---|
| PySR | 6 / 2 / 3, p = 0.29 | 36 / 19 / 5, p = 0.030 |
| Operon | 4 / 5 / 2, p = 1.00 | 32 / 18 / 10, p = 0.065 |
| **Regression** | 10 / 0 / 1 | **26 / 31 / 3** |
| Boosting | 11 / 0 / 0 | 40 / 15 / 5 |
| Mean | 11 / 0 / 0 | 55 / 4 / 1 |
| Accepted law | 3 / 6 / 2 | 53 / 6 / 1 |

After Holm's correction, all four comparisons with PySR and Operon say **"no difference shown"**. The smallest p, 0.030, needed to be 0.0125.

**End blocks, beyond the data:**

| TypedGP against | NIST | SPARC |
|---|---|---|
| PySR | 8 / 2 / 0 | 29 / 24 / 7 |
| Operon | 7 / 2 / 1 | 22 / 25 / 13 |
| Regression | 7 / 3 / 0 | 43 / 13 / 4 |
| Accepted law | 5 / 5 / 0 | 21 / 34 / 5 |

- **Worst miss:** on UGC02916 one TypedGP formula explodes, with an error of 2 × 10²⁵.
- **No law present:** TypedGP was silent on 33 of 36 shuffled tables, but only 13 of 20 random walks.
- **Accepted form:** no program found it on any of the 55 NIST blocks.

## 4. The worst cases, read by hand (post hoc; the result stands)
I read each searching program's 10 worst inside blocks, by error divided by the mean's.

- **TypedGP:** all 10 are galaxies. Most of the formulas are too simple, such as a straight line in one input. NGC1090 and UGC03580 have invented terms.
- **PySR:** mostly overgrown formulas with poles. On Eckerle4, one row next to a pole makes its error 48 times the mean's.
- **Operon:** mostly smooth formulas that bend the wrong way in the gap. Five blocks are in all three lists, so those gaps are simply hard.

**Possible unfairness to TypedGP**
- **Time:** the regression had no time limit. On 92 of 300 galaxy blocks it took over 90 seconds, the cut-off for the searching programs. Counting those as no answer would give 24 losses, not 31. We removed that limit ourselves before the run, so this is no excuse.
- **Gap-filling:** the regression chooses its penalty on blocks in one piece, which is what the test measures. TypedGP does not.
- **Rounding:** TypedGP's printed numbers fit the training rows 2 to 16 times worse than its full-precision ones on 9 blocks of Kirby2, Misra1 and Eckerle4. That is its own fault, and it affected no inside block on SPARC.
- **Search time:** it used about 53 of its 60 seconds, and its rivals used all of theirs.

**Possible unfairness in its favour**
- **The author knew the data:** the author of TypedGP's code knew the accepted NIST laws.

**S2 and S3 use different readings of the warning.** I chose the stricter one for each before the run. If any warning counts, S2 passes (53) and S3 fails (8). If only a warning on the final formula counts, S3 passes (3) and S2 fails (46). Neither reading passes both.

## 5. What may be claimed
**May be claimed**
- On these data, no difference was shown between TypedGP and PySR or Operon at filling gaps.
- On NIST it beat the expanded regression on 10 of 11 studies.
- On SPARC it lost to that regression on 31 of 60 galaxies, which reached the stop rule set in advance.

**May not be claimed**
- That it is "as good as" or "better than" PySR or Operon.
- That it found a law, or that it is reliably silent when there is none.
- Any joint score, or NIST used to soften SPARC.

**Strongest reason the result could be wrong:** the stop rule was met exactly at its limit, with one seed. Two of the 31 losses are close to the line (0.940 and 0.944, against 0.95). One galaxy fewer would not have triggered it, and 26 against 31 is well within chance (p = 0.60). By the same count, PySR would lose 32 galaxies and Operon 30. So this does not show that TypedGP is worse than the regression. It shows that the search earned no clear advantage over a simple method, and that is what the rule was for.

## 6. Recommendation
Follow the stop rule: **end work on the search**, and go on only with the chain from data to proof, and the paper. The paper should report the SPARC stop and the S2 and S3 failures prominently. I don't recommend a rerun with another seed, because that would loosen the rule after seeing the result.

---

# Added later the same day, post hoc too

- **Tables of fewer than 20 rows are never warned about.** `Reliable.hs` says nothing below 20 rows. The three shuffled tables on which TypedGP was not silent are the three made from Misra1, with 11 training rows each, and it answered with formulas of 37 to 45 symbols. This is a fault of TypedGP and no excuse.
- **The seven random walks that count against it were all warned about in its first search.** The repeated searches then gave another formula, and print no warning. The rules, fixed before, count that as not silent.
- **Checked:** the judge of forms answers SAME when given the accepted laws themselves, on the 11 tables with one input. So 0 of 55 for all three programs is not a fault of the judge.
- **Checks made with:** [posthoc.py](posthoc.py). Its output shows rows of a NIST table and is not published.
