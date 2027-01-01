# Third attack on the table reader: VERDICT: FAIL

`new.exe` fe27b459… · rules `RULES.md`, hashed before the first run and unchanged (`RULES.sha256` checks) · all numbers made up.
Four kinds of file are read wrongly without a word, and in two more a refusal promised in the documentation does not come.
The first four also happen with files written by the real pandas or numpy.

## Failures, each looked at by hand (smallest files in `minimal.py`, output in `min.out`)

**1. Decimal commas split into two columns** (the worst: the numbers themselves are wrong). No header line, tab between two
columns, exactly one of the two filled in every row.

    3,7<TAB>            --vars a --drop-missing
    <TAB>7,8
    out:   3.0 7.0 / 7.0 8.0        right: no complete row, so refuse

The comma is taken for the separator and the tab disappears. `-0,1` becomes `-0.0` and `1.0`. The note says only
"a = column 1, the target = column 2". The same table with `;`, or with a header line, is refused.
Found 6 times in random tables (one written by pandas).

**2. A name with a blank or a sign in a comment is not recognised.** The numbers get the wrong name.

    # z,flow rate        --vars "flow rate"
    1.5,2.5
    out:   flow rate = 1.5, target = 2.5        right: flow rate is 2.5

The documentation promises a refusal when a comment speaks of a name in use, and with `flow_rate` it comes. It does not with
`T max`, `E-kin`, `E/kin`, `E.kin`, `flow [m]`, nor with `# x,Mass,flow rate` and `--vars "x,flow rate"`, where the plain
name x is in use as well. The comment is shown, but the rules (5) do not let that excuse it.
Found 15 times in random tables (4 written by numpy `savetxt`).

**3. Pandas tables with two levels of names.**

    a,a,b
    0,1,0
    1.5,1.5,1
    2.5,2.5,2
    out:   first row 0 1 0        right: refuse (that line belongs to the names)

Refused only if ALL numbers beneath have decimals. The documentation promises it from half on, and for whole numbers below
names that occur twice. 21 hand cases: 7 with 2 of 3 decimals (certain), 14 with fewer or none (by the plain reading of
that sentence, which is not quite clear). Real file: `real/multi.csv`.

**4. Single blanks, one cell of every row empty.**

    1.5 5.0<blank>       --vars p
    <blank>6.0 0.6
    out:   6.0 0.6 as columns 1 and 2        right: 6.0 and 0.6 are columns 2 and 3; refuse

37 hand cases, also with two blanks and with an empty cell in the middle, where all numbers have the same width. By chance this
fits "every column has a place of its own", so the documented rule itself lets it through. Real file: `real/sparse_sp.txt`
(pandas `to_csv(sep=' ')`).

**5. A separator at the end of each line switches off the check for column numbers.** 1 case.
`a,b,y,` / `1,2,3,` / `0.5,0.6,0.7,` gives a row 1 2 3. Without the last commas it is refused, as promised.

**6. `12.500` beside decimal commas in a column that is not used.** 4 cases.
`a<TAB>y<TAB>n` / `12.500<TAB>2<TAB>3,5 %` gives 12.5; the right value may be 12500. With `3,5` in place of `3,5 %` it is refused.
The documentation promises "all columns as evidence". (`ca. 3,5`, `3,5%` and `"3,5 %"` do the same.)

**Weak, counted apart: rows of totals or means not pointed out**, though the documentation says they are "if it says so".
42 labels, among them `Insgesamt`, `Durchschnitt`, `avg`, `Totale`, `Suma`, `Promedio`, `Totaal`, `Sub-total`, `Overall`,
`Total (n=2)`, `T O T A L`, `10 (Total)`, and `Total` in the last column. `Total` in the first column is pointed out.
A list of words will never be complete; saying so in the documentation may be the better repair.

## Counts

| new cases | number | flagged by the gate | real failures after a look | my slips or arguable |
|---|---|---|---|---|
| hand cases `hand5.py` | 492 | 130 | 63, and 42 weak | 25 |
| hand cases `hand6.py` (names, scopes, loggers, missing marks) | 331 | 8 | 0 | 8 |
| written by pandas and numpy, `real.py`, 4 seeds | 3900 | 6 | 5 | 1 |
| one known edit to an ordinary table, `edit1.py`, 2 seeds | 2762 | 52 | 16 | 36 |
| `--ode` and `--pde`, `ode.py` | 26 | read by eye | 0 | 0 |

