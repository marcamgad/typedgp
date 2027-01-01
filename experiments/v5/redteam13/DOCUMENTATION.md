**A header line is read.** With `m,v,energy` on top, `--vars m,v` takes the columns
by name, in whatever order they stand, and without `--vars` every column but the
last is an input. `--target-column NAME` names the target when it is not the last
column, or when the table has more columns than you use. The program always says
which column it took for what. Without a header line the columns go by their places,
and that is said too. A header line holds words: names that are numbers, like `2019`,
need quotes, and the numbers below must have none.

Commas, semicolons, tabs or spaces may stand between the values, and quotes around
them. What the first line uses holds for the whole file; only a table without a header
line may mix commas and spaces. Where semicolons or tabs stand between the values, or
spaces below a header line, `2,5` is read as 2.5, and that is said.

**A comment** begins with a `#` at the start of a line or after a blank, unless a
number follows it in the middle of a line. `#N/A` and the other error signs of Excel
are missing values and not comments. Comments below the first line are counted on
screen. A comment line above the numbers never names the columns.

**Nothing is guessed.** A missing value (an empty cell, `NA`, `NaN`) is refused with
its line, or left out and counted with `--drop-missing`; only the columns in use
count. A table that can be read in two ways is refused as well, with the reason:

- a name that is not in the header line, or a comment that calls the columns otherwise;
- `1,234` or `12.500` where the sign may mark thousands or decimals, and a table that
  has both decimal commas and decimal points;
- `1 2,5` without a header line, which may be two numbers or three;
- a first line `0,1,2` above numbers of which half or more have decimals, which may be
  names or a row. Above whole numbers it is read as a row: look at the line on screen
  that says where the numbers begin;
- a row that begins with `#1`, which may be struck out or a name;
- a wide gap in a line where other lines have a value;
- `(5)`, which bookkeepers use for −5, `--5`, and text after a closing quote.

