"""How much does the comparison depend on the judge's strictness?

    python compare/sensitivity.py compare/results/answers.csv

Written AFTER the results were seen, so it is descriptive and replaces nothing in score.py.
frozen   the verdicts of the protocol
lenient  also accepts the law plus small extra terms (LENIENT, read by hand in both programs' misses)
strict   also rejects a constant added to a law that has none
"""
import csv, math, random, re, sys

LENIENT = {30: [("pysr", "II.15.4", "clean")],
           300: [("pysr", p, v) for p, v in [
               ("II.13.17", "clean"), ("III.7.38", "clean"), ("II.15.5", "noisy"), ("II.27.16", "noisy"),
               ("II.34.29b", "noisy"), ("II.37.1", "noisy"), ("III.12.43", "noisy"), ("III.13.18", "noisy"),
               ("III.7.38", "noisy")]]}
OWN_CONSTANT = {"II.11.28", "III.8.54"}  # these laws can be written with a constant of their own
OFFSET = re.compile(r" [+-] \(?-?[\d.]+(e-?\d+)?\)?$")

rows = [r for r in csv.DictReader(open(sys.argv[1], encoding="utf-8")) if r["setting"] == "tuned"]
for budget in (30, 300):
    for reading in ("frozen", "lenient", "strict"):
        good, runs = {}, {}
        for r in rows:
            if int(r["budget"]) != budget:
                continue
            p, s, v = r["problem"].removeprefix("feynman-"), r["system"], r["variant"]
            ok = r["level"] not in ("", "different")
            if reading == "lenient":
                ok = ok or (s, p, v) in LENIENT[budget]
            if reading == "strict" and p not in OWN_CONSTANT and OFFSET.search(r["formula"]):
                ok = False
            good[s, p] = good.get((s, p), 0) + ok / 2
            runs[s, v] = runs.get((s, v), 0) + 2 * ok
        ps = sorted({p for _, p in good})
        d = [good["typedgp", p] - good["pysr", p] for p in ps]
        up, down = sum(x > 0 for x in d), sum(x < 0 for x in d)
        n = up + down
        q = min(1, 2 * sum(math.comb(n, i) for i in range(min(up, down) + 1)) / 2 ** n)
        g = random.Random(1)
        boot = sorted(sum(g.choices(d, k=len(d))) / len(d) for _ in range(10000))
        print(budget, reading, " ".join(f"{s}/{v} {runs[s, v]}%" for s in ("typedgp", "pysr") for v in ("clean", "noisy")),
              f"difference {100 * sum(d) / len(d):+.0f} ({100 * boot[250]:+.0f} to {100 * boot[9750]:+.0f}) better {up} worse {down} p {q:.3f}")
