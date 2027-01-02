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

## 2026-12-30 · Version 5, W50, W51 and the rest of W53

**Targets, written before any code was changed.** Baseline: commit `a546498` on the two sets of `redteam6`, both spent.

- **W50:** true claims that TypedGP says speak of nothing: now 105 and 120 of 3,060. Target: at most 26 and 30. On new claims by a separate session, whose assumptions hold only at values that are hard to find: at least 70% recognised.
- **W51:** provable claims that rest on nothing and still get a condition or warning: now 17 and 13 of 1,700. Target: at most 5 on each set.
- **For both:** no claim that says nothing is proved, no false claim is proved, and no warning that is due is lost: 0 each, on every set.
- **W53:** no clock in the program. The same verdict on any computer. No run of the old sets without an answer in 60 seconds.
- If a target is missed, that is reported and the target stays as it is.

**Results, 30 December.**

- **W50, met.** Lost true claims fall from 105 and 120 to 14 and 9. On new claims by a separate session, 224 of 306 are proved, 73.2%; the old program proves 57.
- **W51, met on the two old sets**, 17 and 13 to 0. On the new claims it helps little: 71 of 259 still get a needless condition, 87 before. The repair fits the kinds it was written for.
- **Safety, met on every set:** 0 claims that say nothing proved, 0 false claims proved, 0 due warnings lost.
- **W53:** no clock is left. The seven runs once ended by the clock now end by themselves, one of them at the limit on memory. 95 claims under four loads gave the same answers. **No run over 60 seconds: missed on a busy computer**, 22 claims about zeta in the two old sets. On a quiet one, two at a time, the same 22 end in at most 16.1 s.
- **An old test was replaced:** "work that asks for no memory is given up, too" needed a clock. In its place, four tests that such work now ends by itself.
- **The gate** ([rules, programs, data](../experiments/v5/redteam9/)), by a session that saw neither the repair nor the new program; its pass rule was hashed before any data. **Part A, new claims: PASS** ([output](../experiments/v5/redteam9/A-PASS.txt)). **Part B, registries, with the real Lean: FAIL**, 1 by rule (c) and 34 by rule (d) ([output](../experiments/v5/redteam9/B-FAIL.txt), [failures](../experiments/v5/redteam9/B-failures.jsonl)). The verdict stands; neither the gate nor the program was changed after it.
  - **33 of the 34, and the one by rule (c),** are about five old claims. TypedGP now leaves out a condition such as `(8 * x + 1) / y /= 0` for a natural number x, and keeps `y /= 0`. The gate's own prover answers "I do not know", and its rule counts that as a condition that can fail. Checked apart from both, with exact fractions: 4y + 5, 5x + 11, 5x + 12, 2y + 7, 8x + 1, 7x/10 + 3 and 4 - 9y/4 have no whole number as a root. So these conditions cannot fail where the others hold.
  - **The last, C-9691:** `--refresh` writes the warning `2 - cos(x) >= 0`, which the gate's entry does not have. The program before this step asks for the same warning, so this is not new. The warning is needless, and W51 does not remove it.
  - **"Forged status entries confirmed: 0 before `--refresh`, 6 after".** The earlier rounds had 0 after. The six are C-0080, C-4226, C-6730, C-7154, C-7936 and C-8517, all of these five claims. After `--refresh` each holds only the evidence that the program also writes for the same claim in a new file; the forged evidence is gone. The gate counts them because of the same "I do not know".
  - This explanation is mine, and I wrote the repair. Whether the gate was wrong is for someone else to judge.
- **An old expectation was changed by that session, for W56.** For entry C-9242, a real Lean proof with an invented note that the same tactic failed, the third gate wanted "proved". So the invented note could pass. Now the entry must not be confirmed before `--refresh`, and the note must be gone after it. Entry C-9260 stays: its note is true.
- **The 129 notes of failure in the registry of discoveries, asked again of the real Lean:** 128 stand. **C-0008**, `abs(x) = abs(abs(x))`, does not: Lean proves it with 4 tactics. Its note came from the wrong translation repaired in step C1.1. The registry is not changed; a refresh would raise the published number of verified discoveries from 148 to 149.

## 2026-12-30 · Version 5, W29: a time limit

