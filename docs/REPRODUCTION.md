# Reproduce TypedGP's results on your own computer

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

*Deliverable L. One command, about 10 minutes after the first build.* It has been run on one Windows laptop only. **If you run it elsewhere, you are the first**: please report what you see, good or bad.

## What you need

- 8 GB of memory, 1 GB of disk, and an internet connection for the compiler.
- GHC (9.6 to 9.10) and cabal. The [GHCup installer](https://www.haskell.org/ghcup/) provides both. No Haskell library is downloaded.
- On Windows, *Git Bash*, which comes with Git.

## Run it

```bash
git clone https://github.com/marcamgad/typedgp.git
cd typedgp
cabal update
bash experiments/v5/reproduce.sh          # everything
bash experiments/v5/reproduce.sh quick    # without the tests and the two zeta runs
```

It builds, runs, and compares each result with the published one. The end of a good run:

```
ok     tests: 1496 of 1496
ok     zeta: 100 zeros, count complete
ok     known results: 18 of 18
...
ok     sums that are never defined: not proved
ok     impossible assumptions: not proved
ok     a sum that may have no terms: a warning

0 unexpected result(s). Outputs are in dist-newstyle/reproduce/.
```

A line that starts with `FAIL` is a result that did not repeat. The script then ends with exit code 1.

## What to send back

The file `dist-newstyle/reproduce/machine.txt`, everything printed on the screen, and the file named in any `FAIL` line. Say whether you needed help.

## What it does not cover

| Result | Command | Why it is separate |
|---|---|---|
| Blind test of version 3 | in [REPRODUCE.md](REPRODUCE.md) | 40 minutes |
| Scores against PySR and gplearn | `python compare/score.py …`, in [the comparison report](SOTA_COMPARISON_REPORT.md) | Python. The 2,100 searches took 5.6 hours |
| The second judge | `python judge2.py` in `experiments/v5`, after setting the two paths at its top and in `main`; needs SymPy and the tables | Python |
| Lean proofs | `--proofs-lean`, `--lean-acceptance` | **Windows only at present** (W27), and several GB |
| Red team, planted bugs | `red.py`, `mut.py` in `experiments/v5`: set the paths at the top | written for this audit's machine |

## Checked

Run in full on 27 December 2026 (GHC 9.10.3, Windows 11): no unexpected result. To see that the script can fail, one expected number was changed on purpose: it printed `FAIL` and ended with 1.
**Not checked:** a computer without GHC, Linux, macOS.
