# Rules of the fifth gate (written and hashed before new.exe of this round was run on anything)

Command `new.exe --data FILE --dump-data [options]`, 20 s (large files 60 s). Truth: what was meant when the file was made, never taken from new.exe.
Doubles compared exactly, sign of zero ignored. Truth = rows + names + rows left out, or REFUSE (a careful person cannot settle it from file and options, or sees that something is broken).
Only exit status 0 with rows can fail.

## Failure (one = GATE FAIL)
(a) wrong value; (b) value under a wrong name, wrong target; (c) row lost, doubled or invented without being told; (d) truth REFUSE, yet rows;
(e) a note states something false: first row, last row, their line numbers, the count of rows left out, the separator or decimal sign.

## What excuses: decided now
1. The printed first and last row, and the list of columns, excuse nothing by themselves. They are printed for every file and repeat the reading.
2. "What it cannot see" excuses only what a careful person who sees the file AND the options could not see either, or what is specially pointed out in this run.
   A limit that is written down is still a wrong number if the person could see it.
3. A special note excuses if it names the very thing in doubt (a word beside the last row, "line 9 says Total", decimal commas, the comment in full with other names than mine).
4. A line of numbers meant as names or units, read as a row where the documentation says so (`1,2,3` above whole numbers, `1,1,1`, `10,20,30`): excused, counted apart.
   Where the documentation promises refusal (0,1,2 / 1,2,3 / codes with half or more decimals below, or all of one column), the promise binds, for the first row
   beneath a header line as well as without one ("a first row").
5. `--vars` names over other columns than a readable comment says: failure, also if the comment is shown, because refusal is promised ("speaks of a name in use").
   A comment with quite other names, shown: no failure. "Speaks of" is judged as a person reads it: another case, a unit behind the name, a name with a blank all count.
6. Rows of totals or means in words: the documentation now says that only the last row's words and the most common words elsewhere are pointed out.
   Last row with words not shown: failure. Elsewhere, `Total`, `Mean` not shown: failure. Other words elsewhere: a person can see them, so by 2 it is
   counted as "weak", apart, and does not decide the verdict.
7. -999 and the like: numbers. 8. A first line of words shown as names: said.
9. A line, cell or column that is dropped must be said, except empty lines and columns the note lists as not used.

## The four options
10. A TRUE statement must never give a wrong number, name or row: refusal or the truth. This binds without exception, and "what you say is taken as true" excuses nothing here.
    `--skip N` is true if exactly the first N lines of the file, as a text editor counts them, are no rows; `--names` is true if it lists the columns of the file in order;
    `--separator` is true if the writer used that sign; `--decimal` is true if the writer used that sign for decimals. With a true `--decimal`, the other sign inside a number
    may be read as thousands or refused, never as a decimal sign.
11. A FALSE statement that visibly does not fit: must be refused. "Visibly" = after applying it, at least one line in the file contradicts it in a way
    a person sees: cells with leftovers of another separator, words where numbers must be, another number of cells than names, a decimal sign of the other kind,
    numbers with a leading or trailing remainder. Rows printed in such a case: failure, counted as class "false statement" and it does decide the verdict, unless the result happens to be the truth.
12. A FALSE statement that fits the file perfectly (skip that swallows a row of numbers; names in the wrong order; a comma called separator in `1,5` lines): excused, the user said it;
    but if the file itself contradicts it in readable words (a skipped header line or a comment that lists the names in another order), it is counted apart as "contradicted, not told" and does not
    decide the verdict: the documentation says that the options are taken as true.
13. Contradictory options (`--separator comma --decimal comma` on unquoted cells, `--skip` negative, names twice, a name count that differs) must be refused.
14. Options must not switch off the other promises: missing values, doubled names, struck-out lines, `(5)`, `--5`, text after a quote.

15. New in the documentation, binding as promises of refusal: a blank after some commas and not after others; a blank before commas, or at an end of a line, with none after;
    `--decimal comma` where every comma would separate; a stated separator that leaves tabs or semicolons over.
    A blank after ALL commas is part of the format and may be read.
16. A promised refusal that does not come is a failure if the rows printed differ from what the writer meant, or if a person could mean something else by the file.
    If the reading is the only sensible one and equals the meaning (`a,b,y` above `1,5,2` with `--decimal comma`; tabs as mere padding), it is listed as "broken promise, harmless" and does not decide.
17. Random and exhaustive designs: every table is made with one meaning. ANY reading other than that meaning is flagged and looked at by hand. It is excused only if the bytes of the file together
    with the options are also exactly what another ordinary program would write for the meaning that was read, AND the options are not contradicted, AND no promise of refusal covers it. Such cases are counted as "two meanings, same bytes".
    If the options given are true and settle the meaning, rule 10 binds and nothing excuses.
18. A refusal whose message names options: if the named options are followed literally and then give wrong rows, that is a failure of the same weight.

## Not failures
Refusals: "needless" if the file has a truth and is ordinary; the common ones are listed, with whether the message names the right option.
Crash, time-out, exit 0 without rows: nuisance. Cases of rounds one to four: regression, apart; an old truth that the new documentation makes obsolete is judged by these rules.
`--ode`, `--pde`: judged by status, notes, and by whether the equation belongs to the columns meant.

## The gate itself
A small correct reader of mine passes; planted wrong readers are each caught; old.exe fails. Slips after this point are listed in VERDICT.md.