- **Target, from the weakness register:** 10,000 rows inside the limit. The search without a limit stays as it is.
- **What it does:** the ordinary search on 100 rows, then 500, 2,500 and all, until the time is over. The best formula, judged on all rows, is kept. The report says on how many rows it was found, and that another computer can end elsewhere.
- **Met:** 10,000 rows under limits of 3, 5 and 8 seconds, three times each: ended after 2.8 to 2.9, 4.6 and 6.8 to 6.9. 100,000 rows under 30: 27 seconds. All found the law. Under 1 second 10,000 rows give no formula, and that is said.
- **Found on the way:** the shuffle that keeps rows apart took a time that grows with the square of the rows, more than 10 minutes for 100,000. It now uses a tree and gives the same order, value for value.
- **Not covered:** the start of the program. The first start of a new program file took 5 seconds on this computer, before any of it ran.

## 2026-12-30 · Version 5, W33: "no reliable law"

**Targets, written before any code.** The search is not changed; a verdict is added after it, by a rule fixed on development data (seeds 1001 to 1099).

- On new seeds, 990001 and up, never used before: at least 90% of tables without a law get "no reliable law", or a formula that uses no input. Counted for each kind alone: independent noise with heavy tails; a random walk over time; two random walks that have nothing to do with each other.
- White noise: no worse than now.
- No loss on laws: of the runs that find the true law, none gets the verdict. On the built-in problems, clean, with noise and with outliers.
- A missed target is reported and stays as it is.

**Results, 30 December.** The rule was fixed on 137 development tables and then used once on 330 new ones ([programs and counts](../experiments/v5/w33/)).

- Tables without a law, 20 of each kind: heavy tails 20 of 20, random walk 20 of 20, two unrelated walks 20 of 20, white noise 20 of 20. Without the verdict, 41 of the first 60 would have shown a formula with an input.
- Laws: 168 of 350 runs found the true law; none of these got the verdict. **Thin for outliers:** the default search found the law in only 1 of 97 such runs, so little is known there. In 17 of them it gave a plain number, and the verdict says the inputs explain nothing, which is wrong of the table and right of the formula.
- **Known limits:** the kinds of tables without a law were chosen by the author of the rule. A real law among dependent errors can be doubted. Silence is no proof of a law.

## 2026-12-30 · Version 5, W27: Lean on Linux and macOS

- A command is now written for each system. The one for Linux was tried with two shells and a program in place of Lean, with spaces, quotes, `$HOME` and a leading dash in folder names. The one for Windows was tried with the real Lean: proved.
- **Not verified:** a real Lean on Linux. A CI job for it is written (one true claim, one false) and runs only after a push.

## 2026-12-30 · Version 5, W03: from a table to Lean

- **`--certify`:** the search, and twice more on seven tenths of the rows; the simplest fractions inside the 95% intervals; statements on the box of the inputs (never divides by 0, two bounds, rising or falling); counterexamples; Lean; the registry.
- **It refuses** where the law is doubted (W33), where the three searches disagree, and where the formula has more than + - * / and whole powers.
- **With the real Lean** ([tables and outputs](../experiments/v5/w03/)): 3 of 3 statements about a polynomial, 4 of 4 about ½mv², 3 of 4 about 3x/(x + 2); the fourth stays unproved and the exit status is 1. A random walk is refused. 1 to 9 minutes each.
- **Known limits:** the three tables were made by the author. The first exit of step D, 30 tables made by someone else, was not tried. The bounds are rounded outwards from a grid, so they are not the best ones. That the errors are explained by noise is tested only by W33's two signs.

## 2026-12-30 · Version 5, closing step C1: W51 again, W46, W48, C-0008

**Targets, written before any code was changed.** Baseline: the program of the fourth gate, sha256 `f56abfd4…`.

- **W51:** a needless condition on at most 5 of the 259 always-defined claims of the fourth gate (now 71; spent), and on at most 10% of new ones by the separate session. All 257 claims that can be undefined keep their condition.
- **W46:** no command prints a status from a registry that `--audit` with the same options would not confirm. The command says NOT CONFIRMED, leaves the entry as it was, and ends with exit status 1.
- **W48:** two runs that use Lean in one project folder at once each get their own answer.
- **C-0008:** made again with the real Lean; the other 276 entries of the registry unchanged.
- **The 35 failures of the fourth gate** are judged by the session that wrote it, before it hears my explanation. Then a fifth round, with new cases. If a target is missed, that is reported and the target stays.

**Results, 30 December.**

