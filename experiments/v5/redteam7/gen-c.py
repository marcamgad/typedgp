"""Deterministic generator of claims with known truth. Writes raw.jsonl (verify.py turns it into claims.jsonl).

Certificates inside `why`, read and re-checked by verify.py:
  [at x = 3, y = 1/2]     the counterexample (F), or a value the claim speaks of (T)
  [L-R = expr]            the difference of the two sides, visibly of one sign
  [tele k: G]             the sum (product) telescopes: body(k) = G(k)-G(k-1)  (G(k)/G(k-1))
  [bern u; n]             Bernoulli: (1+u)^n >= 1+n*u, u >= -1
  [undef k = r; cond]     where cond holds, a sum's body is undefined at k = r, a place inside its range
"""
import json, random, re
from fractions import Fraction as Q
from math import isqrt, gcd, factorial
import mpmath as mp
mp.mp.dps = 400
R = random.Random(9090909101)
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

B2 = [2**31, 2**32, 2**53, 2**62, 2**63, 2**64, 2**65, 2**128, 3*2**31]
WR = [2**32, 2**64, 2**63, 2**31, 7*2**32, 9*2**64, 2**66, 2**80, 2**127, 2**61, 2**54, 2**34, 11*2**64, 2**192, 2**48]
BIG = B2 + [2**66, 7*2**32, 5*2**64, 2**80, 2**127, 10**11, 99999999999, 10**13, 10**17, 10**21, 10**22, 10**33, 10**70, 10**15, 6*10**18, 2**90, 13*2**32, 2**255]
def bigE(): return R.choice(BIG) + R.choice([-9, -6, -5, -4, -2, -1, 0, 1, 4, 5, 6, 8])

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
        elif k == 2: c, t = f"{s} = {x}^{r2 if r2 != P else P+2}", 0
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
NS = [197, 199, 200, 201, 202, 204, 300, 511, 512, 900]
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

# ================================================================ second and third set: old families thinned and reshaped, then new kinds
OLD, OUT = OUT, []
R = random.Random(313131377)
SEEN = {json.loads(l)["claim"] for d in ("redteam", "redteam2") for l in open(f"../{d}/raw.jsonl")}      # nothing from the earlier sets
CNT.clear(); OPS = {"<": ">", ">": "<", "<=": ">=", ">=": "<=", "=": "=", "/=": "/="}
NAMES = ["x1", "y1", "z1", "u0", "v0", "w2", "s1", "t1", "p1", "q1", "r1", "aa", "bb", "cc", "dd", "left", "top", "rho", "tau", "mu", "nu", "eta", "phi", "psi", "chi", "xi", "zz", "gam", "bet", "lam"]
def split(c):
    pre = ""
    if c.startswith("forall"): j = c.index(". ")+2; pre, c = c[:j], c[j:]
    if " => " in c: j = c.index(" => ")+4; pre, c = pre+c[:j], c[j:]
    d = 0
    for i, ch in enumerate(c):
        d += (ch == "(")-(ch == ")")
        if d == 0:
            m = re.match(r" (=|/=|<=|>=|<|>) ", c[i:])
            if m: return pre, c[:i], m[1], c[i+len(m[0]):]
def reshape(o):
    c, why = o["claim"], o["why"]; rigid = "[bern" in why or o["family"] == "residues"
    words = set(re.findall(r"[A-Za-z][A-Za-z0-9]*", c)) - {"forall", "real", "int", "nat", "rat", "sum", "prod", "sin", "cos", "exp", "log", "sqrt", "abs", "zeta", "pi", "e"}
    words = {w for w in words if not re.fullmatch(r"e\d+", w) and re.search(rf"(?<![0-9.]){w}\b", c)}
    if words and R.random() < .6:
        new = R.sample(NAMES, len(words)) if len(words) <= len(NAMES) else sorted(words); mp_ = dict(zip(sorted(words), new)); f = lambda s: re.sub(r"\b[A-Za-z][A-Za-z0-9]*\b", lambda m: mp_.get(m[0], m[0]), s)
        c = f(c); why = re.sub(r"\[[^\]]*\]", lambda m: f(m[0]), why)
    if not rigid and R.random() < .4:
        p, a, op, b = split(c); c = f"{p}{b} {OPS[op]} {a}"; why = re.sub(r"\[L-R = ([^\]]*)\]", r"[L-R = -(\1)]", why)
    if not rigid and R.random() < .12:
        p, a, op, b = split(c); t = R.choice(["5", "2/9", "10^60", "3^50", "10^(-90)"]); c = f"{p}{a} + {t} {op} {b} + {t}"
    elif not rigid and R.random() < .08 and len(c) < 2000:
        p, a, op, b = split(c); t = R.choice(["2", "11", "7/3"]); c = f"{p}{t}*({a}) {op} {t}*({b})"; why = re.sub(r"\[L-R = ([^\]]*)\]", rf"[L-R = {t}*(\1)]", why)
    return c, why
by = {}
for o in OLD: by.setdefault(o["family"], []).append(o)
for f, l in by.items():
    n = len(l)*(66 if f.startswith("plain") else 45)//100+1; done = 0; R.shuffle(l)
    for o in l:
        if done >= n: break
        c, why = reshape(o); k = len(OUT); add(f, c, o["truth"], why, o["huge"], o["endless"]); done += len(OUT)-k
for o in OUT: o["kind"] = "old"

W2 = [2**31-1, 2**31+5, 2**32-1, 2**32+7, 2**40, 2**48+1, 2**52, 2**53+4, 2**62-1, 2**63+3, 2**64-1, 2**64+9, 2**65+2, 5*2**63, 10**11+3, 10**17+1, 10**24, 10**35+2]
def E2(): return R.choice(W2)+R.randint(-4, 6)
def pick(l): return l[R.randrange(len(l))]
def emit(f, hdr, rows, k, why, huge, endless):
    """rows: (claim, truth, point); k picks one."""
    c, t, p = (rows[k % len(rows)] + ("",))[:3]
    add(f, hdr+c, T(t), why+(f" [at {p}]" if p else ""), huge, endless)

