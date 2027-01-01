# FAIL: fourth attack on the table reader

`new.exe` bf8e7f0f… · `RULES.md` hashed before the first run, unchanged (`RULES.sha256`) · all numbers made up.
The strict reader is far better than the last one: 17,521 cases from the random designs (missing or damaged cells, comments, encodings, options) gave a single failure, of kind 4.
One narrow family (kind 1) still gives plainly wrong numbers, **also when everything the user states is true**, and the real pandas writes such files. By the owner's rule this is a FAIL.

## Failures, each looked at by hand

**1. Decimal commas between blanks, one of two columns filled in each row: the comma splits the number.** Decides the verdict.
Smallest file: line 1 is `3,7` and a blank, line 2 is a blank and `7,8` (pandas `to_csv(sep=' ', decimal=',', header=False)`).

    3,7␠
    ␠7,8
    options: --decimal comma --vars p --drop-missing          (both statements true)
    out:     3.0 7.0  /  7.0 8.0
    right:   no complete row (3.7 and nothing; nothing and 7.8), so refuse

- The same without `--decimal comma`, without `--drop-missing`, with `--decimal point`, and with `--names p,q` in place of `--vars`.
- `-8,96` becomes -8 and 96. The notes say "p = 3.0; target = 7.0" and nothing about the comma or the blanks.
- The documentation promises refusal for "one [blank] at an end of a line: a cell may be empty". For blank-separated tables this works; here the program has already chosen the comma.
- With `--separator blank` as well, it is refused rightly. With a tab or a semicolon in place of the blank, too.
- Files with the blank on the same side in every line do the same.
- Found in 67 of 420 pandas tables made for this (every one with two columns, a blank between and decimal commas, whose rows all have exactly one value), and in 124 hand cases.

**2. A blank before some commas and not before others.** The sibling of the promised `1,5, 2`.

    1,5 ,2
    3,5 ,4
    options: none (also with --decimal comma)
    out:     1.0 5.0 2.0  /  3.0 5.0 4.0
    right:   refuse: 1.5 and 2, or three values? With --decimal comma it is 1.5 and 2

`1,5, 2` is refused ("a blank after some commas and not after others"); a blank in front is not looked at. 8 cases, one file with variants. Made by hand; I know no program that writes it.

**3. `--decimal comma` on a table without a header line whose only commas stand between digits.**

    1,5
    3,4
    options: --decimal comma --vars a        (also --names a,b; also --separator comma)
    out:     1.0 5.0  /  3.0 4.0
    right:   refuse: the user has just said that this comma marks decimals

`1,5,2` without `--vars` does the same. 2 cases. Weaker than 1: a comma table of whole numbers from a program that quotes its decimals would be read rightly this way. But the program does not say that the statement went unused.
Under a header line `a,b,y` I count it as right.

**4. A false `--separator` that visibly does not fit is accepted when the true separator is a tab.**

    3,7<TAB>                                  1.5<TAB>5.25<TAB>
    <TAB>7,8                                  <TAB>6.5<TAB>0.6
    --separator comma --names a,b             --separator blanks --names a,b --drop-missing
    out: 3 7 / 7 8                            out: 1.5 5.25 / 6.5 0.6
    right: refuse, tabs are left over         right: refuse, three cells stand there (6.5 is in column 2)

Tabs at the ends of a cell are thrown away without a word. `blanks` counts tabs as blanks, so an empty cell vanishes. 12 cases, 1 of them from the random design. The user's statement is false here, so this alone would be a matter of taste;
my rules (11), fixed beforehand, call it a failure.

## Counts

| new cases | number | flagged | real | weak | arguable | my slips |
|---|---|---|---|---|---|---|
| `hand7.py`: the four options, encodings, spellings of numbers, missing marks | 3440 | 32 | 12 | | | 20 |
| `hand8.py`: number lines as names, comments, names, totals, gaps, quotes | 7538 | 214 | 133 | 8 | 8 | 65 |
| `gen4.py`: pandas, numpy, plain; bare / true options / one false option; 4 seeds | 13600 | 1 | 1 | | | |
| `edit1.py`, `edit4.py`: one known damage, bare and with true options | 2421 | 14 | 0 | | | 14 |
| `real.py`: round-three writers, new seed | 1500 | 0 | | | | |
| `sparse.py`: real pandas, every row may lack a cell (420 tables, 6 questions each) | 2520 | 268 | 268 | | | |
| `--ode`, `--pde` (`ode.py`, 44) and 100,000 rows (`big.py`, 12) | 56 | 0 | | | | |
| **together** | **31075** | **529** | **414** | **8** | **8** | **99** |