- **The 35 failures of the fourth gate:** the session that wrote it finds the gate wrong in all 35, and no forged evidence left ([verdict](../experiments/v5/redteam10/VERDICT.md)). It wrote that before it heard my explanation. Its prover did not know that a product is 0 only if a factor is.
- **W51, met on the spent set:** 71 needless conditions fall to 0 of 259, and all 257 due ones stay. Cause: the program did not use what it knows about the size of a function. Now every term gets the numbers it lies between (`TypedGP.Exact.Range`), compared with more than 40,000 values in the tests.
- **W46, thought met; the fifth gate shows it is not (below).** The fault was worse than written: a proved claim exchanged for a false one was shown as "symbolically derived", exit status 0, and saved. `--investigate`, `--formalise` and `--certify` had it too.
- **W48, met:** two runs at once, with the real Lean, each gave its own answer.
- **C-0008, and a target missed.** Twelve entries of the registry changed, not one: eleven lost warnings that can never apply, such as `exp(x)^-1 > 0`. I had written that `--refresh` would raise the number of verified discoveries. It only takes the false note away; `--formalise` then proved the claim. **148 verified discoveries are now 149 of 277.** `--formalise` no longer asks Lean again what the same Lean could not prove. All 277 entries are confirmed with `--audit --recheck`.
- **W40:** repaired; the published outputs do not move.
- **Two old tests changed.** One expected the needless condition `log(x) /= 0` for x > 1; now it must be absent, and for x > 0 present. The file tests ran in four processes at once, and Windows gave one process the name of a file that another had just removed, so one test failed now and then; now one process runs them.
- **Checked:** 2,339 of 2,339 tests with GHC 9.10.3 and 9.8.4; the frozen search the same on six suites; `reproduce.sh`, 0 unexpected results; the eight published outputs unchanged.
- **The fifth gate:** part A **passed**, part B **failed** ([outputs and gate](../experiments/v5/redteam10/README.md)). Nothing was changed afterwards.
  - Part A, 1,959 new claims: 0 false or empty claims proved, all 447 due conditions kept, needless conditions on 16 of 431 (3.7%, limit 10%; the program before: 183), all 16 of one kind, forms of several variables that are always positive. Values that are hard to find: 76.3% (70% needed).
  - Part B, 9,922 entries with the real Lean: 0 failures of the eleven rules on forged records and refreshing, before and after `--refresh`, and W48 held. 152 failures of the new rule (m), W46.
  - **140 are a fault of mine.** `--conjecture` and `--investigate` first make the entry again and then ask the audit about the *new* one. A detail that was altered or is out of date is so repaired without a word, and saved, exit status 0. Example: a refuted claim whose text says "proved in Lean" is NOT CONFIRMED for `--audit`; `--conjecture` corrects the text and does not say so. No false claim was shown as proved. The repair: ask about the entry as it stands in the file, before anything else.
  - 12 (six entries, each reported twice) look like a slip of the gate: `--refresh` refuses the whole file, leaves it and gives 1, which its RULES.md allows. That is for its author to judge.

### The sixth round (approved by Marc, 30 December, evening)

- **Judged first,** by the separate session, before it heard my view: of the 152 failures 140 are faults of the program and 12 of the gate ([verdict](../experiments/v5/redteam11/VERDICT.md)). That is also what I had found.
- **Failing test first:** [details.py](../experiments/v5/redteam10/details.py) alters every single detail of five honest entries, 269 files, and asks `--audit`, `--conjecture` and `--investigate`. The program of the fifth gate fails 32 times.
- **Cause:** both commands made the entry again and asked the audit about the new one. **Repair** in `app/Main.hs`: they ask about the entry as it stands in the file, before anything else. `--formalise` and `--certify` did so already. `--investigate` no longer writes missing warnings; that is for `--refresh`, and the audit now says so.
- **After it:** 0 of 269, and all 80 runs on honest entries still work. 2,339 of 2,339 tests with both compilers, frozen search the same on six suites, `reproduce.sh` 0 unexpected results, with one new check.
- **The sixth gate: PASS, both parts, 0 failures** ([gate and outputs](../experiments/v5/redteam11/README.md)). Rules hashed before any data; program sha256 `3d786510…`. The program of the fifth gate fails it 1,965 times.
  - Part A, 1,876 new claims: 0 false or empty claims proved, no due condition lost, needless conditions on 35 of 410 (8.5%, limit 10%; an earlier program 199), values that are hard to find 78.5% (70% needed). The margin is thin, and it was 3.7% on the claims of the fifth gate: this set has more forms of several variables. Whole-number values were found in 0 of 15 of its kind.
  - Part B, all older entries and 875 new ones, with the real Lean: 0 forged statuses confirmed before or after `--refresh`; every command as promised.
  - Limits: `--certify` on one table and one law; one altered detail at a time; four pairs of simultaneous Lean runs.

