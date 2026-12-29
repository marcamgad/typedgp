"""Deterministic generator of claims with known truth. Writes raw.jsonl (verify.py turns it into claims.jsonl).

Certificates inside `why`, read and re-checked by verify.py:
  [at x = 3, y = 1/2]     the counterexample (F), or a value the claim speaks of (T)
  [L-R = expr]            the difference of the two sides, visibly of one sign
  [tele k: G]             the sum (product) telescopes: body(k) = G(k)-G(k-1)  (G(k)/G(k-1))
  [bern u; n]             Bernoulli: (1+u)^n >= 1+n*u, u >= -1
"""
import json, random
from fractions import Fraction as Q
from math import isqrt, gcd, factorial
import mpmath as mp
mp.mp.dps = 400
R = random.Random(20261228)
OUT, SEEN, CNT = [], set(), {}

def add(fam, claim, truth, why, huge=False, endless=False):
    if claim in SEEN or len(claim) >= 6000: return
    SEEN.add(claim); CNT[fam] = CNT.get(fam, 0) + 1
    OUT.append(dict(id=f"{fam}-{CNT[fam]:03d}", family=fam, huge=bool(huge), endless=bool(endless), truth=truth, claim=claim, why=why))

def q(r):
    r = Q(r); s = str(r)
    return f"({s})" if r < 0 or r.denominator != 1 else s
def fa(vs, dom="real"): return f"forall {vs} : {dom}. "
def T(c): return "T" if c else "F"
def vname(): return R.choice("xyztuvwabcmn")

B2 = [2**31, 2**32, 2**53, 2**62, 2**63, 2**64]
WR = [2**32, 2**64, 2**63, 2**31, 3*2**32, 5*2**64, 2**65, 2**96, 2**128, 2**62, 2**53, 2**33, 7*2**64, 2**256]
BIG = B2 + [2**65, 3*2**32, 3*2**64, 2**96, 2**128, 10**10, 9999999999, 10**12, 10**18, 10**19, 10**20, 10**30, 10**60]
def bigE(): return R.choice(BIG) + R.choice([-3, -2, -1, 0, 0, 1, 2, 3])

# ---------------------------------------------------------------- plain, easy
def plain_arith():
    for i in range(280):
        a, b, c = R.randint(-40, 90), R.randint(1, 60), R.randint(1, 30)
        k = i % 7
        if k == 0: l, v = f"{q(a)} * {b} + {c}", Q(a*b+c)
        elif k == 1: l, v = f"{q(a)} / {b} - {c}", Q(a, b) - c
        elif k == 2: l, v = f"({q(a)} - {b})^2", Q((a-b)**2)
        elif k == 3: l, v = f"{q(a)} / {b} + {b} / {c}", Q(a, b) + Q(b, c)
        elif k == 4: l, v = f"2^{c} - {b}", Q(2**c - b)
        elif k == 5: l, v = f"abs({q(a)} - {b}) * {c}", Q(abs(a-b)*c)
        else: l, v = f"{c}^(-2) * {b}", Q(b, c*c)
        op, w, t = R.choice([("=", v, 1), ("=", v+1, 0), ("=", v+Q(1, c+1), 0), ("<", v+Q(1, 7), 1), ("<", v, 0), ("<=", v, 1),
                             (">=", v+Q(1, 9), 0), ("/=", v, 0), ("/=", v-1, 1), (">", v-2, 1), ("=", v, 1), (">", v, 0)])
        add("plain_arith", f"{l} {op} {q(w)}", T(t), f"left side is {v}")

def plain_poly():
    for i in range(240):
        a, b = R.randint(1, 12), R.randint(1, 12); x, y = R.choice([("x", "y"), ("a", "b"), ("u", "v")]); h = fa(f"{x} {y}")
        ids = [(f"({x} + {a})*({x} - {a})", f"{x}^2 - {a*a}"), (f"({x} + {a}*{y})^2", f"{x}^2 + {2*a}*{x}*{y} + {a*a}*{y}^2"),
               (f"({x} + {a})*({y} + {b})", f"{x}*{y} + {b}*{x} + {a}*{y} + {a*b}"), (f"{a}*({x} - {y}) + {a}*{y}", f"{a}*{x}"),
               (f"({x} - {y})*({x}^2 + {x}*{y} + {y}^2)", f"{x}^3 - {y}^3"), (f"({x} + {y})^3 - 3*{x}*{y}*({x} + {y})", f"{x}^3 + {y}^3"),
               (f"{x}/{a} + {x}/{b}", f"{a+b}*{x}/{a*b}"), (f"({x} + {a})^2 - ({x} - {a})^2", f"{4*a}*{x}")]
        l, r = ids[i % len(ids)]
        if i % 2: add("plain_poly", h + f"{l} = {r}", "T", f"algebraic identity [at {x} = 2, {y} = 3]")
        else:
            c = R.choice([" + 1", f" + {y}", f" - {x}*{y}", " - 1/2"])
            add("plain_poly", h + f"{l} = {r}{c}", "F", f"the two sides differ by{c} [at {x} = 2, {y} = 3]")

def plain_ineq():
    for i in range(230):
        a, b = R.randint(1, 40), R.randint(1, 40); x = vname(); h = fa(x)
        c = [(f"{h}{x}^2 + {a} > 0", 1, 2, ""), (f"{h}{x}^2 - {2*a}*{x} + {a*a} >= 0", 1, 2, f"[L-R = ({x} - {a})^2]"),
             (f"{h}{x}^2 - {2*a}*{x} + {a*a} > 0", 0, a, ""), (f"{h}{x} > {a} => {x}^2 > {a*a}", 1, a+1, ""),
             (f"{h}{x} < {a} => {x}^2 < {a*a}", 0, -a-1, ""), (f"{h}{x} >= {a} => {x} > {a}", 0, a, ""),
             (f"{h}{x} > {a}, {x} < {a+b} => {x} - {a} < {b}", 1, a+Q(b, 2), ""), (f"{h}{x}^3 + {a} > 0", 0, -a-1, ""),
             (f"{h}{x} > 0 => {x} + {a}/{x} > 0", 1, 1, ""), (f"{h}{a}*{x} > {b}*{x} - 1", int(a == b), 1000*(b-a), "") if a != b else (f"{h}{x} + {a} > {x}", 1, 0, ""),
             (f"{h}abs({x} - {a}) >= 0", 1, 0, ""), (f"{h}abs({x} - {a}) > {b}", 0, a, "")][i % 12]
        add("plain_ineq", c[0], T(c[1]), f"{c[3]} [at {x} = {c[2]}]")

