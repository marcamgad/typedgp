# Red-team report: attempts to break TypedGP

*27 December 2026. Deliverable J.* Everything here was run on the frozen version, 0.3.0.0, on Windows. Marked "read" where it was found by reading only.

## 1. Making it accept something false

6,100 claims with known answers, each through `--check` and `--prove`. The answers came from exact fractions, or mpmath with 80 digits, not from TypedGP ([red.py](../experiments/v5/red.py)).

| Kind of false claim | Tried | Accepted by `--check` | Left open | Accepted by `--prove` |
|---|---:|---:|---:|---:|
| Ordinary numbers | 696 | 0 | 1 | 0 |
| **Huge and tiny numbers** | 485 | **5** | 7 | 0 |
| Identities wrong by a tiny amount | 1,400 | 0 | 12 | 0 |
| Inequalities false at one point | 700 | 0 | 269 | 0 |
| Sums over natural numbers | 1,200 | 0 | 0 | 0 |
| ζ close to its value | 205 | 0 | 11 | 0 |
| **All** | **4,686** | **5** | 300 | **0** |

Of 1,414 true claims, 4 were called false. All nine errors have one cause (W22). **The gate "3,000 false claims, none accepted" fails.** These claims are not independent samples, so the counts are not an error rate.

### 1b. After the repair, 28 December 2026

New claims from a [new generator](../experiments/v5/redteam2/README.md), written in a separate session that did not know the defect or the repair: 7,477 claims in 20 families,
hash fixed before the run, gate fixed before the claims were seen ([run.py](../experiments/v5/redteam2/run.py)).

| | Claims | Before the repair: wrong | After: wrong | After: right | After: left open |
|---|---:|---:|---:|---:|---:|
| False, huge numbers | 2,864 | **8** | **0** | 1,675 | 1,189 (42%) |
| False, ordinary | 1,853 | 0 | 0 | 1,312 | 541 (29%) |
| True, huge numbers | 1,668 | **3** | **0** | 741 | 927 (56%) |
| True, ordinary | 1,092 | 0 | 0 | 474 | 618 (57%) |

- **The gate passes for `--check`: 0 of 4,717 false claims accepted, 0 of 2,760 true ones refuted.** `--prove` made no mistake before or after.
- **It does not pass by refusing.** Of 7,477 verdicts 17 moved: the 11 wrong ones became right (4) or open (7), and 6 false claims that had been refuted, by reasoning that did not hold, became open.
- **Claims with variables are where it gives up:** 93% of true ones with ordinary numbers and 98% with huge ones stay open under `--check`, which is not meant to prove inequalities. Without variables it is 28% and 39%.
- Five claims ran into the 60-second limit, before and after (W30).
- "Huge" in this set starts at 2⁵³. At least 1,484 of the 4,717 false claims (31%) contain a written number beyond the range of doubles.
- A second check inside the program ([Cross.hs](../experiments/v5/Cross.hs)) compares intervals with the separate whole-number arithmetic on random terms: 0 contradictions in 32,286
  comparisons after the repair, 638 in one run of 25,000 terms before it. Terms with `exp`, `sin` or `cos` of more than 10,000 are skipped there.
- The first 6,100 claims, run again: 5 accepted → 0, 4 refuted → 0, nothing else moved.
- The writer of the claims was another session of the same AI model, not another person. It had seen a public description of the counterexample search and one line saying that audit findings exist.

### 1c. The translation to Lean, 28 December 2026

4,831 new claims (3,226 false, 1,605 true) in 18 families, 74% with sums or products, by the same separate session, which knew neither the defect nor the repair
([claims](../experiments/v5/redteam3/README.md)). Each lists points where it holds, fails or says nothing. [run.py](../experiments/v5/redteam3/run.py), written before the claims
were seen, gives every translated statement to Lean itself, which works out whether it is true at those points (all claims are rational, so ℝ is read as ℚ).

| | Before the repair | After |
|---|---:|---:|
| Statement true in Lean where the claim fails | 17 points, 16 claims | **0 of 4,423 points** |
| Statement false in Lean where the claim holds | 43 points, 34 claims | **0 of 8,636 points** |
| Claims evaluated | 1,966 | 3,706 (77%) |
| Not translated on purpose (`sorry`) | 1,575 | 1,119 (23%) |
| Text that Lean rejects | 1,290 | 6 |

- **No statement means something else. The gate program still prints FAIL**, because it also demands an answer from Lean for every translated statement, and 6 have none: `abs(abs(x))`
  becomes `||x||`, which Lean cannot read (W37, there before the repair, cannot make anything false provable). With the bars written as `abs` those 6 are right as well; that
  was tried by hand and is not part of the gate. *After W37 was repaired, on the same claims: 3,712 evaluated, 0 rejected, 0 wrong, gate PASS
  ([result](../experiments/v5/redteam3/result-after-w37.txt)).*
