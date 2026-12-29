# Research log

> **Defect notice, 29 December 2026.** Version 0.3.0 can call a **false claim proved**, translate a claim wrongly for Lean, and accept a
> forged proof in an audit. Every result about proofs in this document was made with it. [What is wrong, with examples](../README.md#check-a-claim-exactly).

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
