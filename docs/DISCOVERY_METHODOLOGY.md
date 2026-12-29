# Discovery methodology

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

How TypedGP proposes new statements, and how each proposal is kept or thrown away. Two
sources exist so far: recurrences guessed from the terms of a sequence, and identities and
inequalities found among small expressions. Both end in the same place: a statement that has
survived everything TypedGP can throw at it is a *conjecture*, and only a proof promotes it.

## 1. Recurrences from sequences

`typedgp --sequence "1, 3, 10, 35, 126, 462, ..."` and `TypedGP.Exact.Recurrence`.

**What is looked for.** A linear recurrence with polynomial coefficients,

```
p_r(n) a(n+r) + ... + p_1(n) a(n+1) + p_0(n) a(n) = 0,
```

with each `p_i` of degree at most `d`. Sequences that have one are called holonomic (or
P-recursive). Fibonacci, Catalan and Apéry's numbers are; Bell numbers and the primes are not.

**How.** The `(r+1)(d+1)` coefficients are unknowns, and each `n` gives one linear equation, so
a recurrence is a vector in the null space of a matrix made from the terms. Shapes `(r, d)` are
tried smallest first, by number of unknowns and then by order, up to 40 unknowns. For each:

1. the first `unknowns + 2` equations are solved modulo the prime 2^61 − 1, which is fast;
2. if exactly one solution exists, it is tried modulo the prime on every later equation;
3. only then is it computed again exactly over the rationals, and checked exactly on every
   later equation.

A recurrence is reported only if it holds on **at least 10 equations that were not used to find
it**; in the acceptance test the margin was 84 to 95. The arithmetic is exact throughout, so a
reported recurrence holds on every given term without rounding.

**Closed forms**, checked on every term:

- constant coefficients whose characteristic polynomial has only rational roots: a sum of
  `c n^j b^n`, as in `3^n − 1`, `n 2^n`, `1/3 n^3 + 1/2 n^2 + 1/6 n`;
- order 1, with both polynomials splitting into rational linear factors: a product of rising
  factorials `(t)_n = t (t+1) ... (t+n−1)`, as in Catalan `4^n (1/2)_n / (2)_n`.

**What "nothing found" means.** That no shape up to 40 unknowns fits, and nothing more. It is not
a proof that a sequence has no recurrence; for that, the known non-holonomic sequences in the
test were chosen from those proved so in the literature (growth faster than any holonomic
sequence, generating functions with infinitely many singularities, or results of Flajolet,
Gerhold and Salvy on arithmetic functions).

**What a found recurrence is.** A guess about the terms not given, supported by every term given.
It is not proved. Proving it (by a closed form, a creative-telescoping certificate, or induction)
is phase 5.

### Acceptance

Fixed before the guesser was written, in [`TypedGP.Exact.Classics`](../src/TypedGP/Exact/Classics.hs):
50 classical sequences, 40 holonomic and 10 not, each computed from its definition and not typed
in. A separate development set of 11 sequences was used while building the guesser. The 50 were
run once, after the guesser was finished: `typedgp-bench --sequences acceptance`.

| Result | |
|---|---|
| Holonomic, recurrence found and checked on unseen equations | **40 of 40** |
| Not holonomic, nothing found | **10 of 10** |
| Closed forms | 16 |
| Time for all 50, 100 terms each | 7.4 s |

Among the 40, Apéry's recurrence for ζ(3) came out exactly as Apéry wrote it,
`(n+2)³ a(n+2) − (34n³ + 153n² + 231n + 117) a(n+1) + (n+1)³ a(n) = 0`.

**A mistake in the protocol.** While trying the command line, before the acceptance run, two of
the held-out sequences were given to the guesser by hand: the first 20 Catalan numbers and the
first 15 primes. The guesser was not changed after either; it was right on both. Without those
two the result is 39 of 39 and 9 of 9.

**Limits of the test.** Most of the 40 have recurrences of order at most 2, the easy end. A
sequence whose smallest recurrence needs more than 40 unknowns, or more terms than were given,
would be reported as having none.

## 2. Identities and inequalities

`typedgp --discover` and `typedgp-bench --discover`, in `TypedGP.Exact.Discover`.

**Candidates.** Every expression up to a size is built from `x`, 0, 1 and 2 with
`-u`, `u^2`, `u^-1`, sin, cos, exp, log, sqrt, abs and the four operations. Parts without `x` other
than 0, 1, 2 are not built; otherwise every statement comes back once for each constant such as
`sin(1)`. Each expression is evaluated at 12 fixed points. Then:

