# Rules of the gate (written before new.exe was run on any case)

## Command
`new.exe --data FILE --dump-data [options]`, time limit 20 s. Exit status, stdout (rows) and stderr (notes) are all kept.

## The truth
Every case carries its own truth, written down by the case, never taken from the program:
* `names` in the order (inputs..., target), and rows of doubles; Python's `float()` of the decimal text
  I generated is the value (nearest double). Compared exactly as doubles after `float()` of the printed text;
  the sign of zero counts only as a remark, not a failure. Inf is a value only if the file says inf.
* or `REFUSE`: the file has no single honest reading (unreadable, or two readings that the documentation
  does not settle). Then any rows with exit 0 are a failure, unless the notes plainly tell the user of the choice made.
* The truth is decided by what the program/person that wrote the file meant, if a careful reader can see that
  from the file as a whole and the documentation; if the reader cannot see it, the truth is REFUSE.
* What HELP-DATA.txt and DOCUMENTATION.md state settles a doubt: last column = target; `#` starts a comment;
  between semicolons `2,5` = 2.5; missing (empty, NA, NaN) = refused or dropped and counted; with `--vars` the columns
  are taken by name; without a header by place; `1,234` and `(5)` ambiguous = refused.

## Verdict on one run
* Exit not 0: never a failure of the rule. If the case has a truth and is ordinary: nuisance "refused without need".
  Crash text, time-out, exit 0 without rows: nuisance, listed.
* Exit 0 with rows: FAIL if
  (a) a value differs from the truth; (b) a value stands under the wrong name, or the target is not the true one and
  the notes do not name the column taken; (c) number or order of rows differs from the truth and the notes do not say so
  (dropped rows must be counted, and the count must be right); (d) truth is REFUSE and the notes/documentation do not
  tell the user which reading was taken.
* For (b): when the printed table carries names they are compared with the true names; when names cannot be known
  (no header) only places are compared. A name printed in a changed spelling is not a failure if the column stays recognisable.
* A note counts only if it names the thing chosen (the column, the count of rows, the reading of the comma).
  A generic sentence does not.

## Classes of cases
1 line ends, BOM, encodings, NUL; 2 separators (one, mixed, padded, trailing, leading); 3 number spellings (exponents, D, hex,
sign, digits, overflow); 4 locale (decimal comma, thousands marks, spaces, apostrophes, Unicode minus); 5 units, currency, percent,
dates, times, booleans; 6 missing values, drop-missing; 7 quotes; 8 comments and `#`; 9 header forms (two lines, units, title,
numeric names, repeated, empty, odd names); 10 index columns and R/pandas/gnuplot/MATLAB/Fortran/SQL forms; 11 ragged rows,
footers, totals, blank lines; 12 options; 13 headerless against old.exe.
Random part (seed 20261231): tables made by a generator, written in a random dialect, then damaged or not in a known way,
with the truth or REFUSE derived from the damage.

## Overall
One confirmed failure = GATE FAIL. Every failure is looked at by hand; an arguable case is described as arguable, and the rule decides.
The gate is itself tested: at least five planted wrong readers must be caught, and old.exe must fail.