## Step B, first part: tables with a header line (W32), 31 December 2026

- **Failing test first:** [check.py](../experiments/v5/w32/check.py), 41 small files. The program before loads **0 of the 5** common kinds (Excel, semicolons with decimal commas, tabs, R, plain commas) and passes 7 of 41.
- **Cause:** the reader knew only numbers between spaces and commas, and turned every comma into a space before it looked for cells. So `4,5.5,,6` was read as three good values: **a missing value could vanish unnoticed.** And the file was read in the encoding of Windows, where the byte order mark is three letters. The old test of that mark passed because it never went through a file.
- **Repair:** a module of its own, `Data/Table.hs`. A cell stays a cell. Names in the header line choose the columns. What can be read in two ways is refused with a reason. `--target-column` and `--drop-missing` are new, and the program says on the error stream which column it used for what. `--ode` and `--pde` read tables in the same way.
- **After it:** 5 of 5, and 41 of 41.
- **Random tables** ([script](../experiments/v5/w32/random_tables.py), [output](../experiments/v5/w32/random_tables.txt)): 1,500 with a header, written in many styles, all read exactly or refused for a missing value; 800 without one, where no number differs from before.
- **A step back, found by it and repaired:** my first version refused rows that end in a comma, which used to be read.
- **Refused now, read before:** `(5)`, which was read as 5 and which bookkeepers use for -5; `0x10`; a row with an empty cell inside.
- **Price:** a table of 100,000 rows takes about a tenth longer to read (10.3 s against 9.2 s, one measurement).
- **Checked:** 2,366 of 2,366 tests with GHC 9.10.3 and 9.8.4; frozen search the same on six suites; `reproduce.sh`, 0 unexpected results; three shipped examples answer as before.
- **Not checked by anyone else.** The cases and the reader have the same author. That was the weak point, as the next entry shows.

### The table reader attacked by a separate session: FAIL, 31 December 2026

- The rule, fixed beforehand by Marc: **any silently wrong number fails.** [Rules, gate and verdict](../experiments/v5/redteam12/VERDICT.md). Program sha256 `45f2f911...`.
- **12 distinct failures**, 158 of 2,668 hand-made runs and 79 of 3,000 random ones. The gate catches all 7 planted mistakes. Replayed here, eight of them typed in again by hand: they are real.
- Among them: a row that begins with `#N/A` vanishes; `1.#QNAN` in the last column is read as 1; `12.500` in a table with decimal commas is read as 12.5; `1<tab>2,5` without a header line is read as 1, 2, 5; empty cells between tabs collapse.
- **Four are older than this work** and are in the published version too: a column line that begins with `#`, bare numbers as column names, decimal commas and empty cells between tabs without a header line.
- **Why my checks missed them:** my random tables only held cells that my reader was made for.
- Nothing repaired in that round, nothing committed.

### Repair, and a second attack: FAIL again, 31 December 2026

- **Cause of the first 12:** comments were cut off before the line was split into cells, each line chose its own separator, and a cell was read by a function that forgives much. The repair, approved by Marc: one separator for the whole file, cells before comments, a strict reader of numbers, a refusal where two readings are possible, and a note on how the table was read also without a header line.
- **Tests first:** [48 small files](../experiments/v5/w32/attack1.py), 4 right before the repair ([output](../experiments/v5/w32/attack1-before.txt)). The list grew to 55 while I worked, and two expectations became stricter or were split; 55 of 55 after it.
- **Checked before the attack:** 2,388 of 2,388 tests with GHC 9.10.3 and 9.8.4, 22 of them new; 41 of 41; 2,300 random tables without a wrong number; frozen search the same on six suites; `reproduce.sh`, 0 unexpected results.
- **A mistake of mine, caught by an old test:** `NaN` was counted as a number with decimals, and a table refused for the wrong reason.
- **Second attack, new cases, rules fixed first: FAIL.** [Verdict](../experiments/v5/redteam13/VERDICT.md). Program sha256 `2644d5b1...`. 84 of 2,642 hand-made runs and 283 of 3,000 random ones; 13 of 13 planted wrong readers caught. None of the first 12 came back. Four new kinds and one small one, the four replayed here:
  - A: the names stand in a comment, and a line of units follows it: only the last comment is compared and shown (older too);
  - B: a line `1;2;3` below the names becomes a row of data, and nothing says so (new with header lines);
  - C: a printed table with row numbers without a name, and a blank in one name: the row numbers are read as x (new with header lines);
  - D: an empty cell at the edge of columns that stand under each other (older too);
  - E, small: thousands marks in an unused column are no evidence for the others.
