# Comparison with other systems

**This comparison has not been run.** TypedGP makes no claim to be better or worse
than PySR, Operon, gplearn, AI Feynman, SINDy or any other program.

Running them needs Python, Julia and several packages that are not on the machine
this work was done on. Published numbers are no substitute: they use other samples,
noise, time limits and definitions of success.

What exists is everything on this side of a fair comparison.

## The protocol, fixed before any other system is run

1. **Same tables.** `typedgp-bench --export FOLDER` writes exactly the training rows
   that this engine sees, one file for each problem, variant and seed.
2. **Same judge.** `typedgp-bench --judge FILE` reads lines of
   `problem variant seed formula` from any program and applies the rules used for this
   engine: law, right form, close fit.
3. **Same budget.** Wall time on the same machine and the same number of cores, at
   three levels: 2, 30 and 300 seconds for each table. The first is about what TypedGP
   uses. A comparison at 2 seconds alone would be unfair to systems built for longer runs.
4. **Settings.** Each system's documented defaults, with the operators this engine has,
   and a second time with settings recommended by its authors.
5. **New problems.** Every suite here has been seen by the author of TypedGP. A
   comparison that counts needs problems chosen by someone else. On `feynman`,
   AI Feynman has the advantage of having been designed for it.
6. **Statistics.** Problems as units, paired differences, bootstrap intervals, sign
   test, Holm correction over the systems.
7. **Everything is reported**, including crashes, timeouts and the problems where
   TypedGP loses.
8. SINDy is compared on `--ode` and `--pde` problems only.

## How to run it

```bash
mkdir tables
cabal run typedgp-bench -- --problems feynman --variants clean,noisy --seeds 10 --export tables
```

Run the other program on every file in `tables`. The last column is the target. Write
one line for each to `answers.txt`, for example
`I.12.1 clean 1 0.98*x1*x2**2`, with the column names from the first line of the table.
Then:

```bash
cabal run typedgp-bench -- --judge answers.txt
```

A formula the judge cannot read counts as a failure and is printed, so check those by
hand: it knows `+ - * / ^ **`, `sin cos tan exp log sqrt tanh abs min max` and `pi`.

## What can be said without it

- TypedGP has no dependencies, is deterministic and takes about two seconds a table.
- Its strongest baseline here is its own previous version, which is a weak standard.
