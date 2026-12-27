"""Judge the answers of run.py and compare the systems. See docs/BENCHMARK_PROTOCOL.md.

    python compare/score.py --results FILE --bench typedgp-bench.exe [--csv OUT]
"""
import argparse, collections, concurrent.futures, glob, json, math, random, subprocess, tempfile, os

HARD = 1.5
RIGHT = {"identical", "same canonical form", "equal as fractions", "equal by trigonometry", "equal values (numerical check)",
         "same structure, other constants"}


def judge(bench, lines):
    """What the judge says of each line, in order."""
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    try:
        try:
            p = subprocess.run([bench, "--judge", f.name], capture_output=True, text=True, encoding="utf-8", timeout=600)
            return [l.strip() for l in p.stdout.splitlines() if l.startswith("  ")]
        except subprocess.TimeoutExpired:
            return ["judge: timed out"] * len(lines)
    finally:
        os.unlink(f.name)


def holm(ps):
    order, out, worst = sorted(range(len(ps)), key=lambda i: ps[i]), [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        worst = max(worst, min(1.0, ps[i] * (len(ps) - rank)))
        out[i] = worst
    return out


def sign_test(d):
    up, down = sum(x > 0 for x in d), sum(x < 0 for x in d)
    n, k = up + down, min(up, down)
    return up, down, min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0


def interval(d):
    rng, n = random.Random(1), len(d)
    means = sorted(sum(rng.choices(d, k=n)) / n for _ in range(10000))
    return means[249], means[9749]


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--results", required=True)
    a.add_argument("--bench", required=True)
    a.add_argument("--csv")
    a = a.parse_args()
    rows = [json.loads(l) for f in sorted(glob.glob(a.results + ".[0-9]")) for l in open(f, encoding="utf-8")]
    for r in rows:
        r["problem"], r["variant"], r["seed"] = r["table"][:-4].rsplit(".", 2)
        r["answered"] = bool(r["formula"]) and not r["note"].startswith("late")
    asked = [r for r in rows if r["answered"]]
    line = lambda r: " ".join([r["problem"], r["variant"], r["seed"], r["formula"]])
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        verdicts = pool.map(lambda r: (judge(a.bench, [line(r)]) or ["judge: no verdict"])[0], asked)
        for r, v in zip(asked, verdicts):
            r["verdict"] = v
    for r in rows:
        v = r.get("verdict", "")
        level = v.rsplit(": ", 1)[-1].replace(", close fit", "")
        r["level"] = level
        r["close"] = v.endswith(", close fit")
        r["structure"] = level in RIGHT
        r["law"] = level in RIGHT - {"same structure, other constants"}
        r["unread"] = r["answered"] and level not in RIGHT and level != "different"
    groups = collections.defaultdict(list)
    for r in rows:
        groups[(r["budget"], r["setting"], r["system"])].append(r)

    print("| Seconds | Setting | System | Runs | Structure, clean | Structure, noisy | Law, clean | Close fit | No answer | Unreadable | Median s | Median size |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    pct = lambda xs: f"{100 * sum(xs) / len(xs):.1f}%" if xs else "-"
    med = lambda xs: sorted(xs)[len(xs) // 2] if xs else float("nan")
    for (b, s, name), g in sorted(groups.items()):
        clean, noisy = [r for r in g if r["variant"] == "clean"], [r for r in g if r["variant"] == "noisy"]
        size = [len(r["formula"]) for r in g if r["formula"]]
        print("|", " | ".join(str(x) for x in [b, s, name, len(g), pct([r["structure"] for r in clean]), pct([r["structure"] for r in noisy]),
              pct([r["law"] for r in clean]), pct([r["close"] for r in g]), sum(not r["answered"] for r in g),
              sum(r["unread"] for r in g), f"{med([r['seconds'] for r in g]):.1f}", f"{med(size)} chars"]), "|")

    def by_problem(g, key):
        d = collections.defaultdict(list)
        for r in g:
            d[r["problem"]].append(r[key])
        return {k: sum(v) / len(v) for k, v in d.items()}

    print("\nTypedGP minus the other, right structure, by problem\n")
    print("| Seconds | Setting | Other | Difference | 95% interval | Better on | Worse on | p | Holm |\n|---|---|---|---|---|---|---|---|---|")
    found = []
    for (b, s, name), g in sorted(groups.items()):
        if name != "typedgp":
            mine, other = by_problem(groups[(b, s, "typedgp")], "structure"), by_problem(g, "structure")
            d = [mine[k] - other[k] for k in sorted(other) if k in mine]
            if d:
                found.append((b, s, name, sum(d) / len(d), interval(d), sign_test(d)))
    primary = [i for i, f in enumerate(found) if f[1] == "tuned" and f[0] in (30, 300)]
    fixed = dict(zip(primary, holm([found[i][5][2] for i in primary])))
    for i, (b, s, name, m, (lo, hi), (up, down, p)) in enumerate(found):
        print(f"| {b} | {s} | {name} | {100 * m:+.1f} | {100 * lo:+.1f} to {100 * hi:+.1f} | {up} | {down} | {p:.4f} | {f'{fixed[i]:.4f}' if i in fixed else '-'} |")

    print("\nFound by problem (runs with the right structure, over all runs), tuned\n")
    keys = [k for k in sorted(groups) if k[1] == "tuned"]
    print("| Problem |", " | ".join(f"{n} {b}s" for b, _, n in keys), "|\n|---|" + "---|" * len(keys))
    for p in dict.fromkeys(r["problem"] for r in sorted(rows, key=lambda r: r["table"])):
        cells = [[r["structure"] for r in groups[k] if r["problem"] == p] for k in keys]
        print("|", p, "|", " | ".join(f"{sum(c)}/{len(c)}" for c in cells), "|")
    odd = [r for r in rows if r["unread"] or r["note"].startswith(("error", "no answer"))]
    print("\nNot read, or failed:", len(odd))
    for r in odd[:40]:
        print("  ", r["system"], r["budget"], r["table"], r["note"][:150], "|", r.get("verdict", "")[-150:])
    if a.csv:
        with open(a.csv, "w", encoding="utf-8", newline="\n") as f:
            f.write("budget,setting,system,problem,variant,seed,seconds,level,close,note,formula\n")
            for r in sorted(rows, key=lambda r: (r["budget"], r["setting"], r["system"], r["table"])):
                f.write(",".join([str(r["budget"]), r["setting"], r["system"], r["problem"], r["variant"], r["seed"], str(r["seconds"]),
                                  r["level"].replace(",", ";"), str(int(r["close"])), json.dumps(r["note"].replace('"', "'")), json.dumps(r["formula"] or "")]) + "\n")


if __name__ == "__main__":
    main()