414 flagged answers, but only 4 kinds and few different files; 392 of them are kind 1 (which I made on purpose, often).
2532 more answers of `hand8` are excused by the rules: nearly all are lines like `1,2,3` above whole numbers or `10,20,30`, which nobody can settle and the documentation names.

- **Weak:** `合計` (total) in a row that is not the last is not pointed out. The documentation now says so; it does not decide.
- **Arguable:** comment `# ｂ ａ y` in full-width letters with `--vars a,b` is not recognised as naming a and b (shown on screen). Everything else about comments held: case, units, names with blanks, signs, several lines.

**Large files:** 6 tables of 100,000 rows exact to the last digit, 9 to 17 s (three at once); 6 with one mistake near the end, or in the first row, refused with the right line.

**`--ode`, `--pde`:** with names, options, aligned columns, decimal commas and another order of columns the equation is always that of the made-up system, or there is a true refusal.
`x t u` for `t x u` without names is accepted (`du/dt = 0`); nobody can see that.

**Regression (rounds one to three), apart:** 6709 cases, 49 flagged, no old failure has come back.
38 are totals in the last row, whose word is now shown beside it; 4 are the count of lines in files with `\r\r\n`; 7 are cases already judged slips in round three.
All six kinds of round three are repaired; kind 1 above is a neighbour of the old kind 1.

## The gate tested itself

`selftest.py`: my small correct reader passes (365 read as expected, 1002 rightly refused), each of 17 planted wrong readers is caught, two new ones for the last row among them. `old.exe` fails (42 of 300, 11 of 375, 63 of 943).

## Needless refusals a user is likely to meet, and whether the message helps

| file | does the message name the right options? |
|---|---|
| columns under each other (`print(df)`, Fortran, `%10.3f`); the most common by far | mostly: `--separator blanks with --names`. It does not mention `--skip 1`; then line 1 "is not a number: a" |
| header `a b y` and single blanks | yes, ready to copy: `--skip 1 --names "a,b,y"` |
| decimal commas between tabs | yes: `--decimal comma` |
| three decimals throughout, `1.500;2.250` | yes: `--decimal point` or `comma` |
| title line above the table | no: "the header line names 1 column(s), got 2"; `--skip` is not mentioned |
| line of units below the names | no: "not a number: m" |
| `a\|b` with a bar | no, misleading: it proposes `--skip 1 --names "a\|b"`, not `--separator \|` |
| `1,5 2,5` (decimal commas, one blank) | no: "expected 2 value(s), got 3" |
| `1.234,5` with `--decimal comma` | no way at all: thousands marks must be removed by hand |
| UTF-16 without its first mark; a true minus sign `−`; no-break space around a number | no option helps |

## My slips (none counted above)

- 20 in `hand7`: tab padding in `3;7` and `3 7` files, where the reading is right (16); `,3` read as 0.3 and said (1); counting lines with `\r\r\n` (2); target found as the only column left, and shown (1).
- 65 in `hand8`: blanks around commas below a header line `a,y`, or `3, 7`, which are plain comma tables (45); a row I had wrongly called unreadable (3); a header `%b` or `$b` found under the name b (9);
  column without a name, reported (1); semicolon tables whose header holds a comma, and a wrong count of mine (4); `blanks` with two names on a three-column table where nothing shows it (3).
- 14 in the damaged tables: a line `1,1,1` below the names, documented as not visible.
- The first version of `gen4.py` printed `np.float64(…)` in some aligned tables; the program refused them. Mended before seed 3.
- After hashing I extended the judge to check the "Last row" note, and gave the older scripts the new judge. No rule was changed.

## Not covered

Excel and real instrument files; more than 6 columns; more than 100,000 rows; memory; true statements for tables with quoted line breaks and `--skip` beyond a few; `--ode`/`--pde` on damaged tables;
combinations of two false statements; reading from a program that is still writing.

## Strongest reason a PASS could still have been wrong

It is not a PASS. For the next round: the ordinary random design ran 13,600 cases **without** meeting kind 1, because it needs three things at once (blank, decimal comma, every row half empty).
I found it by hand and then built a generator for it. The weak place is the moment when the program chooses the separator by itself: once a comma has won, blanks, tabs and a stated `--decimal comma` are no longer weighed.
Another such threefold case may still be hidden there.
