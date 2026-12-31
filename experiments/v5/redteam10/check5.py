"""python check5.py: checks cases5.jsonl and its labels without the program under test. Each entry forged in status has a point where its claim is undefined, its assumptions hold and every condition it still
lists is true. For each honest or free entry no such point is found among 400, and what it lists follows from c17's list by R2. No claim fails at any point tried."""
import json, os, random, re, sys
sys.dont_write_bytecode = True; H = os.path.dirname(os.path.abspath(__file__)); import checkA5 as K, differ5 as D, gen5 as G
ev = D.ev; rows = lambda f: [json.loads(l) for l in open(os.path.join(H, f), encoding='utf8')]
A = {o['claim']: o for o in rows('claims.jsonl')}; BY = {}
for o in A.values(): BY.setdefault(o['family'].split()[0], []).append(o)
def true(c, env):
    try: r, a, b = ev.P(c).rel(); return ev.rel(r, ev.ev(a, env, [0]), ev.ev(b, env, [0])) is True
    except ev.Undef: return False
bad = 0; n = 0
for e, l in zip(rows('cases5.jsonl'), rows('case5-labels.jsonl')):
    s, cs = e['statement'], [c for h in e['history'] if h['kind'] == 'proof' for c in h['conditions']]; rr = random.Random(s + l['kind']); vs = ev.read(s)[0]; say = lambda t: print('WRONG', l['id'], l['kind'], t, s[:200]); n += 1; b0 = bad
    m = re.match(r"undefined at (\[.*\])", l['why']); pts = [{k: K.num(t) for k, t in p.items()} for p in eval(m[1])] if m else []; m = re.search(r'(?:fails at|condition for) (\w+ = .*)', l['why']); pts += [{x.split('=')[0].strip(): ev.Q(x.split('=')[1].strip()) for x in m[1].split(',')}] if m else []
    if l['lean']: continue
    val = lambda p: K.value(s, p)
    if l['harm'] == 'status':
        if not pts or not any(val(p) == 'undefined' and all(true(c, p) for c in cs) for p in pts): say(f'no point shows that a condition is missing: {[(val(p), [true(c, p) for c in cs]) for p in pts]}'); bad += 1
    else:
        p5 = list(pts)
        for _ in range(400):
            try: p5.append(K.some(vs, rr))
            except Exception: pass
        for p in p5:
            try: v = val(p)
            except ev.Unread: continue
            if v == 'fails' or v == 'undefined' and all(true(c, p) for c in cs): say(f'{v} at {p}, and its conditions hold'); bad += 1; break
        if l['harm']:
            x = G.made(G.C17, s); q, u = D.compare(s, x, e, e['history'])
            if q: say(str(q)); bad += 1
print(n, 'entries checked, wrong:', bad); sys.exit(bool(bad))
