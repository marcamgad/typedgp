# VERDICT of the second attack: FAIL

`new.exe` sha256 2644d5b1... The repair holds: nothing of the first round came back, and most new ideas were refused with a good reason.
But four new kinds of files are still read wrong with exit status 0 (A to D), and one small one (E).

| run | cases | right | refused rightly | needless refusal | excused by a note | nuisance | FAIL |
|---|---|---|---|---|---|---|---|
| hand-made (hand2, hand3, hand4) | 2642 | 261 | 1900 | 345 | 52 | 0 | **84** |
| random documents, seed 11 | 1500 | 705 | 201 | 430 | 3 | 0 | **161** |
| random documents, seed 12 | 1500 | 708 | 238 | 427 | 5 | 0 | **122** |
| `old.exe`, seed 11 | 1500 | 100 | 197 | 1093 | - | 63 | 47 |

The numbers of failures say how often I tried a thing, not how common it is. By kind (hand / random): A 49 / 46, B 11 / 92,
C 6 / 138 (130 pandas, 8 R), D 16 / 7, E 2 / 0. Many hand cases are one idea with 40 error signs or 50 missing marks, so 2642 is not 2642 ideas.

Regression on the cases of round one (proves nothing new): 1144 hand cases and 900 random ones, 1 mark each. Both are outdated truths of mine:
`a,y,#n` is now three names, and a missing value in an unused column no longer drops the row; the new documentation says both. So 0 real ones.

## Failures
Command: `new.exe --data FILE --dump-data` plus the options shown. `minimal.py` replays all of them; output in `minimal.out`.

### B. A line of column numbers beneath the names becomes a row of data  (new since header lines are read)
`a;b;y\n1;2;3\n0,51;0,62;0,73\n0,84;0,95;0,16\n` -> rows 1 2 3 / 0.51 0.62 0.73 / 0.84 0.95 0.16. The notes give the names only.
Right: two rows, or refuse. Tables of statistics offices and printed tables number their columns so; pandas writes `x,x,y\n0,1,0\n...` for names in two levels.
Without the names on top the program refuses this very line ("counts up in whole numbers ... is it a header line or a row?"). Beneath names it asks nothing, and unlike
a table without a header line it does not say where the numbers begin. Two readings, one picked, nobody told: rule (d).

### C. A printed table: the row numbers slide under the first name  (new since header lines are read)
`   x  y [m]\n0  1.5    2.5\n1  3.5    4.5\n` -> x = 0, y = 1.5, target = 2.5. Right: x = 1.5, y [m] = 2.5; or refuse.
`   flow rate    y\n0        1.5  2.5\n` -> "flow" = 0, "rate" = 1.5.
This is the shape of `print(df)` or `to_string()` in pandas: the row numbers have no name, and one name holds one blank, so words and numbers come out equal in count.
With no blank in a name it is refused, as it should be. The note says `x = "x"`, which is the wrong statement itself, so it excuses nothing.
A sign to see it by: the header line is indented, and no name stands above the first column. R gives the same when row names are kept and one name holds a blank.

### A. Names in a comment above the numbers, in a form the check does not know  (`old.exe` did the same, without notes)
The check "a comment that calls the columns otherwise" works for `# y x z`, with commas, tabs, semicolons, `##`, quotes, `y(m)`, `y[m]`.
**A2, silent:** `# y x z\n# m s J\n1 2 3.5\n4 5 6\n` with `--vars x,z` -> x = 1, z = 2, target 3.5. Right: x = 2, z = 3.5 (y = 1). Without options also x = 1.
Only the last comment is looked at and shown: the note says `The comment above them says: "m s J"`. A line of units under the names is very common.
The same with `# end of header`, with `# col 1 = y` / `# col 2 = x` / `# col 3 = z`, and with a naming comment that comes after the first row.
**A1, the note shows the comment:** `# y [m]  x [s]  z [J]\n1 2 3.5\n...` with `--vars x,z` -> x = 1. A blank before the unit is enough to miss it. Also
`#Fields: y x z`, `#L y  x  z`, `# columns: y x z`, `# 1:y 2:x 3:z`, `# y | x | z`, `# y/m x/s`, `# Y X Z`, `# y, x, z (in SI)`.
Here the note does print "x = column 1" and beside it the comment that says otherwise, so a user who reads it can see the mistake. My rule, fixed before, counts it (the documentation
promises a refusal); a milder judge would not. **A2 does not depend on that.**

