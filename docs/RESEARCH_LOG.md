# Research log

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

Decisions and what came of them, newest last. Measurements are in
[experiments/registry.json](../experiments/registry.json).

## 2026-12-25 · Version 4, phase 0

Audit written ([V4_AUDIT.md](V4_AUDIT.md)). Main finding: TypedGP fits formulas to real
numbers and has no language for claims, no exact arithmetic and no complex numbers. Decided
to build an exact claim layer next to the search instead of changing the search, so that the
published version 3 numbers stay true.

## 2026-12-25 · Version 4, phase 1

- **A second language rather than a second engine.** Claims have their own terms with exact
  rationals; the search keeps `Expr`. One conversion each way, tested to keep values exactly.
- **Definedness belongs to the statement.** A claim is about the points where both sides are
  defined, and a proof lists those conditions. This is what Lean will need as hypotheses.
- **Equality by cross-multiplication**, not by reduced fractions. Deciding `p/q = r/s` needs no
  greatest common divisor, only `p s - r q = 0`. Reduced forms can come later if printing
  needs them.
- **Atoms as unknowns** gives soundness for free and completeness for none. Kept to rules that
  hold everywhere; anything else is "not decided".
- **Interval rounding without control of the rounding mode**: base Haskell has none, so each
  end moves outward by whole units in the last place. Rigorous for the operations IEEE requires
  to be correctly rounded; an explicit assumption for the others.
- Found while testing: random terms that divide by zero make "commutativity" fail, correctly.
  The test now skips terms that have no value.
- Measured the weakness named in the audit: version 3's floating canonical form calls 9,080 of
  9,713 near-identities equal. The exact form calls none equal.

## 2026-12-25 · Version 4, phase 2

- **Status as a function of history.** The registry stores evidence, and the status is what
  replaying it gives. That makes the audit simple (replay and compare) and makes a hand-edited
  promotion visible.
- **Counterexamples are re-checked, not trusted.** The audit evaluates every stored
  counterexample again in exact arithmetic or intervals, and runs every stored proof again.
- **Boundary values from the claim itself.** Random values almost never hit the root of
  `3x - 7`; the ratio of two constants in the claim does. Ratios, midpoints and neighbours of
  constants took the "hidden root" family from 0 of 40 to 40 of 40.
- **Bounds in the assumptions.** At first only 835 of 3000 values satisfied `x >= 0, y >= 0`.
  Random values are now reflected into such bounds, and values outside them are skipped, not
  counted: 3000 of 3000 are admissible.
- Mistakes found while measuring: the first forgery test moved a counterexample by 1/7, which
  usually gives another real counterexample, so the audit was right to accept it; claims built
  in code were stored in a form that reads back differently. Both fixed; the JSON reader
  accepted a trailing comma, also fixed.
- The planted false families are of kinds the search was designed for. That is a limit of the
  measurement, stated in the protocol.

## 2026-12-26 · Version 4, phase 3

- **Lean as a separate program, through `system`.** base has no process library, but it has
  the C foreign interface, so TypedGP calls the C library's `system` and reads Lean's JSON
  messages from a file. TypedGP still builds with GHC alone.
- **Definedness conditions become hypotheses.** Every division, logarithm and square root adds
  the condition under which it has a value, so the Lean theorem says what TypedGP means, and
  Lean's conventions (`x / 0 = 0`, `log 0 = 0`) cannot make a claim true by accident.
- **Loading Mathlib dominates everything.** On this machine's 5400 rpm disk one load took
  38 min at first, with antivirus inspecting every file Lean opened. With the folders and
  processes excluded, the disk itself was the limit: Lean memory-maps 2.3 GB in small scattered
  reads, about 100 a second. Rewriting the files contiguously did not help a cold load. What
  helped: one file for every claim, so Mathlib loads once, and calling `lean` directly instead
  of through `lake`. A run with the files still cached took 22 min, of which under 17 were proofs.
- **Lean's error limit.** Lean stops after 100 errors, and each failed attempt is one, so the
  first run checked 29 claims and stopped silently. Found by counting the messages.
- **The tactic list was tuned on the acceptance claims**: 44, then 49, then 50 of 50, each change
  general but each made after seeing the failures. Recorded as such in the protocol; a fresh set
  of claims is the honest test and has not been run.

## 2026-12-26 · Version 4, phase 4

