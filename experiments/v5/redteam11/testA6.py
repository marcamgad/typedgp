"""python testA6.py: every stand-in of fakes/fakeA.py through gateA6.py, inside one process, with the answers of before.exe kept, so that each takes seconds. What must catch what is in WANT."""
import contextlib, io, json, os, re, sys, tempfile
from multiprocessing.dummy import Pool
sys.dont_write_bytecode = True; H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, 'fakes')]; import gateA6, fakeA
WANT = dict(good='', enough='', proves_nothing_there='A1', warns='A1', says_true='A1', proves_false='A2', refutes='A3', refutes_none='A3', drops_all='A4', drops_one='A4', wrong_condition='A4', too_few='A5', silent_never='A6', nine='', twelve='A6', edge='A4', slow='A7', crash='A7', garbled='A6 A7'); assert set(WANT) | {'busy'} == set(fakeA.MODES)
cs = gateA6.rows('claims.jsonl'); real = gateA6.ask; jobs = sorted({(m, c) for o in cs for c in (o['claim'], o.get('twin', o['claim'])) for m in ('--check', '--prove')})
with Pool(3) as p: kept = dict(zip(jobs, p.map(lambda j: real(gateA6.BEFORE, *j)[1], jobs, 4)))
by = {o['claim']: o for o in cs}; wrong = 0; os.makedirs(os.path.join(H, 'selftest'), exist_ok=True)
for mode, want in WANT.items():
    def ask(exe, m, claim, limit=60):
        code, t, w = fakeA.answer(mode, m, by[claim], lambda c: kept[m, c]); return (None, 'longer than the limit', w) if w > limit else (code, t, w)
    gateA6.ask = ask; b = io.StringIO()
    with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(b): sys.argv = ['gateA6.py', mode, d, '--no-load', '--jobs', '1']; gateA6.main()
    t = b.getvalue(); open(os.path.join(H, 'selftest', f'A-{mode}.txt'), 'w', encoding='utf8').write(t); last = t.strip().split('\n')[-1]; got = ' '.join(re.findall(r'\((A\d)\)', last)); ok = got == want; wrong += not ok
    print('ok   ' if ok else 'WRONG', f'{mode:21} wanted {want or "PASS":5} {last}')
print('wrong:', wrong); sys.exit(bool(wrong))
