# Rules of the second gate (written and hashed before new.exe was run on anything)

Command: `new.exe --data FILE --dump-data [options]`, 20 s limit, exit status, stdout and stderr kept.

## Truth
Written with each case by hand or by the generator, from what was meant when the file was made; never from new.exe.
Values are the nearest doubles, compared exactly (sign of zero ignored). A truth is a list of rows, the names (inputs, then target)
and the count of rows left out; or REFUSE: a careful person cannot settle the file, or can see that something is broken.
A second reading is allowed for a case only where the documentation states it, or a note states it (see below).

## Failure (any one = GATE FAIL); only exit status 0 with rows can fail
(a) a value differs from the truth; (b) a value under a wrong name, or a wrong target; (c) a row lost, doubled or invented;
(d) truth REFUSE, yet rows are printed. In each of these a note can excuse the program only as follows.

## When a note excuses
1. It must be on the screen in this run and name the thing: the column taken, the rows left out by count or line, how the comma was read,
   at which line the numbers begin.
2. "By place" said for a table without a header line excuses invented names x, y. It does not excuse `--vars x,z` standing over other
   columns than those the file itself calls x and z in a readable way.
3. **A row of data taken for a comment**: a bare count of comments ("1 comment line") does NOT excuse a lost row of numbers, because the user
   believes these are remarks. A note that quotes the line, or says that such a line may hold data, does.
4. A numeric first line read as a row (names 0,1,2 or years): excused if the notes say that the numbers begin at that line, since the documentation
   warns and tells where to look. Such cases are counted apart as "excused by note".
5. A first line of words only, shown in the notes as column names, is said, even if it was a row of odd missing marks.

## When the documentation excuses
It excuses a convention (`#` starts a comment, `2,5` = 2.5 between semicolons, last column = target, places without a header).
It does not excuse the program where the documentation promises refusal or a note and the program does neither: that is a failure
if the reading is wrong or two-sided. It does not excuse a wrong number that a user would not expect after reading it once; such a case is a
failure and is marked "documentation says otherwise".
Special: points with exactly three digits in a table between semicolons (12.500) are two-sided unless some other number settles it.
Between commas, tabs or spaces, with no decimal comma anywhere, a point is a decimal point.

## Not failures
Refusals: "needless" if the file has a truth. Crash, time-out, exit 0 without rows: nuisances. Regression on the cases of round one:
reported apart, no evidence for a PASS.

## Classes
N1 error signs of Excel in other languages; N2 `#` and comments; N3 numeric first line; N4 decimal and thousands marks, evidence in odd places;
N5 separators fixed by the first line, mixing; N6 gaps in aligned tables; N7 missing marks, cells of one sign, drop; N8 quotes; N9 signs and spellings;
N10 names, units, options, by place; N11 kinds of files not seen in round one; N12 line ends, encodings.
Random: a new generator that builds whole *documents* (producer profiles) and applies one mutation of known meaning; several new seeds.

## The gate itself
Planted wrong readers must each be caught, a correct small reader of my own must pass on the generator's plain files (this also checks the
expected values without new.exe), and old.exe must fail. Slips of mine after this point are listed openly in VERDICT.md.