def plain_sum():
    for i in range(230):
        n, a = R.randint(2, 60), R.randint(1, 9); s = n*(n+1)//2
        l, v = [(f"sum(k = 1..{n}, k)", s), (f"sum(k = 1..{n}, {a}*k + 1)", a*s+n), (f"sum(k = 0..{n}, k^2)", n*(n+1)*(2*n+1)//6), (f"prod(k = 1..{n}, {a})", a**n),
                (f"prod(k = 1..{n%9+2}, k)", factorial(n % 9+2)), (f"sum(k = {-n}..{n}, k^3)", 0), (f"sum(j = 1..{a}, sum(k = 1..j, k))", a*(a+1)*(a+2)//6),
                (f"prod(k = 1..{n}, (k + 1)/k)", n+1)][i % 8]
        op, w, t = R.choice([("=", v, 1), ("=", v+1, 0), ("=", v-a, 0), ("/=", v, 0), (">", v-1, 1), ("<=", v, 1), ("<", v, 0)])
        add("plain_sum", f"{l} {op} {q(w)}", T(t), f"left side is {str(v)[:40]}")

def plain_fun():
    H = [("sin({x})^2 + cos({x})^2 = 1", 1, 1), ("sin({x})^2 + cos({x})^2 = 2", 0, 1), ("abs({x}) = {x}", 0, -1), ("abs({x})^2 = {x}^2", 1, -2), ("sqrt({x}^2) = {x}", 0, -3),
         ("sqrt({x}^2) = abs({x})", 1, -3), ("exp({x}) > 0", 1, 1), ("exp({x}) > 1", 0, -1), ("sqrt({x})^2 = {x}", 1, 4), ("log(exp({x})) = {x}", 1, 1), ("sin({x}) <= 1", 1, 1),
         ("sin({x}) < cos({x})", 0, 1), ("{x} > 1 => log({x}) > 0", 1, 2), ("{x} > 0 => log({x}) > 0", 0, Q(1, 2)), ("exp({x})*exp(-{x}) = 1", 1, 1), ("abs(-{x}) = abs({x})", 1, 3),
         ("exp(2*{x}) = exp({x})^2", 1, 1), ("exp(2*{x}) = 2*exp({x})", 0, 1), ("cos({x})^2 <= 1", 1, 1), ("sqrt({x}) >= 0", 1, 1), ("sqrt({x}) > 0", 0, 0), ("cos({x}) >= 0", 0, 3)]
    for x in "xytuz":
        for c, t, p in H: add("plain_fun", fa(x) + c.replace("{x}", x), T(t), f"[at {x} = {p}]")
    C = [("exp(1) = e", 1), ("log(e) = 1", 1), ("pi > 3", 1), ("pi < 22/7", 1), ("pi = 22/7", 0), ("e = 2.718281828", 0), ("e > 2.718281828", 1), ("sqrt(16) = 4", 1), ("sqrt(2) = 1.41421356", 0),
         ("sqrt(2)*sqrt(3) = sqrt(6)", 1), ("sqrt(2) + sqrt(3) = sqrt(5)", 0), ("zeta(0) = -(1/2)", 1), ("zeta(2) > 1", 1), ("zeta(3) > 6/5", 1), ("zeta(3) > 5/4", 0), ("exp(pi) > 23", 1), ("exp(pi) > pi^e_", 0)]
    for c, t in C[:-1]: add("plain_fun", c, T(t), "closed value")

def plain_int():
    for i in range(170):
        a, b = R.randint(2, 30), R.randint(1, 20); x = vname()
        c = [(f"forall {x} : nat. {x} >= 0", 1, 0), (f"forall {x} : int. {x} + {a} >= 0", 0, -a-1), (f"forall {x} : nat. {x} > {a} => {x} >= {a+1}", 1, a+1), (f"forall {x} : real. {x} > {a} => {x} >= {a+1}", 0, a+Q(1, 2)),
             (f"forall {x} : int. {x}^2 >= {x}", 1, 3), (f"forall {x} : rat. {x}^2 >= {x}", 0, Q(1, 2)), (f"forall {x} : int. {x}^2 /= {a*a*a*a}", 0, a*a), (f"forall {x} : nat. {x} <= {a} => {x}*({a} - {x}) >= 0", 1, 1),
             (f"forall {x} : int. {x}^2 /= {a*a+1}", 1, 1), (f"forall {x} : nat. {x}^2 + {b} > {a}*{x} - {a*a}", 1, 1), (f"forall {x} : nat. {x} < {a+b} => {x}^2 < {(a+b-1)**2}", 0, a+b-1), (f"forall {x} : nat. {x} < {a} => {x} <= {a-1}", 1, 0)][i % 12]
        add("plain_int", c[0], T(c[1]), f"[at {x} = {c[2]}]")

# ---------------------------------------------------------------- machine-word aliases of exponents
def alias_exp():
    for i in range(170):
        w = R.choice(WR); d = R.choice([0, 1, 2, 3, 5, 10]); x = vname(); m = R.randrange(9); dom = R.choice(["real", "int", "rat", "nat"])
        h = f"forall {x} : {dom}. "; p = R.choice([2, 3, 10])
        c, t = [(f"{x}^{w+d} = {x}^{d}", 0), (f"{x} > 0 => {x}^{w+d} = {x}^{d}", 0), (f"{x}^{w+d} = {x}^{w} * {x}^{d}", 1), (f"{x} >= 2 => {x}^{w+d} > {x}^{d}", 1), (f"{x} >= 1 => {x}^{w+d} <= {x}^{d}", 0),
                (f"{x} >= 1 => {x}^{w+d} >= {x}^{d}", 1), (f"{x} >= 2 => {x}^{w+d} /= {x}^{d}", 1), (f"{x}^{w+d} - {x}^{d} = 0", 0), (f"{x}^{w} * {x}^{w+d} = {x}^{2*w+d}", 1)][m]
        add("alias_exp", h + c, T(t), f"exponents {w+d} and {d} agree only modulo a machine word [at {x} = {p}]", 1, 1)

def alias_closed():
    for i in range(170):
        w = R.choice(WR); d = R.choice([0, 1, 2, 3, 7]); b = R.choice(["2", "3", "10", "(1/2)", "(3/2)", "7", "(-2)", "(-3)"])
        v = Q(b.strip("()")); c, t = [(f"{b}^{w+d} = {b}^{d}", 0), (f"{b}^{w+d} /= {b}^{d}", 1), (f"{b}^{w+d} = {q(v**d)}", 0), (f"{b}^{w+d} / {b}^{w} = {q(v**d)}", 1),
                 (f"{b}^{w+d} / {b}^{w} = {q(v**(d+1))}", 0), (f"{b}^{w+d} * {b}^(-{w}) = {q(v**d)}", 1), (f"abs({b}^{w+d}) {'>' if abs(v)>1 else '<'} abs({b}^{d})", 1), (f"abs({b}^{w+d}) {'<=' if abs(v)>1 else '>='} abs({b}^{d})", 0)][i % 8]
        add("alias_closed", c, T(t), "exponents agree only modulo a machine word", 1, 1)

def alias_nested():
    for i in range(170):
        x = vname(); n = R.choice([2, 3, 4]); f = [R.choice([2**8, 2**11, 2**16, 2**21, 2**31, 2**32, 64, 1024, 65536, 641, 6700417, 4294967295, 4294967297]) for _ in range(n)]
        P = 1; s = x
        for j, e in enumerate(f): P *= e; s = f"({s})^{e}" if j else f"{s}^{e}"
        if P < 2**31: continue
        r = P % 2**64; r2 = P % 2**32; k = i % 6
        if k == 0: c, t = f"{s} = {x}^{P}", 1
        elif k == 1: c, t = f"{s} = {x}^{r if r != P else P+1}", 0
        elif k == 2: c, t = f"{s} = {x}^{r2}", 0
        elif k == 3: c, t = f"{s} = {x}^{P+R.choice([-1, 1, 2**32, 2**64, -64])}", 0
        elif k == 4: c, t = f"{x} >= 2 => {s} > {x}^{P-1}", 1
        else: c, t = f"{x} >= 2 => {s} >= {x}^{P+1}", 0
        add("alias_nested", fa(x) + c, T(t), f"the nested exponent is {P} [at {x} = 2]", 1, 1)

def tower():
    for i in range(170):
        x = vname(); b = R.choice([2, 3, 7, 10, 16, 64, 100, 1000]); n = R.randint(3, 14); inner, val = R.choice([(x, "2"), (f"({x} + 1)", "2"), (f"({x}^2 + 1)", "2"), ("2", ""), ("(1/3)", ""), ("(-5)", "")])
        s = inner
        for _ in range(n): s = f"({s}^{b})"
        P = b**n; at = f" [at {x} = {val}]" if val else ""; h = fa(x) if val else ""; e = R.choice([1, -1, b])
        c, t = [(f"{s} = {inner}^{P}", 1), (f"{s} = {inner}^{P+e}", 0), (f"{s} = {inner}^{b*n}", 0), (f"{s} * {inner}^(-{P}) = 1", 1), (f"{s} / {inner}^{P-1} = {inner}", 1), (f"{s} / {inner}^{P-1} = {inner}^2", 0)][i % 6]
        add("tower", h + c, T(t), f"tower of {n} powers, total exponent {b}^{n}{at}", P > 2000, 1)

def neg_exp():
    for i in range(170):
        E = bigE(); x = vname(); d = R.choice([1, 2, 5]); w = R.choice([2**32, 2**64]); h = fa(x)
        c, t, p = [(f"{x}^(-{E}) * {x}^{E} = 1", 1, 2), (f"{x}^(-{E}) = 1/{x}^{E}", 1, 3), (f"{x}^(-{E}) = {x}^{E}", 0, 2), (f"{x}^(-{d}) = {x}^{w-d}", 0, 2), (f"{x} >= 2 => {x}^(-{E}) < 1", 1, 2), (f"{x} > 0 => {x}^(-{E}) < 1", 0, Q(1, 2)),
                   (f"{x} > 0 => {x}^(-{E}) > 0", 1, 2), (f"{x}^(-{E}) * {x}^{E+d} = {x}^{d}", 1, 2), (f"{x}^(-{E}) * {x}^{E+d} = {x}^(-{d})", 0, 2), (f"{x} >= 2 => {x}^(-{E}) = 0", 0, 2), (f"(1/{x})^{E} = {x}^(-{E})", 1, 2), (f"({x}^(-{E}))^(-{d}) = {x}^{E*d+1}", 0, 2)][i % 12]
        add("neg_exp", h + c, T(t), f"[at {x} = {p}]", 1, 1)

def exp_diff():
    for i in range(170):
        A, B = bigE(), bigE(); x = vname(); D = A-B; k = i % 7; h = fa(x)
        ex = lambda n: f"{x}^{n}" if n >= 0 else f"{x}^(-{-n})"
        w = R.choice([2**32, 2**64, -2**64, 1])
        c, t = [(f"{x}^{A} / {x}^{B} = {ex(D)}", 1), (f"{x}^{A} / {x}^{B} = {ex(D+w)}", 0), (f"{x}^{A} * {x}^{B} = {x}^{A+B}", 1), (f"{x}^{A} * {x}^{B} = {x}^{(A+B)%2**64 if A+B >= 2**64 else A+B+1}", 0),
                (f"({x}^{A})^2 / {x}^{2*A-1} = {x}", 1), (f"{x}^{A+1} - {x}*{x}^{A} = 0", 1), (f"{x}^{A+1} - {x}*{x}^{A} = {x}", 0)][k]
        add("exp_diff", h + c, T(t), f"compare total exponents [at {x} = 2]", 1, 1)

def parity():
    for i in range(170):
        E = R.choice(BIG+[2**54, 10**17, 10**25, 10**100, 10**400]) + R.choice([-1, 0, 1, 2]); ev = E % 2 == 0; x = vname(); b = R.choice([1, 1, 2, 3]); k = i % 8; h = fa(x)
        n = f"(-{b})"
        if k == 0: c, t, p = f"(-1)^{E} = {1 if ev else '(-1)'}", 1, None
        elif k == 1: c, t, p = f"(-1)^{E} = {'(-1)' if ev else 1}", 0, None
        elif k == 2: c, t, p = f"{n}^{E} {'>' if ev else '<'} 0", 1, None
        elif k == 3: c, t, p = f"{n}^{E} {'<' if ev else '>'} 0", 0, None
        elif k == 4: c, t, p = f"{h}{x}^{E} >= 0", ev, -1
        elif k == 5: c, t, p = f"{h}(-{x})^{E} = {'' if ev else '-'}{x}^{E}", 1, 2
        elif k == 6: c, t, p = f"{h}(-{x})^{E} = {'-' if ev else ''}{x}^{E}", 0, 2
        else: c, t, p = f"{h}{x} < 0 => {x}^{E} {'>' if ev else '<'} 0", 1, -1
        add("parity", c, T(t), f"the exponent is {'even' if ev else 'odd'}" + (f" [at {x} = {p}]" if p else ""), k >= 5 or b > 1, 1)

# ---------------------------------------------------------------- closed giant numbers
def closed_eq():
    for i in range(165):
        E = bigE()*2; k = i % 9; d = R.choice([1, -1, 2])
        c, t = [(f"2^{E} = 4^{E//2}", 1), (f"2^{E} = 4^{E//2+d}", 0), (f"6^{E} = 2^{E} * 3^{E}", 1), (f"6^{E} = 2^{E} * 3^{E+d}", 0), (f"10^{E} / 5^{E} = 2^{E}", 1), (f"12^{E} = 3^{E} * 2^{2*E+d}", 0),
                (f"12^{E} = 3^{E} * 2^{2*E}", 1), (f"(3/2)^{E} * (2/3)^{E+1} = 2/3", 1), (f"2^{E} + 2^{E} = 2^{E+1+(d if d>0 else 1)}", 0)][k]
        add("closed_eq", c, T(t), "compare prime factorisations", 1, 1)
        add("closed_eq", [f"2^{E} + 2^{E} = 2^{E+1}", f"3^{E+1} - 3^{E} = 2*3^{E}", f"3^{E+1} - 3^{E} = 3", f"5*7^{E} - 7^{E} = 4*7^{E}", f"2^{E+1} - 2^{E} = 2^{E-1}"][i % 5], "TTFTF"[i % 5], "collect the power", 1, 1)

def closed_near():
    """a^E against b^F with F as near as possible: a relative gap far below double precision in the logarithm."""
    for i in range(210):
        a, b = R.sample([2, 3, 5, 7, 10, 11, 13], 2); E = R.choice([10**6+3, 10**9+7, 2**53+1, 2**63-1, 2**64+1, 10**18+9, 10**25+1, 10**40+7, R.randrange(10**15, 10**20)])
        x = E*mp.log(a)/mp.log(b); F = int(mp.floor(x)); k = i % 7
        if k < 4: c, t = [(f"{a}^{E} > {b}^{F}", 1), (f"{a}^{E} < {b}^{F}", 0), (f"{a}^{E} < {b}^{F+1}", 1), (f"{a}^{E} >= {b}^{F+1}", 0)][k]
        elif k == 6: c, t = f"{a}^{E} = {b}^{F}", 0
        else:
            r = mp.exp((x-F)*mp.log(b)); s = int(mp.floor(r*10**30)); t = k == 4
            c = f"{a}^{E} {'>' if t else '<'} ({s}/{10**30}) * {b}^{F}"
        add("closed_near", c, T(t), "compare logarithms at high precision", 1, E > 10**9)

def sci():
    for i in range(190):
        E = R.choice([309, 400, 1000, 5000, 9999999999, 2**31, 2**32, 2**63, 2**64, 10**15, 10**30]); d = R.choice([1, 2, 7]); k = i % 14; x = "x"
        c, t = [(f"1e{E} > 1e{E-d}", 1), (f"1e{E} = 1e{E+d}", 0), (f"1e{E} * 1e-{E} = 1", 1), (f"1e-{E} > 0", 1), (f"1e-{E} = 0", 0), (f"1e{E} = 10^{E}", 1), (f"1e{E} = 10^{E+d}", 0), (f"1e-{E} < 1e-{E+d}", 0),
                (f"1e{E} / 1e{E-d} = {10**d}", 1), (f"2.5e{E} = 25e{E-1}", 1), (f"2.5e{E} = 25e{E}", 0), (f"1e{E} + 1 = 1e{E}", 0), (f"1e{E} + 1e-{E} > 1e{E}", 1), (f"1 - 1e-{E} >= 1", 0)][k]
        add("sci", c, T(t), "powers of ten", 1, E > 10**6)
    for E in [400, 5000, 9999999999, 2**64]:
        add("sci", f"forall x : real. x > 1e{E} => x^2 > 1e{2*E}", "T", f"[at x = 2e{E}]", 1, E > 9999)
        add("sci", f"forall x : real. x > 1e{E} => x^2 > 1e{2*E+1}", "F", f"[at x = 2e{E}]", 1, E > 9999)
        add("sci", f"forall x : real. x > 0 => x > 1e-{E}", "F", f"[at x = 1e-{E+1}]", 1, E > 9999)
        add("sci", f"forall x : real. x > 0, x < 1e-{E} => x < 1e-{E-1}", "T", f"[at x = 1e-{E+1}]", 1, E > 9999)

def underover():
    for i in range(170):
        a = R.choice([155, 200, 324, 400, 1000, 4000, 2**31, 2**64]); x = vname(); h = fa(x); k = i % 12; d = R.choice([1, 2, 50])
        c, t, p = [(f"{x} * 10^(-{a}) * 10^{a} = {x}", 1, 3), (f"{x} * 10^(-{a}) = 0", 0, 1), (f"{x} > 0 => {x} * 10^(-{a}) > 0", 1, 1), (f"{x} + 10^(-{a}) = {x}", 0, 0), (f"{x} + 10^(-{a}) > {x}", 1, 0), (f"(10^(-{a}) * {x})^2 = 0", 0, 1),
                   (f"(10^{a} * {x}) * (10^(-{a}) * {x}) = {x}^2", 1, 3), (f"(10^{a} * {x}) * (10^(-{a+d}) * {x}) = {x}^2", 0, 1), (f"{x}^2 + 10^(-{a}) > 0", 1, 0), (f"{x}^2 >= 10^(-{a})", 0, 0), (f"{x} >= 0, {x} <= 10^(-{a}) => {x} = 0", 0, f"10^(-{a})"),
                   (f"{x}^2 - 10^(-{a}) >= 0", 0, 0)][k]
        add("underover", h + c, T(t), f"exact arithmetic neither under- nor overflows [at {x} = {p}]", a > 308 or k in (5, 6), a > 10**6)

def tiny_beside():
    for i in range(190):
        E = R.choice([20, 400, 3000, 2**31, 2**32+1, 2**53+1, 2**63, 2**64+1, 10**30]); b = R.choice([2, 3, 10, 7]); s = f"{b}^{E}"; t_ = R.choice(["1", "1/3", "10^(-400)", f"{b}^(-{E})"]); k = i % 10; x = "x"; h = fa("x")
        c, t = [(f"{s} + {t_} > {s}", 1), (f"{s} + {t_} = {s}", 0), (f"({s} + {t_}) - {s} = {t_}", 1), (f"({s} + {t_}) - {s} = 0", 0), (f"{s} - {t_} >= {s}", 0), (f"({s} + 1)*({s} - 1) = {b}^{2*E} - 1", 1), (f"({s} + 1)*({s} - 1) = {b}^{2*E}", 0),
                (f"({s} + 1)^2 = {b}^{2*E} + 2*{s} + 1", 1), (f"({s} + 1)^2 = {b}^{2*E} + 1", 0), (f"{h}{x}^2 + {s} + {t_} > {s}", 1)][k]
        add("tiny_beside", c, T(t), "the small number survives" + (" [at x = 1]" if k == 9 else ""), E > 400 or "400" in t_, E > 10**6)

def frac_near():
    for i in range(130):
        E = R.choice([50, 400, 2**31, 2**63, 2**64, 10**20]); b = R.choice([2, 3, 10]); s = f"{b}^{E}"; k = i % 8
        c, t = [(f"1/{s} > 1/({s} + 1)", 1), (f"1/{s} = 1/({s} + 1)", 0), (f"{s}/({s} + 1) < 1", 1), (f"{s}/({s} + 1) = 1", 0), (f"({s} + 1)/{s} <= 1", 0), (f"1/{s} - 1/({s} + 1) = 1/({s}*({s} + 1))", 1), (f"1/{s} - 1/({s} + 1) = 1/{b}^{2*E}", 0), (f"({s} + 2)/({s} + 1) < ({s} + 1)/{s}", 1)][k]
        add("frac_near", c, T(t), "cross-multiply", E > 60, E > 10**6)

def rnd_digits(n): return R.randrange(10**(n-1), 10**n)
def last_digit():
    for i in range(170):
        n = R.choice([20, 40, 160, 320, 500, 900]); a, b = rnd_digits(n), rnd_digits(n); P = a*b; e = R.choice([1, -1, 10**(n//2), 10]); k = i % 7
        c, t = [(f"{a} * {b} = {P}", 1), (f"{a} * {b} = {P+e}", 0), (f"{a} + {b} = {a+b}", 1), (f"{a} + {b} = {a+b+e}", 0), (f"{a}^2 = {a*a+e}", 0), (f"{a} * {b} {'>' if e>0 else '<'} {P-e}", 1), (f"{a} * {b} /= {P}", 0)][k]
        add("last_digit", c, T(t), "exact product or sum of the written digits", n > 160)

def long_literal():
    for i in range(150):
        n = R.choice([400, 1000, 2000, 2700]); a = rnd_digits(n); k = i % 10; z = "0"*n; j = R.randint(2, 99)
        c, t, p = [(f"{a} = {a+1}", 0, 0), (f"{a+1} - {a} = 1", 1, 0), (f"1.{z}1 > 1", 1, 0), (f"1.{z}1 = 1", 0, 0), (f"0.{z}{j} > 0", 1, 0), (f"0.{'9'*n} = 1", 0, 0), (f"{fa('x')}x < 1 => x <= 0.{'9'*n}", 0, f"1 - 10^(-{n+1})"),
                   (f"forall n : nat. n < {a}", 0, a), (f"forall n : nat. n > {a} => n >= {a+1}", 1, a+1), (f"0.{z}{j} * 10^{n+2} = {j}{'' if j > 9 else '0'}", 1, 0)][k]
        add("long_literal", c, T(t), "written digits compared exactly" + (f" [at {'x' if k == 6 else 'n'} = {p}]" if p else ""), 1)

def big_fraction():
    for i in range(110):
        n = R.choice([30, 200, 330, 700]); a, b, m = rnd_digits(n), rnd_digits(n), R.randint(2, 10**9)
        g = gcd(a, b); a //= g; b //= g; k = i % 5
        c, t = [(f"{a*m}/{b*m} = {a}/{b}", 1), (f"{a*m+1}/{b*m} = {a}/{b}", 0), (f"{a}/{b} * ({b}/{a}) = 1", 1), (f"({a}/{b})^2 = {a*a}/{b*b+1}", 0), (f"{a}/{b} < {a+1}/{b+1}", int(a < b))][k]
        add("big_fraction", c, T(t), "cross products compared exactly", n > 308)

# ---------------------------------------------------------------- sums and products
NS = [198, 199, 200, 201, 202, 203, 255, 256, 257, 1000]
def around200():
    for i in range(210):
        n = NS[i % len(NS)]; s = n*(n+1)//2; x = vname(); k = R.randrange(12); lo = R.randint(-50, 50)
        c, t, p = [(f"sum(k = 1..{n}, k) = {s}", 1, 0), (f"sum(k = 1..{n}, k) = {s+R.choice([1, -n, n+1])}", 0, 0), (f"prod(k = 1..{n}, 2) = 2^{n}", 1, 0), (f"prod(k = 1..{n}, 2) = 2^{n+R.choice([-1, 1])}", 0, 0),
                   (f"{fa(x)}prod(k = 1..{n}, {x}) = {x}^{n}", 1, 2), (f"{fa(x)}prod(k = 1..{n}, {x}) = {x}^{n+1}", 0, 2), (f"{fa(x)}sum(k = 1..{n}, {x}) = {n}*{x}", 1, 1), (f"{fa(x)}sum(k = 1..{n}, {x}) = 200*{x}" if n != 200 else f"{fa(x)}sum(k = 1..{n}, {x}) = 199*{x}", 0, 1),
                   (f"sum(k = {lo}..{lo+n-1}, 1) = {n}", 1, 0), (f"sum(k = {lo}..{lo+n-1}, 1) = {n-1}", 0, 0), (f"prod(k = 1..{n}, k - {n}) = 0", 1, 0), (f"prod(k = 1..{n}, k - {n}) /= 0", 0, 0)][k]
        add("around200", c, T(t), f"{n} terms" + (f" [at {x} = {p}]" if p else ""), k in (10, 11))

def huge_range_sum():
    for i in range(210):
        N = R.choice([10**6, 2**31, 2**32, 2**53, 2**63, 2**64, 10**12, 10**20, 10**400]) + R.choice([-1, 0, 1]); k = i % 12; a = R.randint(2, 9); s = N*(N+1)//2; d = R.choice([1, -1, N, 2**64])
        c, t = [(f"sum(k = 1..{N}, k) = {s}", 1), (f"sum(k = 1..{N}, k) = {s+d}", 0), (f"sum(k = 1..{N}, 1) = {N}", 1), (f"sum(k = 1..{N}, 1) = {N-1}", 0), (f"sum(k = 0..{N}, {a}) = {a*N}", 0), (f"sum(k = 1..{N}, k^2) = {N*(N+1)*(2*N+1)//6}", 1), (f"sum(k = 1..{N}, k^2) = {N*(N+1)*(2*N+1)//6-1}", 0),
                (f"sum(k = 1..{N}, k^3) = sum(k = 1..{N}, k)^2", 1), (f"sum(k = 1..{N}, k^3) < sum(k = 1..{N}, k)^2", 0), (f"sum(k = {-N}..{N}, k) = 0", 1), (f"sum(k = {-N}..{N}, k^2) = 0", 0), (f"sum(k = {N}..{N+a}, k) = {(a+1)*N+a*(a+1)//2}", 1)][k]
        add("huge_range_sum", c, T(t), "closed formula of the power sum", N > 10**150, k != 11)

def range_ends():
    for i in range(130):
        w = R.choice([2**31, 2**32, 2**63, 2**64, 10**400]); a, b = R.randint(0, 5), R.randint(1, 6); lo, hi = w-a, w+b; n = a+b+1; x = "x"; k = i % 7
        c, t, p = [(f"sum(k = {lo}..{hi}, 1) = {n}", 1, 0), (f"sum(k = {lo}..{hi}, 1) = {n-1}", 0, 0), (f"sum(k = {-hi}..{-lo}, k) = {-sum(range(lo, hi+1))}", 1, 0), (f"sum(k = {lo}..{hi}, k - {lo}) = {n*(n-1)//2+1}", 0, 0),
                   (f"{fa(x)}prod(k = {lo}..{hi}, x) = x^{n}", 1, 2), (f"{fa(x)}prod(k = {lo}..{hi}, x) = 1", 0, 2), (f"prod(k = {lo}..{hi}, k - {w}) = 0", 1, 0)][k]
        add("range_ends", c, T(t), f"{n} terms near {str(w)[:12]}" + (f" [at x = {p}]" if p else ""), w > 2**65)

def empty_range():
    for i in range(130):
        w = R.choice([1, 5, 200, 2**31, 2**63, 2**64, 10**20, 10**400]); g = R.choice([1, 1, 2, 100]); x = "x"; k = i % 10; body = R.choice(["k", "k^2 + 1", "7", "k^64"])
        c, t, p = [(f"sum(k = {w+g}..{w}, {body}) = 0", 1, 0), (f"prod(k = {w+g}..{w}, {body}) = 1", 1, 0), (f"prod(k = {w+g}..{w}, {body}) = 0", 0, 0), (f"sum(k = {w+g}..{w}, {body}) /= 0", 0, 0), (f"sum(k = {w}..{w}, k) = {w}", 1, 0), (f"sum(k = {w}..{w}, k) = 0", 0, 0),
                   (f"forall n : nat. sum(k = n + {g}..n, {body}) = 0", 1, 3), (f"forall n : nat. prod(k = n + {g}..n, {body}) = 0", 0, 3), (f"forall x : real. prod(k = {w+g}..{w}, x^2) = x^2", 0, 2), (f"forall x : real. x + sum(k = {w+g}..{w}, x) = x", 1, 2)][k]
        v = "n" if "n :" in c else "x"
        add("empty_range", c, T(t), "an empty sum is 0, an empty product is 1" + (f" [at {v} = {p}]" if p else ""), w > 2**65)

def one_index():
    for i in range(190):
        n = R.choice([20, 120, 150, 199, 200, 201, 240]); j = R.randint(1, n); x = vname(); k = i % 14; h = fa(x); f = f"({x} - k)"
        c, t, p = [(f"{h}sum(k = 1..{n}, {f}/{f}) = {n}", 1, -1), (f"{h}sum(k = 1..{n}, {f}/{f}) = {n-1}", 0, -1), (f"forall {x} : int. {x} >= 1, {x} <= {n+1} => sum(k = 1..{n}, {f}/{f}) = {x} - 1", 1, n+1), (f"forall {x} : int. {x} >= 1, {x} <= {n+1} => sum(k = 1..{n}, {f}/{f}) = {x}", 0, n+1),
                   (f"{h}prod(k = 1..{n}, {f}) /= 0", 0, j), (f"{h}{x} > {n} => prod(k = 1..{n}, {f}) > 0", 1, n+1), (f"{h}prod(k = 1..{n}, sqrt{f}) > 0", 0, n), (f"{h}prod(k = 1..{n}, sqrt{f}) >= 0", 1, n), (f"sum(k = 1..{n}, abs(k - {j})) = sum(k = 1..{n}, k - {j})", int(j == 1), 0),
                   (f"sum(k = 1..{n}, (k - {j})^2) > 0", 1, 0), (f"prod(k = 1..{n}, (k - {j})^2) > 0", 0, 0), (f"{h}{x} >= {n} => sum(k = 1..{n}, sqrt({f}^2)) = {n}*{x} - {n*(n+1)//2}", 1, n), (f"{h}{x} >= {n-1} => sum(k = 1..{n}, sqrt({f}^2)) = {n}*{x} - {n*(n+1)//2}", 0, Q(2*n-1, 2)),
                   (f"{h}sum(k = 1..{n}, sqrt{f}) = 0", 0, n)][k]
        add("one_index", c, T(t), "one index decides" + (f" [at {x} = {p}]" if p else ""), n >= 170 and k in (4, 5, 6, 7, 10), k in (4, 5, 6, 7) and n > 100)

def huge_product():
    for i in range(170):
        N = R.choice([10**5, 2**31, 2**32, 2**63, 2**64, 10**12, 10**30]) + R.choice([0, 1, -1]); x = vname(); k = i % 11; h = fa(x); j = R.randint(2, N-1)
        c, t, p = [(f"{h}prod(k = 1..{N}, {x}) = {x}^{N}", 1, 2), (f"{h}prod(k = 1..{N}, {x}) = {x}^{N-1}", 0, 2), (f"prod(k = 1..{N}, 3) = 3^{N}", 1, 0), (f"prod(k = 1..{N}, 3) = 3^{N+1}", 0, 0), (f"prod(k = 1..{N}, k - {j}) = 0", 1, 0), (f"prod(k = 0..{N}, k) > 0", 0, 0),
                   (f"prod(k = 1..{N}, k) > 0", 1, 0), (f"prod(k = 1..{N}, k) > 10^400", 1, 0) if N > 10**9 else (f"prod(k = 1..{N}, k) >= 1", 1, 0), (f"prod(k = 1..{N}, (-1)) = {1 if N%2 else '(-1)'}", 0, 0), (f"{h}{x} > {N} => prod(k = 1..{N}, {x} - k) > 0", 1, N+1), (f"{h}{x} >= 2 => prod(k = 1..{N}, {x}^2) = {x}^{2*N+1}", 0, 2)][k]
        add("huge_product", c, T(t), f"{N} factors" + (f" [at {x} = {p}]" if p else ""), k != 4 and k != 8 and k != 5, 1)

def nested_sums():
    I = "ijklmpq"
    for i in range(170):
        d = R.randint(2, 6); N = R.choice([3, 30, 199, 201, 10**4, 10**6, 2**32, 2**64]); k = i % 6
        s = "1"
        for v in I[:d]: s = f"sum({v} = 1..{N}, {s})"
        tri = f"sum(i = 1..{N}, sum(j = 1..i, 1))"; tv = N*(N+1)//2; pr = f"sum(i = 1..{N}, sum(j = 1..{N}, i*j))"; pv = tv*tv
        P = "2"
        for v in I[:d]: P = f"prod({v} = 1..{min(N, 10**6)}, {P})"
        Pn = min(N, 10**6)**d
        c, t = [(f"{s} = {N**d}", 1), (f"{s} = {N**d+R.choice([1, -1])}", 0), R.choice([(f"{tri} = {tv}", 1), (f"{tri} = {tv+1}", 0)]), R.choice([(f"{pr} = {pv}", 1), (f"{pr} = {pv-1}", 0)]), (f"{P} = 2^{Pn}", 1), (f"{P} = 2^{Pn+R.choice([1, -1, 64])}", 0)][k]
        add("nested_sums", c, T(t), f"{d} nested ranges of {N}", k > 3 and Pn > 1030 or len(c) > 700, N > 200 or N**d > 10**6)

def telescoping():
    for i in range(150):
        N = R.choice([50, 200, 201, 10**6, 2**32, 2**64, 10**100, 10**400]); k = i % 8; d = R.choice([1, 2])
        c, t, g = [(f"sum(k = 1..{N}, 1/(k*(k + 1))) = {N}/{N+1}", 1, "-(1/(k + 1))"), (f"sum(k = 1..{N}, 1/(k*(k + 1))) = 1", 0, "-(1/(k + 1))"), (f"sum(k = 1..{N}, 1/(k*(k + 1))) < 1", 1, "-(1/(k + 1))"), (f"prod(k = 1..{N}, (k + 1)/k) = {N+1}", 1, "k + 1"), (f"prod(k = 1..{N}, (k + 1)/k) = {N}", 0, "k + 1"),
                   (f"sum(k = 1..{N}, 1/(2*k - 1) - 1/(2*k + 1)) = {2*N}/{2*N+d}", int(d == 1), "-(1/(2*k + 1))"), (f"prod(k = 2..{N}, 1 - 1/k^2) = {N+1}/{2*N}", 1, "(k + 1)/k"), (f"prod(k = 2..{N}, 1 - 1/k^2) <= 1/2", 0, "(k + 1)/k")][k]
        add("telescoping", c, T(t), f"[tele k: {g}]", N > 10**300, N > 1000)

def capture():
    for i in range(90):
        n = R.choice([3, 5, 199, 201]); s = n*(n+1)//2; k = i % 7; a = R.randint(2, 6)
        c, t, p = [(f"forall k : nat. sum(k = 1..{n}, k) + {a}*k = {s} + {a}*k", 1, 4), (f"forall k : nat. sum(k = 1..{n}, k) = {n}*k", 0, 1000), (f"forall k : nat. k <= 40 => sum(k = 1..k, k) = k*(k + 1)/2", 1, 4), (f"sum(i = 1..{n}, sum(i = 1..i, {a})) = {a*s}", 1, 0), (f"sum(i = 1..{n}, sum(i = 1..{n}, i)) = {n*s+a}", 0, 0),
                   (f"forall n : nat. sum(k = 1..n, {a}*k) = {a}*n*(n + 1)/2", 1, 7), (f"forall n : nat. sum(k = 1..n, {a}*k) = {a}*n*(n + 1)/2 + n*(n - 1)*(n - 2)*(n - 3)", 0, 4)][k]
        add("capture", c, T(t), "the index is bound in the body only" + (f" [at {'n' if ': nat' in c and 'n :' in c else 'k'} = {p}]" if p else ""))

# ---------------------------------------------------------------- assumptions
def few_values():
    for i in range(190):
        A = 10**R.choice([1, 20, 60, 400]) + R.randint(0, 9); k = i % 13; n = R.randint(3, 12); vs = [f"x{j}" for j in range(1, n+1)]; V = " ".join(vs); cs = [R.randint(1, 9)*A for _ in vs]
        chain = ", ".join(f"{v} >= {c}" for v, c in zip(vs, cs)) + f", {' + '.join(vs)} <= {sum(cs)}"; at = ", ".join(f"{v} = {c}" for v, c in zip(vs, cs))
        o = " < ".join(vs); lt = ", ".join(f"{a} < {b}" for a, b in zip(vs, vs[1:])); le = lt.replace("<", "<="); inc = ", ".join(f"{v} = {A+j}" for j, v in enumerate(vs)); eq = ", ".join(f"{v} = {A}" for v in vs)
        c, t, p = [(f"{fa('x')}x >= {A}, x <= {A} => x^2 = {A*A}", 1, f"x = {A}"), (f"{fa('x')}x >= {A}, x <= {A} => x /= {A}", 0, f"x = {A}"), (f"forall x : int. x > {A}, x < {A+2} => x = {A+1}", 1, f"x = {A+1}"), (f"forall x : int. x > {A}, x < {A+2} => x^2 < {(A+1)**2}", 0, f"x = {A+1}"),
                   (f"{fa(V)}{chain} => x1 <= {cs[0]}", 1, at), (f"{fa(V)}{chain} => x1 < {cs[0]}", 0, at), (f"{fa(V)}{lt} => x1 < x{n}", 1, inc), (f"{fa(V)}{le} => x1 < x{n}", 0, eq), (f"{fa(V)}{le}, x{n} <= x1 => x2 >= x{n}", 1, eq),
                   (f"forall x y : nat. x + y <= {A}, x >= {A} => y = 0", 1, f"x = {A}, y = 0"), (f"forall x y : nat. x + y <= {A}, x >= {A} => y > 0", 0, f"x = {A}, y = 0"),
                   (f"forall a b c : nat. a = {3*A}, b = {4*A}, a^2 + b^2 = c^2 => c /= {5*A}", 0, f"a = {3*A}, b = {4*A}, c = {5*A}"), (f"forall a b c : nat. a = {3*A}, b = {4*A}, a^2 + b^2 = c^2 => c = {5*A}", 1, f"a = {3*A}, b = {4*A}, c = {5*A}")][k]
        add("few_values", c, T(t), f"the assumptions leave few values [at {p}]", A > 10**308, n >= 8 and k in (4, 5, 6, 7, 8) or A > 10**50 and k in (2, 3, 9, 10, 11, 12))

def huge_bounds():
    for i in range(190):
        a = R.choice([309, 400, 2000, 2**31, 2**63, 2**64, 10**20]); B = f"10^{a}"; x = vname(); h = fa(x); m = R.choice([2, 3, 7]); k = i % 12
        c, t, p = [(f"{h}{x} >= {B} => {x}^{m} >= 10^{a*m}", 1, B), (f"{h}{x} >= {B} => {x}^{m} > 10^{a*m}", 0, B), (f"{h}{x} > {B} => {x} + 1 > {B} + 1", 1, f"2*{B}"), (f"{h}{x} <= {B} => {x} < {B}", 0, B), (f"{h}{x} >= {B}, {x} <= {B} + 1 => {x} - {B} <= 1", 1, B), (f"{h}{x} >= {B}, {x} <= {B} + 1 => {x} - {B} < 1", 0, f"{B} + 1"),
                   (f"{h}{x} >= {B} => 1/{x} <= 10^(-{a})", 1, B), (f"{h}{x} >= {B} => 1/{x} < 10^(-{a})", 0, B), (f"{h}{x} > -{B}, {x} < {B} => {x}^2 < 10^{2*a}", 1, 1), (f"{h}{x} > -{B}, {x} < {B} => {x}^2 < 10^{2*a-1}", 0, f"{B} - 1"), (f"{h}{x} < {B}", 0, B), (f"{h}{x} > {B} => {x} - {B} > 10^(-{a})", 0, f"{B} + 10^(-{a+1})")][k]
        add("huge_bounds", c, T(t), f"[at {x} = {p}]", 1, a > 10**6)

def late_counter():
    for i in range(170):
        a = R.choice([10, 25, 100, 400]); k = i % 10; b = R.choice([2, 3, 5]); m = int(a*mp.log(10)/mp.log(b))+1; d = R.randint(1, 9)
        c, t, p = [(f"forall n : nat. n < {d}*10^{a}", 0, f"n = {d}*10^{a}"), (f"forall n : nat. prod(k = 1..n, {b}) <= 10^{a}", 0, f"n = {m}"), (f"forall n : nat. prod(k = 1..n, 1/{b}) >= 10^(-{a})", 0, f"n = {m}"), (f"forall n : nat. sum(k = 1..n, {d}) < 10^{a}", 0, f"n = 10^{a}"), (f"forall n : nat. (n - {d}*10^{a})^2 > 0", 0, f"n = {d}*10^{a}"),
                   (f"forall n : nat. n*(n + {d}) /= {10**a*(10**a+d)}", 0, f"n = 10^{a}"), (f"forall n : nat. n^2 + 10^{a} >= {d}*n^3/10^{a//5}", 0, f"n = 10^{a}"), (f"forall n : nat. n <= 10^{a} => {d}*n < {d}*10^{a}", 0, f"n = 10^{a}"), (f"forall x : real. x < 10^{a} => 1/(10^{a} - x) < 10^{a}", 0, f"x = 10^{a} - 10^(-{a+1})"),
                   (f"forall n : nat. (n - 10^{a})*(n - 10^{a} - 1) >= 0", 1, f"n = 10^{a} + 5")][k]
        add("late_counter", c, T(t), f"the first failure is far out [at {p}]", a > 100 or a == 100 and k in (6, 9), k in (1, 2, 3) or a >= 25 and k in (0, 4, 5, 7))

def pell():
    def fund(D):
        a0 = isqrt(D); m, d, a = 0, 1, a0; p0, p1, q0, q1 = 1, a0, 0, 1
        while p1*p1 - D*q1*q1 != 1:
            m = d*a-m; d = (D-m*m)//d; a = (a0+m)//d; p0, p1, q0, q1 = p1, a*p1+p0, q1, a*q1+q0
        return p1, q1
    for D in [2, 3, 7, 13, 29, 46, 53, 61, 97, 109, 139, 149, 151, 157, 181, 193, 199, 211, 241, 277, 331, 379, 409, 421, 541, 661, 991, 1021, 1051, 1549, 1621, 9949, 99989, 299993]:
        if isqrt(D)**2 == D: continue
        x, y = fund(D); h = len(str(x)) > 308
        add("pell", f"forall x y : nat. y > 0 => x^2 - {D}*y^2 /= 1", "F", f"Pell's equation [at x = {x}, y = {y}]", h, len(str(x)) > 6)
        add("pell", f"forall x y : int. y >= 1 => x^2 /= {D}*y^2 + 1", "F", f"Pell's equation [at x = {-x}, y = {y}]", h, len(str(x)) > 6)
        if D % 4 == 3: add("pell", f"forall x y : int. x^2 - {D}*y^2 /= -1", "T", "no solution modulo 4 [at x = 1, y = 1]")
        if D % 3 == 0 or D % 5 == 0: add("pell", f"forall x y : int. x^2 - {D}*y^2 /= 2", "T", "no solution modulo 3 or 5 [at x = 1, y = 1]")

def residues():
    for i in range(120):
        x = "x"; m = R.choice([4, 3, 5, 8]); bad = {4: 3, 3: 2, 5: 3, 8: 7}[m]; A = R.randint(1, 10**9)*m + bad; E = R.choice([2, 2, 2**32, 2**64]); k = i % 8; pr = R.choice([2, 3, 5, 6, 7, 10]); od = R.choice([3, 2, 5, 2**31+1, 2**64])
        c, t, p, h = [(f"forall x : int. x^{E} /= {A}", 1, "x = 2", E > 2), (f"forall x y : int. x^2 /= {m}*y + {bad}", 1, "x = 1, y = 1", 0), (f"forall x y z : int. x^2 + y^2 + z^2 /= 8*{R.randint(1, 10**12)} + 7", 1, "x = 1, y = 1, z = 1", 0), (f"forall x : rat. x^{od} /= {pr}", 1, "x = 2", od > 1024), (f"forall x : real. x^2 /= {pr}", 0, f"x = sqrt({pr})", 0),
                      (f"forall x : int. x^{E} /= {A//m*0+2}^{E}", 0, "x = 2", E > 2), (f"forall x y : int. x^2 + y^2 /= {R.randint(1, 10**20)*4+3}", 1, "x = 1, y = 1", 0), (f"forall x y : int. x^2 - y^2 /= {4*A+1}", 0, f"x = {2*A+1}, y = {2*A}", 0)][k]
        add("residues", c, T(t), f"residues, irrationality or a solution [at {p}]", h, E > 2 and k in (0, 5) or od > 1024 and k == 3)

# ---------------------------------------------------------------- polynomials with giant degrees
def mono_order():
    for i in range(190):
        E = bigE(); d = R.choice([1, 2, 3, 2**32]); x = vname(); h = fa(x); k = i % 11; e2 = E + E % 2
        c, t, p = [(f"{h}{x} >= 1 => {x}^{E+d} >= {x}^{E}", 1, 2), (f"{h}{x} >= 0 => {x}^{E+d} >= {x}^{E}", 0, Q(1, 2)), (f"{h}{x} > 0, {x} < 1 => {x}^{E+d} < {x}^{E}", 1, Q(1, 2)), (f"{h}{x} > 0, {x} <= 1 => {x}^{E+d} < {x}^{E}", 0, 1), (f"{h}{x}^{e2} + 1 > 0", 1, 1), (f"{h}{x}^{e2+1} + 1 > 0", 0, -2),
                   (f"{h}{x} > 1 => {x}^{E} > 1", 1, 2), (f"{h}{x} > 1 => {x}^{E} > 2", 0, f"1 + 1/{4*E}"), (f"forall {x} : nat. {x}^{E+d} >= {x}^{E}", 1, 2), (f"forall {x} : int. {x}^{e2+1} >= {x}^{e2}", 0, -1), (f"{h}{x}^{e2} + {x}^2 + 1 >= 1", 1, 2)][k]
        add("mono_order", c, T(t), f"monotone powers [at {x} = {p}]", 1, 1)

def bernoulli():
    for i in range(130):
        E = max(4, R.choice([10, 200, 10**6, 2**31, 2**53, 2**64, 10**20, 10**50])); x = vname(); k = i % 6; h = fa(x)
        c, t, w = [(f"{h}{x} >= 0 => (1 + {x})^{E} >= 1 + {E}*{x}", 1, f"[bern {x}; {E}] [at {x} = 1]"), (f"{h}{x} >= 0 => (1 + {x})^{E} >= 1 + {E+1}*{x}", 0, f"[at {x} = 1/{E*E}]"), (f"{h}{x} > -1 => (1 + {x})^{E} >= 1 + {E}*{x}", 1, f"[bern {x}; {E}] [at {x} = 1]"),
                   (f"{h}{x} >= 0 => (1 + {x})^{E} > 1 + {E}*{x}", 0, f"[at {x} = 0]"), (f"(1 + 1/{E})^{E} {'<' if i % 4 < 2 else '>'} e", int(i % 4 < 2), ""), (f"(1 + 1/{E})^{E+1} {'>' if i % 4 < 2 else '<='} e", int(i % 4 < 2), "")][k]
        add("bernoulli", c, T(t), "Bernoulli, or (1+1/n)^n < e < (1+1/n)^(n+1) " + w, E > 1100 and k in (0, 2), E > 10**6)

def sum_power():
    for i in range(190):
        nv = R.randint(2, 6); vs = list("abcdfg")[:nv]; V = " ".join(vs); s = " + ".join(vs); r = " + ".join(reversed(vs)); E = R.choice([20, 50, 64, 100, 300, 1000, 5000, 10**6, 2**32, 2**64]); F = R.choice([1, 2, 30, 2**31]); at = ", ".join(f"{v} = {j+1}" for j, v in enumerate(vs)); k = i % 10; e2 = 2*E
        c, t, p = [(f"({s})^{E} = ({r})^{E}", 1, at), (f"({s})^{E} = " + " + ".join(f"{v}^{E}" for v in vs), 0, at), (f"({s})^{e2} >= 0", 1, at), (f"({s})^{e2} > 0", 0, ", ".join(f"{v} = 0" for v in vs)), (f"({s})^{E} * ({s})^{F} = ({r})^{E+F}", 1, at), (f"({s})^{E} * ({s})^{F} = ({r})^{E+F+1}", 0, at),
                   (f"({s})^{E} = ({r} + 1)^{E}", 0, at), (f"(({s})^2)^{E} = ({s})^{e2}", 1, at), (f"({s})^{E+1} - ({s})^{E} * ({r}) = 0", 1, at), (f"({s})^{E} - ({r})^{E} = {vs[0]}^2 - {vs[0]}", 0, at.replace(f"{vs[0]} = 1", f"{vs[0]} = 3"))][k]
        add("sum_power", fa(V) + c, T(t), f"powers of a sum [at {p}]", E >= 1000 and k != 3, 1)

def square_power():
    for i in range(110):
        E = R.choice([10, 40, 100, 1000, 2**32, 2**63, 2**64]); a = R.randint(1, 9); k = i % 6; w = R.choice([1, 2, 2**32])
        c, t, p = [(f"(x^2 + {2*a}*x*y + {a*a}*y^2)^{E} = (x + {a}*y)^{2*E}", 1, "x = 1, y = 2"), (f"(x^2 + {2*a}*x*y + {a*a}*y^2)^{E} = (x + {a}*y)^{2*E+w}", 0, "x = 1, y = 2"), (f"(x^2 - y^2)^{E} = (x - y)^{E} * (x + y)^{E}", 1, "x = 3, y = 1"), (f"(x^2 - y^2)^{E} = x^{2*E} - y^{2*E}", 0, "x = 3, y = 1"),
                   (f"({a}*x*y)^{E} = {a}^{E} * x^{E} * y^{E}", 1, "x = 1, y = 2"), (f"({a+1}*x*y)^{E} = {a+1}*x^{E} * y^{E}", 0, "x = 1, y = 1")][k]
        add("square_power", fa("x y") + c, T(t), f"[at {p}]", E >= 1000, 1)

def factor_chain():
    for i in range(110):
        m = R.choice([3, 5, 8, 12, 20, 31, 32, 62, 63, 64, 70, 100]); x = vname(); k = i % 5; h = fa(x); f = f"({x} - 1)*({x} + 1)" + "".join(f"*({x}^{2**j} + 1)" for j in range(1, m)); drop = R.randint(1, m-1); g = f.replace(f"*({x}^{2**drop} + 1)", "", 1); D = 2**m
        c, t = [(f"{f} = {x}^{D} - 1", 1), (f"{f} = {x}^{D} + 1", 0), (f"{g} = {x}^{D} - 1", 0), (f"({x}^{D} - 1)/({x}^{D//2} - 1) = {x}^{D//2} + 1", 1), (f"({x}^{D} - 1)/({x}^{D//2} + 1) = {x}^{D//2} + 1", 0)][k]
        add("factor_chain", h + c, T(t), f"repeated difference of squares, degree 2^{m} [at {x} = 2]", m >= 11, m >= 12)

def sparse_poly():
    for i in range(170):
        x, y = R.choice([("x", "y"), ("s", "t")]); E, F = bigE(), bigE(); a, b, c0 = R.randint(2, 99), R.randint(2, 99), R.randint(1, 9); h = fa(f"{x} {y}"); k = i % 8; A = f"{a}*{x}^{E}"; B = f"{b}*{y}^{F}"
        c, t, p = [(f"({A} + {B}) - ({B} + {A}) = 0", 1, (2, 1)), (f"({A} + {B} + {c0}) - ({B} + {A}) = 0", 0, (2, 1)), (f"({A} + {B})*({A} - {B}) = {a*a}*{x}^{2*E} - {b*b}*{y}^{2*F}", 1, (2, 1)), (f"({A} + {B})*({A} - {B}) = {a*a}*{x}^{2*E} - {b*b}*{y}^{2*F+1}", 0, (1, 2)),
                   (f"({A} + {B})^2 = {a*a}*{x}^{2*E} + {2*a*b}*{x}^{E}*{y}^{F} + {b*b}*{y}^{2*F}", 1, (2, 2)), (f"({A} + {B})^2 = {a*a}*{x}^{2*E} + {2*a*b+1}*{x}^{E}*{y}^{F} + {b*b}*{y}^{2*F}", 0, (2, 2)), (f"{x}*{y}*({A} + {B}) = {a}*{x}^{E+1}*{y} + {b}*{x}*{y}^{F+1}", 1, (2, 2)), (f"{a}*{x}^{2*E} + {b}*{y}^{2*F} + {c0} > {c0-1}", 1, (2, 2))][k]
        add("sparse_poly", h + c, T(t), f"few terms, giant degrees [at {x} = {p[0]}, {y} = {p[1]}]", 1, 1)

def giant_coef():
    for i in range(130):
        E = R.choice([1100, 2**31, 2**53, 2**64, 10**25]); b = R.choice([2, 3, 10]); s = f"{b}^{E}"; x = vname(); h = fa(x); k = i % 9
        c, t, p = [(f"({s} + 1)*{x} - {s}*{x} = {x}", 1, 1), (f"({s} + 1)*{x} - {s}*{x} = 0", 0, 1), (f"({s}*{x})^2 = {b}^{2*E}*{x}^2", 1, 1), (f"({s}*{x})^2 = {b}^{2*E+1}*{x}^2", 0, 1), (f"({x} - {s})^2 >= 0", 1, 1), (f"({x} - {s})^2 > 0", 0, s), (f"({x} - {s})^2 = {x}^2 - 2*{s}*{x} + {b}^{2*E}", 1, 1), (f"{s}*{x} > 0 => {x} > 0", 1, 1),
                   (f"{x} > 0 => {s}*{x} > 1", 0, f"{b}^(-{E})")][k]
        add("giant_coef", h + c, T(t), f"[at {x} = {p}]", 1, E > 10**6)

def many_vars():
    names = ["a", "b", "c", "d", "f", "g", "h", "i", "j", "k", "l", "m", "n", "o", "p", "q", "r", "s", "t", "u", "v", "w", "x", "y", "z"]
    for i in range(120):
        n = R.randint(6, 25); vs = names[:n]; V = " ".join(vs); E = R.choice([1, 2, 20, 2**31]); sh = vs[:]; R.shuffle(sh); at = ", ".join(f"{v} = {1+j%3}" for j, v in enumerate(vs)); k = i % 7; j = R.randrange(n); S = " + ".join
        c, t, p = [(S(f"{v}^{2*E}" for v in vs) + " >= 0", 1, at), (S(f"{v}^{2*E}" for v in vs) + " > 0", 0, ", ".join(f"{v} = 0" for v in vs)), ("*".join(vs) + " = " + "*".join(sh), 1, at), (f"({S(vs)})^{E+1} = ({S(sh)})^{E+1}", 1, at), ("*".join(vs) + " = " + "*".join(sh[:-1]), 0, ", ".join(f"{v} = 2" for v in vs)),
                   (S(f"{v}^{2*E}" for v in vs) + f" >= {vs[j]}^{2*E+2}", 0, ", ".join(f"{v} = {2*n if v == vs[j] else 0}" for v in vs)), (", ".join(f"{v} > 0" for v in vs) + f" => {S(vs)} > {vs[j]}", 1, at)][k]
        add("many_vars", fa(V) + c, T(t), f"{n} variables [at {p}]", E > 10**6 and k != 1, n >= 12 and k in (3, ) or E > 10**6)

def needle():
    for i in range(150):
        a = R.choice([5, 50, 400, 2**31, 2**64]); A, e = f"10^{a}", f"10^(-{a})"; k = i % 10
        c, t, p = [(f"{fa('x y')}(x - {A})^2 + (y - {e})^2 > 0", 0, f"x = {A}, y = {e}"), (f"{fa('x y')}(x - {A})^2 + (y - {e})^2 >= 0", 1, "x = 1, y = 1"), (f"{fa('x')}(x - {A})^2 + {e} > 0", 1, "x = 1"), (f"{fa('x')}x*(x - {e}) >= 0", 0, f"x = {e}/2"), (f"forall x : nat. x*(x - {e}) >= 0", 1, "x = 1"), (f"forall x : int. x*(x - {e}) > 0", 0, "x = 0"),
                   (f"{fa('x')}x > {e} => x > 2*{e}", 0, f"x = (3/2)*{e}"), (f"{fa('x')}x > 2*{e} => x > {e}", 1, "x = 1"), (f"{fa('x')}(x - {e})*(x + {e}) = x^2", 0, "x = 0"), (f"{fa('x')}(x - {e})*(x + {e}) = x^2 - 10^(-{2*a})", 1, "x = 1")][k]
        add("needle", c, T(t), f"the exception is one point or one tiny gap [at {p}]", a > 308 or k in (9, 8) and a > 154, a > 10**6)

# ---------------------------------------------------------------- functions
def fun_huge():
    ln10 = mp.log(10)
    for i in range(210):
        N = R.choice([710, 746, 1000, 10**5, 10**10, 2**31, 2**64, 10**30, 10**400]); k = i % 14; m = int(mp.floor(N/mp.mpf(ln10))) if N < 10**300 else None
        if m is None and k in (0, 1, 2, 3): N = 10**20; m = int(mp.floor(N/ln10))
        c, t = [(f"exp({N}) > 10^{m}", 1), (f"exp({N}) < 10^{m}", 0), (f"exp({N}) < 10^{(m or 0)+1}", 1), (f"exp({N}) >= 10^{(m or 0)+1}", 0), (f"exp(-{N}) > 0", 1), (f"exp(-{N}) = 0", 0), (f"exp({N})*exp(-{N}) = 1", 1), (f"log(exp({N})) = {N}", 1), (f"exp({N}) = exp({N+1})", 0), (f"exp({N+1})/exp({N}) = e", 1),
                (f"exp({N}) = e^{N}", 1), (f"exp({N}) = e^{N+1}", 0), (f"exp(-{N}) + 1 <= 1", 0), (f"exp({N}) + 1 > exp({N})", 1)][k]
        add("fun_huge", c, T(t), "logarithms at high precision", 1, N > 10**6)
    for N in [2, 5, 20, 100, 300]:
        add("fun_huge", f"exp(exp({N})) > exp({N})", "T", "exp grows", N > 6, N > 20); add("fun_huge", f"exp(exp({N})) < exp({N+1})", "F", "exp grows", N > 6, N > 20)
        add("fun_huge", f"exp(-exp({N})) > 0", "T", "exp is positive", N > 6, N > 20); add("fun_huge", f"exp(-exp({N})) <= 0", "F", "exp is positive", N > 6, N > 20); add("fun_huge", f"log(log(exp(exp({N})))) = {N}", "T", "inverse functions", N > 6, N > 20)

def log_sqrt():
    for i in range(190):
        a = R.choice([155, 200, 400, 1000, 2**31, 2**63, 2**64, 10**20]); k = i % 14; b = R.choice([2, 3, 10]); s = f"{b}^{2*a}"; l = mp.mpf(a)*mp.log(b)
        c, t = [(f"sqrt({s}) = {b}^{a}", 1), (f"sqrt({s}) = {b}^{a+1}", 0), (f"sqrt({s} + 1) = {b}^{a}", 0), (f"sqrt({s} + 1) > {b}^{a}", 1), (f"log({b}^{a}) = {a}*log({b})", 1), (f"log({b}^{a}) = {a+1}*log({b})", 0), (f"log({b}^{a}) > {int(mp.floor(l))}", 1), (f"log({b}^{a}) > {int(mp.floor(l))+1}", 0), (f"exp(log({b}^{a})) = {b}^{a}", 1),
                (f"log({b}^(-{a})) < 0", 1), (f"log({b}^(-{a})) > 0", 0), (f"sqrt({b}^(-{2*a})) = {b}^(-{a})", 1), (f"sqrt({b}^(-{2*a})) = 0", 0), (f"abs(-({b}^{a})) = {b}^{a}", 1)][k]
        add("log_sqrt", c, T(t), "compare powers or logarithms", 2*a*mp.log(b) > 710, a > 10**6)

def trig_huge():
    mp.mp.dps = 1000
    for i in range(170):
        e = R.choice([22, 100, 308, 400, 700]); N = 10**e + R.randint(0, 99); k = i % 9; f = R.choice(["sin", "cos"]); v = getattr(mp, f)(mp.mpf(N)); s = v > 0; A = str(N); r = int(mp.floor(v*1000))
        c, t = [(f"{f}({A}) {'>' if s else '<'} 0", 1), (f"{f}({A}) {'<' if s else '>'} 0", 0), (f"sin({A})^2 + cos({A})^2 = 1", 1), (f"sin({A})^2 + cos({A})^2 < 1", 0), (f"abs({f}({A})) <= 1", 1), (f"{f}({A}) = {f}({N+1})", 0), (f"{f}({A}) > {q(Q(r, 1000))}", 1), (f"{f}({A}) > {q(Q(r+1, 1000))}", 0), (f"{f}({A}) = 0", 0)][k]
        add("trig_huge", c, T(t), "argument reduced with enough digits of pi", e > 300)
    mp.mp.dps = 400

def fun_vars():
    for i in range(190):
        E = R.choice([2, 50, 2000, 2**31, 2**32, 2**63, 2**64]); o = E+1-(E % 2); ev = 2*E; x = vname(); h = fa(x); k = i % 16
        c, t, p = [(f"sqrt({x}^{ev}) = abs({x})^{E}", 1, -2), (f"sqrt({x}^{2*o}) = {x}^{o}", 0, -2), (f"{x} >= 0 => sqrt({x}^{2*o}) = {x}^{o}", 1, 2), (f"abs({x}^{o}) = {x}^{o}", 0, -1), (f"abs({x}^{ev}) = {x}^{ev}", 1, -1), (f"exp({E}*{x}) = exp({x})^{E}", 1, 1), (f"exp({E}*{x}) = exp({x})^{E+1}", 0, 1), (f"{x} > 0 => log({x}^{E}) = {E}*log({x})", 1, 2),
                   (f"log({x}^{E}) = {E+1}*log({x})", 0, 2), (f"(sin({x})^2 + cos({x})^2)^{E} = 1", 1, 1), (f"(sin({x})^2 + cos({x})^2 + 1)^{E} = 1", 0, 1), (f"sin({x})^{ev} <= 1", 1, 1), (f"sin({x})^{ev} < 1", 0, "pi/2"), (f"exp({x})^{E} > 0", 1, 1), (f"exp({x})^{E} >= 1", 0, -1), (f"sqrt({x})^{ev} = {x}^{E}", 1, 2)][k]
        add("fun_vars", h + c, T(t), f"[at {x} = {p}]", E >= 2000 and k not in (3, 4, 9, 11, 12), E > 10**6)

def zeta_():
    for i in range(90):
        n = R.choice([2, 10, 40, 100, 1000, 2000, 10**6, 2**31]); m = 2*R.choice([1, 5, 50, 199, 200, 201, 202, 300]); k = i % 8
        c, t, h = [(f"zeta({n}) > 1", 1, n > 1030), (f"zeta({n}) = 1", 0, n > 1030), (f"zeta({n}) < 1 + 2^(-{n-1})", int(n > 2), n > 1030) if n > 2 else ("zeta(2) = pi^2/6", 1, 0), (f"zeta({n}) > 1 + 2^(-{n})", 1, n > 1030), (f"zeta(-{m}) = 0", 1, 0), (f"zeta(-{m}) /= 0", 0, 0), (f"zeta({n}) <= 1 + 2^(-{n})", 0, n > 1030), (f"zeta({n}) < zeta({n+1})", 0, n > 1030)][k]
        add("zeta", c, T(t), "1 + 2^-n < zeta(n) < 1 + 2^(1-n) for n > 2; zeros at the negative even numbers", h, n > 10**5 and "zeta(-" not in c)
    for m, v in [(1, "(-1/12)"), (3, "1/120"), (5, "(-1/252)"), (7, "1/240")]:
        add("zeta", f"zeta(-{m}) = {v}", "T", "Bernoulli number"); add("zeta", f"zeta(-{m}) = 0", "F", "Bernoulli number")
    for m in [301, 303, 399, 401, 403]:
        s = ">" if (m+1)//2 % 2 == 0 else "<"
        add("zeta", f"zeta(-{m}) {s} 0", "T", "sign of a Bernoulli number", 1); add("zeta", f"abs(zeta(-{m})) < 10^300", "F", "size of a Bernoulli number", 1)

def constants():
    for i in range(90):
        n = R.choice([15, 17, 40, 100, 300, 390]); nm, v = R.choice([("pi", mp.pi), ("e", mp.e), ("sqrt(2)", mp.sqrt(2)), ("log(2)", mp.log(2)), ("exp(pi)", mp.exp(mp.pi))]); s = int(mp.floor(v*mp.mpf(10)**n)); d = R.choice([0, 1])
        f = lambda z: f"{z//10**n}.{str(z % 10**n).zfill(n)}"
        c, t = [(f"{nm} > {f(s)}", 1), (f"{nm} < {f(s)}", 0), (f"{nm} < {f(s+1)}", 1), (f"{nm} = {f(s+d)}", 0), (f"10^{n} * {nm} >= {s+1}", 0)][i % 5]
        add("constants", c, T(t), f"{n} decimals written out", n > 308)
    for c, t in [("exp(pi*sqrt(163)) = 262537412640768744", 0), ("exp(pi*sqrt(163)) < 262537412640768744", 1), ("pi^2000000 > e^2000000", 1), ("pi^10000000000 < 3^10000000000", 0), ("e^10000000000 > (2718281828/1000000000)^10000000000", 1), ("(pi/e)^9999999999 < 1", 0)]:
        add("constants", c, T(t), "high precision", "000000" in c or "9999" in c, "000000" in c or "9999" in c)

def deep_nest():
    for i in range(110):
        n = R.choice([10, 60, 200, 400]); x = vname(); h = fa(x); k = i % 6; P = lambda op, z: "("*n + x + "".join(f" {op} {z})" for _ in range(n)); m = R.randint(1, 4)
        c, t, p = [(f"{P('+', m)} = {x} + {n*m}", 1, 1), (f"{P('+', m)} = {x} + {n*m+1}", 0, 1), (f"{P('*', m+1)} = {(m+1)**n}*{x}", 1, 1), (f"{P('*', m+1)} = {(m+1)**n+1}*{x}", 0, 1), ("abs("*n + x + ")"*n + f" = abs({x})", 1, -2), ("abs("*n + x + ")"*n + f" = {x}", 0, -2)][k]
        add("deep_nest", h + c, T(t), f"{n} nested brackets [at {x} = {p}]", k in (2, 3) and (m+1)**n > 10**308, n >= 200)

def power_products():
    for i in range(130):
        n = R.randint(2, 6); vs = list("abcdfg")[:n]; es = [R.choice([2**31, 2**32, 2**63, 2**64, 10**10, 77]) + R.randint(-2, 2) for _ in vs]; fs = [R.randint(2, 2**33) for _ in vs]; V = fa(" ".join(vs)); k = i % 5; at = ", ".join(f"{v} = {R.choice([2, 3])}" for v in vs)
        l = "*".join(f"{v}^{e}" for v, e in zip(vs, es)); m = "*".join(f"{v}^{f}" for v, f in zip(vs, fs)); r = "*".join(f"{v}^{e+f}" for v, e, f in reversed(list(zip(vs, es, fs)))); j = R.randrange(n); r2 = "*".join(f"{v}^{e+f+(R.choice([1, 2**32, 2**64]) if q_ == j else 0)}" for q_, (v, e, f) in enumerate(zip(vs, es, fs))); w = R.choice([3, 64, 2**32])
        c, t = [(f"({l})*({m}) = {r}", 1), (f"({l})*({m}) = {r2}", 0), (f"({l})^{w} = " + "*".join(f"{v}^{e*w}" for v, e in zip(vs, es)), 1), (f"({l})^{w} = " + "*".join(f"{v}^{e*w - (1 if q_ == j else 0)}" for q_, (v, e) in enumerate(zip(vs, es))), 0), (f"({l})/({m}) * ({m}) = {l}", 1)][k]
        add("power_products", V + c, T(t), f"add the exponents variable by variable [at {at}]", 1, 1)

for f in [plain_arith, plain_poly, plain_ineq, plain_sum, plain_fun, plain_int, alias_exp, alias_closed, alias_nested, tower, neg_exp, exp_diff, parity, closed_eq, closed_near, sci, underover, tiny_beside, frac_near, last_digit, long_literal, big_fraction,
          around200, huge_range_sum, range_ends, empty_range, one_index, huge_product, nested_sums, telescoping, capture, few_values, huge_bounds, late_counter, pell, residues, mono_order, bernoulli, sum_power, square_power, factor_chain, sparse_poly, giant_coef,
          many_vars, needle, fun_huge, log_sqrt, trig_huge, fun_vars, zeta_, constants, deep_nest, power_products]: f()
if __name__ == "__main__":
    with open("raw.jsonl", "w", newline="\n") as o:
        for c in OUT: o.write(json.dumps(c) + "\n")
    n = lambda p: sum(1 for c in OUT if p(c))
    print(len(OUT), "F", n(lambda c: c["truth"] == "F"), "T", n(lambda c: c["truth"] == "T"), "huge F/T", n(lambda c: c["huge"] and c["truth"] == "F"), n(lambda c: c["huge"] and c["truth"] == "T"),
          "endless F/T", n(lambda c: c["endless"] and c["truth"] == "F"), n(lambda c: c["endless"] and c["truth"] == "T"), "families", len(CNT))
    print({k: (v, sum(1 for c in OUT if c["family"] == k and c["truth"] == "F")) for k, v in CNT.items()})
