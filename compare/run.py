"""Run TypedGP, PySR and gplearn on the same tables with the same time budgets.

    python compare/run.py --tables DIR --out FILE --typedgp EXE --plan PLAN --workers 4

Each worker is one process that runs one table at a time on one core. The jobs of all
systems are shuffled together, so a slow spell of the machine hits every system alike.
Worker I appends its results to FILE.I as JSON lines; a job already there is not run again.
The protocol is docs/BENCHMARK_PROTOCOL.md. This file is not part of the Haskell package.
"""
import argparse, faulthandler, json, os, random, re, subprocess, sys, time, warnings

HARD = 1.5  # an answer later than this many budgets counts as a timeout


def read(path):
    with open(path) as f:
        names = f.readline().lstrip("#").split()[:-1]
        rows = [[float(x) for x in line.split()] for line in f if line.strip()]
    return names, [r[:-1] for r in rows], [r[-1] for r in rows]


# ---------------------------------------------------------------- TypedGP

def typedgp_call(exe, args, limit):
    """Its output, or None when it had to be stopped."""
    try:
        p = subprocess.run([exe, *args, "+RTS", "-N1"], capture_output=True, text=True,
                           encoding="utf-8", timeout=max(limit, 0.05))
        return p.stdout
    except subprocess.TimeoutExpired:
        return None


def typedgp(exe, path, names, budget, tuned):
    """One default search. With time left, a consensus of more searches; if that has to
    be stopped, the first answer stands."""
    start = time.time()
    base = ["--data", path, "--vars", ",".join(names)]
    if tuned:
        base += ["--weights", "zeta=0, gamma=0"]
    out = typedgp_call(exe, base, budget * HARD)
    if out is None:
        return None, "timeout"
    m = re.search(r"^Best formula : (.*)$", out, re.M)
    if not m:
        return None, "no answer: " + out[-200:]
    answer, note = m.group(1).strip(), "single"
    searches = {30: 5, 300: 60}.get(budget, 0)
    if searches:
        out = typedgp_call(exe, base + ["--consensus", str(searches)], budget - (time.time() - start))
        m = out and re.search(r"^\s*1\. (.*)$", out, re.M)
        if m:
            answer, note = m.group(1).strip(), "consensus"
        else:
            note = "consensus stopped, single kept"
    return answer, note


# ------------------------------------------------------------------- PySR

def pysr_model(budget, tuned, seed):
    from pysr import PySRRegressor
    settings = dict(
        binary_operators=["+", "-", "*", "/", "^"],
        unary_operators=["sin", "cos", "exp", "log", "sqrt", "tanh", "abs"],
        niterations=10 ** 7, timeout_in_seconds=budget, parallelism="serial",
        random_state=seed, progress=False, verbosity=0, temp_equation_file=True, delete_tempfiles=True,
        input_stream="devnull")  # otherwise it waits on the standard input of a background process
    if tuned:  # the author's tuning page, but not turbo: compiling it takes minutes here
        inner = {f: 0 for f in ["sin", "cos", "exp", "log", "tanh"]}
        settings.update(
            weight_optimize=0.001, adaptive_parsimony_scaling=1000.0,
            constraints={"^": (9, 1)}, nested_constraints={f: dict(inner) for f in inner})
    return PySRRegressor(**settings)


def pysr(names, X, y, budget, tuned, seed):
    import numpy as np
    model = pysr_model(budget, tuned, seed)
    columns = [f"x{i}" for i in range(len(names))]
    model.fit(np.array(X), np.array(y), variable_names=columns)
    return rename(str(model.get_best()["equation"]), names), "ok"


def rename(text, names):
    text = re.sub(r"\bx(\d+)\b", lambda m: names[int(m.group(1))], text)
    # "a * -2.0" becomes "a * (-2.0)".
    return re.sub(r"(?<=[*/^+\-] )-(\d[\d.]*(?:e-?\d+)?)", r"(-\1)", text)


# ---------------------------------------------------------------- gplearn

def protected_functions():
    import numpy as np
    from gplearn.functions import make_function

    def exp(a):
        with np.errstate(all="ignore"):
            return np.where(a < 50, np.exp(np.minimum(a, 50)), np.exp(50.0))

    def power(a, b):
        with np.errstate(all="ignore"):
            r = np.power(np.abs(a), b)
            return np.where(np.isfinite(r) & (np.abs(r) < 1e12), r, 1.0)

    return [make_function(function=exp, name="exp", arity=1),
            make_function(function=np.tanh, name="tanh", arity=1),
            make_function(function=power, name="pow", arity=2)]