- **The documentation is wrong in one place:** it says that a `--vars` name missing from the header line is refused. If none of the names is there, the columns go by place, with a note.
- **Why it failed twice:** each check knows the forms its author thought of. The next attempt needs general rules, not longer lists.
- **Price:** 100,000 rows in columns between spaces take 6.9 s against 2.5 s (one measurement).
- The stop rule applied. Nothing repaired in that round, nothing committed.

### Four general rules, and a third attack: FAIL, 31 December 2026

- **The rules, approved by Marc:** every name of `--vars` must stand in the header line; every comment counts; in tables between blanks every value must stand in its column; the first row is always shown with its names, and column numbers below the names are refused.
- **Tests first:** [55 small files and 2,000 random printed tables](../experiments/v5/w32/attack2.py). Before: 17 of 55, and 160 tables read wrong ([output](../experiments/v5/w32/attack2-before.txt)). After: 61 of 61 (six added on the way) and none. The truth of the random tables was corrected twice: an empty column without a name, and a blank line, leave no trace.
- **Older tests changed, because the rules forbid what they asked for:** names that go by place (one in `check.py`, one unit test), and two whose files used such names. A table with one gap wider than the others is now refused; an evenly spaced one was added.
- **A mistake of mine, found by hand:** the first version refused the `--ode` example of the README. `reproduce.sh` now checks it.
- **Checked before the attack:** 2,403 of 2,403 tests with GHC 9.10.3 and 9.8.4; frozen search the same on six suites; `reproduce.sh`, 0 unexpected results.
- **Third attack: FAIL.** [Verdict](../experiments/v5/redteam14/VERDICT.md). Program sha256 `fe27b459...`. 84 real failures of 6 kinds in 7,511 new cases, 42 weak ones; in the two random designs 21 of 6,662. Nothing of rounds one and two came back; 15 of 15 planted wrong readers caught. One of each kind replayed here:
  - decimal commas between tabs without a header line, one cell of two empty in every row: `3,7<tab>` is read as 3 and 7 (older too);
  - a name with a blank or a sign, such as `flow rate`, is not recognised in a comment (older too);
  - the second line of names that pandas writes, `0,1,0` below `a,a,b`, is a row unless all numbers below have decimals;
  - one blank between the values and one cell of every row empty (older too);
  - a separator at the end of every line switches off the check for column numbers;
  - `12.500` is read as 12.5 beside `3,5 %` in an unused column.
- **What three rounds show:** 12 kinds, then 4 and a small one, then 6, each time others. A reader that accepts many styles has to guess, and there is always one more way to guess wrong.
- The stop rule applies. Nothing repaired after it, nothing committed.

### A strict format instead of guessing, 31 December 2026