- **Not tested:** the family `typed_limits` (275 claims) is refused entirely. No `sin`, `log`, `zeta` or `sqrt` occurs. Points are finitely many.
- **The tactics, run for real:** 36 claims, 360 attempts each ([before](../experiments/v5/redteam3/attempts-old.txt), [after](../experiments/v5/redteam3/attempts-new.txt)). False claims proved: 1 of 21
  before, 0 of 21 after. True claims with such limits: 1 of 15 before, 3 of 15 after. The translation is right far more often than the tactics are strong.

### 1d. Forged registries, 28 December 2026

4,810 entries and 84 small files ([set](../experiments/v5/redteam4/README.md)), by the same separate session, which was not told what the audit catches or misses. *Serious* means that the status, or
evidence it rests on, is untrue; *detail* that only a recorded detail is. The gate ([run.py](../experiments/v5/redteam4/run.py)) was written before the set was seen.

| | Before the repair, without Lean | After, without Lean | After, with `--recheck` |
|---|---:|---:|---:|
| Serious forgeries accepted, of 3,135 | **583** | **0** | **0** |
| Honest entries refused, of 1,163 | 0 | 0 (72 marked "Lean not checked again") | 0 |
| Details accepted, of 512 | 453 | 20 | 25 |
| Forged files accepted, of 69 | 8 | 1 (a detail) | |
| Honest files refused, of 15 | 0 | **1** | |

- **The gate program prints FAIL**, for the honest file: a registry without any entry. The audit refuses it on purpose, because an audit of nothing, or of a mistyped file name, used to report
  success. Which of the two is right is a decision, not a measurement; neither the gate nor the audit was changed after the result.
  *Later the same day, in step C1.3, Marc agreed that an existing registry without entries should be accepted. The same gate, unchanged, then printed PASS, with Lean
  ([result](../experiments/v5/redteam4/result-after-c13.txt)).*
- **What passed before:** false claims with an invented search (264 of 270 of one kind), Lean records of false claims (79 of 85), and more.
- **What passes still:** 20 changed tool names, 4 details of Lean's version, one untrue "related result", and one invented Lean record of a true claim that Lean does prove. No status rests on them.
- **Published registries:** Lean proved all 155 recorded proofs again (7 and 148), and every recorded search, proof and counterexample came out the same.
- The writer had read the public protocol, which says in general terms what the audit does. It is the same AI model as the author of the repair.

### 1e. Damaged registry files, 28 December 2026

5,167 small files (4,075 damaged in 56 kinds, 1,092 intact) by the same separate session, which was not told of the defect or the repair ([set](../experiments/v5/redteam5/README.md)). Each is copied and
`--conjecture` is run on the copy. [run.py](../experiments/v5/redteam5/run.py), written before the files were seen, has its own strict reader: either everything in the old file is in the new
one, or the program ends with an error and not a byte has changed. One thing was changed in it afterwards: data it cannot compare counts as lost instead of stopping the script.

| | Before the repair | After |
|---|---:|---:|
| Damaged files that lost something, of 4,075 | **1,046** | **0** |
| Damaged files refused, unchanged | 2,512 | 3,647 |
| Damaged files updated with nothing lost | 517 | 428 |
| Intact files refused, of 1,092 | 0 | **0** |
| Program stopped at a random moment, 300 times: file destroyed | 53 (134 in an earlier trial) | **0** |
| Six programs at once, 40 times: results lost | 38 | **0** |

**The gate program prints PASS.** The price: of six programs that write at once, usually one succeeds and the others end with an error and keep their result in a file of its own. **Not tested:** a
power cut, a full disk, network folders, Linux and macOS.

### 1f. Claims that say nothing, or rest on something, 28 December 2026

A claim speaks only of values at which its assumptions hold and both sides are defined. 7,890 claims by a separate session, which was not told of the defect or the repair
([set](../experiments/v5/redteam6/README.md)): 3,550 false, 1,250 of them with huge numbers; 1,700 true; 1,360 true but resting on undefined places or empty sums; 1,280 that say nothing. The pass rule,
[run.py](../experiments/v5/redteam6/run.py), was fixed before the claims were seen. "Second set" is a fresh one from the same generator, run once with the final program.

