# The protocol for the comparison with other systems

**Written on 2026-12-27, before any system was run on the test problems.** It carries out
the protocol in [SOTA_COMPARISON_REPORT.md](SOTA_COMPARISON_REPORT.md), which was fixed at
version 3. Where the two differ, the last section says why.

## The question

With the same tables, time and cores, how often does each program find the law?

## Problems

Rows 51 to 100 of Table IV–V of Udrescu and Tegmark (2020), in the paper's order: the suite
`feynman-rest` in [Feynman.hs](../src/TypedGP/Feynman.hs). Rows 1 to 50 were used up by version
3. TypedGP had never been run on these 50, its engine was frozen before they were written down,
and they were chosen by other people. The author of the comparison knew the equations, as every
physicist does.

- 100 training rows, uniform on 1 to 5. The few ranges changed to keep an equation defined are
  marked in the source.
- Two variants: `clean`, and `noisy` (the package's standard 5% noise).
- Seeds 1 and 2 at 5 seconds; seed 1 at 30 and 300 seconds.
- Easy for everyone: about half the equations are products and quotients.

## Systems

| System | Version | `default` | `tuned` |
|---|---|---|---|
| TypedGP | 0.3.0.0, frozen engine | the command line's defaults, one search | without `gamma` and `zeta`, which the others do not have |
| PySR | 2.7.3, Julia 1.11.9 | its defaults, with this engine's operators | its author's tuning page: `weight_optimize=0.001`, `adaptive_parsimony_scaling=1000`, constraints on powers, no nested functions |
| gplearn | 0.4.3 | its defaults, with this engine's operators | the first example of its documentation: population 5000, parsimony 0.01 and its other rates |

- Operators: `+ - * / ^ sin cos exp log sqrt tanh abs`. gplearn has no `exp`, `tanh` or `^`, so
  they are added in its own protected style.
- Each system gives the one formula it would give a user: PySR's `best`, gplearn's best program,
  TypedGP's "Best formula".

## Time

- One core for each run, four runs at a time on an Intel i7-8565U (4 cores), all systems shuffled
  together. The hours are wall time.
- Three levels: **5, 30 and 300 seconds** for each table. The longest level uses `tuned` only.
- PySR stops itself with `timeout_in_seconds`. Compiling Julia code happens before the clock starts.
- gplearn has no time limit, so it runs one generation at a time until the next would not fit,
  in place of its default of 20 generations.
- TypedGP has no time limit either. It makes one search; at 30 and 300 seconds it then runs
  `--consensus` with 5 and 60 searches. If that has to be stopped, the first answer stands. The
  numbers come from the old problems, where one search took 3 s (median).
- An answer later than 1.5 budgets counts as a failure, for every system.

## Judging

`typedgp-bench --judge`, the same for all, on test points the programs never saw and beyond the
training range:

1. **right structure** (the primary measure): the true law once the constants are refitted,
   without any part dropping out. Version 3 defined this as the measure to use with noise, where
   no constant is ever exact; it also does not punish a program for printing few digits;
2. **finds the law**: equal by algebra, or in value to six digits inside and beyond the range.
   Clean tables only;
3. **close fit**: normalised error on clean test points below 5%.

No answer, a crash, a late answer and an unreadable formula all count as failures and are counted
separately.

## Statistics

- The unit is the problem (50 of them): the mean over variants and seeds.
- Difference from TypedGP in the same setting and level: mean, 95% bootstrap interval over
  problems (10,000 resamples), two-sided sign test.
- **The primary comparisons are the four on right structure with `tuned` at 30 and 300 seconds**,
  against PySR and gplearn, with Holm's correction over these four. Everything else is
  descriptive.

## Differences from the protocol of version 3

- The first level is 5 s and not 2 s, because one TypedGP search takes about 3 s with four
  running at once. This helps the other systems.
- `default` is not run at 300 s, and the longer levels use one seed. The whole plan already
  takes about nine hours.
- Not run: Operon, AI Feynman and SINDy. Nothing is claimed about them.
- PySR's tuning page also suggests `turbo`. It is left out because compiling it took over two
  minutes for one search here, which would have used up PySR's time. Found on old problems.
- Both `random_state` and the time limit are set for PySR, and a time limit makes its result
  depend on the machine. TypedGP's single searches are reproducible; PySR's and gplearn's
  timed runs are not, exactly.
