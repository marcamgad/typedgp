**A header line is read.** With `m,v,energy` on top, `--vars m,v` takes the columns
by name, in whatever order they stand, and without `--vars` every column but the
last is an input. `--target-column NAME` names the target when it is not the last
column, or when the table has more columns than you use. The program always says
which column it took for what. Without a header line the columns go by their places,
and that is said too. Every name given with `--vars` must stand in the header line.
The first row is printed with its names, so that you can compare it with your file.
A header line holds words: names that are numbers, like `2019`, need quotes,
and the numbers below must have none.

Commas, semicolons, tabs or spaces may stand between the values, and quotes around
them. What the first line uses holds for the whole file; only a table without a header
line may mix commas and spaces. Where semicolons or tabs stand between the values, or
spaces below a header line, `2,5` is read as 2.5, and that is said.

**A comment** begins with a `#` at the start of a line or after a blank, unless a
number follows it in the middle of a line. `#N/A` and the other error signs of Excel
are missing values and not comments. Comments below the first line are counted on
screen, and those above the numbers are shown. A comment never names the columns. But
where a table has no header line and a comment speaks of a name in use, one comment
must list the names in the order of the columns, as `# m v energy` does.

**Between blanks,** either the same gap stands between all values, or every column has
a place of its own that all its values cover. Everything else is refused, because an
empty cell cannot be seen there.

**Nothing is guessed.** A missing value (an empty cell, `NA`, `NaN`) is refused with
its line, or left out and counted with `--drop-missing`; only the columns in use
count. A table that can be read in two ways is refused as well, with the reason:

- a name that is not in the header line;
- `1,234` or `12.500` where the sign may mark thousands or decimals, with all columns as
  evidence, and a table that has both decimal commas and decimal points;
- `1 2,5` without a header line, which may be two numbers or three;
- a first line `0,1,2`, or codes like `00010`, above numbers of which half or more have decimals, which may be
  names or a row. Above whole numbers it is read as a row: look at the line on screen
  that says where the numbers begin;
- a line `1,2,3` or codes just below the names, above numbers of which half or more have decimals,
  and whole numbers below names that occur twice;
- a row that begins with `#1`, which may be struck out or a name;
- `(5)`, which bookkeepers use for −5, `--5`, and text after a closing quote.

**What it cannot see.** A line such as `10,20,30` above decimals is read as a row, even
if it was meant as names. In a table with one blank between the values, row numbers
without a name and a name with a blank in it can add up to a complete table; a first
column that counts the rows is therefore pointed out. A last line of totals is a row
like the others, and is pointed out if it says so. Numbers that stand for a gap, such
as `-999`, are numbers. So compare the printed first row with your file.