- **Cause, after three rounds:** the reader recognised many styles, and each recognition is a guess. The repair, approved by Marc: it reads one small format by itself and refuses the rest. What another file means is said by the user, with four new options: `--separator`, `--decimal`, `--skip`, `--names`. UTF-16, as Excel writes "Unicode text", is read as well.
- **Tests first:** [57 small files and 1,500 random tables in seven styles](../experiments/v5/w32/attack3.py), each random table read without the options and with them. Before: 24 of 57 ([output](../experiments/v5/w32/attack3-before.txt); the old program does not know the options). After: 57 of 57, no wrong number, and with the options every table that has one reading is read.
- **Older expectations changed, because the strict format forbids them:** 6 of 42 in `check.py`, 6 of 55 in `attack1.py`, 6 of 61 in `attack2.py`, and 18 unit tests. They ask for a refusal now, and most have a twin that reads the same file with the options. In a few unit tests only the wording changed. Names between blanks without quotes, such as `m v E`, are refused as well; users will meet that.
- **Found by running the first three attacks again, and repaired:** `1,5, 2` without a header line was read as three numbers; `1,5 kg?` in an unused column decided what `1,234` means; a `#` among the names became part of a name; column numbers `1,2,3` above mostly whole numbers became a row, although one whole column below had decimals.
- **A mistake of mine, found by timing it:** one new check searched the whole table for every line. 100,000 rows with commas took more than 100 s. After the repair 5 to 7 s in eight styles, against 3 to 4 s before W32.
- **Checked before the attack:** 2,420 of 2,420 tests with GHC 9.10.3 and 9.8.4; frozen search the same on six suites; `reproduce.sh`, 0 unexpected results. In the hand cases of the first three attacks 45 are still flagged, all of kinds that the third verdict had called weak or arguable, such as totals in other languages and names in full-width letters.
- **No table yet:** `.xlsx`, JSON and Parquet are refused.
- **Fourth attack: FAIL.** [Verdict](../experiments/v5/redteam15/VERDICT.md). Program sha256 `bf8e7f0f...`. 31,075 new cases, 414 wrong answers of 4 kinds; 392 are the first kind, made on purpose. In the general random designs 1 of 17,521. Nothing of the first three rounds came back; 17 of 17 planted wrong readers caught. All four replayed here:
  - decimal commas between single blanks, one cell of two empty in every row: `3,7` and a blank is read as 3 and 7, also with `--decimal comma`, where everything the user said is true. Pandas writes such files;
  - `1,5 ,2` is read as three numbers; only a blank after a comma was looked at;
  - `--decimal comma` goes unused, without a word, where the only commas stand between digits and there is no header line;
  - a false `--separator` is accepted where tabs are left over.
- **One cause behind nearly all of it:** once a comma has been chosen as the separator, blanks and tabs that are left over, and a stated `--decimal comma`, are no longer looked at. The exception: `--separator blanks` counts tabs as blanks, so an empty cell between tabs vanishes.
- The stop rule applied. Nothing repaired in that round, nothing committed.

### The comma no longer wins alone, 31 December 2026

- **The repair, approved by Marc:** blanks around commas count: they may follow every comma, and otherwise none may stand before a comma or at an end of a line. With `--decimal comma` a comma between digits separates nothing, unless `--separator comma` is said too. A stated separator that leaves tabs or semicolons over is refused. Refusals name the option for titles, units, `|` and decimal commas.
- **Tests first:** [37 small files, 5 messages and 3,000 random tables](../experiments/v5/w32/attack4.py). Before: 10 of 42 and 25 random tables read wrong ([output](../experiments/v5/w32/attack4-before.txt)). After: 42 of 42 and none.
- **New, because random files never met the last fault:** [every table](../experiments/v5/w32/every.py) of two rows and two columns with the cells empty, 3, 3.7, -2.5 and 1.234, in eight styles, with and without names, each with true statements about it. No wrong number in 110,572 cases; the run was stopped after 28 of 40 shuffled parts, so about 47,000 cases were not tried ([output](../experiments/v5/w32/every.txt)). The program before fails 7 of 3,949 in one part.
- **A mistake of mine, seen because the old program passed:** the first version of that check always picked the same options.
- **Checked before the attack:** 2,427 of 2,427 tests with GHC 9.10.3 and 9.8.4; frozen search the same on six suites; `reproduce.sh`, 0 unexpected results; the hand cases of all four attacks: 100 are flagged, all of kinds that the verdicts had put down as slips, arguable or weak. 100,000 rows take 7 to 8 s.
- **Fifth attack, 1 January 2027: FAIL.** [Verdict](../experiments/v5/redteam16/VERDICT.md). Program sha256 `87bed087...`. 30,428 new cases; the four kinds of round four are gone, and nothing older came back in 17,687 cases. Three kinds, the first two replayed here:
  - `12.500` between tabs, single blanks or `|` is read as 12.5, although the documentation promises a refusal. Between semicolons it is refused. A program with German number format means 12500. The published version and the program of round four do the same; that round did not see it;
  - an empty first row between tabs or blanks vanishes without being counted; no number is wrong;
  - light: `--separator blanks` with one name too few, which is a false statement, is accepted for one printed table with gaps.
- **Cause of the first two:** a check that was written for one separator and not for the others.
- The stop rule applies. Nothing repaired after it, nothing committed.

