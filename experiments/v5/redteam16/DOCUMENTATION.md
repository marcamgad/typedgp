### Prepare your data

One example per line, separated by commas or spaces, with the **target
last**:

```
# m v energy
4.7613, 5.2874, 66.92
1.2207, 3.4410, 7.21
```

**What is read by itself.** One small format, and nothing else:

- commas, semicolons or tabs between the values, or exactly one blank if there is no
  header line; the same sign everywhere, and the same number of cells on every line. A blank may follow the commas if it follows all;
- a header line, if there is one, holds words, all different; between blanks every name
  is in quotes;
- decimals have a point. Between semicolons a comma will do, and that is said;
- comments begin with a `#` and stand above the table;
- quotes stand around whole cells. UTF-8 and UTF-16 are both read.

With `m,v,energy` on top, `--vars m,v` takes the columns by name, in whatever order they
stand, and without `--vars` every column but the last is an input. `--target-column NAME`
names the target when it is not the last column. Without a header line the columns go by
their places. The program always says which column it took for what, and shows the first
and the last row with their names. Compare these with your file.

**Every other text table is read when you say what it is.** Nothing is guessed: such a
file is refused with a reason, and these options answer it:

| option | meaning |
|---|---|
| `--separator S` | `comma`, `semicolon`, `tab`, `blank`, one sign such as `\|`, or `blanks` for columns under each other (needs `--names`) |
| `--decimal S` | `point` or `comma` |
| `--skip N` | leave out the first N lines: titles, units, a header line |
| `--names a,b,c` | the names of all columns in the file; then every line is a row |

```bash
# columns under each other, below a line of names and a line of units
cabal run typedgp -- --data table.txt --separator blanks --skip 2 --names t,T,p --vars t,T --target-column p
# decimal commas between tabs
cabal run typedgp -- --data table.txt --separator tab --decimal comma
```

Spreadsheets (`.xlsx`), JSON, Parquet and other files that are no text tables are not
read. Save them as CSV first.

**A missing value** (an empty cell, `NA`, `NaN`, `#N/A`) is refused with its line, or left
out and counted with `--drop-missing`; only the columns in use count.

**Refused, because it can be read in two ways:**

- `1,234` or `12.500` where the sign may mark thousands or decimals, with all columns as
  evidence, and a table that has both decimal commas and decimal points;
- commas with a blank after some and not after others, or with a blank before them or at an
  end of the line and none after: `1,5, 2` may be three values, or two;
- `--decimal comma` where every comma would separate, and a stated separator that leaves
  tabs or semicolons over;
- more than one blank between two values, or one at an end of a line: a cell may be empty;
- a first row `0,1,2` or `1,2,3`, or codes like `00010`, where half or more of the numbers
  below have decimals, or all of one column: names, or a row?
- a table without a header line whose comment speaks of a name in use, unless one comment
  lists the names in the order of the columns, as `# m v energy` does;
- a line below the first one that begins with a `#`;
- `(5)`, which bookkeepers use for −5, `--5`, and text after a closing quote.

**What it cannot see.** Column numbers `1,2,3` above whole numbers are read as a row, and
so is any other line of numbers that was meant as names or units, such as `1,1,1`. A
comment with quite other names than yours is shown and not compared. A line of totals is
a row like the others; if it stands last, the words beside it are shown, and elsewhere
only the most common ones (`Total`, `Mean`). Numbers that stand for a gap, such as `-999`,
are numbers. What you say with the four options is taken as true.

