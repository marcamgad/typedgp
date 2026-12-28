# What the version 5 audit read

*27 December 2026.* "Read" means the code was read for this audit. Tests passing is not reading. "Nearly" means that only export lists,
imports or comments were skipped.

| Read | Modules |
|---|---|
| Fully | `Exact/`: Term, Check, Normal, Decide, Interval, Prove, BallEval, Lean, Registry, Complex, Zeta, ZetaZeros, Recurrence. Also `Equivalence`, `Compare`, `Canonical`, `Identities` |
| Nearly | `Exact/`: Poly, Univariate, Search, Ball, Riemann, Json. Also `Links` |
| Partly | `Evolution`, `Solve`, `Eval`, `Parse`, `Exact/Discover`, `Feynman`, `app/Main.hs` (lines 1–520), `bench/Main.hs` (searched only), `test/ExactSpec.hs`, `test/Spec.hs` |
| **Not read** | `Exact/`: Classics, Textbook, ProofSet. Engine: Benchmark, Checkpoint, Columns, Config, Consensus, Constants, Data.Dataset, Differentiate, DomainStats, Dynamics, Expr, Family, Fields, Fitness, Gen.Grow, Grammar, Guide, GuideWeights, Identify, Laws, LeastSquares, LocalSearch, Ops.\*, Optimise, Parallel, Physics, Pieces, Population, Pretty, Problems, Random, Regimes, Report, Simplify, Spectral, Statistics, Study, Symmetry, Systems, Uncertainty, UnitSearch, Units, Vector. 33 of the 35 test files |
| Python | `compare/run.py`, `score.py`, `sensitivity.py`: read |
| Documents | read: README, V4 report, formal verification, foundations, proof search, comparison report, benchmark protocol, project history. Partly: the others of version 4, version 3 results and audit. Not read: the design notes of versions 1 and 2 |

**Where it stopped:** the trusted parts of the exact layer were read first, then the regression core. About 40 engine modules remain, so
**the search engine must not be called audited.** Next to read: `Fitness`, `Simplify`, `LeastSquares`, `Population`, `Random`.
