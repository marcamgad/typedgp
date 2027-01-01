# FAIL: fifth attack on the table reader

`new.exe` 87bed087… · `RULES.md` hashed before the first run, unchanged (`RULES.sha256`) · all numbers made up.
The four kinds of round four are repaired. One kind still gives wrong numbers without a word, by a factor of 1000, in files an ordinary program writes.
**It was there in round four already, and I missed it then.** A second kind loses an empty first row; there no number is wrong.

## Failures, each looked at by hand

**1. `12.500` between tabs (single blanks, `|`, `/`) is read as 12.5.** Decides the verdict.

    a<TAB>y
    12.500<TAB>2
    options: none; also with the true statement --separator tab
    out:     12.5 2.0
    right:   refuse. 12.500 may be twelve thousand five hundred (German) or twelve and a half

- The documentation promises refusal for "`12.500` where the sign may mark thousands or decimals, with all columns as evidence". **Between semicolons it is refused, with good advice.** Between the other separators nothing is asked and nothing is said.
- Checked with a real program: PowerShell, numbers written with the German format `N0` and joined by tabs: 12500, 3250, 1875 are read as 12.5, 3.25, 1.875 (`files/de_tab.txt`, `files/de_tab2.txt`).
- `1234` or `7` in the same column or beside it, and `€ 5` in an unused column, change nothing. `1.234.567` or a decimal comma anywhere in the table does bring the refusal.
- Against me: the documentation also says "decimals have a point", so one may say that a tab table has points by definition. But then the promise above is not true as written, and a person who opens such a file cannot tell.
- 191 cases. Not counted: the same between commas (54 cases), where a German program would hardly use the comma as separator.

**2. A first row whose cells are all empty disappears without being counted** (tab or single blank).

    <TAB>
    1<TAB>2
    4<TAB>5
    options: --vars p      (also with --drop-missing, with --separator tab, below a comment, after --skip)
    out:     1 2 / 4 5, and no note
    right:   refuse, because a value is missing; with --drop-missing: the same rows and "left out 1 of 3"

- In the middle, at the end, or below a header line, the same row is refused ("only blanks; is this a row of empty cells?"). With `;`, `,` or `|` it is counted rightly. Two such rows on top vanish as well.
- No number is wrong, only the count. By my rules (c) a lost row that is not told is a failure; taken alone it would be a light one. 122 cases.

**3. `--separator blanks` with too few names, although the numbers visibly stand in three places.** The statement is false. 1 case, a real pandas print (`gen4.py`, seed 101):

       6.45209  723.0
                993.0   -0.019561
     -7.411188        -217.300312
    options: --skip 2 --names q0,q1 --separator blanks --drop-missing      (true would be three names; then it is refused)
    out:     6.45209 723.0 / 993.0 -0.019561 / …        right: refuse: 993.0 stands in the second column

Counted by my rule 11, but it does not carry the verdict. The documentation says: "What you say with the four options is taken as true."

## Counts

| new cases | number | flagged | real | arguable | harmless | documented limit | my slips |
|---|---|---|---|---|---|---|---|
| `tiny.py`: nearly every 2x2 table over five cells, and random ones up to 4x3; 6 separators, bare and true options | 13464 | 21 | 21 | | | | |
| `traps.py`: small tables with up to six oddities at once | 4300 | 38 | 3 | | | 34 | 1 |
| `thou.py`: thousands marks (German, American, Swiss, French, blank) | 3468 | 240 | 186 | 54 | | | |
| `hand9.py`: empty rows, blanks around commas, leftovers, evidence, three things at once | 3427 | 395 | 99 | 2 | 207 | | 87 |
| `advice.py`: the messages' advice followed to the letter | 791 | 5 | 2 | | | | 3 |
| `gen4.py`, `real.py`, `sparse.py`: real pandas and numpy, new seeds | 4920 | 1 | 1 | | | | |
| `--ode`, `--pde` (44), 100,000 rows (12), German PowerShell files (2) | 58 | 2 | 2 | | | | |
| **together** | **30428** | **702** | **314** | **56** | **207** | **34** | **91** |

314 answers, but three kinds and a handful of different files; I made them often on purpose.