- **Held-out set first.** The 50 classics were written into the code before the guesser existed,
  each computed from its definition. The guesser was built on 11 other sequences and run on the 50
  once: 40 of 40 and 10 of 10. Slip: Catalan and the primes were typed into the command line while
  trying it, before the run. Nothing was changed after; recorded in the methodology.
- **Modular first, exact second.** Solving modulo 2^61 − 1 rejects a shape in microseconds; only a
  vector that survives every later equation modulo the prime is recomputed over the rationals.
  All 50 sequences take 7 s, most of it spent proving the 10 non-holonomic ones have no small shape.
- **The identity search was flooded three times, each for a different reason.** First by
  statements true only because one side confines the variable (`x = exp(log x)`): now counted
  apart when the sides are defined at different points. Then the deduplication merged expressions
  with equal values, which hid every genuine identity: now only equal exact normal forms merge.
  Then congruences (`sin x = sin(log(exp x))` after `x = log(exp x)`): earlier identities now
  act as rewrite rules anywhere in a term. Survivors fell from 171 to 50 identities.
- **What is still over-counted**: weakenings and monotone images of earlier inequalities. Needs
  reasoning; phase 5.
- **Lean on unseen statements.** Phase 3's tactics, unchanged, proved 148 of the 277 survivors
  (53%), against 50 of 50 on the claims they were tuned on.


## 2026-12-26 · Version 4, phase 5

- **The claim set came first, the prover second.** 100 true and 20 false claims were written
  into `ProofSet` before `Prove` existed, and the counterexample search was run on them to
  check the set itself: it refuted the 20 false claims and none of the true ones. The old checker
  proved 2 of the 100. But the methods were chosen after reading the set, and the same author
  wrote both, so the set is not blind the way the held-out sequences were. The search was
  debugged on 12 separate development claims, and the acceptance run was made once.
- **Sums needed a value cap.** With a product as a sum's body, the first numerical check spent
  over 9 minutes on one claim, multiplying ever larger rationals. A cap on terms (200) and on
  size (4096 bits) brought it to 4 s.
- **A soundness bug, found by reading before the run.** Taking the last `c` terms off a sum up
  to `h + c` is valid only when `h >= lo - 1`. The first version checked the condition on
  `h + c`, which is weaker. Fixed before any acceptance run.
- **Certificates are printed and checked twice.** The simplex method returns its multipliers.
  The combination is multiplied out again and compared exactly, and then printed in the proof,
  so a bug in the linear programming cannot turn into a false proof. Re-running after this change
  gave the same verdict on all 120 claims.
- **96 of 100, 0 of 20.** The four misses are explained in the protocol: one needs a different
  multiplier, one needs a strengthened lemma, one has the induction variable inside the body, and
  one has a square root.
- **Lean**: with phase 3's tactics and two induction scripts, all fixed before the run, Lean proved
  54 of the 100 and none of the 20 false ones. All 54 are among TypedGP's 96. The 42 that only
  TypedGP proves rest on its own exact checks; their certificates are what a Lean proof would need.

## 2026-12-27 · Version 4, phase 6

- **Ball arithmetic on whole numbers, not on `Double`.** Phase 1's intervals assume that the
  system's `exp`, `log`, `sin` and `cos` err by under three units in the last place. To prove
  anything about ζ, that assumption had to go. Each ball is a whole-number midpoint and radius
  times a power of two. The elementary functions are summed from their series, with the omitted
  tail added to the radius, so no assumption about libraries remains.
- **The remainder bound is derived, not quoted.** For Euler–Maclaurin, the bound
  `|B̃_p(x)| ≤ 2 p! ζ(p)/(2π)^p` from the Fourier series is simple and enough. For Stirling's series
  the bound is taken from DLMF 5.11(ii) (`sec^(2n)(½ ph z)` times the first omitted term), confirmed
  against the page before the code was written.
- **Counting by the argument principle, not Turing's method.** ζ is evaluated on whole pieces of
  the segment from `2 + iT` to `1/2 + iT`, as balls. Where the image rectangle lies in a
  half-plane, the change in the argument is the difference of its end values. This is simpler to
  justify than Turing's method, and fast enough at height 237.
- **Everything worked on the first run.** ζ at six known points matched to 25 digits. Ten zeros,
  then 100, were complete on the first grid. All 100 agree with Odlyzko's table. No parameter was
  changed after a result was seen. The 30 new tests passed on their first run.
