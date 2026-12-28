# Regression first, evolution second: a small deterministic engine for finding laws in data

*Draft, 2026-12-25. Not reviewed. The references exist as given; what is said
about them comes from general knowledge and should be checked before this goes anywhere.*

## Abstract

Symbolic regression looks for a formula that explains a table of numbers. We describe
TypedGP, a deterministic engine in Haskell with no dependencies, in which regression over
transformed targets and evolution both propose formulas, and description length decides. On 50 physics equations not run before the engine was frozen, it returns
the law itself in 58.6% of runs, against 44.6% for its predecessor (difference 14.0 points,
95% interval 6.4 to 22.8), missing the 20 points we had fixed in advance. Optional modules
use units, find laws with corners and jumps, and recover differential equations. On accurate
data they work well on unseen problems; with 5% noise most of the advantage is gone. Three
established improvements to evolutionary search, and a small neural guide, did not help. On 50 further
equations, with equal time on one core, it finds the right structure far more often than gplearn, and more often than PySR
at 5 seconds (67% against 40.5%). A second judge, following a published
definition, confirms that lead on clean tables only. At 30 seconds the two do not differ significantly, and at 300 seconds their order
depends on how strictly small leftovers in a formula are judged.

## 1. Introduction

A formula can fit and be wrong. Reports of symbolic regression often count close fits as
discoveries. We separate three claims: the formula predicts well, it has the right form, and
it is the law. On our blind test the first is true in 77% of runs and the last in 59%.

Contributions:

1. an engine in which each part does what it is good at, with every part removable;
2. levels of equality between formulas, stated with every result;
3. a protocol with targets fixed in advance, one run, and failures reported;
4. negative results for adaptive operators, quality-diversity, semantic crossover and
   neural guidance in this setting;
5. a check of whether a result that survives resampling is right: 21 of 23 were, against
   12 of 34 of the unstable ones.

## 2. Related work

Genetic programming [5] with linear scaling [7]. Semantic operators [8]. Quality-diversity
[9]. Decomposition guided by physics and units [1, 11]. Sparse regression for dynamics [10]
and its weak form [13]. Constants by variable projection [2]. Choice by description length
[3]. Neural search [14]. Modern engines [12, 15].

## 3. Method

**Language.** Expression trees with protected, total arithmetic; a second evaluator knows
where ordinary mathematics is undefined.

**Regression.** For links g such as 1/y, y², log y, regress g(y) on products of simple
functions, invert, and refine the constants on y itself. Rational forms are linear after
multiplying out.

**Evolution.** A population judged by its best scale and offset; constants by
Levenberg–Marquardt; terms added and dropped by significance.

**Choice.** Description length: misfit in nats plus the price of symbols and constants.

**Units.** Exact linear algebra gives y = U·f(π₁, …). Sums of products with legal units are
fitted to y as well, since dividing by U distorts noise.

**Pieces.** Thresholds on inputs, products and ratios are screened with quadratics; laws on
both sides are joined as a maximum, a minimum or a step.

**Dynamics.** Integrated equations over windows, or weak forms with a bump function for
fields; terms by the same criterion; judged on the last quarter of the data.

## 4. Experiments

The unit is the problem, intervals are bootstrapped over problems, tests are sign tests,
and p values are uncorrected. Full tables: [version 3 results](v3-results.md) and
[structural discovery](STRUCTURAL_DISCOVERY_REPORT.md).

| Experiment | Before | After |
|---|---:|---:|
| Blind, law | 44.6% | 58.6% |
| Blind, right form with 5% noise | 41.8% | 49.4% |
| Units, unseen, law on clean data | 64.4% | 100% |
| Units, second unseen set, form with noise | 78.8% | 83.8% (not significant) |
| Corners and jumps, unseen, law on clean data | 0% | 93.8% |
| Corners and jumps, form with noise | 0% | 28.8% |

## 5. Discussion

Most of the gain came from asking regression better questions, not from better search. That
may be why improving the search showed nothing: evolution was left with little to do.

Good forecasts were a poor guide to truth. For a system outside its library the method
found a false equation that forecast within 0.5% of the spread.

## 6. Limitations

Only two other systems were run, and the judge, written by the author, suits this engine at long time
limits. The author of the engine had read the blind equations, and wrote
the new problem sets. Sets are small. The advantage of the optional modules mostly
disappears with noise. That stable results are usually right was measured on problems
seen in development.

## 7. Reproducibility

[Commands](REPRODUCE.md), [every experiment](../experiments/registry.json), deterministic
seeds, one compiler and no packages.

## References

Checked against OpenAlex on 2026-12-25: they exist, with these titles, authors and years.

1. Buckingham, E. (1914). On physically similar systems; illustrations of the use of dimensional equations. *Physical Review* 4, 345.
2. Golub, G. H., Pereyra, V. (1973). The differentiation of pseudo-inverses and nonlinear least squares problems whose variables separate. *SIAM Journal on Numerical Analysis*. doi:10.1137/0710036
3. Rissanen, J. (1978). Modeling by shortest data description. *Automatica*. doi:10.1016/0005-1098(78)90005-5
4. Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics*.
5. Koza, J. R. (1992). *Genetic programming: on the programming of computers by means of natural selection*. MIT Press.
6. Hansen, N., Ostermeier, A. (2001). Completely derandomized self-adaptation in evolution strategies. *Evolutionary Computation*. doi:10.1162/106365601750190398
7. Keijzer, M. (2003). Improving symbolic regression with interval arithmetic and linear scaling. *EuroGP*. doi:10.1007/3-540-36599-0_7
8. Moraglio, A., Krawiec, K., Johnson, C. G. (2012). Geometric semantic genetic programming. *PPSN XII*. doi:10.1007/978-3-642-32937-1_3
9. Mouret, J.-B., Clune, J. (2015). Illuminating search spaces by mapping elites. arXiv:1504.04909
10. Brunton, S. L., Proctor, J. L., Kutz, J. N. (2016). Discovering governing equations from data by sparse identification of nonlinear dynamical systems. *PNAS*. doi:10.1073/pnas.1517384113
11. Udrescu, S.-M., Tegmark, M. (2020). AI Feynman: a physics-inspired method for symbolic regression. *Science Advances*. doi:10.1126/sciadv.aay2631
12. Burlacu, B., Kronberger, G., Kommenda, M. (2020). Operon C++: an efficient genetic programming framework for symbolic regression. *GECCO Companion*. doi:10.1145/3377929.3398099
13. Messenger, D. A., Bortz, D. M. (2021). Weak SINDy for partial differential equations. *Journal of Computational Physics*. doi:10.1016/j.jcp.2021.110525
14. Petersen, B. K., et al. (2021). Deep symbolic regression: recovering mathematical expressions from data via risk-seeking policy gradients. *ICLR*. arXiv:1912.04871
15. Cranmer, M. (2023). Interpretable machine learning for science with PySR and SymbolicRegression.jl. arXiv:2305.01582
