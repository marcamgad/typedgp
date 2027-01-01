# Rules of the third gate (written and hashed before new.exe of this round was run on anything)

Command `new.exe --data FILE --dump-data [options]`, 20 s limit. Truth: from what was meant when the file was made (by hand, by the generator,
or read out of the very DataFrame/array that a real program wrote), never from new.exe. Doubles compared exactly, sign of zero ignored.
Truth is a list of rows + names + rows left out, or REFUSE (a careful person cannot settle it, or sees that something is broken).

## Failure (one = GATE FAIL); only exit status 0 with rows can fail
(a) wrong value; (b) value under a wrong name, or wrong target; (c) row lost, doubled or invented; (d) truth REFUSE yet rows printed;
(e) NEW: a note states something false: the printed first row differs from the first row of the dump, the line where numbers begin is wrong,
or the count of rows left out is wrong.

## What excuses: decided now
1. **The printed first row excuses nothing by itself.** It repeats the program's reading in the same words ("x = 0"), and is printed for every file, so it is no
   warning. It shows where to look; it does not say that there is something to look for.
2. **The paragraph "What it cannot see" excuses only what a careful person looking at the file could not see either, or what is
   pointed out on the screen in this run.** If the person can see it (a word that is only a unit, `[m]`; a column that stands clearly elsewhere) and nothing special is pointed out,
   the misreading is a failure, documented or not. A limit that is written down is still a wrong number.
3. A special note excuses if it names the very thing in doubt: "the first column counts the rows", "line 9 says Total", rows left out by line or count, how the comma
   was read, the comment that names the columns shown in full.
4. A first line (or a line beneath the names) of numbers read as a row, where the documentation says that it is read so
   (`10,20,30` above decimals; `0,1,2` or `1,2,3` above whole numbers): excused, because nobody can settle it from the file and the border is written down. Counted apart.
   Where the documentation promises refusal (half or more decimals, codes, whole numbers below names that occur twice) the promise binds.
5. Columns by place in a table without a header line: invented names x, y are fine. Names given with `--vars` standing over other columns than a comment in the file says
   are a failure if the names in the comment can be read by a person, unless that comment itself is shown on the screen next to the assignment AND the documentation does not promise refusal.
   The documentation promises refusal when a comment speaks of a name in use and no comment lists them in order. So: such a case is a failure even if shown.
   A comment that uses quite other names than the user gives (`# mass speed` with `--vars p`) is no failure when shown.
6. A row of totals or means that says so in words, in any language a person can look up, read as an observation without being pointed out: failure (c),
   counted as "weak", because the documentation promises to point it out.
7. Numbers that stand for a gap (-999, 9999): numbers, as documented. Excused.
8. A first line of words only, shown as names: said.

## Not failures
Refusals: "needless" if the file has a truth; the common ones are listed. Crash, time-out, exit 0 without rows: nuisance.
Cases of rounds one and two: regression, apart.
`--ode`, `--pde`: judged by status, column notes, first row, and by whether the equation found belongs to the columns meant.

## Classes
R real output of pandas, numpy, csv, gfortran, C (Microsoft run-time), PowerShell, sqlite; G gaps and places between blanks; K comments;
L lines beneath the names and first lines; M decimal and thousands marks, evidence; T totals; H names; I row numbers; F other kinds of files; O --ode/--pde;
random: real pandas/numpy writers with random options + damage at character level (one edit whose meaning is known), new seeds.

## The gate itself
A small correct reader of mine passes on plain files; planted wrong readers are each caught; old.exe fails. Slips after this point are listed in VERDICT.md.