- **What it is not.** It is not a step towards proving RH: these 100 zeros have been known to lie on
  the line since the 1930s. It is the gate for phase 7, which needs ζ that can be trusted. The
  other domains that the directive lists for this phase are not started.

## 2026-12-27 · Version 4, phase 7

- **The list came first.** [RIEMANN_RESEARCH_PLAN.md](RIEMANN_RESEARCH_PLAN.md) fixed 18 known
  results and how each is checked before the module was written. All 18 pass. The checks are of
  three kinds:
  - enclosures at points;
  - exact checks over finite ranges;
  - the zeros of phase 6.
- **Mathlib already has most of the general statements.** These are reused, not re-proved: ζ(2),
  ζ(4), the values at negative integers, the trivial zeros, the functional equation, the Euler
  product, the Dirichlet series, no zeros for Re s > 1, the residue, conjugation, positivity and
  Bertrand's postulate. Lean confirms that each statement as the plan writes it is a Mathlib
  theorem, which is a check of the plan's wording rather than new mathematics.
- **`zeta` in the claim language.**
  - It means the real ζ for real `x ≠ 1`, and in Lean `(riemannZeta x).re`.
  - Its values at 0 and the negative integers are exact and built in, and the verdict says so.
  - Other values come from the ball arithmetic, through the interval evaluator, and through a new
    whole-number evaluator for claims without variables. That evaluator settles comparisons that
    are too close for doubles.
  - The identity search of phase 4 leaves `zeta` out, and its counts are unchanged.
- **Two bugs in the first Lean run, both in my generated text.**
  - Multi-line `try have … := by` blocks were indented less than the `have`, so no ζ fact was
    established.
  - R12 needs `open scoped ComplexOrder`.

  After the fixes the second run confirmed 14 of 14 statements and proved 10 of 12 true claims
  and 0 of 5 false ones. The tactics were not tuned further after seeing which claims failed.
- **What it is not.** Lagarias's inequality holds up to 10,000, and Trudgian's bound holds with a
  wide margin, the largest |S(T)| being 0.31. Both are what everyone expects, and neither is
  evidence that could settle RH.

## 2026-12-27 · Version 4, phase 8

- **The first comparison with other programs.** PySR 2.7.3 and gplearn 0.4.3, on 50 equations TypedGP had not been run
  on. Results and limits: [SOTA_COMPARISON_REPORT.md](SOTA_COMPARISON_REPORT.md).
- **The fixed test** at 300 seconds favours TypedGP over PySR by 16 points (p = 0.009 corrected).
- **It was not believed at first sight,** because PySR got worse with noise as it got more time. Reading all the misses
  showed why: the judge forgives an added constant, which TypedGP nearly always prints, and not an added small term, which
  PySR often prints. Under a lenient reading the lead could be chance, and under a strict one PySR wins. All three are
  reported, and the claim made is the weakest of them.
- **Lesson for the next comparison:** test the judge on typical flaws of *every* program before fixing the rules. Here it
  was tested on TypedGP's habits only.
- **Changes to the protocol after the start:** none. `compare/sensitivity.py` was written after the results and says so.
- **Found on the way:** searches slowed about 40 times by `zeta`; PySR's `turbo` option breaks when four processes install
  it at once.

## 2026-12-27 · Version 5, first task: the audit

- **No code was changed.** The results are in [V5_AUDIT.md](V5_AUDIT.md) and the documents it names.
- **A false claim can be "Proved".** Numbers above 2^1024 become an interval that does not hold them. Every acceptance set had missed it, because all
  used ordinary sizes.
- **Lesson: test sets share their author's blind spots.** Interval tests used only points, forged records only the kinds the author thought of, and the judge only TypedGP's
  flaws. 15 of 36 planted bugs passed the tests.
- **Evolution matters.** +22 points on 50 equations not used in development, against +4 on familiar ones. The earlier conclusion was drawn from the wrong problems.
- **Two slips in the audit itself, corrected:** a crashed run had first been counted as "bugs caught", and the script for evolution first read only 36 of 50 problems.

## 2026-12-28 · Version 5, step C1.1: numbers beyond the range of doubles

- **Cause:** a number too large for a double became "infinity", and the code then compared that infinity as if it were an ordinary number. Haskell turns infinity into exactly 2^1024 when
  asked for a fraction, so the comparison gave an answer instead of an error. The same mistake was in the bounds of sums.