- expressions with the same values and the same exact normal form are merged into the smallest
  one, so identities that follow by normalisation alone never become candidates;
- two expressions with the same values wherever both are defined are a candidate **identity**;
- two expressions ordered at every point where both are defined, equal at one of them and not at
  all, are a candidate **inequality**. Touching is required, because almost any two expressions
  are ordered with room to spare, like `x <= x + 1`.

**Sides defined in different places.** TypedGP reads a statement as "wherever both sides are
defined". So `x = exp(log x)` is true, but only because the right side confines `x` to where the
two agree. Candidates whose sides are defined at different sample points are counted and not
judged.

**Each candidate then meets the earlier phases**, smallest first:

1. The exact layer and the counterexample search (phases 1 and 2): a counterexample makes it
   *false*; a proof by the exact layer alone makes it *follow by normalisation*.
2. The earlier survivors. Each surviving identity becomes a rewrite rule from its larger side to
   its smaller, with `x` standing for any term and applied anywhere inside a term. A candidate is
   *redundant* if its sides rewrite to the same term, if it is an earlier survivor with `x`
   replaced by a subterm (times a positive number, for an inequality), or if a chain of earlier
   inequalities joins its sides.
3. What is left is a *survivor*: `--discover` records it in the registry as a conjecture, with its
   search as evidence, and `--formalise` tries Lean on it (phase 3).

### Measured

Sides up to 4 nodes for identities, up to 6 nodes together for inequalities, search budget 3000,
seed 1. 36 s.

| | Identities | Inequalities |
|---|---|---|
| Candidates | 891 | 2376 |
| Sides defined in different places, not judged | 500 | 1044 |
| False | 8 | 29 |
| Follow by normalisation (as judged) | 0 | 0 |
| Redundant | 333 | 1076 |
| **Survivors** | **50** (12.8% of those judged) | **227** (17.0%) |

Before any of this, 7,452 of the 14,743 expressions defined at six points or more had the exact
normal form of a smaller one. Each is an identity that follows by normalisation and was never a
candidate, which is why that row is 0.

**Lean on the survivors** (`--formalise`, the 8 tactics of phase 3, unchanged, one file, 58 min on
the hard disk):

| | Identities | Inequalities | Both |
|---|---|---|---|
| Survivors | 50 | 227 | 277 |
| Proved in Lean, standard axioms only | 23 | 125 | **148** (53%) |
| Not proved, still conjectures | 27 | 102 | 129 |

**The share asked for in the audit**, non-trivial outputs that were verified: 148 of the 1,723
candidates judged (8.6%), or 148 of all 3,267 candidates (4.5%). Tactics that proved them:
`simp` with known facts 71, `norm_num` 32, `positivity` 24, facts from the hypotheses 11,
`nlinarith` with known facts 9, `nlinarith` with squares 1.

Some easy survivors were not proved, such as `abs(x) = abs(abs(x))` and `exp(x)^2 = exp(x + x)`:
the fixed tactics do not include `abs_abs` or `Real.exp_add`. The tactics were not changed for
this set, so 53% is what phase 3's list does on statements it has not seen.

**What survivors are.** True statements, as far as the search can tell, that the rewriting does
not reduce to earlier ones: `log(sqrt x) = log(x) / 2`, `exp(x)^2 = exp(x + x)`,
`sin(|sin x|) = |sin(sin x)|`, `x (2 − x) <= 1`, `cos x <= cos(sin x)`, `|cos x| <= cos(sin x)`.
They are textbook facts, not new mathematics; at this size nothing new is to be expected.

**What is still counted as a survivor and should not be.** Weakenings and monotone images of
earlier survivors: `sin x <= 2|x|` after `sin x <= |x|`, and `1 <= exp(x^2)` after `0 <= x^2`.
Recognising those needs reasoning about which functions are increasing and which slack is
nonnegative, which belongs to phase 5. The survivor count is therefore an upper bound on what is
genuinely different.

## 3. Rules that apply to both

- A statement is proposed only after every check that could refute it has been run.
- Nothing found is reported as "not found within these limits", never as "does not exist".
- Held-out sets are written down before the method exists, and run once.
- A survivor is a conjecture. A proof by the exact layer or by Lean is what changes its status, and
  the registry ([CONJECTURE_PROTOCOL.md](CONJECTURE_PROTOCOL.md)) records which.