def gplearn(names, X, y, budget, tuned, seed):
    import numpy as np
    from gplearn.genetic import SymbolicRegressor
    start = time.time()
    settings = dict(function_set=["add", "sub", "mul", "div", "sqrt", "log", "abs", "sin", "cos", *protected_functions()],
                    random_state=seed, n_jobs=1, warm_start=True)
    if tuned:  # the first example of its documentation
        settings.update(population_size=5000, stopping_criteria=0.01, p_crossover=0.7, p_subtree_mutation=0.1,
                        p_hoist_mutation=0.05, p_point_mutation=0.1, max_samples=0.9, parsimony_coefficient=0.01)
    model = SymbolicRegressor(generations=1, **settings)
    X, y, done, last = np.array(X), np.array(y), 0, 0.0
    # One generation at a time, as many as fit: the budget replaces its default of 20.
    while done == 0 or time.time() - start + last < budget:
        t = time.time()
        done += 1
        model.set_params(generations=done)
        model.fit(X, y)
        last = time.time() - t
        if done > 1 and model.run_details_["best_fitness"][-1] <= settings.get("stopping_criteria", 0.0):
            break
    return prefix(model._program, names), f"{done} generations"


def prefix(program, names):
    """gplearn's program, as it computes: log and sqrt take absolute values."""
    out, todo = [], []
    forms = {"add": "({} + {})", "sub": "({} - {})", "mul": "({} * {})", "div": "({} / {})", "pow": "(abs({}) ^ {})",
             "sqrt": "sqrt(abs({}))", "log": "log(abs({}))"}
    for node in reversed(program.program):
        if isinstance(node, (int,)) or hasattr(node, "__index__"):
            out.append(names[int(node)])
        elif isinstance(node, float) or not hasattr(node, "arity"):
            out.append(f"({float(node)!r})")
        else:
            args = [out.pop() for _ in range(node.arity)]
            out.append(forms.get(node.name, node.name + "({})").format(*args))
    return out[-1]


# ------------------------------------------------------------------ worker

def worker(jobs, out, exe, tables):
    warnings.filterwarnings("ignore")
    if any(j[1] == "pysr" for j in jobs):  # compile before the clock starts, on a problem that is not in the test
        X = [[1 + (i * 37 % 100) / 25, 1 + (i * 61 % 100) / 25] for i in range(100)]
        y = [a * b + a for a, b in X]
        for tuned in (False, True):
            pysr(["a", "b"], X, y, 5, tuned, 0)
    print("warm", flush=True)
    for table, system, setting, budget in jobs:
        path = os.path.join(tables, table)
        names, X, y = read(path)
        seed = int(table[:-4].rsplit(".", 1)[1])
        tuned, start = setting == "tuned", time.time()
        try:
            if system == "typedgp":
                formula, note = typedgp(exe, path, names, budget, tuned)
            else:
                formula, note = {"pysr": pysr, "gplearn": gplearn}[system](names, X, y, budget, tuned, seed)
        except Exception as e:
            formula, note = None, "error: " + repr(e)[:300]
        took = time.time() - start
        if formula and took > budget * HARD:
            note = "late: " + note
        with open(out, "a", encoding="utf-8") as f:
            f.write(json.dumps(dict(table=table, system=system, setting=setting, budget=budget,
                                    seconds=round(took, 2), note=note, formula=formula)) + "\n")


def main():
    a = argparse.ArgumentParser()
    for k in ["tables", "out", "typedgp", "plan"]:
        a.add_argument("--" + k, required=True)
    a.add_argument("--workers", type=int, default=4)
    a.add_argument("--worker", type=int, help="used by the program itself")
    a = a.parse_args()
    if a.worker is None:
        ps = [subprocess.Popen([sys.executable, *sys.argv, "--worker", str(i)], stdin=subprocess.DEVNULL,
                               stdout=open(f"{a.out}.{i}.log", "a"), stderr=subprocess.STDOUT) for i in range(a.workers)]
        print("exit codes", [p.wait() for p in ps], flush=True)
        return
    if os.environ.get("DUMP"):
        faulthandler.dump_traceback_later(int(os.environ["DUMP"]), exit=True)
    # A plan is "system:setting:budget:seeds" joined by commas, for example pysr:tuned:30:1-2.
    files, todo = sorted(f for f in os.listdir(a.tables) if f.endswith(".txt")), []
    for part in a.plan.split(","):
        system, setting, budget, seeds = part.split(":")
        lo, hi = (seeds.split("-") * 2)[:2]
        todo += [(f, system, setting, int(budget)) for f in files if int(lo) <= int(f[:-4].rsplit(".", 1)[1]) <= int(hi)]
    random.Random(8).shuffle(todo)
    mine, out = todo[a.worker::a.workers], f"{a.out}.{a.worker}"
    if os.path.exists(out):
        done = [json.loads(line) for line in open(out, encoding="utf-8")]
        done = {(r["table"], r["system"], r["setting"], r["budget"]) for r in done}
        mine = [j for j in mine if j not in done]
    print(len(mine), "jobs, about", round(sum(j[3] for j in mine) / 3600, 1), "hours", flush=True)
    worker(mine, out, a.typedgp, a.tables)


if __name__ == "__main__":
    main()