- **Tests first:** 23 new ones, 20 failed before the repair. All pass after it.
- **Result:** the gate is met in the first round, on claims written without knowledge of the defect ([RED_TEAM_REPORT.md](RED_TEAM_REPORT.md), 1b).
- **The published results without Lean were run again and did not move.** Lean is due at the end of step C1.
- **Two statements about PySR contradicted each other.** One used the frozen judge, the other the second one, and neither said so. They now name the judge.

## 2026-12-28 · Version 5, step C1.4, first part: the limits of sums in Lean

- **Cause:** limits were written in the natural numbers, where `0 - 1` is 0. An empty range then had a term. A second effect of the same oversight: conditions inside an empty sum were assumed.
- **Tests first:** 15 new ones with a small reader of Lean's rules, 10 failed before the repair. All pass after it.
- **Result:** Lean itself finds 0 wrong statements among 3,706 (50 claims were wrong before). The gate program prints FAIL all the same, because of 6 texts Lean cannot read (W37).
- **No published Lean record changes:** the statements of 235 textbook and proof claims, 287 registry claims and 17 zeta claims are the same to the letter.
- **Lesson: a gate must fail when nothing ran.** A wrong path made the C1.1 gate program print PASS over 13,577 errors (W43). The results recorded for C1.1 are real.

## 2026-12-28 · Version 5, step C1.2, with W37 and W43: the audit of the registry

- **Cause:** the audit believed every text it did not make again. Lean records were one case; the counts of a search were another, and let a false claim stand as *conjectured*.
- **Rule now:** the same budget and seed must give the same evidence, to the letter, and only a new run of Lean confirms a Lean proof. So `--audit` alone fails on a registry with Lean proofs.
- **Tests first:** 25 new ones, 21 failed before the repair. All pass after it.
- **Result:** 0 of 3,135 serious forgeries accepted (583 before), 0 of 1,163 honest entries refused. The gate prints FAIL for one honest file without entries, which the audit refuses on purpose.
- **Lean proved all 155 published proofs again.** This is part of the rerun due at the end of C1.
- **W37:** absolute values inside one another, and `log(e)`, can now be read by Lean. One published claim changes its Lean statement, `|x| = ||x||`; it had no proof.
- **W43:** the gate programs fail when nothing ran.

## 2026-12-28 · Version 5, step C1.3: the registry file

- **Cause:** TypedGP wrote over files it had not fully read, in place. One byte that is not UTF-8 was the known case. The others: unknown or repeated fields, two entries with one identifier, texts the
  JSON reader changed, a program stopped while writing, two programs at once.
- **Rule now:** no file means no file, and every other error stops the command. A registry is updated only if TypedGP would write back all it holds. The new version takes the old one's name in one step.
- **Tests first:** 21 new ones, 15 failed before the repair. All pass after it.
- **Gate: PASS.** 0 of 4,075 damaged files lost anything (1,046 before), 1,092 of 1,092 intact files accepted.
- **The audit accepts a registry without entries again**, as Marc agreed, and says that there is nothing to check. A missing file stays an error.
- **Checkpoints and study reports** are written the same way. Their contents are the same as before, and the frozen search is untouched.

## 2026-12-28 · Version 5, W47: old answers of Lean

- **Cause:** TypedGP read Lean's answer file without making sure that this run had written it. If the file could not be written, the answer of an earlier run was read, and `x > x + 1` counted as proved.
- **Same mistake elsewhere:** the file with Lean's version. Repaired too.
- **Rule now:** the old files are removed first; if one stays, Lean is not run and nothing is proved. An answer without any message is no answer.
- **Tests first:** 5 new ones, 4 failed before the repair. All pass after it.
- **Rated too low:** the register had it as Low and "never seen". Both ways to make it happen took a test of a few lines.

## 2026-12-28 · Version 5, step C1.4, second part: claims that say nothing