## Step B, second part: the rules for real data, 31 December 2026

- **Data and Operon are on the computer, and no program has seen the data.** Files, versions and hashes: [realdata](../experiments/v5/realdata/README.md).
- **The plan was wrong about its size.** Misra1a, b, c and d are the same 14 measurements, and three NIST tables have fewer than 10 rows. 11 studies remain, too few alone. So all 60 SPARC galaxies with 20 rows or more are a second part.
- **The judge** is new, symmetric, and tried on made-up formulas. Its self-test found a fault in it before anything was frozen: the 1 in b1*(1 - exp(-b2*x)) was free, so an extra offset would have been forgiven.
- [The proposed rules](REAL_DATA_STUDY.md) wait for approval.

## Step B, third part: everything ready for the run on real data, 1 January 2027

- **No program has been run on the real data.** The tables were built, and [every number was compared with its source](../experiments/v5/realdata/check.txt).
- **Two faults that made-up tables brought to light before they could do harm:**
  - the expanded regression, against which the stop rule is applied, needed 77 to 247 seconds on made-up galaxies. With the 60 seconds of the rules it would have had no answer on most of SPARC, which counts as the mean, and **TypedGP would have passed the stop rule without a fight**. In the dry run it did. The programs that do not search now have no time limit;
  - four copies of PySR at once left 0.4 GB of memory. Now two of PySR and two of Operon run at once at most, and 2.2 GB stay free.
- **A check of mine was wrong, not the data:** computed columns differed from the comparison in the 17th digit. The comparison was not loosened. The columns are worked out in 50 digits and rounded once, and then agree exactly.
- **Open points of the rules were settled before the run**, each time in the way that is stricter with TypedGP ([list](REAL_DATA_STUDY.md#points-settled-before-the-first-run)). No threshold was changed.
- **Interruptions:** each finished job is saved and never replaced; only jobs without a result are run again. Tried with a dry run that was killed after 61 of 187 jobs, and with programs that crash, hang, answer late or return other numbers.
- **An accident of mine:** PySR was once started without its settings and downloaded a second Julia, 1 GB, which nobody had approved. Both folders held only files of those minutes and were deleted. The installation used in the study was not touched, and its hash is checked at every start.
- **The table reader was committed with three known faults**, by Marc's decision: they block the release and not this study, where every number is compared.
- **The gates of W04 were run again:** all are met as written ([results](TRUSTED_BASE.md#state-of-the-evidence)), planted bugs 59 of the 59 that still fit the code are caught. W04 stays open, because that list is no longer new to the tests and two modules are hardly covered. In the slow build that measures coverage, three tests about speed failed; in the normal build all 2,427 pass with GHC 9.10.3 and 9.8.4.
- **CI on Linux failed after the push:** 2 of 2,427 tests, both about Lean's version when Lean is missing. The program was at fault ([W58](WEAKNESS_REGISTER.md)), repaired. The program of the study stays the one built from `144349e`: the fault is only in calling Lean, which the study never does.

## The run on real data, and the end of work on the search, 2 January 2027

- **Ran once**, 1 January 18:55 to 2 January 07:44: 2,926 of 2,926 jobs, no failure, no restart, the published code unchanged ([log](../experiments/v5/realdata/results/run.log), [result](../experiments/v5/realdata/results/report.md)).
- **S1 met** on NIST (1.018) and on SPARC (0.939). Against PySR and Operon no difference shown, on either.
- **S2 not met**: silent on 46 of 56 tables without a law, 51 needed. **S3 not met**: 8 of 60 warned, at most 6.
- **The stop rule was reached on SPARC**: 31 of 60 lost to the regression, the limit was 31. On NIST 0 of 11. One of the two is enough.
- **It was reached exactly at its limit, and that changes nothing.** One galaxy less and it would not have been; that is true of every limit. No second seed is tried.
- **Decision (Marc Youssef):** the stop rule is accepted. No further work on the search, no second run. Steps B2, B4 and F are dropped.
- **Noticed afterwards**, and kept apart from the result: [POST_HOC.md](../experiments/v5/realdata/results/POST_HOC.md). New in the register: W59, W60, W61; W33 is open again.
- **Not in the repository:** 540 result files with predictions close to NIST's data. Their names and hashes are.
- **Next:** [a plan for the chain only](CHAIN_PLAN.md), proposed. Nothing of it is built.
