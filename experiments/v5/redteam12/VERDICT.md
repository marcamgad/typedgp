# VERDICT: FAIL

`new.exe` (sha256 45f2f911...) gives silently wrong tables: exit status 0, rows printed, no note that says so.
Under the owner's rule one is enough; there are 12 distinct ones. Seven or eight of them need no strange file.

| run | cases | right | refused rightly | refused, though readable | nuisance | FAIL |
|---|---|---|---|---|---|---|
| hand-made, `new.exe` (1144 files; with a sweep of `--vars` widths 2668 runs) | 2668 | 340 | 1900 | 263 | 7 | **158** |
| random, seed 20261231 | 1500 | 1016 | 152 | 284 | 9 | **39** |
| random, seed 20261232 | 1500 | 1023 | 139 | 284 | 14 | **40** |
| `old.exe`, hand (without the sweep) | 1144 | 25 | 499 | 589 | 2 | 29 |
| `old.exe`, random | 1200 | 142 | 139 | 913 | - | 6 |

The 237 failures of `new.exe` are repeats of the causes below; the number says how often I tried a thing, not how common it is.
The first random round of 2500 (before the corrections below) showed no cause that is not listed here.

## Distinct failures
Every command is `new.exe --data FILE --dump-data` plus the options shown. `\t` is a tab. `minimal.py` replays all of them.
"old" says whether `old.exe` did the same on this file.

### Clear, with ordinary files
**F1. A row whose first cell is an Excel error vanishes.** (c) New: the header form was refused before.
`a,b,y\n1,2,3\n#N/A,5,6\n7,8,9\n` -> rows 1 2 3 and 7 8 9; no word about line 3. Right: refuse, or drop and count.
Same for `#DIV/0!`, `#REF!`, `#VALUE!`, `#NUM!`, with `,` `;` tab, and with `--drop-missing` (it does not count the row). The same with row ids
`#1,2,3` (there the documented "# starts a comment" is a defence; for `#N/A` it is a poor one).

**F2. `1.#QNAN` and `-1.#IND` in the last column are read as 1 and -1.** (a) NEW DAMAGE: `old.exe` refused `-1.`.
`a,b,y\n1,2,1.#QNAN\n4,5,6\n` -> y = 1.0. `1 2 -1.#IND` -> -1.0. `1.#INF` -> 1.0. Right: missing or infinite, refuse.
This is how programs built with older Microsoft compilers print NaN and infinity. `#` cuts the cell in the middle.

**F3. A column line that begins with `#` is thrown away without a word, and `--vars` then goes by place.** (b) old: same.
`# y x z\n1 2 3\n4 5 6\n` with `--vars x,z` -> x = 1, z = 2, target = 3. Right: x = 2, z = 3 (target y = 1). Without options also x = 1.
Checked with a file from numpy's own `savetxt(header='y x z')`. The program's own dump also writes `# x y target`:
read back with `--vars y,x` it is swapped.
`#,x,y\n1,10,20\n` (row-number column headed `#`), no options -> x = 1, y = 10, target 20. Right: x = 10, y = 20.
Arguable in part: "# starts a comment" and "without a header line the columns go by their places" are documented.
But the file says x is one thing, the output says another, and the notes are empty.

**F4. Numeric column names are read as a row of data.** (c, d) old: same for bare numbers; new for quoted ones.
`"2019","2020","2021"\n0.5,0.6,0.7\n0.8,0.9,0.1\n` -> three rows, the first 2019 2020 2021. Right: two rows.
`0,1,2\n0.51,0.62,0.73\n...` -> the same; checked with a file that pandas itself wrote (`DataFrame(array).to_csv(index=False)`).
Bare numbers can be argued about, so (d) asks for a note; quoted names over unquoted numbers cannot.

**F5. German thousands points are read as decimal points, 1000 times too small.** (a, d) New: semicolon tables could not be read before.
`a;y\n12.500;1,5\n8.000;2,5\n` -> 12.5 and 8.0. The file shows that its decimal mark is the comma, so 12500 and 8000 is the likely meaning.
The program refuses `1,234` as two-sided, but accepts the mirror case `1.234` in a decimal-comma file.

**F6. Tables without a header line, tabs or spaces between, decimal commas: the comma splits the number.** (a) old: same.
`1\t2,5\n3\t4,5\n`, no options -> x = 1, y = 2, target = 5. Right: 1 and 2.5. `1,5 2\n3,5 4\n` -> 1, 5, 2.
Excel's "Text (tab delimited)" in Germany or France writes this. It shows when the pieces add up to the expected count
(3 without `--vars`). Same root: `1 234,5,6`, no-break and thin spaces, with a `--vars` one longer than the real table.

**F7. Empty cells between tabs collapse in tables without a header line.** (a) old: same.
`1\t\t3\t4\n5\t6\t\t7\n` -> 1 3 4 and 5 6 7; the 3 stands in the second column. With `--drop-missing` the same, nothing counted. Right: refuse / drop 2.
(Arguable cousin: columns aligned with blanks, with one blank cell in each row.)

**F8. `--drop-missing` can throw the header line away as "a row with a missing value".** (b)
`,x,2020\n0,1.5,10\n1,2.5,20\n` -> the row-number column becomes x (0, 1), the true x becomes y. The note only says
"Left out 1 of 3 rows with a missing value; the first is line 1". Right: x = 1.5, 2.5, or refuse, as it does without the option.
A table from pandas with its index and one numeric name does this. The random part found it.