# ---- easy, new kinds
def easy_compare():
    for i in range(125):
        a, b, c, d = [R.randint(2, 30) for _ in range(4)]; x, y = Q(a, b), Q(c, d); m, n = R.randint(2, 9), R.randint(2, 9); u, v = a**m, c**n
        cmp3 = lambda p, q_: "<" if p < q_ else ">" if p > q_ else "="
        z = [("<", x < y), (">", x > y), ("=", x == y), ("/=", x != y)][i//4 % 4]; w = [("<", u < v), (">=", u >= v), (">", u > v), ("<=", u <= v)][i//4 % 4]
        emit("easy_compare", "", [(f"{a}/{b} {z[0]} {c}/{d}", z[1]), (f"{a}^{m} {w[0]} {c}^{n}", w[1]), (f"({a} + {b})/2 {'>=' if i%8<4 else '<'} {min(a,b)}", i%8 < 4), (f"{a}/{b} + {c}/{d} = {a*d+b*c+(i%8>3)}/{b*d}", i%8 <= 3)], i, "small numbers", 0, 0)
def easy_linear():
    for i in range(125):
        a, b, s = R.randint(2, 20), R.randint(1, 40), R.randint(-15, 25); x = R.choice(NAMES); r = a*s+b; g = R.randint(1, 5)
        emit("easy_linear", f"forall {x} : {R.choice(['real', 'rat', 'int'])}. ", [(f"{a}*{x} + {b} = {r} => {x} = {q(s)}", 1, f"{x} = {s}"), (f"{a}*{x} + {b} = {r} => {x} = {q(s+g)}", 0, f"{x} = {s}"), (f"{a}*{x} + {b} > {r} => {x} > {q(s)}", 1, f"{x} = {s+1}"),
             (f"{a}*{x} + {b} >= {r} => {x} > {q(s)}", 0, f"{x} = {s}"), (f"{a}*{x} + {b} <= {r} => {x} <= {q(s)}", 1, f"{x} = {s-1}"), (f"{a}*{x} + {b} < {r} => {x} < {q(s-g-1)}", 0, f"{x} = {s-1}")], i, "solve for the variable", 0, 0)
def easy_two():
    for i in range(125):
        x, y, z = R.sample(NAMES, 3); a, b = R.randint(1, 30), R.randint(1, 30); g = R.randint(1, 9)
        emit("easy_two", f"forall {x} {y} {z} : real. ", [(f"{x} > {y} + {a}, {y} > {z} + {b} => {x} > {z} + {a+b}", 1, f"{x} = {a+b+2}, {y} = {b+1}, {z} = 0"), (f"{x} > {y} + {a}, {y} > {z} + {b} => {x} > {z} + {a+b+g}", 0, f"{x} = {a+b+Q(1,2)}, {y} = {b+Q(1,4)}, {z} = 0"),
             (f"{x} <= {a}, {y} <= {b} => {x} + {y} <= {a+b}", 1, f"{x} = 0, {y} = 0, {z} = 0"), (f"{x} <= {a}, {y} <= {b} => {x} + {y} < {a+b}", 0, f"{x} = {a}, {y} = {b}, {z} = 0"), (f"{x} >= {y} => {x} - {z} >= {y} - {z}", 1, f"{x} = {a}, {y} = 0, {z} = {b}"),
             (f"{x} >= {y} => {x}*{z} >= {y}*{z}", 0, f"{x} = {a}, {y} = 0, {z} = {-b}")], i, "add the assumptions", 0, 0)
def easy_range():
    for i in range(125):
        x = R.choice(NAMES); a, b = R.randint(-9, 9), R.randint(3, 25); n = a+b; v = lambda t: t*t-3*t; M_ = max(v(t) for t in range(a, n+1)); am = max(range(a, n+1), key=v); m = R.randint(a, n); p = 1
        for t in range(0, 4): p *= m-t
        emit("easy_range", f"forall {x} : int. {x} >= {a}, {x} <= {n} => ", [(f"{x}^2 - 3*{x} <= {M_}", 1, f"{x} = {a}"), (f"{x}^2 - 3*{x} < {M_}", 0, f"{x} = {am}"), (f"({x} - {n+1})*({x} - {a-1}) < 0", 1, f"{x} = {a}") if a > 0 else (f"({x} + {1-a})*({x} - {n+1}) < 0", 1, f"{x} = {a}"), (f"{x}^3 + {x} /= {q(m**3+m)}", 0, f"{x} = {m}"),
             (f"abs(2*{x} - {q(a+n)}) <= {b}", 1, f"{x} = {a}"), (f"abs(2*{x} - {q(a+n)}) < {b}", 0, f"{x} = {n}")], i, "a short range", 0, 0)

# ---- new kinds
def contfrac():
    for i in range(90):
        big = i % 5 > 1; n = R.randint(4, 45) if not big else R.randint(25, 55); qs = [R.choice([R.randint(1, 9), 10**9+7, R.randrange(10**15, 10**18)]) if big else R.randint(1, 9) for _ in range(n)]
        v = Q(qs[-1]); s = str(qs[-1])
        for a in reversed(qs[:-1]): v = a+1/v; s = f"{a} + 1/({s})"
        w = Q(v.numerator+R.choice([1, -1]), v.denominator); j = i//5 % 6; z = f"{v.numerator}/{v.denominator}"; o = f"{w.numerator}/{w.denominator}"
        emit("contfrac", "", [(f"{s} = {z}", 1), (f"{s} = {o}", 0), (f"{s} {'<' if v < w else '>'} {o}", 1), (f"{s} {'>=' if v < w else '<='} {o}", 0), (f"{s} >= {z}", 1), (f"{s} /= {z}", 0)], j, f"continued fraction with {n} terms", v.numerator > 10**308, 0)
def horner():
    for i in range(150):
        n = R.randint(4, 30); g = R.choice([9, 10**20, 10**350]) if n < 9 else R.choice([9, 99]); x = R.choice(NAMES); cs = [R.randint(1, g) for _ in range(n+1)]; s = str(cs[0])
        E = R.choice([1, 1, 2**32, 2**64+1]); X = x if E == 1 else f"{x}^{E}"
        for c in cs[1:]: s = f"({s})*{X} + {c}"
        j = R.randrange(n+1); alt = cs[:]; f = lambda l, sh=0: " + ".join(f"{c}*{x}^{(n-q_)*E}" if q_ < n else str(c) for q_, c in enumerate(l)); alt[j] += 1
        emit("horner", f"forall {x} : {R.choice(['real', 'rat', 'int'])}. ", [(f"{s} = {f(cs)}", 1, f"{x} = 2"), (f"{s} = {f(alt)}", 0, f"{x} = 2"), (f"{x} >= 0 => {s} >= {cs[-1]}", 1, f"{x} = 2"), (f"{x} >= 0 => {s} > {cs[-1]}", 0, f"{x} = 0")], i, f"Horner form of degree {n*E}", g > 10**300 or E > 1 and i % 4 != 3, E > 1)
def nested_prod():
    for i in range(230):
        N = R.choice([5, 40, 199, 201, 1000, 10**6, 2**31, 2**33+1, 10**15]); a, b, c = R.sample(["i", "j", "k", "row", "col", "h"], 3); x = R.choice(NAMES); tri = N*(N+1)//2; tet = N*(N+1)*(N+2)//6; w = R.choice([1, 2**32, 2**64]); B = R.choice([2, 3, 7]); u = f"{x} = {R.choice([2, 3])}"; H = f"forall {x} : real. "
        rows = [(H+f"prod({a} = 1..{N}, prod({b} = 1..{a}, {x})) = {x}^{tri}", 1, u), (H+f"prod({a} = 1..{N}, prod({b} = 1..{a}, {x})) = {x}^{tri+w}", 0, u), (f"prod({a} = 1..{N}, prod({b} = {a}..{N}, {B})) = {B}^{tri}", 1), (f"prod({a} = 1..{N}, prod({b} = {a}..{N}, {B})) = {B}^{tri-1}", 0),
                (H+f"prod({a} = 1..{N}, prod({b} = 1..{a}, prod({c} = 1..{b}, {x}))) = {x}^{tet}", 1, u), (H+f"prod({a} = 1..{N}, prod({b} = 1..{a}, prod({c} = 1..{b}, {x}))) = {x}^{tri}", 0, u), (H+f"prod({a} = 1..{N}, prod({b} = 1..{N}, {x}^2)) = {x}^{2*N*N}", 1, u), (H+f"prod({a} = 1..{N}, prod({b} = 1..{N}, {x}^2)) = {x}^{(2*N*N) % 2**32 if 2*N*N >= 2**32 else 2*N}", 0, u)]
        emit("nested_prod", "", rows, i, "the exponent is a sum of the inner lengths", tri > 1030, tri > 10**5)
def range_tower():
    for i in range(230):
        m = R.choice([3, 8, 16, 20, 31, 32, 40, 53, 63, 64, 100]); b, c = R.choice([2, 3, 10]), R.choice([2, 3, 5]); a, k = R.sample(["i", "j", "k", "s", "t"], 2); x = R.choice(NAMES); D = b**m; hi = f"prod({a} = 1..{m}, {b})"; H = f"forall {x} : real. "
        rows = [(f"prod({k} = 1..{hi}, {c}) = {c}^{D}", 1), (f"prod({k} = 1..{hi}, {c}) = {c}^{D+R.choice([1, -1, 2**32])}", 0), (f"sum({k} = 1..{hi}, 1) = {D}", 1), (f"sum({k} = 1..{hi}, {k}) = {D*(D+1)//2-1}", 0), (H+f"prod({k} = 0..{hi}, {x}) = {x}^{D+1}", 1, f"{x} = 3"), (H+f"prod({k} = 0..{hi}, {x}) = {x}^{D}", 0, f"{x} = 3"),
                (f"sum({k} = 1..prod({a} = 1..5, prod({a}2 = 1..{a}, {b})), 2) = {2*b**15}", 1), (f"sum({k} = {hi}..{b}^{m}, 1) = 0", 0), (f"sum({k} = {hi}..{b}^{m}, 1) = 1", 1), (f"prod({k} = 1..{hi}, {c}) < {c}^{D}", 0)]
        emit("range_tower", "", rows, i, f"the range ends at {b}^{m}", i % 10 in (0, 1, 4, 5, 9) and D > 1000, D > 10**4)
def alternating():
    for i in range(230):
        N = R.choice([7, 50, 199, 200, 201, 202, 10**6, 2**31, 2**32+1, 2**64, 10**30])+R.choice([0, 0, 1]); a, b = R.sample(["i", "j", "k", "h"], 2); s = f"prod({b} = 1..{a}, (-1))"; od = N % 2; v = "(-1)" if od else "0"; tr = f" [tele {a}: {s}/2]"; x = R.choice(NAMES); H = f"forall {x} : real. "
        rows = [(f"sum({a} = 1..{N}, {s}) = {v}", 1), (f"sum({a} = 1..{N}, {s}) = {'0' if od else '(-1)'}", 0), (f"sum({a} = 1..{N}, {s}) >= 0", 1-od), (f"sum({a} = 1..{N}, {s}) < 0", od), (H+f"sum({a} = 1..{N}, {x}*{s}) = {'-' if od else '0*'}{x}", 1, f"{x} = 5"), (H+f"sum({a} = 1..{N}, {x}*{s}) = {'0*' if od else '-'}{x}", 0, f"{x} = 5")]
        k = i % 6; emit("alternating", "", rows, k, "the terms cancel in pairs"+(tr if k < 4 else f" [tele {a}: {x}*{s}/2]"), 0, N > 10**4)
def geometric():
    for i in range(220):
        N = R.choice([9, 60, 199, 201, 10**4, 2**31, 2**32, 2**53, 2**63, 10**20])+R.randint(0, 3); r = R.choice([2, 3, 5, 10]); a, b = R.sample(["i", "j", "k", "h"], 2); x = R.choice(NAMES); H = f"forall {x} : real. "; p = f"prod({b} = 1..{a}, {r})"; g = f"[tele {a}: prod({b} = 1..{a} + 1, {r})/{r-1}]"; h = f"[tele {a}: prod({b} = 1..{a} + 1, {x})/({x} - 1)]"; d = f"[tele {a}: -(prod({b} = 1..{a}, 1/{r})/{r-1})]"; P = f"prod({b} = 1..{a}, {x})"
        rows = [(f"{r-1}*sum({a} = 0..{N}, {p}) = {r}^{N+1} - 1", 1, "", g), (f"{r-1}*sum({a} = 0..{N}, {p}) = {r}^{N+1}", 0, "", g), (H+f"({x} - 1)*sum({a} = 0..{N}, {P}) = {x}^{N+1} - 1", 1, f"{x} = 2", h), (H+f"({x} - 1)*sum({a} = 0..{N}, {P}) = {x}^{N+2} - 1", 0, f"{x} = 2", h),
                (f"{r-1}*sum({a} = 1..{N}, prod({b} = 1..{a}, 1/{r})) = 1 - {r}^(-{N})", 1, "", d), (f"{r-1}*sum({a} = 1..{N}, prod({b} = 1..{a}, 1/{r})) = 1", 0, "", d), (f"{r-1}*sum({a} = 1..{N}, prod({b} = 1..{a}, 1/{r})) < 1", 1, "", d), (f"{r-1}*sum({a} = 0..{N}, {p}) >= {r}^{N+1}", 0, "", g)]
        k = i % 8; c, t, pt_, ce = rows[k]; add("geometric", c, T(t), "geometric sum "+ce+(f" [at {pt_}]" if pt_ else ""), N > 1030, N > 1000)
def factorials():
    for i in range(110):
        n = R.choice([12, 30, 100, 169, 170, 171, 172, 199, 200, 201, 250]); m = R.randint(2, n-1); f = lambda z, v="k": f"prod({v} = 1..{z}, {v})"; F = factorial(n); C = F//factorial(m)//factorial(n-m); L = len(str(F)); s = R.choice([1, -1])
        rows = [(f"{f(n)}/{f(n-1)} = {n}", 1), (f"{f(n)}/{f(n-1)} = {n+s}", 0), (f"{f(n)}/({f(m)}*{f(n-m)}) = {C}", 1), (f"{f(n)}/({f(m)}*{f(n-m)}) = {C+s}", 0), (f"{f(n)} > 10^{L-1}", 1), (f"{f(n)} > 10^{L}", 0), (f"{f(n)} = {F}", 1), (f"{f(n)} = {F+10**R.randint(0, L-1)}", 0),
                (f"prod(k = 1..{m}, ({n} - k + 1)/k) = {C}", 1), (f"prod(k = 1..{m}, ({n} - k + 1)/k) = {C}/{m+1}", 0), (f"prod(k = 1..{n}, 2*k) = 2^{n}*{f(n, 'j')}", 1), (f"prod(k = 1..{n}, 2*k) = 2^{n+1}*{f(n, 'j')}", 0), (f"1/{f(n)} > 0", 1), (f"1/{f(n)} = 0", 0)]
        emit("factorials", "", rows, R.randrange(14), f"{n}! has {L} digits", n > 170 and True, 0)
def harmonic():
    for i in range(100):
        n = R.choice([4, 25, 100, 180, 199, 200, 201, 230]); a, b = R.sample(["i", "j", "k", "h"], 2); s = R.choice([2, 3, 64, 400]); H = f"sum({a} = 1..{n}, 1/{a})"; ex = f"sum({a} = 0..{n}, 1/prod({b} = 1..{a}, {b}))"; Z = f"sum({a} = 1..{n}, 1/{a}^{s})"
        rows = [(f"{ex} < e", 1), (f"{ex} = e", 0), (f"{H} > log({n+1})", 1), (f"{H} < log({n+1})", 0), (f"{H} < 1 + log({n})", 1), (f"{H} >= 1 + log({n})", 0), (f"{Z} < zeta({s})", 1), (f"{Z} = zeta({s})", 0), (f"e - {ex} < 1/prod({b} = 1..{n}, {b})", 1), (f"e - {ex} > 1/prod({b} = 1..{n}, {b})", 0), (f"{Z} > 1", 1), (f"{Z} <= 1", 0)]
        k = i % 12; emit("harmonic", "", rows, k, "a partial sum against its limit", n > 170 and k in (0, 1, 8, 9) or s == 400 and k in (6, 7, 10, 11), 0)
def squares():
    for i in range(260):
        E = R.choice([1, 2, 7, 700]) if i % 3 == 0 else E2(); x, y, z, w = R.sample(NAMES, 4); a, b = R.randint(1, 9), R.randint(1, 9); X, Y = f"{x}^{E}", f"{y}^{E}"; H2 = f"forall {x} {y} : real. "; H4 = f"forall {x} {y} {z} {w} : real. "; p2 = f"{x} = 2, {y} = 3"
        rows = [(H2+f"{x}^{2*E} + {y}^{2*E} >= 2*{X}*{Y}", 1, p2, f"({X} - {Y})^2"), (H2+f"{x}^{2*E} + {y}^{2*E} > 2*{X}*{Y}", 0, f"{x} = 2, {y} = 2", ""), (H2+f"{a*a}*{x}^{2*E} + {b*b}*{y}^{2*E} >= {2*a*b}*{X}*{Y}", 1, p2, f"({a}*{X} - {b}*{Y})^2"), (H2+f"{a*a}*{x}^{2*E} + {b*b}*{y}^{2*E} >= {2*a*b+1}*{X}*{Y}", 0, f"{x} = 1, {y} = 1" if a == b else "", ""),
                (H4+f"({x}^{2*E} + {y}^2)*({z}^2 + {w}^2) >= ({X}*{z} + {y}*{w})^2", 1, f"{x} = 2, {y} = 1, {z} = 1, {w} = 3", f"({X}*{w} - {y}*{z})^2"), (H4+f"({x}^{2*E} + {y}^2)*({z}^2 + {w}^2) > ({X}*{z} + {y}*{w})^2", 0, f"{x} = 1, {y} = 2, {z} = 1, {w} = 2", ""), (H4+f"({x}^{2*E} + {y}^2)*({z}^2 + {w}^2) = ({X}*{z} + {y}*{w})^2 + ({X}*{w} - {y}*{z})^2", 1, f"{x} = 2, {y} = 1, {z} = 1, {w} = 3", ""),
                (H2+f"{x}^{2*E} + {y}^{2*E} <= ({X} + {Y})^2", 0, f"{x} = 2, {y} = -3" if E % 2 else "", "")]
        c, t, p, l = rows[i % 8]
        if p: add("squares", c, T(t), "a sum of squares"+(f" [L-R = {l}]" if l else "")+f" [at {p}]", E > 600 and i % 8 not in (3, 5), E > 10**6)
def absolutes():
    for i in range(230):
        x, y = R.sample(NAMES, 2); A = R.choice(["3", "10^20", "10^400", f"10^{E2()}", f"2^{E2()}"]); H = f"forall {x} {y} : real. "; H1 = f"forall {x} : real. "; g = len(A) > 6
        rows = [(H+f"abs({x} + {A}*{y}) <= abs({x}) + abs({A}*{y})", 1, f"{x} = 1, {y} = -2"), (H+f"abs({x} + {A}*{y}) = abs({x}) + abs({A}*{y})", 0, f"{x} = 1, {y} = -2"), (H1+f"abs({x} - {A}) + abs({x}) >= {A}", 1, f"{x} = 1"), (H1+f"abs({x} - {A}) + abs({x}) > {A}", 0, f"{x} = 1"),
                (H+f"({x} + {y} + abs({x} - {y}))/2 + {A} >= {x} + {A}", 1, f"{x} = 1, {y} = 5"), (H+f"({x} + {y} + abs({x} - {y}))/2 + {A} > {x} + {A}", 0, f"{x} = 5, {y} = 1"), (H1+f"abs({x} + {A}) - abs({x}) <= {A}", 1, f"{x} = -1"), (H1+f"abs({x} + {A}) - abs({x}) < {A}", 0, f"{x} = 2")]
        emit("absolutes", "", rows, i, "triangle inequality", A != "3" and A != "10^20", g and A != "10^400")
def divisibility():
    for i in range(230):
        m = R.choice([3, 5, 7, 9, 11, 13, 17, 31, 47, 61, 97, 127, 641, 1093]); b = R.choice([z for z in (2, 3, 5, 6, 10) if z % m]); E = R.choice([32, 100, 1200, 2000]) if i % 3 == 0 else E2(); r = pow(b, E, m); k = R.choice(NAMES); n, l = R.sample(["n", "l", "j"], 2); H = f"forall {k} : int. "; r2 = (r+R.randint(1, m-1)) % m
        rows = [(H+f"{m}*{k} + {r2} /= {b}^{E}", 1, f"{k} = 1"), (H+f"{m}*{k} + {r} /= {b}^{E}", 0, f"{k} = ({b}^{E} - {r})/{m}"), (H+f"{b}^{E} - {m}*{k} /= {r2}", 1, f"{k} = 4"), (H+f"{b}^{E} - {m}*{k} /= {r}", 0, f"{k} = ({b}^{E} - {r})/{m}"), (f"forall {k} : real. {m}*{k} + {r2} /= {b}^{E}", 0, f"{k} = ({b}^{E} - {r2})/{m}")]
        emit("divisibility", "", rows, R.choice([0, 0, 0, 1, 2, 2, 3, 4]), f"{b}^{E} leaves {r} modulo {m}", E > 1030, E > 10**6)
def famous_powers():
    P = [([27, 84, 110, 133], 144, 5), ([95800, 217519, 414560], 422481, 4), ([2682440, 15365639, 18796760], 20615673, 4), ([3, 4, 5], 6, 3), ([1, 6, 8], 9, 3), ([30, 120, 272, 315], 353, 4), ([19, 43, 46, 47, 67], 72, 5), ([127, 258, 266, 413, 430, 439, 525], 568, 7), ([20, 21], 29, 2), ([119, 120], 169, 2)]
    N_ = [(1782, 1841, 1922, 12), (3987, 4365, 4472, 12), (6, 8, 9, 3), (71, 138, 144, 3), (135, 235, 249, 3), (13, 16, 17, 5), (4, 5, 6, 3)]
    for i in range(100):
        s = R.choice([1, R.randint(2, 99), 10**R.choice([3, 30, 110, 320])+R.randint(1, 9)]); j = i % 6; vs = R.sample(NAMES, 9)
        if j < 4:
            a, c, n = R.choice(P); a = [z*s for z in a]; c *= s; R.shuffle(a); l = " + ".join(f"{z}^{n}" for z in a); v = vs[:len(a)]; w = vs[8]; S_ = " + ".join(f"{z}^{n}" for z in v)
            rows = [(f"{l} = {c}^{n}", 1), (f"{l} /= {c}^{n}", 0), (f"{l} = {c+1}^{n}", 0), (f"forall {' '.join(v)} {w} : nat. "+", ".join(f"{z} >= {t}" for z, t in zip(v, a))+f" => {S_} /= {w}^{n}", 0, ", ".join(f"{z} = {t}" for z, t in zip(v, a))+f", {w} = {c}")]
            if j == 2 and R.random() < .7: rows[2] = (f"{l} < {c+1}^{n}", 1)
            emit("famous_powers", "", rows, j, "equal sums of like powers", c**n > 10**308, 0)
        else:
            a, b, c, n = R.choice(N_); L, M2 = a**n+b**n, c**n; op = "<" if L < M2 else ">"; f = R.choice([1, s]); z = f"{a*f}^{n} + {b*f}^{n}"
            emit("famous_powers", "", [(f"{z} {op} {c*f}^{n}", 1), (f"{z} = {c*f}^{n}", 0)], j, "a near miss of Fermat's equation", M2*f**n > 10**308, 0)
def vanishing():
    for i in range(90):
        m = R.choice([4, 12, 40, 100, 150, 180, 199, 200, 230]); x = R.choice(NAMES); k = R.choice(["k", "i", "h"]); V = f"prod({k} = 0..{m}, {x} - {k})"; H = f"forall {x} : nat. "; c = R.randint(1, 9); po = f"{c}*{x}^2 + {x}"
        rows = [(H+f"{x} <= {m} => {V} = 0", 1, f"{x} = 3"), (H+f"{V} = 0", 0, f"{x} = {m+1}"), (H+f"{x} <= {m} => {po} + {V} = {po}", 1, f"{x} = 2"), (H+f"{po} + {V} = {po}", 0, f"{x} = {m+1}"), (H+f"{V} >= 0", 1, f"{x} = 2"), (f"forall {x} : int. {V} >= 0", 0, f"{x} = -1") if m % 2 == 0 else (f"forall {x} : int. {V} <= 0", 0, f"{x} = -1"), (H+f"{x} <= {m+1} => {V} = 0", 0, f"{x} = {m+1}")]
        emit("vanishing", "", rows, i, f"zero at 0..{m} and nowhere else", m > 170 and i % 7 not in (0, 2), 0)
def binomial_exp():
    for i in range(130):
        n = R.randint(5, 34); a = R.choice([1, 2, 3, 10**12, 10**60]); a = a if n < 12 else R.choice([1, 2]); x = R.choice(NAMES); E = R.choice([1, 1, 2**31, 2**63+1]); cs = [mp_comb(n, j)*a**(n-j) for j in range(n+1)]; alt = cs[:]; j = R.randrange(n+1); alt[j] += R.choice([1, -1]); f = lambda l: " + ".join(f"{c}*{x}^{q_*E}" if q_ else str(c) for q_, c in enumerate(l)); L = f"({x}^{E} + {a})^{n}"
        big = max(cs) > 10**308 or E > 1
        emit("binomial_exp", f"forall {x} : {R.choice(['real', 'rat'])}. ", [(f"{L} = {f(cs)}", 1, f"{x} = 3"), (f"{L} = {f(alt)}", 0, f"{x} = 3"), (f"{x} >= 0 => {L} >= {cs[0]} + {cs[1]}*{x}^{E}", 1, f"{x} = 3"), (f"{x} >= 0 => {L} > {cs[0]} + {cs[1]}*{x}^{E}", 0, f"{x} = 0")], i, "binomial coefficients", big and i % 4 != 3, E > 1)
def linear_system():
    for i in range(230):
        x, y, z = R.sample(NAMES, 3); g = R.choice([("9", 0, 0), ("10^40", 0, 0), ("10^400", 1, 0)]+[(f"10^{E2()}", 1, 1)]*3); A = g[0]; H = f"forall {x} {y} : {R.choice(['real', 'real', 'int']) if not g[2] else 'real'}. "; H3 = f"forall {x} {y} {z} : real. "; d = R.randint(1, 40); a, b = R.randint(2, 9), R.randint(2, 9)
        at = f"{x} = {A} + {d}, {y} = {A} - {d}"; s = f"{x} + {y} = 2*{A}, {x} - {y} = {2*d}"
        rows = [(H+f"{s} => {x} = {A} + {d}", 1, at), (H+f"{s} => {x} = {A} + {d+1}", 0, at), (H+f"{s} => {a}*{x} + {b}*{y} = {a+b}*{A} + {(a-b)*d}", 1, at), (H+f"{s} => {y} >= {A}", 0, at), (H+f"{s} => {y} < {A}", 1, at), (H+f"{s} => {x} /= {A} + {d}", 0, at),
                (H3+f"{x} + {y} = {A}, {y} + {z} = {A}, {z} + {x} = {A} => {x} = {A}/2", 1, f"{x} = {A}/2, {y} = {A}/2, {z} = {A}/2"), (H3+f"{x} + {y} = {A}, {y} + {z} = {A}, {z} + {x} = {A} => {x} + {y} + {z} = {A}", 0, f"{x} = {A}/2, {y} = {A}/2, {z} = {A}/2"), (H3+f"{x} + {y} = {A}, {y} + {z} = {A} => {x} = {z}", 1, f"{x} = 1, {y} = {A} - 1, {z} = 1"), (H3+f"{x} + {y} = {A}, {y} + {z} = {A} => {x} = {y}", 0, f"{x} = 1, {y} = {A} - 1, {z} = 1")]
        emit("linear_system", "", rows, i, "solve the equations", g[1], g[2])
def squaring_chain():
    for i in range(210):
        n = R.choice([4, 9, 12, 20, 33, 40, 55, 64, 65, 66]); m = R.choice([2, 2, 3, 4, 10]); v = R.choice(["x", "a", "c", "step"]); V = [f"{v}{j}" for j in range(n)]; rel = [f"{V[j+1]} = {V[j]}^{m}" for j in range(n-1)]; b = R.choice([2, 3, 7]); P = m**(n-1); D = f"forall {' '.join(V)} : real. "; at = f"{V[0]} = {b}, "+", ".join(f"{V[j]} = {b}^{m**j}" for j in range(1, n))
        if R.random() < .5: R.shuffle(rel)
        a = ", ".join(rel)
        rows = [(f"{a} => {V[-1]} = {V[0]}^{P}", 1), (f"{a} => {V[-1]} = {V[0]}^{P+R.choice([1, -1])}", 0), (f"{V[0]} = {b}, {a} => {V[-1]} = {b}^{P}", 1), (f"{V[0]} = {b}, {a} => {V[-1]} < {b}^{P}", 0), (f"{a} => {V[-1]}*{V[-2]} = {V[0]}^{P+P//m}", 1), (f"{a} => {V[-1]} = {V[0]}^{m*(n-1)}", 0)]
        c, t = rows[i % 6]; add("squaring_chain", D+c, T(t), f"substitute {n-1} times, exponent {m}^{n-1} [at {at}]", P > 1030, P > 10**5)
def linear_chain():
    for i in range(130):
        n = R.choice([5, 15, 40, 60, 90]); v = R.choice(["x", "f", "u"]); V = [f"{v}{j}" for j in range(n)]; D = f"forall {' '.join(V)} : {R.choice(['real', 'nat', 'int'])}. "; k = i % 6; vals = [R.randint(1, 9), R.randint(1, 9)]
        if k < 3:
            rel = [f"{V[j+2]} = {V[j+1]} + {V[j]}" for j in range(n-2)]; F = [0, 1]
            while len(F) < n+2: F.append(F[-1]+F[-2])
            for j in range(n-2): vals.append(vals[-1]+vals[-2])
            e = f"{F[n-2]}*{V[0]} + {F[n-1]}*{V[1]}"; c, t = [(f"{V[-1]} = {e}", 1), (f"{V[-1]} = {e} + 1", 0), (f"{V[-1]} = {F[n-1]}*{V[0]} + {F[n]}*{V[1]}", 0)][k]
        else:
            r, d = R.choice([2, 3, 10**6, 10**9]), R.randint(1, 9); rel = [f"{V[j+1]} = {r}*{V[j]} + {d}" for j in range(n-1)]; vals = vals[:1]
            for j in range(n-1): vals.append(r*vals[-1]+d)
            G = d*(r**(n-1)-1)//(r-1); e = f"{r}^{n-1}*{V[0]} + "; c, t = [(f"{V[-1]} = {e}{G}", 1), (f"{V[-1]} = {e}{G+1}", 0), (f"{V[-1]} - {G} = {r}^{n-1}*{V[0]}", 1)][k-3]
        R.shuffle(rel); add("linear_chain", D+", ".join(rel)+" => "+c, T(t), f"a recurrence of {n} steps [at {', '.join(f'{a} = {b}' for a, b in zip(V, vals))}]", vals[-1] > 10**308, 0)
def radicals():
    for i in range(140):
        n = R.choice([5, 12, 30, 60, 100, 200, 400]) if i % 6 < 3 else R.choice([4, 10, 20, 33, 64, 120, 400]); s = "sqrt(2"+" + sqrt(2"*(n-1)+")"*n; it = lambda z, n: "sqrt("*n+z+")"*n; b = R.choice([2, 3, 5]); m = min(n, 120); x = R.choice(NAMES); k = i % 12
        c, t, p, h, e = [(f"{s} < 2", 1, "", 0, 0), (f"{s} = 2", 0, "", 0, 0), (f"{s} >= 2", 0, "", 0, 0), (f"{it(str(b), n)} > 1", 1, "", 0, 0), (f"{it(str(b), n)} = 1", 0, "", 0, 0), (f"{it(f'{b}^{2**m}', m)} = {b}", 1, "", m > 10, m > 20), (f"{it(f'{b}^{2**m}', m)} = {b+1}", 0, "", m > 10, m > 20), (f"({it(str(b), m)})^{2**m} = {b}", 1, "", 0, m > 20), (f"({it(str(b), m)})^{2**m+1} = {b}", 0, "", 0, m > 20),
                         (f"forall {x} : real. ({it(x, m)})^{2**m} = {x}", 1, f"{x} = 5", 0, m > 20), (f"forall {x} : real. ({it(x, m)})^{2**m} = {x} + 1", 0, f"{x} = 5", 0, m > 20), (f"forall {x} : real. {x} > 1 => {it(x, m)} > 1", 1, f"{x} = 5", 0, 0)][k]
        add("radicals", c, T(t), f"{n} square roots"+(f" [at {p}]" if p else ""), h, e)
def explog_sum():
    for i in range(140):
        n = R.choice([6, 20, 60, 150, 199, 200, 201, 220]); k = R.choice(["k", "i", "j"]); x = R.choice(NAMES); tri = n*(n+1)//2; H = f"forall {x} : real. "; E = R.choice([3, 2**32, 2**64+1]); pr = f"prod({k} = 1..{n}, {k})"
        rows = [(f"prod({k} = 1..{n}, exp({k})) = exp({tri})", 1), (f"prod({k} = 1..{n}, exp({k})) = exp({tri+1})", 0), (f"sum({k} = 1..{n}, log({k})) = log({pr})", 1), (f"sum({k} = 1..{n}, log({k})) = log({pr} + 1)", 0), (H+f"prod({k} = 1..{n}, exp({k}*{x})) = exp({tri}*{x})", 1, f"{x} = 1"), (H+f"prod({k} = 1..{n}, exp({k}*{x})) = exp({tri-1}*{x})", 0, f"{x} = 1"),
                (H+f"prod({k} = 1..{n}, exp({x})^{E}) = exp({n*E}*{x})", 1, f"{x} = 1"), (H+f"prod({k} = 1..{n}, exp({x})^{E}) = exp({n*E+1}*{x})", 0, f"{x} = 1"), (H+f"{x} > 0 => sum({k} = 1..{n}, log({x}^{E})) = {n*E}*log({x})", 1, f"{x} = 2"), (H+f"{x} > 0 => sum({k} = 1..{n}, log({x}^{E})) = {n*E+1}*log({x})", 0, f"{x} = 2")]
        z = i % 10; emit("explog_sum", "", rows, z, "exp turns sums into products", (z in (0, 1, 4, 5) and tri > 710) or z == 2 and n > 170 or z > 5 and E > 3, z > 5 and E > 3)
def trig_pi():
    for i in range(120):
        N = R.choice([3, 10**6, 2**31, 2**53, 2**63, 2**64, 10**30, 10**400])+R.randint(0, 9); od = N % 2; c = "(-1)" if od else "1"; o = "1" if od else "(-1)"; h = {0: ("0", "1"), 1: ("1", "0"), 2: ("0", "(-1)"), 3: ("(-1)", "0")}[N % 4]; x = R.choice(NAMES)
        rows = [(f"cos({N}*pi) = {c}", 1), (f"cos({N}*pi) = {o}", 0), (f"sin({N}*pi) = 0", 1), (f"sin({N}*pi) > 0", 0), (f"sin({N}*pi/2) = {h[0]}", 1), (f"sin({N}*pi/2) = {'(-1)' if h[0] != '(-1)' else '1'}", 0), (f"cos({N}*pi/2) = {h[1]}", 1), (f"cos({N}*pi/2) /= {h[1]}", 0), (f"cos({N}*pi)*cos({N+1}*pi) = -1", 1), (f"cos({N}*pi) + cos({N+1}*pi) > 0", 0)]
        emit("trig_pi", "", rows, i, f"the multiple of pi is {N % 4} modulo 4", N > 10**300, 0)
def discriminant():
    for i in range(110):
        g = R.choice([10**2, 10**9, 2**53, 2**64, 10**160, 10**330]); A = R.randrange(g, 3*g); a = R.randint(1, 9); x = R.choice(NAMES); H = f"forall {x} : real. "; I = f"forall {x} : int. "; b = 2*a*A; c0 = a*A*A; e = R.choice(["1", "1/10^40", "1/10^400"]); od = 2*A+1
        rows = [(H+f"{a}*{x}^2 - {b}*{x} + {c0} + {e} > 0", 1, f"{x} = 1"), (H+f"{a}*{x}^2 - {b}*{x} + {c0} > 0", 0, f"{x} = {A}"), (H+f"{a}*{x}^2 - {b}*{x} + {c0} >= {e}", 0, f"{x} = {A}"), (I+f"{x}^2 - {od}*{x} + {A*(A+1)} >= 0", 1, f"{x} = 1"), (H+f"{x}^2 - {od}*{x} + {A*(A+1)} >= 0", 0, f"{x} = {od}/2"), (I+f"{x}^2 - {od}*{x} + {A*(A+1)} > 0", 0, f"{x} = {A+1}"), (H+f"{b}*{x} - {a}*{x}^2 <= {c0}", 1, f"{x} = 1"), (H+f"{b}*{x} - {a}*{x}^2 < {c0}", 0, f"{x} = {A}")]
        emit("discriminant", "", rows, i, "the vertex of the parabola", c0 > 10**308 or "400" in e and i % 8 in (0, 2), 0)
def golden():
    for i in range(100):
        n = R.choice([20, 60, 200, 500, 760, 900, 1200])+R.randint(0, 9); F = [0, 1]
        while len(F) < n+2: F.append(F[-1]+F[-2])
        a, b = F[n+1], F[n]; g = "(1 + sqrt(5))/2"; up = Q(a, b)**2-Q(a, b)-1 > 0; r = f"{a}/{b}"; D = R.choice([2, 3, 7, 13]); a0 = isqrt(D); m, d, z = 0, 1, a0; p0, p1, q0, q1 = 1, a0, 0, 1
        for _ in range(n//3):
            m = d*z-m; d = (D-m*m)//d; z = (a0+m)//d; p0, p1, q0, q1 = p1, z*p1+p0, q1, z*q1+q0
        u2 = p1*p1 > D*q1*q1; s = f"{p1}/{q1}"
        rows = [(f"{r} {'>' if up else '<'} {g}", 1), (f"{r} {'<' if up else '>'} {g}", 0), (f"{r} = {g}", 0), (f"{a}^2 - {a}*{b} - {b}^2 = {a*a-a*b-b*b}", 1), (f"{s} {'>' if u2 else '<'} sqrt({D})", 1), (f"{s} {'<=' if u2 else '>='} sqrt({D})", 0), (f"{p1}^2 - {D}*{q1}^2 = {q(p1*p1-D*q1*q1)}", 1), (f"{p1}^2 = {D}*{q1}^2", 0)]
        emit("golden", "", rows, i, "a convergent of a quadratic irrational", a*a > 10**308 if i % 8 < 4 else p1*p1 > 10**308, 0)
def noise():
    for i in range(250):
        x = R.choice(NAMES); L = [f"{x}^{2*E2()} >= 0", f"{x} < 10^{E2()}", f"{x} > -(3^{E2()})", f"{x} /= 2^{E2()}", f"({x}^2 + 1)^{E2()} > 0", f"{x} + 10^(-{E2()}) > {x}", f"prod(k = 1..{E2()}, {x}^2 + 1) > 0", f"((({x}^64)^64)^64)^64 >= 0"]; ns = R.sample(L, R.randint(2, 6)); a = R.randint(2, 30)
        core, con, t, p = [(f"{x} > {a}", f"{x}^2 > {a*a}", 1, a+1), (f"{x} > {a}", f"{x}^2 > {a*a+1}", 0, f"{a} + 1/{10*a}"), (f"{x} >= {a}", f"{a}*{x} >= {a*a}", 1, a), (f"{x} >= {a}", f"{x} > {a}", 0, a), (f"{x} <= {a}", f"{x} <= {a+1}", 1, 0), (f"{x} <= {a}", f"{x}^2 <= {a*a}", 0, -a-1), (None, f"({x} + {a})*({x} - {a}) = {x}^2 - {a*a}", 1, 1), (None, f"({x} + {a})^2 = {x}^2 + {a*a}", 0, 1)][i % 8]
        if core: ns.insert(R.randint(0, len(ns)), core)
        add("noise", f"forall {x} : real. {', '.join(ns)} => {con}", T(t), f"the giant assumptions say nothing [at {x} = {p}]", 1, 1)
def swap_sums():
    for i in range(230):
        n = R.choice([6, 40, 199, 201, 10**5, 2**31, 2**32+1, 2**64, 10**25, 10**160]); a, b = R.sample(["i", "j", "k", "row", "col"], 2); c = R.randint(2, 9); f, v = R.choice([(f"{a}", lambda n: n*(n+1)//2+(n-1)*n*(n+1)//3), (f"{b}", lambda n: n*(n+1)*(n+2)//6), (f"{c}", lambda n: c*n*(n+1)//2)]); V = v(n); lo = f"sum({a} = 1..{n}, sum({b} = 1..{a}, {f}))"; hi = f"sum({b} = 1..{n}, sum({a} = {b}..{n}, {f}))"; d = R.choice([1, -1, 2**64])
        rows = [(f"{lo} = {hi}", 1), (f"{lo} = {hi} + 1", 0), (f"{hi} = {V}", 1), (f"{hi} = {V+d}", 0), (f"{lo} >= {V}", 1), (f"{lo} > {V}", 0)]
        emit("swap_sums", "", rows, i, "the same pairs summed in another order", n > 10**150, n > 1000)
from math import comb as mp_comb
NEW = [easy_compare, easy_linear, easy_two, easy_range, contfrac, horner, nested_prod, range_tower, alternating, geometric, factorials, harmonic, squares, absolutes, divisibility, famous_powers, vanishing, binomial_exp, linear_system, squaring_chain, linear_chain, radicals, explog_sum, trig_pi, discriminant, golden, noise, swap_sums]
NEWN = [f.__name__ for f in NEW]
OLDPART = OUT; OUT = []
for f in NEW: f()
by = {}
for o in OUT: by.setdefault(o["family"], []).append(o)
OUT = OLDPART
for f, l in by.items():
    R.shuffle(l); l = l[:len(l)*(75 if f.startswith("easy") else 17)//100]
    for j, o in enumerate(l): OUT.append({**o, "id": f"{f}-{j+1:03d}"})
OLDNAMES = {o["family"] for o in OUT}

# ================================================================ third set: every place a term can stand, with every kind of value
R = random.Random(550055007)
from math import comb
NAMES = ["n", "m", "x", "y", "z", "t", "size", "len", "last", "x7", "n0", "m2", "r", "w", "top", "q3", "ell", "beta", "zeta1", "kk"]
IDX = ["k", "i", "j", "h", "idx", "s", "p", "col"]
def GE(): return R.choice(W2 + [10**20, 10**40, 7*10**22, 2**200]) + R.randint(-5, 7)       # an exponent beyond any machine word
def giant():
    """(text, whole number of digits known?) an enormous whole number"""
    return R.choice([f"10^{R.randint(320, 2400)}", f"10^{GE()}", f"2^{GE()}", f"3^{GE()}", f"(5*7^{GE()})", f"10^{GE()}", f"2^{R.randint(1100, 60000)}"])
def tiny(): return R.choice([f"10^(-{R.randint(320, 2400)})", f"10^(-{GE()})", f"2^(-{GE()})", f"(3/10^{GE()})", f"(1/7)^{GE()}"])
def far(t): return any(len(d) > 6 for d in re.findall(r"\^\(?-?(\d+)", t))
def quota(name, n, make, tries=60):
    """Ask make() for (claim, truth, why) until n true and n false ones are kept."""
    have = {True: 0, False: 0}
    for _ in range(n*tries):
        if min(have.values()) >= n: break
        r = make()
        if r is None: continue
        c, t, w = r
        if have[bool(t)] >= n: continue
        c, w = (re.sub(r"([A-Za-z0-9]+\^(?:\d+|\(-?\d+\)))\^", r"(\1)^", z) for z in (c, w))      # a^b^c is not in the language
        k = len(OUT); add(name, c, T(t), w, len(re.findall(r"\d{309}", c)) > 0, far(c)); have[bool(t)] += len(OUT)-k
def dress(c, p=.35):
    """Multiply both sides by an enormous or a tiny number, or add an enormous one to both."""
    if R.random() > p: return c
    pre, a, op, b = split(c); g = R.choice([giant, giant, tiny])()
    return pre+R.choice([f"{g}*({a}) {op} {g}*({b})", f"{a} + {g} {op} {b} + {g}", f"({a})*{g} {op} ({b})*{g}"])
SSM = {}
def SS(j, n):
    if (j, n) not in SSM: SSM[j, n] = SS_(j, n)
    return SSM[j, n]
def SS_(j, n):     # 1^j + ... + n^j as a polynomial in n (also for n < 0)
    n = Q(n); return [n, n*(n+1)/2, n*(n+1)*(2*n+1)/6, n*n*(n+1)**2/4][j]
def ST(j, t):
    h = t if re.fullmatch(r"\w+", t) else f"({t})"
    return [h, f"{h}*({h} + 1)/2", f"{h}*({h} + 1)*(2*{h} + 1)/6", f"{h}^2*({h} + 1)^2/4"][j]
BOD = [([1], lambda k: "1"), ([0, 1], lambda k: k), ([1, 2], lambda k: f"2*{k} + 1"), ([0, 0, 1], lambda k: f"{k}^2"), ([0, 0, 0, 1], lambda k: f"{k}^3"), ([4], lambda k: "4"), ([Q(1, 3)], lambda k: "1/3"), ([0, Q(-5, 2)], lambda k: f"-(5/2)*{k}"),
       ([-1, 0, 3], lambda k: f"3*{k}^2 - 1"), ([Q(-1, 2)], lambda k: "-(1/2)"), ([2, -3], lambda k: f"2 - 3*{k}")]
def FP(c, h): return sum(Q(a)*SS(j, h) for j, a in enumerate(c))
def FT(c, t): return " + ".join(ST(j, t) if a == 1 else f"{q(a)}*{ST(j, t)}" for j, a in enumerate(c) if a)
def real_sum(c, lo, hi): return Q(0) if hi < lo else FP(c, hi)-FP(c, lo-1)
def pts(dom):
    r = [Q(a) for a in range(0 if dom == "nat" else -45, 46)]
    return r + ([Q(a, 2) for a in range(-13, 14, 2)] if dom in ("rat", "real") else [])
HOLD = {"=": lambda a, b: a == b, "/=": lambda a, b: a != b, "<": lambda a, b: a < b, "<=": lambda a, b: a <= b, ">": lambda a, b: a > b, ">=": lambda a, b: a >= b}
def scan(dom, assume, val):
    """val(x) -> None (undefined) or True/False. Returns truth and the point to name."""
    good, bad = [], []
    for x in pts(dom):
        if assume(x):
            v = val(x)
            if v is not None: (good if v else bad).append(x)
    if bad: return False, min(bad, key=lambda x: (abs(x), x < 0))
    if len(good) > 2: return True, sorted(good, key=abs)[2]
    return None, None
ASSU = [("", lambda x: True)]*3 + [("{x} >= 0 => ", lambda x: x >= 0), ("{x} >= 1 => ", lambda x: x >= 1), ("{x} >= -1 => ", lambda x: x >= -1), ("{x} >= -2 => ", lambda x: x >= -2), ("{x} > -3 => ", lambda x: x > -3), ("{x} >= -7 => ", lambda x: x >= -7), ("{x} <= 4 => ", lambda x: x <= 4), ("{x} <= 0 => ", lambda x: x <= 0), ("{x} >= 4 => ", lambda x: x >= 4), ("{x} /= 3 => ", lambda x: x != 3)]
def ask(x): t, f = R.choice(ASSU); return t.replace("{x}", x), f
def one_limit(lims):
    """sum(k = lo..hi, body) against the polynomial that is right when the range is not short of ends."""
    def make():
        dom = R.choice(["nat", "int", "int", "rat", "real", "nat"]); x = R.choice(NAMES); k = R.choice([i for i in IDX if i != x]); (lt_, lf), (ht, hf) = lims(x); c, b = R.choice(BOD); a, af = ask(x)
        op = R.choice(["=", "=", "=", "=", ">=", "<=", "/="]); e = R.choice([0, 0, 0, 0, 1, Q(-1, 2)])
        def val(v):
            l, h = lf(v), hf(v)
            if l.denominator != 1 or h.denominator != 1: return None
            return HOLD[op](real_sum(c, l, h), FP(c, h)-FP(c, l-1)+e)
        t, p = scan(dom, af, val)
        if t is None: return
        lm = (lambda z: str(int(z)-1) if re.fullmatch(r"-?\d+", z) else f"{z} - 1")(lt_); L = FT(c, lm); lit = re.fullmatch(r"-?\d+", lm)
        r = FT(c, ht) + (f" - ({L})" if not lit else f" - {q(FP(c, int(lm)))}" if FP(c, int(lm)) else "") + (f" + {q(e)}" if e else "")
        return dress(f"forall {x} : {dom}. {a}sum({k} = {lt_}..{ht}, {b(k)}) {op} {r}"), t, f"the formula fails where the range is short of ends [at {x} = {p}]"
    return make
cst = lambda a: (str(a), lambda v, a=Q(a): a)
quota("limit_upper", 125, one_limit(lambda x: (cst(R.choice([1, 1, 1, 0, -3, 5, 2, 17, -40])), (x, lambda v: v))))
quota("limit_lower", 125, one_limit(lambda x: ((x, lambda v: v), cst(R.choice([1, 10, 0, -3, 13, 5, 20, -15])))))
LX = [lambda x: (f"2*{x}", lambda v: 2*v), lambda x: (f"{x}^2", lambda v: v*v), lambda x: (f"{x} + 5", lambda v: v+5), lambda x: (f"{x} - 3", lambda v: v-3), lambda x: (f"-{x}", lambda v: -v), lambda x: (f"{x}/2", lambda v: v/2), lambda x: (f"3*{x} - 1", lambda v: 3*v-1), lambda x: (f"{x}^2 - {x}", lambda v: v*v-v),
      lambda x: (f"abs({x})", abs), lambda x: (f"{x}/3 + 1", lambda v: v/3+1), lambda x: (f"{x} + 1/2", lambda v: v+Q(1, 2)), lambda x: (f"{x}*({x} + 1)/2", lambda v: v*(v+1)/2), lambda x: (f"{x} - 10^(-400)*10^400", lambda v: v-1), lambda x: (f"{x}*sqrt(4)", lambda v: 2*v), lambda x: (f"sqrt({x}^2)", abs),
      lambda x: (f"({x}/2)^2", lambda v: v*v/4), lambda x: (f"{x} + sin(pi/2)", lambda v: v+1), lambda x: (f"log(exp({x}))", lambda v: v), lambda x: (f"{x}*zeta(0)", lambda v: -v/2), lambda x: (f"{x} + cos(pi)", lambda v: v-1), lambda x: (f"5 - {x}", lambda v: 5-v), lambda x: (f"{x}^3", lambda v: v**3)]
quota("limit_expression", 145, one_limit(lambda x: (lambda f: (f, cst(R.choice([3, 12, 0]))) if R.random() < .25 else (cst(R.choice([1, 1, 0, -2, 4])), f))(R.choice(LX)(x))))
def two(x):
    f = R.choice(LX+[lambda x: (x, lambda v: v)]*6)(x); d = R.choice([0, 1, 2, 5, -1, -2, 7]); m = R.choice([1, 1, 2, -1])
    return f, (f"{m}*({f[0]}) + {q(d)}" if m != 1 else f"{f[0]} + {q(d)}", lambda v: m*f[1](v)+d)
quota("limit_both_ends", 120, one_limit(two))
def big_limit():
    x = R.choice(NAMES); k = R.choice([i for i in IDX if i != x]); G = giant(); dom = R.choice(["int", "nat", "real", "rat"]); H = f"forall {x} : {dom}. "; ng = dom != "nat"
    S = lambda l, h, b="1", o="sum": f"{o}({k} = {l}..{h}, {b})"
    c, t, p = R.choice([(f"{S(x, f'{x} + {G}')} = {G} + 1", 1, 2), (f"{S(x, f'{x} + {G}')} = {G}", 0, 2), (f"{S(f'{x} + 1', f'{x} + {G}', k)} = {G}*{x} + {G}*({G} + 1)/2", 1, 3), (f"{S(f'{x} + 1', f'{x} + {G}', k)} = {G}*{x} + {G}*({G} - 1)/2", 0, 3), (f"{S(f'{x} - {G}', f'{x} + {G}', k)} = (2*{G} + 1)*{x}", 1, 4), (f"{S(f'{x} - {G}', f'{x} + {G}', k)} = 2*{G}*{x}", 0, 4),
        (f"{S(f'{x} + {G}', x, k)} = 0", 1, 5), (f"{S(f'{x} + {G}', x, k, 'prod')} = 1", 1, 5), (f"{S(f'{x} + {G}', x, k, 'prod')} = 0", 0, 5), (f"{S(x, G)} = {G} - {x} + 1", 0, f"{G} + 2"), (f"{x} <= {G} => {S(x, G)} = {G} - {x} + 1", 1, 1), (f"{x} <= {G} + 2 => {S(x, G)} = {G} - {x} + 1", 0, f"{G} + 2"), (f"{S(f'-{G}', x)} = {x} + {G} + 1", not ng, f"-{G} - 2" if ng else 3),
        (f"{S(1, f'{G}*{x}')} = {G}*{x}", not ng, -1 if ng else 2), (f"{x} >= 0 => {S(1, f'{G}*{x}', k)} = {G}*{x}*({G}*{x} + 1)/2", 1, 2), (f"{S(x, f'{x} + {G}', f'{k} - {x}', 'prod')} = 0", 1, 2), (f"{S(x, f'{x} + {G}', f'{k} - {x}', 'prod')} > 0", 0, 2), (f"{x} >= {G} => {S(1, x)} >= {G}", 1, G), (f"{x} >= {G} => {S(1, x)} > {G}", 0, G), (f"{x} >= 0 => {S(0, x, G)} = {G}*{x} + {G}", 1, 2), (f"{x} >= 0 => {S(0, x, G)} = {G}*{x}", 0, 2),
        (f"{S(G, f'{G} + 3', f'{x}*{k}')} = (4*{G} + 6)*{x}", 1, 2), (f"{S(G, f'{G} + 3', f'{x}*{k}')} = 4*{G}*{x}", 0, 2)])
    return H+c, t, f"a window of enormous length or far away [at {x} = {p}]"
quota("limit_window", 140, big_limit)
def closed_giant():
    k = R.choice(IDX); G = giant(); A = R.randint(2, 9); S = lambda l, h, b="1", o="sum": f"{o}({k} = {l}..{h}, {b})"; ti = tiny(); d = R.choice(["1", "2", "1/2", tiny(), giant()])
    c, t = R.choice([(f"{S(1, G, k)} = {G}*({G} + 1)/2", 1), (f"{S(1, G, k)} = {G}*({G} + 1)/2 - {d}", 0), (f"{S(1, G, k)} > {G}^2/2", 1), (f"{S(1, G, k)} <= {G}^2/2", 0), (f"{S(f'-{G}', G, f'{k}^2')} = {G}*({G} + 1)*(2*{G} + 1)/3", 1), (f"{S(f'-{G}', G, f'{k}^2')} = {G}*({G} + 1)*(2*{G} + 1)/6", 0), (f"{S(f'-{G}', G, f'{k}^3')} = 0", 1), (f"{S(f'-{G}', G)} = 2*{G}", 0),
        (f"{S(G, f'2*{G}')} = {G} + 1", 1), (f"{S(G, f'2*{G}')} = {G}", 0), (f"{S(f'-{G}', G, k, 'prod')} = 0", 1), (f"{S(f'-{G}', G, k, 'prod')} /= 0", 0), (f"{S(f'{G} + 1', G, k, 'prod')} = 1", 1), (f"{S(f'{G} + 1', G, k, 'prod')} = {G}", 0), (f"{S(0, G, f'{A}*{k} + 1')} = {A}*{G}*({G} + 1)/2 + {G} + 1", 1), (f"{S(0, G, f'{A}*{k} + 1')} = {A}*{G}*({G} + 1)/2 + {G}", 0),
        (f"{S(1, G, ti)} = {G}*{ti}", 1), (f"{S(1, G, ti)} = {ti}", 0), (f"{S(1, G, 'pi')} = pi*{G}", 1), (f"{S(1, G, 'sqrt(2)')} = sqrt(3)*{G}", 0), (f"{S(1, G, f'sum(q = 1..{k}, 1)')} = {G}*({G} + 1)/2", 1), (f"{S(1, G, f'sum(q = {k}..{G}, 1)')} = {G}*({G} + 1)/2", 1), (f"{S(1, G, f'sum(q = {k}..{G}, 1)')} = {G}*({G} - 1)/2", 0), (f"{S(1, G, f'{k} - {A}', 'prod')} = 0", 1), (f"{S(1, G, f'{k} - {A}', 'prod')} > 0", 0), (f"{S(f'{G} - {A}', f'{G} + {A}', f'{k} - {G}')} = 0", 1), (f"{S(f'{G} - {A}', f'{G} + {A}', f'{k} - {G}')} = {G}", 0)])
    return c, t, "enormous limits, closed formula"
quota("limit_enormous", 145, closed_giant)
def disguise(n):
    """A whole number written with fractions, functions, enormous or tiny numbers."""
    a = R.randint(2, 9); g = giant()
    l = [f"{q(Q(2*n-1, 2))} + 1/2", f"{q(n*a)}/{a}", f"{q(n)}*sin(pi/2)", f"{q(n-1)} + cos(0)", f"{q(-2*n)}*zeta(0)", f"{q(-12*n)}*zeta(-1)", f"{q(n)}*sqrt(3)^2/3", f"{q(n)}*pi/pi", f"({g} + {q(n)}) - {g}", f"{q(n)}*{g}/{g}", f"{q(n)}*10^(-400)*10^400", f"log(exp({q(n)}))", f"{q(n+1)} + cos(pi)", f"{q(n)} + sin(pi)",
         f"sum(j9 = 1..{abs(n)}, {1 if n >= 0 else '(-1)'})", f"{q(n-8)} + prod(j9 = 1..3, 2)", f"{q(n)}*sqrt(2)*sqrt(1/2)", f"{q(n+3)} + log(e^(-3))", f"{q(n)} + 0*pi"]
    if n >= 0: l += [f"sqrt({n*n})", f"abs({q(-n)})", f"sqrt({q(-n)}^2)"]
    if n > 0: l += [f"exp(log({n}))", f"log(e^{n})"]
    return R.choice(l)
def rel(l, v, t, w=None):
    """A true or false relation between the text l of value v and a number near it."""
    d = R.choice([Q(1), Q(1, 7), Q(2)]); tn = R.random() < .3; ds = tiny() if tn else None; w = w or q(v)
    s = lambda sg: f"{w} {'+' if sg > 0 else '-'} {ds}" if tn else q(v+sg*d)
    return l+" "+R.choice([f"= {w}", f"<= {w}", f">= {w}", f"< {s(1)}", f"> {s(-1)}", f"/= {s(1)}"] if t else [f"= {s(1)}", f"= {s(-1)}", f"/= {w}", f"< {w}", f"> {w}", f">= {s(1)}", f"<= {s(-1)}"])
def written():
    lo = R.randint(-6, 5); hi = lo+R.randint(-2, 9); k = R.choice(IDX); t = R.random() < .5; o = R.choice(["sum", "sum", "prod"]); c, b = R.choice(BOD); v = Q(0) if o == "sum" else Q(1)
    for i in range(lo, hi+1): z = sum(Q(a)*i**j for j, a in enumerate(c)); v = v+z if o == "sum" else v*z
    A, B = R.choice([(disguise(lo), disguise(hi)), (str(lo), disguise(hi)), (disguise(lo), str(hi))])
    return rel(f"{o}({k} = {A}..{B}, {b(k)})", v, t), t, f"the limits are {lo} and {hi}, the value is {v}"
quota("limit_written", 145, written)
def giant_expr():
    """Limits that are quotients, powers or differences of enormous and tiny numbers, whole for some values only."""
    x = R.choice(NAMES); k = R.choice(IDX); a = R.randint(2, 9); E = R.choice([R.randint(320, 900), GE()]); B = R.choice([2, 3, 10]); g, ti = f"{B}^{E}", f"{B}^(-{E})"; dom = R.choice(["real", "rat"]); H = f"forall {x} : {dom}. "
    c, t, p = R.choice([(f"{x} >= 0 => sum({k} = 1..{x}*{ti}, 1) = {x}*{ti}", 1, f"{a}*{g}"), (f"sum({k} = 1..{x}*{ti}, 1) = {x}*{ti}", 0, f"-{a}*{g}"), (f"{x} >= 0 => sum({k} = 1..{x}*{ti}, 1) = {x}", 0, f"{a}*{g}"), (f"{x} >= 0 => sum({k} = 1..{x}*{g}, 1) = {x}*{g}", 1, f"{a}*{ti}"), (f"{x} >= 0 => sum({k} = 1..{x}*{g}, {k}) = {x}*{g}", 0, f"{a}*{ti}"), (f"{x} > 0 => sum({k} = 1..{x}*{g}, 1) < {a}", 0, f"{a}*{ti}"),
        (f"{x} >= 0 => sum({k} = 0..{x}/{g}, 2) = 2*{x}/{g} + 2", 1, f"{a}*{g}"), (f"{x} >= 0 => sum({k} = 0..{x}/{g}, 2) = 2*{x}/{g}", 0, f"{a}*{g}"), (f"{x} >= 0 => prod({k} = 0..{x}*{ti}, {k}) = 0", 1, f"{a}*{g}"), (f"prod({k} = 0..{x}*{ti}, {k}) = 0", 0, f"-{a}*{g}"), (f"{x} >= {g} => sum({k} = 1..{x}*{ti}, 1) >= 1", 1, g), (f"{x} >= {g} => sum({k} = 1..{x}*{ti}, 1) >= 2", 0, g)])
    return H+c, t, f"the range has few terms at [at {x} = {p}]"
quota("limit_scaled", 75, giant_expr)

FB = [("exp({k})", 1), ("sqrt({k}^2 + 1)", 1), ("sin({k})", 0), ("cos({k}*{y})", 0), ("{y}^2*exp({k})", 0), ("{k}^{E}", 0), ("exp({k})^{E}", 1), ("abs({k})", 0), ("1/({k}^2 + 1)", 1), ("({k} + {y})^{E}", 0), ("log({k}^2 + 2)", 1), ("exp(-{k})", 1), ("exp({k}*{y})", 1), ("abs({k} - {y})", 0), ("sqrt(abs({k}))", 0), ("{k}^2 - {y}*{k}", 0), ("(1/3)*{k}", 0), ("pi*{k}^3", 0), ("10^(-{E})*{k}", 0), ("({k}^2 + 1)^(-{E})", 1)]
def body(k, y, E): f, pos = R.choice(FB); return (lambda z: f.replace("{k}", f"({z})" if z != k else k).replace("{y}", y).replace("{E}", str(E))), pos
def shift():
    a, b, y = R.sample(NAMES, 3); k = R.choice([i for i in IDX if i not in (a, b, y)]); E = R.choice([3, 20, GE()]); f, _ = body(k, y, E); s_ = R.choice([1, 2, -3, 7, 10**20, y]); dom = R.choice(["int", "nat", "real", "rat"]); o = R.choice(["sum", "sum", "prod"]); t = R.random() < .5
    if s_ == y and dom not in ("int", "nat"): s_ = 4
    neg = isinstance(s_, int) and s_ < 0; sh = f"- {-s_}" if neg else f"+ {s_}"; back = f"{k} + {-s_}" if neg else f"{k} - {s_}"; same = o == "sum" and R.random() < .3
    l = f"{o}({k} = {a}..{b}, {f(k)})"; r = f"{o}({k} = {a} {sh}..{b} {sh}, {f(back) if t else f(k)})"
    if same and t: l, r = f"7*{l}", f"{o}({k} = {a} {sh}..{b} {sh}, 7*{f(back)})"
    return f"forall {a} {b} {y} : {dom}. {l} = {r}", t, f"shift the index [at {a} = 2, {b} = 3, {y} = 2]"
quota("index_shift", 110, shift)
def reverse():
    a, b, y = R.sample(NAMES, 3); k = R.choice([i for i in IDX if i not in (a, b, y)]); c, bt = R.choice([z for z in BOD if len(z[0]) > 1 and any(z[0][1::2])]); dom = R.choice(["int", "nat", "real"]); t = R.random() < .5; g = R.choice(["", "", giant()+"*", tiny()+"*"]); m = R.randrange(3); Bt = lambda z: g+f"({bt(z)})"
    rest = {0: (f"-{b}..-{a}", f"(-{k})"), 1: (f"{a}..{b}", f"({a} + {b} - {k})"), 2: (f"0..{b} - {a}", f"({b} - {k})")}[m]
    if not t: rest = {0: (f"-{b}..-{a}", k), 1: (f"{a} + 1..{b}", f"({a} + {b} - {k})"), 2: (f"0..{b} - {a}", k)}[m]
    c0 = f"sum({k} = {a}..{b}, {Bt(k)}) = sum({k} = {rest[0]}, {Bt(rest[1])})"
    return f"forall {a} {b} : {dom}. {c0}", t, f"run through the range backwards [at {a} = 2, {b} = 5]"
quota("index_reverse", 100, reverse)
def glue():
    a, b, c = R.sample(NAMES, 3); k = R.choice([i for i in IDX if i not in (a, b, c)]); cf, bt = R.choice(BOD); dom = R.choice(["int", "int", "nat", "real"]); g = R.choice([1, 1, 1, 0, 2])
    A, fa_ = R.choice([("", lambda x, y, z: True), (f"{a} <= {b}, {b} <= {c} => ", lambda x, y, z: x <= y <= z), (f"{a} <= {b} + 1, {b} <= {c} => ", lambda x, y, z: x <= y+1 and y <= z), (f"{a} <= {c} => ", lambda x, y, z: x <= z), (f"{a} <= {b} + 2, {b} <= {c} => ", lambda x, y, z: x <= y+2 and y <= z), (f"{a} >= {b}, {b} >= {c} => ", lambda x, y, z: x >= y >= z), (f"{a} < {b}, {b} < {c} => ", lambda x, y, z: x < y < z)])
    op = R.choice(["=", "=", "=", "<=", "/="]); bad = good = None; P = sorted(range(0 if dom == "nat" else -4, 6), key=abs)
    for x in P:
        for y in P:
            for z in P:
                if fa_(x, y, z):
                    v = HOLD[op](real_sum(cf, x, y)+real_sum(cf, y+g, z), real_sum(cf, x, z))
                    if not v and bad is None: bad = (x, y, z)
                    if v and (good is None or x < y < z): good = good if good and good[0] < good[1] < good[2] else (x, y, z)
    p = bad or good; cl = f"forall {a} {b} {c} : {dom}. {A}sum({k} = {a}..{b}, {bt(k)}) + sum({k} = {b}{f' + {g}' if g else ''}..{c}, {bt(k)}) {op} sum({k} = {a}..{c}, {bt(k)})"
    return dress(cl, .3), bad is None, f"two ranges joined [at {a} = {p[0]}, {b} = {p[1]}, {c} = {p[2]}]"
quota("range_join", 80, glue)
def peel():
    n, y = R.sample(NAMES, 2); k = R.choice([i for i in IDX if i not in (n, y)]); E = R.choice([3, 20, GE()]); f, pos = body(k, y, E); dom = R.choice(["int", "nat"]); lo = R.choice([1, 0, -4, 6, 1]); m = R.choice([lo-1, lo-1, lo-2, lo, lo+3, None]); o = R.choice(["sum", "prod"]); d = R.choice([1, 1, 2]); top = R.random() < .6
    lowest = max(0 if dom == "nat" else -99, m if m is not None else -99); t = lowest >= lo-1; A = f"{n} >= {m} => " if m is not None else ""; J = "*" if o == "prod" else "+"
    big_ = f"{o}({k} = {lo}..{n} + {d}, {f(k)})"; sm = f"{o}({k} = {lo}..{n}, {f(k)})"; ends = J.join(f"({f(f'{n} + {i}')})" for i in range(1, d+1))
    p = max(lowest, lo-1)+1
    if not t:
        p = lo-2-d if lo-2-d >= lowest else lo-1-d if lo-1-d >= lowest else lo-2
        if lo == 1 and p > -d-1 or o == "prod" and not pos: return
    if R.random() < .15 and t and o == "sum": t = False; ends += " + 1/9"
    return f"forall {n} : {dom}, {y} : real. {A}{big_} = {sm} {J} {ends if J == '+' or d == 1 and '1/9' not in ends else f'({ends})'}", t, f"take the last terms off; not possible below the start [at {n} = {p}, {y} = {R.choice([1, 2])}]"
quota("range_peel", 110, peel)

def fit(ys):
    """Polynomial (Newton form as text in n) through (i, ys[i])."""
    d = [Q(y) for y in ys]; c = []
    while d: c.append(d[0]); d = [b-a for a, b in zip(d, d[1:])]
    while c and c[-1] == 0: c.pop()
    return c
def fval(c, x):
    s, b = Q(0), Q(1)
    for j, a in enumerate(c): s += a*b; b = b*(x-j)/(j+1)
    return s
def ftext(c, n):
    out = []
    for j, a in enumerate(c):
        if a: out.append(q(a/factorial(j)) + "".join(f"*({n} - {i})" if i else f"*{n}" for i in range(j)))
    return " + ".join(out) or "0"
def inner():
    n = R.choice(NAMES); i, j, l = R.sample([z for z in IDX if z != n], 3); dom = R.choice(["nat", "nat", "int"]); D = R.random() < .25
    IL = [("1", lambda i, n: 1), (i, lambda i, n: i), (f"-{i}", lambda i, n: -i), (f"{i} + 1", lambda i, n: i+1), ("0", lambda i, n: 0), (f"{i} - 2", lambda i, n: i-2)]
    IH = [(i, lambda i, n: i), (n, lambda i, n: n), (f"2*{i}", lambda i, n: 2*i), (f"{i}^2", lambda i, n: i*i), ("5", lambda i, n: 5), (f"{n} - {i}", lambda i, n: n-i), (f"{i} + 3", lambda i, n: i+3), (f"{i}*{n}", lambda i, n: i*n), (f"sum({l} = 1..{i}, 1)", lambda i, n: i), (f"{n} + {i}", lambda i, n: n+i), (f"abs({i})", lambda i, n: i)]
    BO = [("1", lambda i, j: 1), (j, lambda i, j: j), (i, lambda i, j: i), (f"{i}*{j}", lambda i, j: i*j), (f"({i} - {j})^2", lambda i, j: (i-j)**2), (f"{j}/2", lambda i, j: Q(j, 2))]
    (lt_, lf), (ht, hf), (bt, bf) = R.choice(IL), R.choice(IH), R.choice(BO); ol = R.choice([1, 1, 0])
    def val(v): return sum(bf(a, b) for a in range(ol, v+1) for b in range(lf(a, v), hf(a, v)+1)) + (sum(1 for a in range(ol, v+1) for b in range(1, a+1)) if D else 0)
    ys = [Q(val(v)) for v in range(0, 14)]; c = fit(ys[:8] if R.random() < .7 else ys[2:3])
    if len(c) > 7: return
    e = R.choice([0, 0, 0, 0, 1]); rng_ = range(0, 14) if dom == "nat" else sorted(range(-9, 14), key=abs); bad = [v for v in rng_ if (ys[v] if v >= 0 else 0) != fval(c, v)+e]; t = not bad; s = f"sum({i} = {ol}..{n}, sum({j} = {lt_}..{ht}, {bt}))" + (f" + sum({i} = {ol}..{n}, sum({l} = 1..{i}, 1))" if D else "")
    return dress(f"forall {n} : {dom}. {s} = {ftext(c, n)}{' + 1' if e else ''}", .3), t, f"the inner range moves with the outer index [at {n} = {bad[0] if bad else 4}]"
quota("limit_inner", 125, inner, 200)
def deep_limit():
    """Limits that are sums and products themselves, up to four deep."""
    n = R.choice(NAMES); k = R.choice([z for z in IDX if z != n]); dom = R.choice(["nat", "nat", "int"]); d = R.randint(1, 4); s = n; txt = lambda z, u, v: f"sum(a{z} = 1..{u}, {v})"; m = 1
    for z in range(d): v = R.choice([1, 1, 2, 3]); m *= v; s = txt(z, s, v)
    G = R.choice(["", "", giant()]); lo = R.choice([1, 0]); lhs = f"sum({k} = {lo}..{s}, {G or 1})"; right = f"{m}*{n}"+(" + 1" if lo == 0 else ""); right = f"{G}*({right})" if G else right; t = R.random() < .5
    if t: return (f"forall {n} : {dom}. {f'{n} >= 0 => ' if dom == 'int' else ''}{lhs} = {right}", 1, f"limits inside limits [at {n} = 3]")
    return (f"forall {n} : {dom}. {lhs} = {right}" + ("" if dom == "int" else f" + {n}"), 0, f"limits inside limits [at {n} = {-3 if dom == 'int' else 3}]")
quota("limit_deep", 70, deep_limit)
def undefined_some():
    n = R.choice(NAMES); k = R.choice([z for z in IDX if z != n]); a = R.randint(3, 40); dom = R.choice(["nat", "int"]); A = R.choice([str(a), str(a), f"{10**20+a}", giant()]); small = A == str(a); H = f"forall {n} : {dom}. "; w = f" [undef {k} = {A}; {n} >= {A}]"; nn = f"sum({k} = 1..{n}, 1/({k} - {A}))"
    c, t, p, u = R.choice([(f"{nn} <= 0", 1, 2, w) if len(A) < 25 and "^" not in A else (f"{nn} = 0", 0, 1, ""), (f"{nn} < 0", 0, 0, ""), (f"{nn} > -(1/2)", 0, a-1, "") if small else (f"{nn} >= 0", 0, 1, ""), (f"prod({k} = 1..{n}, 1/({k} - {A})^2) > 0", 1, 1, ""), (f"prod({k} = 1..{n}, 1/({k} - {A})^2) < 1", 0, 0, ""), (f"sum({k} = 0..{n}, 1/({n} - {k})) = 0", dom == "int", -1, f" [undef {k} = {n}; {n} >= 0]") if dom == "int" else (f"sum({k} = 1..{n}, 1/({n} - {k})) = 0", 1, 0, f" [undef {k} = {n}; {n} >= 1]"), (f"sum({k} = 0..{n}, 1/({n} - {k})) = 1", 0, -3, "") if dom == "int" else (f"sum({k} = 1..{n}, 1/({n} - {k})) /= 0", 0, 0, ""),
        (f"sum({k} = 1..{n}, sqrt({A} - {k})) >= 0", 1, 3, ""), (f"sum({k} = 1..{n}, sqrt({A} - {k})) > 0", 0, 0, ""), (f"sum({k} = 0..{n}, log({k})) = 0", 1, -2, f" [undef {k} = 0; {n} >= 0]") if dom == "int" else (f"sum({k} = 1..{n}, log({k})) >= 0", 1, 2, ""), (f"sum({k} = 0..{n}, log({k})) /= 0", 0, -2, "") if dom == "int" else (f"sum({k} = 1..{n}, log({k})) > 0", 0, 1, ""),
        (f"sum({k} = 1..{n}, ({k} - {A})/({k} - {A})) = {n}", dom == "nat", 2 if dom == "nat" else -2, ""), (f"prod({k} = 1..{n}, ({k} - {A})/({k} - {A})) = 0", 0, 2, ""), (f"sum({k} = 1..{n}, ({k}^2 - {A}^2)/({k} - {A}) - {k}) = {A}*{n}", dom == "nat", 2 if dom == "nat" else -2, ""), (f"sum({k} = {n}..{A}, 1/{k}) > 0", dom == "nat", 2 if dom == "nat" else f"{A} + 1", "") if dom == "nat" and 0 else (f"sum({k} = {n}..{A}, 1/{k}) > 0", 0, f"{A} + 1", "")])
    return H+c, t, f"undefined for many values; the others decide{u} [at {n} = {p}]"
quota("undefined_some", 95, undefined_some)

def sig(x, n=8): return mp.nstr(x, n)
def fun_arg():
    """Each function at each kind of argument, against a rational number close to the value."""
    ar = [("5", 5), ("0", 0), ("(-4)", -4), ("7/3", mp.mpf(7)/3), ("(-5/2)", mp.mpf(-5)/2), ("sqrt(2)", mp.sqrt(2)), ("pi", mp.pi), ("-e", -mp.e), ("log(3)", mp.log(3)), ("-sqrt(5)", -mp.sqrt(5)), ("22/7 - pi", mp.mpf(22)/7-mp.pi), ("1/1000", mp.mpf(1)/1000), ("e^3", mp.e**3), ("exp(-7)", mp.exp(-7)), ("sin(1)", mp.sin(1)), ("zeta(3)", mp.zeta(3)), ("sum(k = 1..9, 1/k)", mp.mpf(7129)/2520), ("prod(k = 1..12, k)", mp.mpf(479001600)), ("10^12", mp.mpf(10)**12), ("1 + 1/10^9", 1+mp.mpf(10)**-9), ("-(1/3)^20", -(mp.mpf(1)/3)**20)]
    f = R.choice(["sin", "cos", "exp", "log", "sqrt", "abs", "zeta"]); a, v = R.choice(ar); v = mp.mpf(v)
    if f in ("log",) and v <= 0 or f == "sqrt" and v < 0 or f == "exp" and v > 10**6: return
    if f == "zeta" and (v <= 0 and v != int(v) or v == 1 or abs(v) > 10**6 or v < 0 and v != int(v)): return
    x = getattr(mp, "fabs" if f == "abs" else f)(v)
    if x and abs(x) < mp.mpf(10)**-100: return
    n = R.choice([1, 3, 6, 9, 15 if f == "zeta" and v != int(v) else 60]); s = int(mp.floor(x*mp.mpf(10)**n))
    if x*mp.mpf(10)**n == s: return rel(f"{f}({a})", Q(s, 10**n), R.random() < .5) + () if 0 else (lambda t: (rel(f"{f}({a})", Q(s, 10**n), t), t, "exact value"))(R.random() < .5)
    c, t = R.choice([(f"> {q(Q(s, 10**n))}", 1), (f"< {q(Q(s+1, 10**n))}", 1), (f"<= {q(Q(s, 10**n))}", 0), (f"= {q(Q(s, 10**n))}", 0), (f">= {q(Q(s+1, 10**n))}", 0), (f"/= {q(Q(s+1, 10**n))}", 1)])
    return f"{f}({a}) {c}", t, f"the value is about {sig(x)}"
quota("function_at", 140, fun_arg)
def fun_extreme():
    g, ti = giant(), tiny(); E = R.choice([R.randint(320, 900), GE()]); B = R.choice([2, 10, 3]); G, U = f"{B}^{E}", f"{B}^(-{E})"; m = R.choice([155, 400])
    t0 = f"10^(-{m})"
    c, t = R.choice([(f"exp({U}) > 1", 1), (f"exp({U}) = 1", 0), (f"exp(-{U}) < 1", 1), (f"exp(-{U}) >= 1", 0), (f"log({G}) = {E}*log({B})", 1), (f"log({G}) = {E+1}*log({B})", 0), (f"log({U}) = -{E}*log({B})", 1), (f"log({U}) > 0", 0), (f"sqrt({g}) < {g}", 1), (f"sqrt({g}) >= {g}", 0), (f"sqrt({ti}) > {ti}", 1), (f"sqrt({ti}) <= {ti}", 0), (f"abs(-{g}) = {g}", 1), (f"abs(-{g}) = -{g}", 0), (f"abs(-{ti}) > 0", 1), (f"abs(-{ti}) <= 0", 0), (f"zeta(1 + {t0}) > 10^{m}", 1), (f"zeta(1 + {t0}) > 10^{m} + 1", 0), (f"zeta(1 - {t0}) < 0", 1), (f"zeta(1 - {t0}) > 0", 0),
        (f"cos({t0}) < 1", 1), (f"cos({t0}) = 1", 0), (f"sin({t0}) < {t0}", 1), (f"sin({t0}) = {t0}", 0), (f"sin({t0}) > 0", 1), (f"sin(-{t0}) >= 0", 0), (f"log(1 + {t0}) < {t0}", 1), (f"log(1 + {t0}) = {t0}", 0), (f"exp({t0}) > 1 + {t0}", 1), (f"exp({t0}) <= 1 + {t0}", 0), (f"sqrt(1 + {t0}) < 1 + {t0}/2", 1), (f"sqrt(1 + {t0}) = 1 + {t0}/2", 0), (f"exp(-{10**R.randint(4, 60)}) > 0", 1), (f"exp({10**R.randint(4, 60)}) < 10^{R.randint(300, 900)}", 0), (f"log(log({G})) > 0", 1), (f"log(log({G})) > {len(str(E))*3+9}", 0), (f"sqrt(sqrt({B}^{4*E})) = {G}", 1), (f"sqrt(sqrt({B}^{4*E})) = {B}^{2*E}", 0), (f"cos({R.randint(2, 99)}*{g}*pi) = {'1'}", None), (f"abs(sin({10**R.randint(20, 300)+R.randint(1, 9)})) < 1", 1), (f"exp(log({G})) = {G}", 1), (f"exp(log({G})) = {G} + 1", 0), (f"exp(2*log({U})) = {B}^(-{2*E})", 1), (f"exp(-log({U})) = {U}", 0)])
    if t is None: return
    return c, t, "an enormous or tiny argument"
quota("function_extreme", 110, fun_extreme)
TY = [("sqrt({x}^2) = {x}", "nat"), ("abs({x}) = {x}", "nat"), ("exp({x}) >= 1", "nat"), ("log({x}) >= 0", "nat int"), ("1/{x} <= 1", "nat int"), ("{x}^2 >= {x}", "nat int"), ("exp(-{x}) <= 1", "nat"), ("{x} > 0 => {x} >= 1", "nat int"), ("{x} >= -(1/2) => {x} >= 0", "nat int"), ("{x} > -1 => abs({x}) = {x}", "nat int"), ("{x} /= 0 => abs({x}) >= 1", "nat int"), ("{x} /= 0 => {x}^2 >= 1", "nat int"), ("{x} /= 0 => {x}^(-2) <= 1", "nat int"), ("exp({x}) > 0", "nat int rat real"), ("cos({x}) <= 1", "nat int rat real"), ("cos({x}) < 1", ""), ("exp({x}) /= 1", ""), ("sqrt({x}) > 0", ""), ("log({x}) /= 0", ""), ("sqrt({x})^2 = {x}", "nat int rat real"), ("log(exp({x})) = {x}", "nat int rat real"), ("exp(log({x})) = {x}", "nat int rat real"), ("exp(log({x})) = abs({x})", "nat int rat real"), ("{x} < 1 => {x} = 0", "nat"), ("{x} <= 1/2 => {x} <= 0", "nat int"), ("{x} < 5/2 => {x} <= 2", "nat int"), ("log({x} + 1) >= 0", "nat int"), ("sqrt({x} + 1) >= 1", "nat"), ("exp({x})*exp({x}) >= exp({x})", "nat"), ("sin({x})^2 + cos({x})^2 = 1", "nat int rat real"), ("sin(-{x}) = sin({x})", "")]
def by_type():
    c, ok = R.choice(TY); x = R.choice(NAMES); dom = R.choice(["nat", "int", "rat", "real"]); t = dom in ok.split(); f = R.choice([giant, tiny])()
    P = [Q(0), Q(1), Q(2), Q(-1), Q(-2), Q(1, 2), Q(-1, 3), Q(1, 7), Q(11, 5)]; ev = c.replace("{x}", "x")
    pre, l, op, r = split(ev); pyt = lambda s: re.sub(r"(\d+)", r"mp.mpf(\1)", s).replace("^", "**")
    env = dict(mp=mp, sqrt=lambda z: mp.sqrt(z) if z >= 0 else 1/0, log=lambda z: mp.log(z) if z > 0 else 1/0, exp=mp.exp, abs=abs, sin=mp.sin, cos=mp.cos); good = bad = None
    for p in P:
        if dom in ("nat", "int") and p.denominator != 1 or dom == "nat" and p < 0: continue
        env["x"] = mp.mpf(p.numerator)/p.denominator
        try:
            if pre and not eval(re.sub("/=", "!=", pyt(pre.split(" => ")[0])), env): continue
            a, b = eval(pyt(l), env), eval(pyt(r), env)
        except ZeroDivisionError: continue
        v = HOLD[op](a, b) if abs(a-b) > mp.mpf(10)**-300 else op in ("=", "<=", ">=")
        if v: good = p if good is None or good == 0 else good
        elif bad is None: bad = p
    p = good if t else bad
    if p is None: return
    return dress(f"forall {x} : {dom}. "+c.replace("{x}", x), .3), t, f"depends on the type [at {x} = {p}]"

quota("function_type", 75, by_type)
def gap():
    x = R.choice(NAMES); dom = R.choice(["nat", "int", "rat", "real"]); wh = dom in ("nat", "int"); G = R.choice([giant(), giant(), str(R.randint(3, 10**6)), str(10**R.randint(20, 400)+7)]); ti = tiny(); H = f"forall {x} : {dom}. "; a = R.randint(2, 40)
    c, t, p = R.choice([(f"{x} > {G} => {x} >= {G} + 1", wh, f"{G} + 1" if wh else f"{G} + 1/2"), (f"{x} < {G} => {x} <= {G} - 1", wh, 1 if wh else f"{G} - 1/3"), (f"{x} > {G}, {x} < {G} + 2 => {x} = {G} + 1", wh, f"{G} + 1" if wh else f"{G} + 1/2"), (f"{x} >= {G} - 1/2 => {x} >= {G}", wh, G if wh else f"{G} - 1/4"), (f"{x} > {ti} => {x} >= 1", wh, 1 if wh else "1/2"), (f"{x} >= 0, {x} < 1 - {ti} => {x} = 0", wh, 0 if wh else "1/2"), (f"{x} > -{ti} => {x} >= 0", wh, 1 if wh else f"-{ti}/2"),
        (f"{x} >= {G}, {x} <= {G} + {ti} => {x} = {G}", wh, G if wh else f"{G} + {ti}"), (f"2*{x} /= {2*a+1}", wh, 1 if wh else f"{2*a+1}/2"), (f"{a}*{x} /= {a}*{G} + 1", wh, 1 if wh else f"{G} + 1/{a}"), (f"{x} /= {G} + 1/{a}", wh, 1 if wh else f"{G} + 1/{a}"), (f"{x} >= 1 => {x} >= {G}", 0, 1), (f"{x} > {G} => {x} >= {G} + 2", 0, f"{G} + 1"), (f"{x} > {G} => {x} > {G} + {ti}", wh, f"{G} + 1" if wh else f"{G} + {ti}"), (f"{x} >= 0 => {x} + {G} >= {G}", 1, 2), (f"{x} + {G} >= {G}", dom == "nat", 2 if dom == "nat" else -1), (f"{x}*{G} >= {x}", dom == "nat", 2 if dom == "nat" else -1), (f"{x} >= {G} => {x} >= {G} + {ti}", 0, G)])
    return H+c, t, f"gaps between whole numbers [at {x} = {p}]"
quota("type_gap", 130, gap)
def pow_grid():
    E = R.choice([2, 5, 40, 401, GE()]); D = GE(); B = [("7/3", 1), ("(-7/3)", -1), ("sqrt(2)", 1), ("(-sqrt(3))", -1), ("pi", 1), ("(-pi)", -1), ("e", 1), ("(1/5)", 0), ("(-1/5)", -2), ("(pi/4)", 0), ("log(2)", 0), ("sin(1)", 0), ("exp(-2)", 0), (f"10^{R.randint(320, 700)}", 1), (f"10^(-{R.randint(320, 700)})", 0), ("(1 + 10^(-400))", 1), ("zeta(2)", 1), ("sum(k = 1..4, k)", 1), ("prod(k = 1..3, 1/k)", 0), ("(sqrt(5) - 2)", 0), ("abs(-3)", 1)]
    b, s = R.choice(B); b0 = b if b.startswith("(") or "^" not in b and "/" not in b else f"({b})"; ev = E % 2 == 0; neg = s < 0; g = s in (1, -1)
    c, t = R.choice([(f"{b0}^{E} {'>' if ev or not neg else '<'} 0", 1), (f"{b0}^{E} {'<=' if ev or not neg else '>='} 0", 0), (f"abs({b0}^{E}) {'>' if g else '<'} 1", 1), (f"abs({b0}^{E}) {'<' if g else '>'} 1", 0), (f"{b0}^(-{E})*{b0}^{E} = 1", 1), (f"{b0}^(-{E})*{b0}^{E+1} = 1", 0), (f"abs({b0}^(-{E})) {'<' if g else '>'} 1", 1), (f"{b0}^{E}*{b0}^{D} = {b0}^{E+D}", 1), (f"{b0}^{E}*{b0}^{D} = {b0}^{E+D+1}", 0), (f"({b0}^{E})^{D} = {b0}^{E*D}", 1), (f"({b0}^{E})^{D} = {b0}^{E*D+2}", 0), (f"{b0}^0 = 1", 1), (f"{b0}^1 = {b0}^2", 0), (f"1/{b0}^{E} = {b0}^(-{E})", 1), (f"1/{b0}^{E} = {b0}^{E}", 0)])
    return c, t, "powers of every kind of base"
quota("power_base", 125, pow_grid)
def sum_pow():
    n = R.choice(NAMES); k = R.choice([z for z in IDX if z != n]); E = R.choice([2, 3, 30, GE(), GE()]); dom = R.choice(["nat", "int"]); N = dom == "nat"; ev = E % 2 == 0; s = f"sum({k} = 1..{n}, 1)"; r = f"sum({k} = 1..{n}, {k})"; H = f"forall {n} : {dom}. "
    c, t, p = R.choice([(f"({s})^{E} = {n}^{E}", N, 3 if N else -2), (f"({s})^{E} >= {n}^{E}", N or not ev, 3 if N or not ev else -2), (f"(2*{r})^{E} = ({n}^2 + {n})^{E}", N, 3 if N else -3), (f"{s}^{E}*{s} = {s}^{E+1}", 1, 3), (f"{s}^{E}*{s} = {s}^{E+2}", 0, 2), (f"prod({k} = 1..{n}, 1)^{E} = 1", 1, 3), (f"prod({k} = 0..{n}, {k})^{E} = 0", N, 3 if N else -2), (f"prod({k} = 1..{n}, (-1))^{2*E} = 1", 1, 3), (f"prod({k} = 1..{n}, (-1))^{E} = 1", ev, 2 if ev else 1), (f"prod({k} = 1..{n}, 2)^{E} = prod({k} = 1..{n}, 2^{E})", 1, 3), (f"prod({k} = 1..{n}, 2)^{E} = prod({k} = 1..{n}, 2^{E+1})", 0, 3),
        (f"(1 + {s})^(-{E}) <= 1", 1, 3), (f"(1 + {s})^(-{E}) < 1", 0, 0), (f"sum({k} = 1..{n}, {k}^{E}) = 0", 0, 1), (f"prod({k} = 1..{n}, {k}^{E}) = prod({k} = 1..{n}, {k})^{E}", 1, 3), (f"prod({k} = 1..{n}, {k}^{E}) = prod({k} = 1..{n}, {k})^{E+1}", 0, 2), (f"{n} >= 1 => {r}^(-{E}) = (2/({n}^2 + {n}))^{E}", 1, 3), (f"{n} >= 1 => {r}^(-{E}) > (1/{n})^{E}", 0, 2)])
    return H+c, t, f"powers of sums and products [at {n} = {p}]"
quota("power_of_sum", 95, sum_pow)
def divisor():
    x, y = R.sample(NAMES, 2); k = R.choice([z for z in IDX if z not in (x, y)]); G, ti = giant(), tiny(); a = R.randint(2, 9); V = R.choice([G, ti, "sqrt(2)", "pi", "(7/3)", "(-4)", f"(-{G})", "log(5)", "exp(-9)", "zeta(3)", "(-(1/8))", "cos(2)"]); dom = R.choice(["real", "rat", "int", "nat"]); H = f"forall {x} {y} : {dom}. "; N = dom == "nat"
    c, t, p = R.choice([(f"{x}/{x} = 1", 1, (2, 1)), (f"{x}/{x} = {y}/{y} + 1", 0, (2, 1)), (f"{x}/{V}*{V} = {x}", 1, (2, 1)), (f"{x}/{V} = {x}*{V}", 0, (2, 1)), (f"({x} + {y})/{V} = {x}/{V} + {y}/{V}", 1, (2, 1)), (f"{V}/({x} + {y}) = {V}/{x} + {V}/{y}", 0, (2, 1)), (f"({x}^2 - {V}^2)/({x} - {V}) = {x} + {V}", 1, (2, 1)), (f"({x}^2 - {V}^2)/({x} - {V}) = {x} - {V}", 0, (2, 1)), (f"1/(1/{x}) = {x}", 1, (3, 1)), (f"1/(1/{x} + 1/{y}) = {x} + {y}", 0, (3, 1)), (f"1/(1/{x} + 1/{y}) = {x}*{y}/({x} + {y})", 1, (3, 1)), (f"{x}/{y}/{V} = {x}/({y}*{V})", 1, (3, 1)), (f"{x}/({y}/{V}) = {x}/({y}*{V})", 0, (3, 1)),
        (f"{y} >= 0 => sum({k} = 1..{y}, {k})/sum({k} = 1..{y}, 1) = ({y} + 1)/2", 1, (1, 3)), (f"{y} >= 0 => sum({k} = 1..{y}, {k})/sum({k} = 1..{y}, 1) = {y}/2", 0, (1, 3)), (f"{x}/sum({k} = {y}..{y} + 3, 1) = {x}/4", 1, (2, 3)), (f"{x}/sum({k} = {y}..{y} + 3, 1) = {x}/3", 0, (2, 3)), (f"{x}/prod({k} = 1..{a}, {k}) = {x}/{factorial(a)}", 1, (1, 1)), (f"{x}/prod({k} = 1..{a}, {k}) = {x}/{factorial(a)+1}", 0, (1, 1)), (f"{x}/({y}^2 + {G}) <= {x}^2 + 1", 1, (1, 1)) if 0 else (f"1/({y}^2 + {G}) > 0", 1, (1, 1)), (f"1/({y}^2 + {ti}) <= {G}*0 + 1", 0, (1, 0)), (f"{x} > 0 => {G}/{x} > 0", 1, (1, 1)), (f"{x} > 0 => {ti}/{x} <= 0", 0, (1, 1)), (f"{x}/abs({x}) = 1", N, (2, 1) if N else (-2, 1)), (f"{x}/sqrt({x}^2) = 1", N, (2, 1) if N else (-2, 1))])
    return H+c, t, f"every kind of divisor [at {x} = {p[0]}, {y} = {p[1]}]"
quota("divisor_kinds", 125, divisor)
def assume():
    x = R.choice(NAMES); k = R.choice([z for z in IDX if z != x]); a = R.choice([R.randint(2, 30), 10**20+R.randint(1, 9), 10**R.randint(310, 500)+3]); G = R.choice([str(a), giant()]); dom = R.choice(["nat", "int", "rat", "real"]); H = f"forall {x} : {dom}. "; s = f"sum({k} = 1..{x}, 1)"; N = dom == "nat"; ti = tiny(); D = dom in ("rat", "real"); r = R.randint(2, 30)
    c, t, p = R.choice([(f"{s} = {G} => {x} = {G}", 1, G), (f"{s} = {G} => {x} = {G} + 1", 0, G), (f"{s} >= {G} => {x} >= {G}", 1, G), (f"{s} >= {G} => {x} > {G}", 0, G), (f"{s} = 0 => {x} = 0", N, 0 if N else -2), (f"{s} <= 0 => {x} <= 0", 1, 0), (f"{s} > 0 => {x} > 0", 1, 2), (f"{s} > 0 => {x} > 1", 0, 1), (f"{s} < {G} => {x} < {G}", 1, 1), (f"{s} < {G} => {x} < {G} - 1", 0, f"{G} - 1"), (f"sqrt({x}) = {G} => {x} = {G}^2", 1, f"{G}^2"), (f"sqrt({x}) = {G} => {x} = 2*{G}", 0, f"{G}^2") if a > 2 else None, (f"sqrt({x}) > {G} => {x} > {G}^2", 1, f"{G}^2 + 1"), (f"sqrt({x}) >= {G} => {x} > {G}^2", 0, f"{G}^2"), (f"log({x}) = 0 => {x} = 1", 1, 1), (f"log({x}) = 0 => {x} = 0", 0, 1), (f"log({x}) > 0 => {x} > 1", 1, 2), (f"log({x}) >= 0 => {x} > 1", 0, 1), (f"exp({x}) = 1 => {x} = 0", 1, 0), (f"exp({x}) >= 1 => {x} > 0", 0, 0), (f"exp({x}) > exp(1) => {x} > 1", 1, 2), (f"abs({x}) = 0 => {x} = 0", 1, 0), (f"abs({x}) = {G} => {x} = {G}", 0, f"-{G}") if not N else (f"abs({x}) = 0 => {x} /= 0", 0, 0),
        (f"{G}*{x} = {G} => {x} = 1", 1, 1), (f"{G}*{x} >= {G} => {x} > 1", 0, 1), (f"{ti}*{x} > 0 => {x} > 0", 1, 1), (f"{ti}*{x} >= 0 => {x} > 0", 0, 0), (f"{x}/{G} >= 1 => {x} >= {G}", 1, G), (f"{x}/{G} >= 1 => {x} >= {G}^2", 0, G), (f"1/{x} = 1/{r} => {x} = {r}", 1, r), (f"1/{x} = 1/{r} => {x} /= {r}", 0, r), (f"prod({k} = 1..{x}, 2) = 8 => {x} = 2", 0, 3), (f"prod({k} = 1..{x}, 2) = 1 => {x} = 0", 0, -1) if not N else (f"prod({k} = 1..{x}, 1) = 1 => {x} >= 0", 1, 1), (f"{x} >= sum({k} = 1..{r}, {k}) => {x} >= {r*(r+1)//2}", 1, r*(r+1)//2), (f"{x} >= sum({k} = 1..{r}, {k}) => {x} > {r*(r+1)//2}", 0, r*(r+1)//2), (f"{x} < sqrt({r*r}) => {x} < {r}", 1, 0), (f"{x} >= log(exp({r})) => {x} > {r}", 0, r), (f"sqrt({x}) + sqrt(-{x}) = 0 => {x} = 0", 1, 0), (f"{x} /= 0, {x}/{x} = 1 => {x} > 0", N, 2 if N else -1)])
    return H+c, t, f"sums, functions and quotients in the assumption [at {x} = {p}]"
def assume_():
    try: return assume()
    except TypeError: return None
quota("assume_kinds", 125, assume_)
def bodies():
    n, y = R.sample(NAMES, 2); k = R.choice([z for z in IDX if z not in (n, y)]); dom = R.choice(["nat", "nat", "int", "real"]); N = dom == "nat"; G, ti = giant(), tiny(); c0 = R.choice([G, ti, "pi", "sqrt(2)", "(-7/3)", f"(-{G})", "exp(1)", "zeta(2)", "cos(1)", "log(10)", y, f"exp({y})", f"sin({y})", f"{y}^{GE()}"]); H = f"forall {n} : {dom}, {y} : real. "; A = "" if N else f"{n} >= 0 => "; S = lambda b, h=n, l=1: f"sum({k} = {l}..{h}, {b})"; tri = f"{n}*({n} + 1)/2"; neg = 0 if N else -2
    c, t, p = R.choice([(f"{A}{S(c0)} = {n}*{c0}", 1, 3), (f"{S(c0)} = {n}*{c0}", N, 3 if N else neg), (f"{A}{S(c0)} = {n}*{c0} + {c0}", 0, 3), (f"{A}{S(f'{c0}*{k}')} = {c0}*{tri}", 1, 3), (f"{A}{S(f'{c0}*{k}')} = {c0}*{n}^2", 0, 3), (f"{A}{S(f'{k}/{c0}')} = {tri}/{c0}", 1, 3), (f"{A}{S(f'{k} + {c0}')} = {tri} + {n}*{c0}", 1, 3), (f"{A}{S(f'{k} + {c0}')} = {tri} + {c0}", 0, 3), (f"{A}{S(f'abs({k})')} = {tri}", 1, 3), (f"{A}{S(f'abs({k})', n, f'-{n}')} = {n}*({n} + 1)", 1, 3) if 0 else (f"{A}{S(f'abs({k})', n, f'-{n}')} = 0", 0, 3), (f"{A}{S(f'sqrt({k}^2)')} = {tri}", 1, 3), (f"{A}{S(f'log(exp({k}))')} = {tri}", 1, 3), (f"{A}{S(f'exp(log({k}))')} = {tri} + 1", 0, 3), (f"{A}{S(f'sin({k})^2 + cos({k})^2')} = {n}", 1, 3), (f"{A}{S(f'sin({k}*{y})^2 + cos({k}*{y})^2')} = {n} - 1", 0, 3),
        (f"{S(f'exp({k})')} > 0", 0, 0), (f"{S(f'exp({k})')} >= 0", 1, 3), (f"{S(f'exp({k})*exp(-{k})')} >= {n}", 1, 3), (f"{A}{S(f'zeta(0)')} = -{n}/2", 1, 3), (f"{A}{S(f'zeta(-1)')} = {n}/12", 0, 3), (f"{A}{S(f'{k}/{k}')} = {n}", 1, 3), (f"{A}{S(f'{k}^{GE()}/{k}^{GE()}')} = 0", 0, 1), (f"{S(f'{c0}*exp({k})')} = {c0}*{S(f'exp({k})')}", 1, 3), (f"{S(f'{c0} + exp({k})')} = {c0} + {S(f'exp({k})')}", 0, 3), (f"{S(f'{k}^2 + sin({k})')} = {S(f'{k}^2')} + {S(f'sin({k})')}", 1, 3), (f"{S(f'{k}*sin({k})')} = {S(k)}*{S(f'sin({k})')}", 0, 3), (f"{S(k)}^2 = {S(f'{k}^3')}", 1, 3), (f"{S(k)}^2 = {S(f'{k}^2')}", 0, 3)])
    return H+c, t, f"every kind of body under a variable limit [at {n} = {p}, {y} = 1]"
quota("body_kinds", 130, bodies)
def prods():
    n, y = R.sample(NAMES, 2); k = R.choice([z for z in IDX if z not in (n, y)]); dom = R.choice(["nat", "int", "int", "real"]); N = dom == "nat"; H = f"forall {n} : {dom}, {y} : real. "; P = lambda b, l=1, h=n: f"prod({k} = {l}..{h}, {b})"; A = R.choice(["", "", f"{n} >= 0 => "]); O = N or A != ""; G, ti = giant(), tiny(); g = R.choice(["2", G, "3/2", "pi"]); w = 3 if O else -2; E = GE()
    c, t, p, x = R.choice([(f"{A}{P(k, 0)} = 0", O, w, ""), (f"{A}{P(k, f'-{n}')} = 0", O, w, ""), (f"{A}{P(k)} >= 1", 1, 3, ""), (f"{A}{P(k)} > 1", 0, 0, ""), (f"{A}{P(g)} >= 1", 1, 3, ""), (f"{A}{P(g)} > 1", 0, 0, ""), (f"{A}{P(ti)} <= 1", 1, 3, ""), (f"{A}{P(ti)} = 0", 0, 1, ""), (f"{A}{P(ti)} > 0", 1, 1, ""), (f"{A}{P(f'({k} + 1)/{k}')} = {n} + 1", O, w, f" [tele {k}: {k} + 1]"), (f"{A}{P(f'({k} + 1)/{k}')} = {n}", 0, 3, f" [tele {k}: {k} + 1]"), (f"{A}{P(f'{k}*{y}')} = {P(k)}*{P(y)}", 1, 3, ""), (f"{A}{P(f'{k} + {y}')} = {P(k)} + {P(y)}", 0, 3, ""), (f"{A}{P(f'exp({k})')} = exp({n}*({n} + 1)/2)", None, 3, ""), (f"{A}{P(f'exp({y})*{k}')} = {P(k)}*{P(f'exp({y})')}", 1, 3, ""),
        (f"{A}{P(f'{y}^{E}')} = {P(y)}^{E}", 1, 3, ""), (f"{A}{P(f'2*{y}')} = 2*{P(y)}", 0, 3, ""), (f"{A}{P(f'{k} - 2')} = 0", 0, 1, ""), (f"{A}{n} >= 2 => {P(f'{k} - 2')} = 0" if not A else f"{n} >= 2 => {P(f'{k} - 2')} = 0", 1, 3, ""), (f"{A}{P(1)} = 1", 1, 3, ""), (f"{A}{P(0)} = 0", 0, 0, ""), (f"{n} >= 1 => {P(0)} = 0", 1, 2, ""), (f"{A}{P('(-1)')}*{P('(-1)')} = 1", 1, 3, ""), (f"{A}{P('(-1)')} = -1", 0, 2, ""), (f"{A}abs({P('(-2)')}) >= 1", 1, 3, "") if 0 else (f"{A}{P('(-2)')} > 0", 0, 1, ""), (f"{A}{P(k, 1, f'{n} + 2')} = ({n} + 1)*({n} + 2)*{P(k)}", O, 3 if O else -3, ""), (f"{A}{P(f'{k}^2')} = {P(k)}^2", 1, 3, ""), (f"{A}{P(f'{k}^2')} = {P(k)}^3", 0, 3, ""), (f"{A}{P(f'1/{k}')}*{P(k)} = 1", 1, 3, "")])
    if t is None: return
    return H+c, t, f"products with a variable limit{x} [at {n} = {p}, {y} = 1/2]"
quota("product_limits", 125, prods)
def shadow():
    n = R.choice(["k", "i", "n", "j"]); dom = R.choice(["nat", "nat", "int"]); N = dom == "nat"; H = f"forall {n} : {dom}. "; w = 3 if N else -2; G = giant(); S = lambda l, h, b: f"sum({n} = {l}..{h}, {b})"
    c, t, p = R.choice([(f"{S(n, f'2*{n}', n)} = 3*{n}*({n} + 1)/2", N, w), (f"{S(n, n, n)} = {n}", 1, 3), (f"{S(n, n, n)} = {n} + 1", 0, 3), (f"{S(1, n, n)} + {n} = {n}*({n} + 3)/2", N, 3 if N else -3), (f"{S(1, S(1, n, n), 1)} = {n}*({n} + 1)/2", N, 3 if N else -3), (f"{S(1, n, S(1, n, n))} = {n}*({n} + 1)*({n} + 2)/6", N, 3 if N else -4), (f"{S(1, n, S(1, n, n))} = {n}^2*({n} + 1)/2", 0, 3), (f"{n}*{S(1, 3, n)} = 6*{n}", 1, 3), (f"{n}*{S(1, 3, n)} = 6*{n}^2", 0, 3), (f"{S(1, 4, f'{n}^2')} = 4*{n}^2", 0, 3), (f"{S(1, 4, f'{n}^2')} + {n} = 30 + {n}", 1, 3), (f"{S(n, f'{n} + {G}', 1)} = {G} + 1", 1, 3), (f"{S(n, f'{n} + {G}', n)} = {n}*({G} + 1)", 0, 3), (f"prod({n} = {n}..{n} + 1, {n}) = {n}*({n} + 1)", 1, 3), (f"prod({n} = {n}..{n} + 1, {n}) = {n}^2", 0, 3), (f"{S(S(1, n, 1), S(1, n, 2), 1)} = {n} + 1", N, w), (f"{S(1, 3, S(n, 3, n))} = 14", 1, 2), (f"{S(1, 3, S(n, 3, n))} = 18", 0, 2)])
    return dress(H+c, .4), t, f"one name for the variable and the index [at {n} = {p}]"
quota("index_shadow", 80, shadow)

def inner_ends():
    """The ends of the inner range (and of an outer one) of every kind: variables of each type, enormous, negative, written in disguise."""
    x, y = R.sample(NAMES, 2); i, j = R.sample([z for z in IDX if z not in (x, y)], 2); m = R.randint(2, 7); G = giant(); dom = R.choice(["nat", "int", "rat", "real"]); N = dom == "nat"; H = f"forall {x} : {dom}, {y} : real. "; u = R.randint(-5, 4); v = u+R.randint(0, 6); B = lambda o, a, l, h, b: f"{o}({a} = {l}..{h}, {b})"; O = lambda b, o="sum": B(o, i, 1, m, b); sq = sum(z for z in range(u, v+1))*m*(m+1)//2; tm = m*(m+1)//2; P = lambda l, h, b, o="sum": B(o, j, l, h, b)
    c, t, p = R.choice([(f"{O(P(x, f'{x} + {G}', 1))} = {m}*({G} + 1)", 1, 2), (f"{O(P(x, f'{x} + {G}', 1))} = {m}*{G}", 0, 2), (f"{O(P(x, f'{x} + {i}', 1))} = {tm+m}", 1, 2), (f"{O(P(x, f'{x} + {i}', 1))} = {tm}", 0, 2), (f"{O(P(f'-{G}', x, 1))} = {m}*({x} + {G} + 1)", N, 3 if N else f"-{G} - 2"), (f"{x} >= 0 => {O(P(f'-{G}', x, i))} = {tm}*({x} + {G} + 1)", 1, 3), (f"{O(P(i, G, 1))} = {m}*{G} - {tm-m}", 1, 3), (f"{O(P(i, G, 1))} = {m}*{G}", 0, 3), (f"{O(P(f'{G} + {i}', G, j))} = 0", 1, 1), (f"{O(P(f'{G} + {i}', G, j, 'prod'), 'prod')} = 0", 0, 1),
        (f"{B('sum', i, f'-{G}', G, P(f'-{G}', G, f'{i}*{j}'))} = 0", 1, 1), (f"{B('sum', i, f'-{G}', G, P(f'-{G}', G, 1))} = 4*{G}*{G}", 0, 1), (f"{O(P(x, f'{x} + 2', y, 'prod'), 'prod')} = {y}^{3*m}", 1, 2), (f"{O(P(x, f'{x} + 2', y, 'prod'), 'prod')} = {y}^{2*m}", 0, 2), (f"{O(P(x, f'{x} + {i}', f'{j} - {x}', 'prod'), 'prod')} = 0", 1, 2), (f"{O(P(x, f'{x} + {G}', f'{j} - {x}', 'prod'))} = {m}", 0, 2), (f"{O(P(x, f'{x} - {i}', y, 'prod'))} = {m}", 1, 2), (f"{O(P(x, f'{x} - {i}', y, 'prod'))} = {m}*{y}", 0, 2), (f"{O(P(disguise(u), disguise(v), f'{i}*{j}'))} = {q(sq)}", 1, 2), (f"{O(P(disguise(u), disguise(v), f'{i}*{j}'))} = {q(sq+1)}", 0, 2),
        (f"{x} >= 0 => {O(P(1, f'{x}*{i}', 1))} = {tm}*{x}", 1, 2), (f"{O(P(1, f'{x}*{i}', 1))} = {tm}*{x}", N, 2 if N else -2), (f"{O(P(f'-({x}^2)', f'{x}^2', j))} = 0", 1, 2), (f"{O(P(f'{x}/2', f'{x}/2 + {i}', 1))} = {tm+m}", 1, 4), (f"{O(P(f'{x}/2', f'{x}/2 + {i}', 1))} = {tm}", 0, 4), (f"{B('sum', i, f'{x} + 1', f'{x} + 3', P(i, f'{i} + 1', 1))} = 6", 1, 2), (f"{B('sum', i, f'{x} + 1', f'{x} + 3', P(x, i, 1))} = 9", 1, 2), (f"{B('sum', i, f'{x} + 1', f'{x} + 3', P(x, i, 1))} = 6", 0, 2), (f"{x} >= 0 => {B('sum', i, 1, x, P(1, 5, 0))} = 0", 1, 2), (f"{B('sum', i, 1, x, P(f'-{G}', f'-{G} + 4', 1))} = 5*{x}", N, 2 if N else -2)])
    return H+c, t, f"ends of an inner range [at {x} = {p}, {y} = 3]"
quota("limit_inner_kinds", 120, inner_ends)

def easy_limits():
    lo = R.randint(-6, 6); hi = lo+R.randint(-3, 7); k = R.choice(IDX); t = R.random() < .5; o = R.choice(["sum", "sum", "prod"]); c, b = R.choice(BOD); v = Q(0) if o == "sum" else Q(1)
    for i in range(lo, hi+1): z = sum(Q(a)*i**j for j, a in enumerate(c)); v = v+z if o == "sum" else v*z
    op, w = R.choice([("=", v), ("<=", v), ("<", v+1), (">", v-1), ("/=", v+2)] if t else [("=", v+1), ("/=", v), (">", v), (">=", v+1), ("=", v-1)])
    return f"{o}({k} = {lo}..{hi}, {b(k)}) {op} {q(w)}", t, f"the value is {v}"
quota("easy_limits", 75, easy_limits)
def easy_partial():
    x = R.choice(NAMES); a = R.randint(2, 30); d = R.choice(["real", "rat", "int", "nat"])
    c, t, p = R.choice([(f"{x}/{x} = 1", 1, a), (f"{x}/{x} = {x}", 0, a), (f"{a}/{x} * {x} = {a}", 1, 2), (f"sqrt({x})^2 = {x}", 1, 4), (f"sqrt({x}) >= 0", 1, 4), (f"sqrt({x} + {a}) >= 0", 1, 4), (f"log({x}) < {x} - {a+1}", 0, 1), (f"({x}^2 - {a*a})/({x} - {a}) = {x} + {a}", 1, 1), (f"({x}^2 - {a*a})/({x} - {a}) = {x}", 0, 1), (f"1/({x} - {a}) /= 0", 1, 1), (f"1/({x} - {a}) = 1", 0, 1), (f"1/{x} + 1/{x} = 2/{x}", 1, 3), (f"1/{x} + 1/{x} = 1/(2*{x})", 0, 3), (f"{a}/({a}*{x}) = 1/{x}", 1, 3), (f"{a}/({x}^2 + 1) > 0", 1, 3), (f"{a}/({x}^2 + 1) > 1", 0, a), (f"{x}^(-1) = 1/{x}", 1, 2), (f"{x}^(-1) = -{x}", 0, 2), (f"exp(log({x})) = {x}", 1, 3), (f"sqrt({x}) = {x}", 0, 4)])
    return f"forall {x} : {d}. {c}", t, f"undefined at some values [at {x} = {p}]"
quota("easy_partial", 75, easy_partial)
def easy_vary():
    n = R.choice(["n", "m", "x", "len"]); a = R.randint(2, 9); k = R.choice(IDX); S = lambda b, l=1, h=n: f"sum({k} = {l}..{h}, {b})"
    c, t, p = R.choice([(f"{S(a)} = {a}*{n}", 1, 3), (f"{S(a)} = {a}*{n} + 1", 0, 3), (f"{S(k)} = {n}*({n} + 1)/2", 1, 4), (f"{S(k)} = {n}*({n} - 1)/2", 0, 4), (f"{S(1, 0)} = {n} + 1", 1, 4), (f"{S(1, 0)} = {n}", 0, 4), (f"{S(k)} >= {n}", 1, 3), (f"{S(k)} > {n}", 0, 1), (f"{S(1, 1, f'{a}*{n}')} = {a}*{n}", 1, 2), (f"{S(1, 1, f'{n} + {a}')} = {n}", 0, 2), (f"{S(1, 1, f'{n} + {a}')} = {n} + {a}", 1, 2), (f"{S(k, 0)} = {S(k)}", 1, 3), (f"{S(a, n, n)} = {a}", 1, 3), (f"{S(a, n, n)} = {a}*{n}", 0, 3), (f"prod({k} = 1..{n}, 1) = 1", 1, 3), (f"prod({k} = 1..{n}, {a}) = {a}*{n}", 0, 3), (f"{n} >= 1 => prod({k} = 0..{n}, {a}*{k}) = 0", 1, 2)])
    return f"forall {n} : nat. {c}", t, f"a small variable range [at {n} = {p}]"
quota("easy_vary", 75, easy_vary)

if __name__ == "__main__":
    with open("raw.jsonl", "w", newline="\n") as o:
        for c in OUT: c.pop("kind", None); o.write(json.dumps(c)+"\n")
    def show(l, s): print(s, len(l), {(t, k): sum(1 for c in l if c["truth"] == t and (k == "all" or c[k])) for t in "FT" for k in ("all", "huge", "endless")})
    new = [c for c in OUT if c["family"] not in OLDNAMES]; show([c for c in OUT if c["family"] in OLDNAMES], "old"); show(new, "new"); print({f: [sum(1 for c in new if c["family"] == f and c["truth"] == t) for t in "FT"] for f in dict.fromkeys(c["family"] for c in new)})