### D. Blank cells in the first or last column of an aligned table are not seen  (`old.exe` the same)
`1.0  5.5\n2.0  6.5\n     7.5  0.3\n4.0  8.5\n` with `--vars p` -> the third row is read as 7.5, 0.3 beside 1.0, 5.5. Right: refuse; 7.5 belongs to the second column.
`1  2  3\n   5  6  7\n8  9  1\n` does it without options. The check for wide gaps works between values (all such cases were refused), but not at the edges:
an indented line, or a line that ends early. It is also not made below a header line when an unnamed row number fills up the count:
`     a     y\n0  1.5\n1        2.5\n` -> a = 0, 1; target = 1.5, 2.5.

### E. Marks in an unused column are not used as evidence  (small; contrived files)
`a,b,note\n12.500,2,"1.234,50 EUR"\n` with `--vars a --target-column b` -> 12.5, though the file writes 1.234,50 for one thousand and more.
`a;y;b\n1,234;5,5;1,234,567\n` -> 1.234. I would not hold the release for E alone. Plain numbers in unused columns are used as evidence, and that works.

## Excused by a note, but the documentation should be mended
* **`--vars` with names that are not in the header line.** The documentation says that this is refused. In fact, when none of the names is there, the columns are taken by place:
  `y,x_1,x_2` with `--vars x1,x2` -> x1 = "y", x2 = "x_1", target = "x_2". The note says so, therefore no failure by my rule, but it is the nearest miss of all: one
  underscore puts every number under the wrong name. Near spellings (`x1_mm`, `X.1`, `x 1`, `α`) deserve the promised refusal.
* `2000,2010,2020`, `10,20,30`, `400.5,401.0,401.5` or descending years above numbers with decimals are read as a row, though the documentation says that a first line "like" 0,1,2 there is refused; only
  lines that count up by one are caught. The note "the numbers begin in line 1" excuses it (16 cases). `0,1,2` above whole numbers: as documented.
* A last row `Total` in an unused column is read as data, and the note says so ("Line 3 says "Total""). Good.

## Needless refusals (no failures)
* A single quoted line break in an unused note; `lot # b` in the middle of a row; a column called `No. #` in first place.
* A row that begins with `#NV`, `#WERT!`, `#VALEUR!` and so on: refused even with `--drop-missing`, as "may be a comment"; the English signs are known. Safe, but common in German and French Excel files.
* `Err:502`, `n.d.`, `..`, `:` and such marks are not dropped by `--drop-missing`; "not a number" says so clearly.
* `1.234,5` between semicolons, `1.5D0`, UTF-16 (good message), CR-only text broken by form feeds.
* No crash, no endless run. A table of 20000 rows was read right.

## The gate
* `RULES.md` was written and hashed (`RULES.sha256`) before the first run, and is unchanged.
* `selftest.py`: a small correct reader of mine passes on the generator's plain files, which also checks the expected values without `new.exe`; 13 planted wrong readers are all caught
  (gaps closed up, thousands points taken for decimals, sign lost, rounding, columns by place, wrong target, missing as zero, rows left out silently,
  last row twice, equal rows merged, struck rows read, row numbers as a column, naming comments ignored). `old.exe` fails.
  The small reader does not cover the producers and mutations of kinds B and C, aligned tables, or blank edges in tables between blanks; those truths I checked by eye.
* **Slips of mine after the first run, all in cases, generator or small reader:** 21 hand cases were too strict (listed at the end of `hand2.py`, `hand3.py`, `hand4.py`; e.g. `"5<tab>"` is 5; a note
  did name the column taken); 5 further cases of kind D were added after seeing the first; in the generator a truth was not updated for three-digit decimals, tab tables from France were
  given points for thousands, all-quoted numeric names were not marked as excused, and trailing tabs were put on R tables; the small reader took struck rows for names. Seeds 11 and 12 were run only after these corrections.

## Not covered
* No file came from the real programs: pandas, R, Excel, instruments are imitated from knowledge of their formats. The pandas shape of C should be confirmed with one real `to_string()`.
* `--ode` and `--pde` (same reader, but they do not print the table), `--compare`, and the search itself.
* Big files beyond 20000 rows, other system languages, files that change while read.

## The strongest reason a PASS could be wrong (once A to D are repaired)
Each check looks for forms its author knows: words in comments, gaps between values, first lines that count up by one. Both rounds broke it in the same way, by a form one step beside
the known one. A repair that adds these forms to the lists will pass my cases and still miss the next form. Three general rules would close more: show **all** comments above
the numbers and refuse if a used name stands in any of them at another place; always print the line where the numbers begin and the **first row as read, with names**, also below a
header line; and in tables between blanks, compare the place of every value with the header line and the other lines, edges included. I also judge as the same kind of mind that wrote the
reader; real files from many users would be better evidence than a third round from me.
