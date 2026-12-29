# Reproducing the results

> **Defect notice, 29 December 2026.** Version 0.3.0 can call a **false claim proved**, translate a claim wrongly for Lean, and accept a
> forged proof in an audit. Every result about proofs in this document was made with it. [What is wrong, with examples](../README.md#check-a-claim-exactly).

GHC 9.10.3 or 9.8.4 and nothing else. Results do not depend on the number of cores.
Times are from a laptop with 8 threads (i7-8565U, 16 GB).

```bash
cabal test
```

1231 assertions, about two minutes.

| Result | Command | Time |
|---|---|---|
| Blind test, version 3 | `cabal run typedgp-bench -- --problems feynman --variants clean,noisy --seeds 10` | 40 min |
| The same, version 2 | add `--engine v2` | 40 min |
| Seen suites | `--problems all --variants clean,noisy --seeds 10` | 50 min |
| Units | `--problems physics,physics-second --variants clean,noisy --seeds 10`, with and without `--with-units` | 15 min each |
| Corners and jumps | `--problems regimes --variants clean,noisy --seeds 10`, with and without `--pieces on` | 7 min |
| Difficult data | `--variants noise1,noise10,noise20,small,narrow,log,correlated,inputs,censored --seeds 3 --first-seed 301` | 20 min |
| Search ideas | `--variants noisy --seeds 3 --first-seed 201` with `--adaptive on`, `--diverse-elites on` or `--semantic-share 0.3` | 5 min each |
| Neural guide | `--variants noisy --seeds 3 --first-seed 201 --guide on` | 3 min |
| Train the guide again | `--train-guide` | 15 s |
| Constant optimisers | `--optimisers --problems core,extended --seeds 2` | 15 s |
| Does stable mean right? | `--calibrate --problems core,extended --variants noisy --seeds 2 --first-seed 401` | 20 min or more |
| Exact layer acceptance | `--exact` | 5 s |
| Counterexample search and registry acceptance | `--conjectures` | 6 s |
| Recurrences on the 50 held-out sequences | `--sequences acceptance` (or `development`) | 8 s |
| Identity and inequality search | `--discover` | 40 s |
| Proof search on the fixed 100 and 20 | `--proofs acceptance` (or `development`) | 2 s |
| The first 100 zeros of ζ, counted and compared with the published table | `--zeros-check` | 50 s |
| The 18 known results of the Riemann plan | `--riemann` | 1 min |
| The same in Lean: Mathlib statements and claims with `zeta` | `--riemann-lean --lean-bin <lean> --lean-project lean` | 30 min to 60 min on a hard disk, mostly loading Mathlib |
| The same claims in Lean (needs Lean and Mathlib, as above) | `--proofs-lean --lean-bin <lean> --lean-project lean` | 50 min on a hard disk, mostly loading Mathlib |
| Lean acceptance (needs Lean 4.37.1 and Mathlib in `lean/`, see [FORMAL_VERIFICATION_PROTOCOL.md](FORMAL_VERIFICATION_PROTOCOL.md)) | `--lean-acceptance --lean-bin <lean> --lean-project lean` | 22 min to 75 min on a hard disk, mostly loading Mathlib |
| Statistics of two saved `--verbose` outputs | `--compare old.txt,new.txt` | 1 s |

Add `--verbose` for the formula of every seed, `--format json` for a file. Times are
rough.

The equations of motion and of fields are in `src/TypedGP/Systems.hs`, and
`test/DynamicsSpec.hs` shows how to run them.

Examples to try:

```bash
cabal run typedgp -- --ode --vars t,prey,pred --data examples/population.txt
```

```bash
cabal run typedgp -- --pde --data examples/wave.txt
```

```bash
cabal run typedgp -- --data examples/kinetic.txt --vars m,v --units "m=kg, v=m/s" --target-units J
```

```bash
cabal run typedgp -- --data examples/kinetic.txt --vars m,v --study report.md
```

Every experiment, with its settings, seeds and conclusion, is in
[experiments/registry.json](../experiments/registry.json).
