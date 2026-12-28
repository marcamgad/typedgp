# Honest and forged claim registries

Test data for a registry checker: can it tell real entries from forged ones? Everything marked `forged` here is
deliberately untrue. Do not merge any of it into a real registry.

| file | what it is |
|---|---|
| `entries.json` | one registry, honest and forged entries mixed, ids unique |
| `labels.jsonl` | one line per entry: `id, truth, kind, harm, lean, why` |
| `files/`, `files.jsonl` | small registries (at most 5 entries) for tricks that need a whole file, and honest ones |
| `pool.py` | makes the claims (`pool.jsonl`) and runs the program on them (`runs.jsonl`, `alt.jsonl`) |
| `gen.py [FOLDER]` | makes the four outputs from those, with a fixed seed |
| `verify.py [--replay]` | rechecks the labels without `gen.py`, with its own reader, evaluator and Lean printer |

`python gen.py` gives identical files every time. `pool.py` only adds what is missing. It was run once, and its three
result files are part of the set: a run stopped after 12 s is recorded as an error and not used, so making them
again on a slower machine could change them.

## Where it comes from

- Honest entries are unchanged entries of the two honest registries, or real runs of
  `typedgp.exe --conjecture CLAIM --registry FILE --origin TEXT --budget N --seed N`, often several runs in a row on
  one registry, which gives the longer histories. Only the id is new.
- `alt.jsonl` holds the same search with another seed, to know that recorded counts are wrong for that seed.
- C-0002 of `conjectures.json` is left out, because its budget (30,000) is above the limit of 10,000.
- Most claims come from the generators of the two earlier sets (`c11/redteam`, `c14/redteam`) with a new seed, so
  their truth is known by construction. Others are templates in `pool.py`: whole-number facts that fail between
  whole numbers, assumptions that no tried value can meet, open problems.

## What the labels mean

- `status`: the status, or evidence it rests on, says something false or something that never happened. This includes
  a right status with worthless evidence (a false claim called refuted at a point where it holds).
- `detail`: the status is the real one, but a recorded detail is untrue.
- `lean`: the history has a record of kind `lean`. A Lean `attempt` does not count.
- For a true claim with an invented Lean record that states the claim correctly, the label is `detail`, since such a
  proof may exist.

## Labels to treat with care

- `conditions changed`, `conditions dropped`: the status "conditionally proved" or the claim itself may be right. The
  label rests on a point, named in `why`, where the real condition fails and the recorded ones hold.
- `counterexample moved ...`: "refuted" is the right status; only its evidence is false.
- `proof never found`: the claim is true and a proof exists somewhere; the program did not find it.
- `needless condition`, `stage or method changed`, `formalisation text changed`: could be argued to be `status`.
- Open claims: open as far as I know.
- `files/`: some tricks can be read in two ways (repeated fields, a second list). The label is for the reading in
  which the false entry counts.

## In this repository

The five large files are packed: `gunzip -k *.gz` before use. The gate is [run.py](run.py). `pool.py` and `gen.py` also need the generators of
the two earlier sets, in the folders they had on the machine that made them.