### Real, but rarer or arguable
**F9. A first row of `-nan -nan -nan` is taken for the header line.** (c) `-nan -nan -nan\n1 2 3\n4 5 6\n` -> two rows; with `--drop-missing` it is not
counted. The same with `nil`, `missing`, `<NA>`, `NaT`, `\N`, `(null)`, `void`. The note does show `nan = "-nan"`, so a reader who looks closely can see it.
C on Linux prints 0/0 as `-nan`.

**F10. Text after a closing quote is glued to the number.** (a) `"1" 5` -> 15, `"5"6` -> 56, `"-"5` -> -5, `"5"e3` -> 5000. Right: refuse. Broken files only.

**F11. `--5` is read as 5 and `+-5` as -5.** (a) `---5` is refused. Right: refuse. Typing errors only.

**F12. A quoted note over two lines can make a row that does not exist.** (c, d)
`a,b,y,note\n1,2,3,"x\n4,5,6,y"\n7,8,9,z\n` with `--vars a,b --target-column y` -> three rows; by the CSV rules there are two.
Contrived: normally a line break inside quotes is refused. Weakest of the list.

## Nuisances (not failures of the rule)
Common in practice:
* Decimal commas are refused everywhere but between bare semicolons: tab tables (`1,5\t2,5`) and quoted `"1,5"` in a comma table. "not a number: 1,5" does not hint at the comma.
* A units line under the names (`m,s,kg`): "not a number: m".
* R's `write.table` (one name fewer than cells): refused with a clear count, but it is R's default form.
* Excel's first line `sep=;` is taken for the header line; the message then speaks of 2 columns.
* `1.234,5` and `1,234.5` between semicolons are refused though they have one reading.
* A line break inside a quoted, unused note, and a name with a comma in a tab table (`a, m\tb, m`), are refused; the messages talk of column counts.
* Separators: `|` is unknown ("no column is left for an input"); names between spaces over values between commas or tabs are refused.
* `--drop-missing` does not know `-nan`, `1.#QNAN` or a `#N/A` in the middle (refused, for the last with a message about column counts).
* The message "expected 3 value(s), got 4" for a table without header does not say that `--vars` sets the count.

Less common:
* Exit status 0 without any row: an empty file, a file of blank lines, and `--drop-missing` when every row is left out (30 cases, one nuisance).
* CR-only line ends: refused, as "expected 3 value(s), got 9".
* Fortran `1.5D+02`, `" 5"` with a blank inside the quotes, a final Ctrl-Z, names such as `2020` or `1st` beside words: refused.
* Error messages go to the standard output, not to the error stream, so with `> file` they land in the file.
* `--vars p,q` on a header `M,V,E` takes the columns by place when none of the names is there. The notes say so (`p = "M"`), so this is
  no failure, but the documentation says that a name not in the header line is refused.

No crash and no endless run. UTF-16 is refused with a good message. One batch of commands, begun with a WSL call, ran past two minutes and then finished
by itself while one `new.exe` was seen running; the same file takes 0.15 s, 30 repeats took 4 s together, so I could not reproduce it and do not know its cause.

What held: 0 wrong digits in all numbers that were read as whole cells (long, tiny, exponents, 17 digits); `--vars` and `--target-column` never swapped a
column when a header line was recognised; byte order marks, CRLF, comments, trailing separators, capital letters, twin names;
on 134 headerless tables that both programs read, the output is the same.

## The gate
* `RULES.md` was written before the first run; `RULES.sha256` still matches. (Before writing it I had read only the two texts for users.)
* `selftest.py`: a small correct reader passes; seven planted mistakes are all caught (empty cells dropped, comma dropped,
  minus lost, single precision, columns in file order, rows dropped silently, last row lost). `old.exe` fails the gate.
* **Slips of my own, corrected after the first run**, all in the cases or the judge, not in `RULES.md`:
  1. about 20 truths were too strict (e.g. `1,234` beside `2,5` is settled; a note did tell the choice; a stray quote where the lines are plain);
     they stand at the end of `hand.py` under "corrections". They took failures away. 2. The judge ignored the permitted second readings when the truth was "refuse".
  3. Headerless tables need `--vars` unless they have three columns, so I added a sweep of widths; it added failures of kinds F5 to F7, but some of
     those use a `--vars` that does not fit the table, and I base no failure on them alone. 4. My generator wrote one name with bad quoting. 5. Cases were added after seeing the first results (F3, F5, F6, F8, F10).

## Limits
* The truth is my judgement of what a careful reader sees; F3, F4 (bare numbers), F9 and F12 can be argued. F1, F2, F5, F6, F7, F8 and quoted F4 stand on their own.
* Of the tools, only pandas and numpy wrote real files; Excel, R, MATLAB, Fortran and SQL forms were imitated by hand from knowledge.
* `--ode` was tried on four files only, `--pde` not at all; neither prints its table.
* No big files (speed, memory), and no other system locale than this Windows.
* The random part writes rather friendly files; its share of failures is no estimate for files in the world.

Files: `RULES.md`, `gate.py` (`gate.py new.exe hand`, `gate.py new.exe random 1500 -s 20261232`), `gatelib.py`, `hand.py`, `rnd.py`, `selftest.py`, `minimal.py`; results in
`new-hand.out`, `new-rnd1.out`, `new-rnd2.out`, `old-rnd.out`, `cmp.out`, `self.out`, `minimal.out`.