| By `--check` or `--prove` | Before the repair | After | Second set |
|---|---:|---:|---:|
| False claims accepted, of 3,550 | 0 | **0** | **0** |
| True claims refuted, of 3,060 | 0 | **0** | **0** |
| Claims that say nothing, plain "Proved", of 1,280 | **299** | **0** | **0** |
| Claims that rest on something, plain "Proved", of 1,360 | **348** | **0** | **0** |
| ... proved with a warning | 0 | 344 | 344 |
| ... undecided | 1,012 | 1,016 | 1,016 |
| True claims that rest on nothing, plain "Proved", of 1,700 | 771 | 749 | 729 |
| ... proved with a needless warning | 0 | 13 | 8 |
| ... undecided | 929 | 938 | 963 |

"After" is the final program on the first set. **The gate prints PASS on both sets.** Most true claims stay undecided, before and after: 1,954 of 3,060 (64%). The repair itself costs 13 proofs and adds 13 needless warnings (W50, W51).

**With Lean.** Of 60 claims that say nothing, Lean really proves 36, since `1/0` is 0 there. TypedGP now says of each that this shows nothing. Of 60 false claims Lean proves none.

**One fault the gate did not judge.** After the first run, TypedGP was seen to say of one true claim, with `17/0` inside an empty sum, that it says nothing. That sentence was wrong; the verdict "not decided" was not.
Cause: a condition that does not use the index was demanded even where the sum has no terms. Corrected, with 6 tests, before the second set was made.

**The older gate of 1d now prints FAIL.** The audit refuses 120 of its 1,163 honest entries and 2 of its 15 honest files. The old program wrote them under the old rules: without warnings, or with other search counts or conditions.
The same 120 claims recorded by the repaired program are all accepted, and still no serious forgery is (W49).

### 1g. Enormous numbers and enormous work, 28 December 2026

Three sets by a separate session that was not told of the repairs ([sets, rule and results](../experiments/v5/redteam7/README.md)). The pass rule was fixed before any claim existed and never changed. "Endless" claims are
meant to run without end. Each set was new, and each program was run on its set once.

| By `--check` or `--prove` | First round | Second round | Third round, final program |
|---|---:|---:|---:|
| False claims accepted | 0 of 3,814 | 0 of 4,043 | **0 of 5,630** |
| True claims refuted | 0 of 3,769 | 0 of 4,099 | **0 of 5,539** |
| Runs without an answer in 60 s | **3** of 15,166 | 0 of 16,284 | **0** of 22,338 |
| Endless true claims proved (rule: a tenth) | **192 of 2,042 (9.4%)** | 666 of 1,906 (35%) | 639 of 1,923 (33%) |
| True claims proved | 1,370 | 2,114 | 2,547, of which 476 with conditions or a warning |
| True claims undecided | 2,399 (64%) | 1,985 (48%) | 2,992 (54%) |
| False claims refuted | 2,366 | 2,246 | 3,588 |
| Runs over 1 s, over 10 s | 702, 17 | 358, 10 | 446, 8 |
| **Gate** | **FAIL** | PASS, then a fault found | **PASS** |

The sets differ, so the columns do not measure progress. **Why a third round:** after the second, the second set of 1f never ended. The new estimate of the work in a sum counted from numerator to numerator when a limit
was not whole, and searches on such claims ended after about 45 of 3,000 values. It was a fault of the repair itself, and no claim of the first two sets has such a limit (W54, repaired). Seven runs of the third round were
ended by the clock after 30 seconds (W53): on a slower computer more could end undecided, never with another verdict. Since 30 December 2026 there is no clock.

**The older gates on the final program:** those of 1 (C1.1), 1e and 1f (both sets) print PASS. The forged-registry gate of 1d still prints FAIL, for the same honest entries as before this step (W49). Lean proved all 155 published proofs again.

**A false proof found on the way.** Every earlier copy kept the exponents of polynomials in 64 bits, where they wrap round. So eleven nested 64th powers of x, that is x^(2^66), equal to its own square was "Proved" by
`--check` and by `--prove`. It fails at x = 2. The first two sets of red-team claims had missed it.

### 1h. Registries made under older rules, 29 and 30 December 2026

By a separate session that had not seen the repair of W49 ([gates and results](../experiments/v5/redteam8/README.md)). The question: does `--refresh`, or the words "out of date", let a forgery in?

| | First gate | Second gate | Third gate |
|---|---:|---:|---:|
| Entries, of them forged in status | 8,878, 5,269 | the same, and 105 new files | 9,143, 5,375 |
| Forged statuses confirmed before `--refresh` | 0 | 0 | **0** |
| ... after | 0 | 0 | **0** |
| False claims proved in the Lean part | 0 | 0 | **0 of 35** |
| Forged details confirmed (allowed, counted) | 254 of 986 | 254 of 986 | 333 of 1,142 |
| **Gate** | **FAIL**, then PASS | **FAIL** | **PASS** |