- **Arguable:** `12.500` between commas (54); a row of `NA` between the names and a line `1;2;3` above decimals: the number line is then read, without the NA row it is refused (2).
- **Harmless, promise not kept to the letter:** a blank or tab as mere padding (`3;7 ` with `--separator semicolon`), a blank-only line under another separator, `1, 5, 2` with `--decimal comma`, which is promised to be refused and is read as 1, 5, 2, the only sensible reading.
- **Documented limit:** column numbers above whole numbers, and a line of units such as `1;1`, or `-` read as missing and counted.

**What held:** blanks around commas, decimal commas between blanks, rows that each lack a cell, leftovers of another separator, comments, names of several words, UTF-16, all orders of `--vars`; where the messages' advice, followed to the letter, led to a reading (42 of 791 cases), no number was wrong. In 621 the script stopped, because the message left values to the user or the file is unreadable; so this was tested thinly.
**Large files:** 6 tables of 100,000 rows exact, 13 to 32 s with other runs beside them (9 to 17 s in round four); 6 with one fault refused with the right line.
**`--ode`, `--pde`:** 44 cases, same results as in round four, no failure.

**Regression (rounds one to four), apart:** 17,687 cases, 104 flagged. Each of the 104 was flagged in an earlier round too, and none of the kinds I failed then has come back. They are:
totals in the last row, whose word is now shown (38); plain comma tables `3, 7` (15); a header such as `%b` found under the name b (10); full-width or italic letters in a comment (10);
`合計` in a row that is not the last, a documented limit (8); line counts with `\r\r\n` (6); an empty cell after a tab, rightly counted (3); of the sort of kind 3 (3); single cases judged before (11).

## The gate tested itself

`selftest.py`: my small correct reader passes (365 read as expected, 1002 rightly refused); each of 17 planted wrong readers is caught. `old.exe` fails (1 of 500, 6 of 224); on 300 tiny tables it is not caught, because it refuses nearly everything there.

## Needless refusals a user is likely to meet, and whether the message helps

| file | does the message name the right options? |
|---|---|
| columns under each other (`print(df)`, Fortran); the most common by far | yes, now with `--skip`; the three options are named, the values are left to the user |
| header `a b y` and single blanks | yes, ready to copy |
| title line, line of units | yes: `--skip` |
| `a\|b` with a bar | yes: `--separator "\|"` |
| `a:b` with a colon | no, misleading: `--skip 1 --names "a:b"` |
| `1,5 2,5` | half: `--decimal comma` is named |
| decimal commas between tabs; `1.500;2.250` meant as decimals | yes |
| a separator at the end of each line, no header line | no: it speaks of `--skip`; one name more is needed |
| `1,5,2` with `--decimal comma` | no: "expected 3 value(s), got 1", and `--skip` |
| `1.234,5` or `12.500` meant as thousands; a true minus sign `−`; no-break space | no option helps; the marks must be removed by hand |

The last line matters for kind 1: who has 12500 written as `12.500` cannot state it with any option.

## My slips (none counted above)

- 87 in `hand9`: `,3` and `7,1` beside another separator, rightly read as decimals and said (80); `00,001` and `0,123` as evidence, which do settle it (4); `/` and `:` stated by the user (2); a wrong count of mine (1). Two cases `1,5<TAB>,2`, also rightly read, are in the harmless column.
- 1 in `traps`: a header line that begins with the name `#n` is a comment. 3 in `advice`: a wrong count, or `--drop-missing` added by my own script.
- The first two runs of `traps.py` and one regression run were cut off by the time limit; their output was thrown away and the work repeated in parts.
- The first draft of this file had wrong splits for `hand9` and for the regression; I found it on recounting the output files, and corrected it.
- After hashing, `traps.py` learnt to recognise documented number lines (strictly where refusal is promised). No rule was changed.
- Kind 1 was reachable with the cases of round four; my generators then made no whole numbers with thousands points outside semicolons.

## Not covered

Excel and instrument files; more than 6 columns; more than 100,000 rows; memory; several false statements at once; thousands marks together with missing cells; `--ode`/`--pde` on tables with kind 1.

## Strongest reason a PASS could still have been wrong

It is not a PASS. Kind 1 was already there in round four, and my tests of that round did not show it. Others like it may be left. The likeliest next place is again a check that exists for one separator and not for the others:
kinds 1 and 2 are both of that sort (thousands only between semicolons, empty rows only between visible signs).