- **Cause:** every way to a proof showed that the relation holds *at* the values a claim speaks of. None asked whether there are any, or said which are left out. Conditions on the index of a sum were dropped without a word.
- **Rule now:** one check for all three ways, Lean included. No proof without a known value the claim speaks of; undefined places and sums that may be empty are named with the proof, and kept in the registry.
- **Tests first:** 44 of the first 54 new ones failed before the repair. One old test had to go: it demanded that a claim with false assumptions is "true", which is what this step rules out.
- **Result:** the gate is met on two sets of 7,890 claims, with a rule fixed before they were seen ([RED_TEAM_REPORT.md](RED_TEAM_REPORT.md), 1f). 299 claims that say nothing had been "Proved" before.
- **A fault of my own repair,** found by reading the results, not by the gate: a condition that does not use the index was demanded inside an empty sum too. It is the mistake of the first part again. 6 tests, 5 failed before.
- **Moved:** the proof set is still 96 of 100 and 0 of 20, but 57 of the 96 now carry a warning. 37 of the 155 published Lean proofs do too. No status changed, and Lean proved all 155 again.
- **The forged-registry gate now prints FAIL:** 120 honest entries made by the old program are refused, since they follow the old rules (W49).

## 2026-12-28 · Version 5, step C1.5: enormous numbers

- **Cause:** nothing asked how large a number, power, sum or polynomial would become before working it out. So a claim of twelve characters could run for ever.
- **Rule now:** sizes are estimated first, and work is counted. Beyond a limit there is no value and no verdict. A last limit, on memory asked for and on time, ends what the others miss.
- **A false proof found on the way (W52):** exponents wrapped round at 2^64, so x^(2^66) = x^(2^67) was "Proved". Every earlier copy has it.
- **Tests first:** 65 of 102 runs of the first new tests were wrong or without an answer before the repair, and 19 of the 30 tests of the second round failed before it.
- **The first round failed:** three claims with roots very close together ran on, because the search for roots halves its interval once for each binary digit; and 9.4% of the endless true claims were proved, where the rule asks for 10%.
- **Second round, approved by Marc with the rule unchanged:** roots of very different sizes are now separated by their number of digits, the work is counted, and equations between powers too large to work out are proved from their factors.
- **Result:** gate passed on 8,142 new claims, run once ([RED_TEAM_REPORT.md](RED_TEAM_REPORT.md), 1g).
- **Then a fault of the repair itself (W54),** found by an older gate that never ended: the work of a sum with limits that are not whole numbers was estimated by a count that can be endless. My tests and both sets had no such limits. Repaired on 29 December, after 10 of 14 new tests had failed. A third set covers every place where a term can stand, and passed.
- **Checked separately:** 136 pairs of terms that the new rules call equal agree modulo the prime 2^127 - 1, worked out by other code.

## 2026-12-29 · Version 5, step C1.6: would the tests notice?

- **Method:** the sizes and values in the new tests come from other code: fixed-point sums for zeta, exp, log and the rest, printed tables for classical sequences, and values tried one by one for proofs.
- **Rule fixed first:** at least 80% of a new list of planted bugs caught, and 90% of expressions run. The bugs were written by a separate session and read here only after the tests were frozen.
- **Result, first round:** 50 of 60 caught (83%), 92.5% of expressions run. The older tests alone catch 34 of the 60.
- **Known flaw of the blinding:** the report of the other session, which named the modules and a few of the bugs, arrived before the last tests were written. No test was aimed at them.
- **No fault was found in the engine.** One file changed, `Zeta.hs`, so that tests can choose the number of terms; all published outputs are the same.

## 2026-12-29 · Version 5, W49: registries made under older rules