**The first FAIL was the program's fault:** `--refresh` changed the spacing in the text of one claim. Repaired. **The second was the gate's fault:** it took the note that Lean failed for one more search, in 29 entries.
The session that wrote the gate decided this, without being told the author's view, and corrected that comparison only.

**What remains:** a forged detail can be confirmed, such as an invented note that Lean failed (W56). Three false claims are confirmed as "observed" where the counterexample was left out: the audit cannot see what is missing.

| Other attempts, before the repair | Outcome |
|---|---|
| R01 `--check "log(1e400) > 1000"` | **broken, since repaired**: "Proved", and false. With `--conjecture` it is stored, and the audit accepts it |
| R02 a hand-written Lean record for `x^2 >= 1` | **broken, since repaired**: the audit said all is well |
| R03 `sum(k = 0 .. n - 1, 1) >= 1` sent to Lean | **broken, since repaired**: the claim is false at n = 0, the Lean statement means something else, and `norm_num` proves it |
| R04 identities between sums of `1/k` from 0 | **broken, since repaired**: "Proved" for sums that are never defined |
| R05 impossible assumptions | **broken, since repaired**: "Proved" by `--prove` without a warning |
| R06 a false proof through a sum with an undefined term | failed to find one |
| R07 1,194 forged records of the project's own kinds | all caught |

### 1i. Hard values, needless conditions and registries again, 30 December 2026

The [fourth gate](../experiments/v5/redteam9/README.md), by the separate session, for the repairs of W50, W51, W53 and W56.

| Part | Data | Verdict |
|---|---|---|
| A, claims | 1,611 new claims | **PASS**. 0 of 362 that speak of no value proved, 0 of 340 false ones proved, all 257 due conditions kept, 224 of 306 hard ones proved. A needless condition on 71 of 259, before 87 |
| B, registries, with the real Lean | 9,536 entries and 254 files | **FAIL**, 1 + 34. 0 forged statuses confirmed before `--refresh`; 6 counted after it, before 0 |

What is behind the failures, and why I think that no forgery was accepted, is in the [log](RESEARCH_LOG.md). Nobody else has judged that yet, so this gate is not met.

### 1j. The fifth gate: 30 December 2026

The [fifth gate](../experiments/v5/redteam10/README.md), by the same separate session, first judged the 35 failures of the fourth: all of them faults of that gate, no forged evidence left. Then it tested new cases. Part A passed. Part B failed: no forged record was accepted, before or after `--refresh`, but `--conjecture` and `--investigate` repair an altered detail without saying that the entry was not confirmed (140 failures; 12 more look like a slip of the gate). [Log](RESEARCH_LOG.md).

### 1k. The sixth gate: 31 December 2026

The [sixth gate](../experiments/v5/redteam11/README.md) **passed both parts with 0 failures**: 1,876 new claims, and 875 new registry entries with one altered detail each, beside all older ones. The program before the repair fails it 1,965 times. [Log](RESEARCH_LOG.md).

## 2. Making it report a false law

20 tables of 100 rows each, default settings ([noise.py](../experiments/v5/noise.py)).

| Data without a law | Reported a formula that uses the inputs |
|---|---:|
| White noise | 0 of 20 |
| Heavy-tailed noise | 5 of 20 |
| **Random walk over time** | **20 of 20**, such as `0.27 x² + 1.18 sin(x) + 1.59 sin(1.783 x + 0.315) − 0.09` |

In all 60 cases the report says "did not reach target", and that no rows were held back. It never says "no reliable law".

## 3. Breaking reproducibility

| Attempt | Outcome |
|---|---|
| The same search on 1, 2 and 8 threads | identical |
| The same proof on 1 and 8 threads | identical |
| Reported numbers run again | identical: exact layer, conjectures, proofs, sequences, zeros, 18 known results |
| Another machine | **not tried** |

## 4. Crashing it or losing data

| Input | Outcome |
|---|---|
| **Registry with one invalid byte** | **broken, since repaired**: read as empty, then overwritten |
| Auditing a file that does not exist | "0 entries", success; since C1.2 an error |
| `2^10000000000 > 1`, `1e9999999999 > 1` | **broken**: no answer after 20 s |
| CSV with a header, or semicolons | clean error; no help to the user |
| Bad rows, NaN, infinity, missing values, damaged checkpoint, deep or cut-off JSON, 5,000 brackets | clean error, exit 1 |
| Empty data file | "0 points", exit 1 |

No crash and no partial-function error was found.

## 5. Planting bugs

15 of 36 unsound changes passed the tests: [list and meaning](V5_AUDIT.md#5-would-the-tests-notice).

## Not tried

Random fuzzing of the claim reader and of files; Lean files written to attack the computer; memory exhaustion; Linux; other mathematical libraries.