7511 new cases: **84 real failures of 6 kinds, and 42 weak ones.** The hand cases press on suspected places, so their share says
nothing about ordinary files; in the two random designs it was 21 of 6662. The files in `real/` from gfortran, C, PowerShell,
scipy and sklearn were run one by one as well: only the two pandas files named above are wrong. No crash, no endless run.

**Regression (rounds one and two), apart:** 5886 cases, no old failure has come back. 3 were flagged, none of them real:
`chead-017` and `rnd-851` expect what the older documentation said, and `N12-092` (line ends `\r\r\n`) turns on how lines are counted.

**`--ode` and `--pde`:** columns by name, in another order, without a header line, with decimal commas, with extra columns and with
missing rows gave the equation of the made-up system, or a refusal with a true reason. A comment in another order is refused.
Without names or comment, `x t u` for `t x u` is accepted (`du/dt = 0`); nobody can see that, and the columns are named on screen.

## The gate tested itself

`selftest.py`, without `new.exe`: a small correct reader of my own passes (366 read as expected, 996 rightly refused), so the
expected values agree with a second reader. Each of 15 planted wrong readers is caught (empty cells dropped, thousands, sign,
rounding, columns by place, wrong target, zero for a gap, lost row not said, row twice, equal rows dropped, row numbers without
a name, comment not heeded, struck-out row read, false line number, false first row). `old.exe` fails too (41 of 362, 54 of 400,
144 of 492 cases).

## My slips and arguable cases (none counted above)

- `hand5`, 25: other names in a comment that the screen shows (`yy xx zz`, `y1 x1 z1`, full-width letters; 8); `/s` and `<m>` shown
  as names (2); `+1,+2,+3` below the names (contrived); `1;2;3` above whole numbers (excused by rule 4); labels such as `Min`, `Max`,
  `Count`, `SD`, which are neither totals nor means (7).
- Of these 25, 6 are arguable: `flow rate y` above rows that begin 1990, 1991, 1992. Row numbers from 1 are pointed out, years are not.
- `hand6`, 8: `x (err)` used as x, `~A` as a name (all shown on screen); rows `#NV,#NV,#NV` reported as comments with their line.
- `edit1`, 36: a line `1 1 1` below different names (30; nobody can tell units from a row) and an empty column between blanks (6).
- `real`, 1, arguable: under single blanks, a row with ALL cells empty is a line with one blank. It is skipped and not counted.
- The first grids for `--pde` were too small, and the first self-test failed: my reader lacked the "First row" note, and my choice of
  tables left out those that show dropped cells. Both were mended before the results above.
- The copied scripts of round two were changed to use this folder's gate. No rule was changed.

## Needless refusals (not failures) a user is likely to meet

- **pandas `to_string` / `print(df)` with the row numbers**: by far the most common (102 of about 200 refusals in 700 tables).
- Right- or left-aligned prints whose columns do not line up fully under one another.
- Tables with exactly three decimals throughout in `;` files (`1.500;10.250`), as `float_format='%.3f'` writes.
- Names `0 1 2` as pandas writes them; `y [m]` with a blank in a printed table.
- `"1,5","10,25"` in a comma table and `"1,500.0"`. The message for the latter contradicts itself:
  "1,500.0 has a point, but the table also has 1,500.0".

## Not covered

Files above a few hundred rows (apart from the 1600-row fields), speed and memory; Excel itself (not used); real files from
instruments (I only imitated their form); encodings beyond a few probes; more than 5 columns in the random designs; `--ode` and
`--pde` with the table faults above, though they print the same notes.

## Strongest reason a PASS could have been wrong

It is not a PASS. If a later round passes, the likeliest hole is **tables in which every row lacks a cell**, and names that are not
one plain word: kinds 1 and 4 rest on the first, kind 2 on the second, and earlier generators hardly made either.
Kind 1 appeared only once in the first 3200 pandas tables, so a random run without failures proves little.
