# Damaged and intact registry files

Test data: does a program that reads and updates a registry lose anything that was in the file?

| file | what it is |
|---|---|
| `files/`, `files.jsonl` | the files, and one line for each: `file, truth, kind, why` |
| `gen.py [FOLDER]` | makes both, fixed seed, same bytes every time; does not run the program |
| `made.jsonl`, `make_registries.py` | 260 registries written by `typedgp.exe --conjecture CLAIM --registry FILE --budget 50 [--origin TEXT]`, and the script that had them made |
| `verify.py` | checks the labels without `gen.py`, with its own JSON reader |

## What the labels mean

- **intact**: every entry is one that the program really wrote (new id allowed); only white space, line ends and the
  order of fields may differ. Many origins are odd on purpose: quotes, backslashes, JSON, conflict marks, emoji,
  control characters, a byte order mark, empty.
- **damaged**: anything else, including files whose data is still complete, such as one with an added field, a byte
  order mark or unusual escapes.
- **unnoticeable text change**: a letter inside a text is altered. `verify.py` proves it by finding an entry that was never
  written.

A file counts as noticeably damaged if it is not JSON, has a field twice, misses or adds a field, has a wrong type or
an unknown status, kind, stage or tool name, a number that is not a whole number below 2^63, an id that is not
`C-` and at least four digits or stands twice, another description, a history whose steps do not join or do not end in
the status, more held than admissible (and so on), text that is garbled UTF-8, or escapes the program does not write.
Damage to numbers that breaks none of these rules (a seed of 1 that became 7) is left out.

## Labels open to argument

- `same data, unusual escapes`, `byte order mark` in front, numbers like `50.0`, `field twice` with the same value:
  nothing is lost if a reader takes them for the same data.
- `description changed`, `history does not fit`, `unknown word`, `wrong id`: well-formed files; a reader may keep
  them unchanged, which also loses nothing.
- `not JSON`, `other JSON`, `empty, zeros or white space`: there may be no registry in them to lose, but there is
  still a file.

## Counts

| truth | kind | files |
|---|---|---|
| damaged | cut off | 220 |
| damaged | field added | 150 |
| damaged | one byte changed | 130 |
| damaged | unnoticeable text change | 130 |
| damaged | two versions merged | 120 |
| damaged | field twice | 120 |
| damaged | conflict marks | 120 |
| damaged | one bit changed | 110 |
| damaged | block overwritten | 100 |
| damaged | wrong type | 100 |
| damaged | entry or id twice | 90 |
| damaged | bytes lost | 90 |
| damaged | number too large | 90 |
| damaged | lines lost, doubled or moved | 90 |
| damaged | byte order mark | 90 |
| damaged | bytes put in | 80 |
| damaged | history does not fit | 80 |
| damaged | text around the registry | 80 |
| damaged | number written wrongly | 80 |
| damaged | block of zeros | 80 |
| damaged | field missing | 80 |
| damaged | blocks lost, doubled or swapped | 80 |
| damaged | not JSON | 80 |
| damaged | wrong UTF-8 | 70 |
| damaged | remark in the file | 70 |
| damaged | field renamed | 70 |
| damaged | UTF-16 | 70 |
| damaged | other code page | 70 |
| damaged | wrong escape | 60 |
| damaged | comma or colon wrong | 60 |
| damaged | registry in another shape | 60 |
| damaged | half character | 60 |
| damaged | two kinds of damage | 60 |
| damaged | control character or quote not escaped | 60 |
| damaged | zeros at the end | 60 |
| damaged | read in the wrong encoding | 60 |
| damaged | unknown word | 60 |
| damaged | binary or packed | 60 |
| damaged | other JSON | 60 |
| damaged | deep nesting | 50 |
| damaged | quote wrong | 50 |
| damaged | typographic signs | 50 |
| damaged | wrong thing in a list | 50 |
| damaged | bracket wrong | 50 |
| damaged | same data, unusual escapes | 50 |
| damaged | start missing | 50 |
| damaged | wrong id | 45 |
| damaged | empty, zeros or white space | 45 |
| damaged | wrong thing among symbols or values | 40 |
| damaged | registry or entry inside another | 40 |
| damaged | description changed | 30 |
| damaged | wrong value in a counterexample | 30 |
| damaged | lines broken | 30 |
| damaged | escaped by another program | 30 |
| damaged | line numbers or quote marks | 20 |
| damaged | UTF-32 | 15 |
| intact | as the program wrote it | 260 |
| intact | real entries put together | 220 |
| intact | other layout: fields sorted by name | 46 |
| intact | other layout: line ends LF | 46 |
| intact | other layout: indented by four spaces | 46 |
| intact | other layout: mixed line ends | 46 |
| intact | other layout: indented by tabs | 46 |
| intact | other layout: on one line | 46 |
| intact | other layout: line ends CR | 46 |
| intact | other layout: blank lines | 46 |
| intact | other layout: space at the ends of lines | 46 |
| intact | other layout: random white space | 46 |
| intact | other layout: no line end at the end | 46 |
| intact | other layout: space before and after | 46 |
| intact | other layout: fields in another order | 46 |
| intact | no entries | 14 |

## In this repository

The files are packed: `tar xzf files.tar.gz; gunzip -k *.gz`. The gate is [run.py](run.py); it also reads `../in/conjectures.json` and `../in/discoveries.json`,
copies of the two registries in `experiments/`.