- **Cause:** an entry did not say by which rules it was made. So the audit could not tell a change of the rules from a change of the entry, and refused 120 of 1,163 honest ones.
- **Repair:** new evidence names the number of its rules. The audit says "NOT CONFIRMED (out of date)" where only the rules may differ; that is not confirmed, and the exit status is 1. `--refresh` makes the checks again, and the status rests on them alone.
- **Gate:** written by a separate session that had not seen the repair: 8,878 entries, 5,269 of them forged in their status, and 149 files.
- **Round 1, 29 December: FAIL.** No forgery was confirmed, before or after `--refresh`. But one rule was broken, on one file: `--refresh` changed the text of a claim. The entry said `n  -  m  +  m  >  n`, with extra spaces, and was saved as `n - m + m > n`.
- **Cause of the FAIL:** `refresh` built the new entry from the claim as it was understood, not from the text as it was written. My tests held no claim in other than standard spelling.
- **Second repair, approved by Marc:** such an entry is left as it is, not confirmed, and the reason is printed. The test for it failed before the repair ([output](../experiments/v5/redteam8/round2-test-before-fix.txt)).
- **Round 2, 29 December, Lean included.** The unchanged gate: **PASS** ([output](../experiments/v5/redteam8/round2-old-gate-PASS.txt)). It knows only the old words, so it ran on a build that says "OUT OF DATE" and differs in nothing else.
- **The second gate, with 105 new files, on the real program: FAIL**, 29 times rule (d), all in the Lean part ([output](../experiments/v5/redteam8/round2-new-gate-FAIL.txt)). 0 of 5,269 forged statuses confirmed before `--refresh`, 0 after. All 105 new files as promised.
- **Cause of the second FAIL:** where Lean fails to prove a claim, `--refresh` notes "Lean: none of the 1 tactics proved it". The gate builds the history it expects with the old program and without Lean, and takes that note for one more search. In all 29 entries the rest of the history, the status, the warnings and the symbols are equal, and none is proved ([check](../experiments/v5/redteam8/round2-cause.py)).
- **State:** W49 is not closed. The gate was not changed, and neither was the program after it. Marc decides.
- **Who was wrong in the second FAIL, 29 December:** the session that wrote the gate got the 29 entries, the pass rule and the documentation, and was told only that the author had a view and was not giving it. Its verdict: **the gate, in all 29.** It asks for a history "exactly" as the old program gives without Lean, while the documentation asks that a failed Lean proof be recorded. By the letter of the rule the entries do fail; the rule was written too narrowly. Marc had allowed the correction of that one comparison, with new cases, if this was the verdict.
- **The correction:** after `--refresh --recheck` the gate sets aside one last event, the note that Lean failed, and only if it matches the expected one letter for letter. The rest is compared as before. 265 new cases with invented or altered Lean histories, 20 of them for the Lean part. 25 stand-in programs that abuse the note all fail it; the older stand-ins get the verdicts they had.
- **Round 3, 30 December, the whole third gate with Lean, the same program as in round 2: PASS** ([output](../experiments/v5/redteam8/round3-PASS.txt)). 0 of 5,375 forged statuses confirmed before `--refresh`, 0 after. In the Lean part, 65 entries, none of the 35 false claims ends as proved. A first attempt was broken off when the app closed and has no verdict.
- **What the pass does not say:** 333 of 1,142 forged details are confirmed before `--refresh`, among them 79 of the 156 new ones about Lean notes (W56). Three of these are false claims shown as "observed", with the counterexample left out and only a note about Lean in the history; the gate counts them as details, since "observed" needs no evidence. And a gate cannot see whether Lean was really asked: for two entries that rests on the program's word.
- **State:** both FAILs stand above as they were. Repaired and passed; Marc accepts it or not.

## 2026-12-30 · Version 5, the small defects: W55, W56, W57, half of W53, W41

- **W55, tests:** 118 new tests for the ten planted bugs that had passed, each for the kind of mistake and not only the example. Planted again, all ten are caught ([results](../experiments/v5/planted/README.md)). The tests were written knowing them, so this is no new share.
- **W56, notes that Lean failed:** the audit took them as they stood. With `--recheck` Lean now tries the same tactics again, and a note in a form TypedGP does not write is refused. Without it the audit says how many it did not check. Four of the new tests failed or could not be written before the change.
- **W57:** a wrong sentence in the documentation, corrected.
- **W53, the clock:** 50 seconds must now pass both by the clock and of the processor's time. A test that waits 2.5 seconds under a limit of 1 failed before the change. Of the 7 runs once ended by the clock, 4 now end by themselves, 1 at the limit on memory, 2 still by time. None of the 7 is proved or refuted either way. **Cause of the rest:** the search counts operations and not the length of the numbers.
- **W41:** version 0.4.0, and `--version`. Not released.
- **Checked:** 2,091 of 2,091 tests on both compilers; the frozen search on six suites; published outputs, unchanged but for the new line on notes; `reproduce.sh`, 20 of 20. The unchanged third gate of W49, without its Lean part: PASS, 0 of 5,375 forged statuses ([output](../experiments/v5/redteam8/after/gate3-0.4.0-without-lean.txt)); forged details confirmed before `--refresh` fall from 333 to 309.
- **With the real Lean** ([output](../experiments/v5/redteam8/after/notes-with-lean.txt)): three invented notes refused; after `--refresh --recheck` the entries are confirmed without them. In the project's registry of examples all 10 entries are confirmed, among them the one where Lean truly failed with 8 tactics. The registry of discoveries, with 129 such notes, was not run.
