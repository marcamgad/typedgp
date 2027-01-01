"""The run script and the verdicts, tried with fake programs and made-up errors. No real data, nothing installed is needed.  python test_run.py"""
import glob, json, os, sys, tempfile, threading, time
import run, report
bad = []; run.COPIES = dict(light=2, pysr=1, operon=1)
def check(name, ok): print('ok  ' if ok else 'FAIL', name, flush=True); bad.append(name) if not ok else None
FAKE = r'''
import json, os, sys, time; sys.path.insert(0, sys.argv[2]); from programs import fingerprint
mode, folder = json.load(open(sys.argv[3])), os.path.dirname(sys.argv[3])
print(json.dumps(dict(pid=os.getpid(), boot=open(folder + '/boot').read())), flush=True)
for l in sys.stdin:
    j = json.loads(l); m = mode.get(j['program'], '') if j['X'][0][0] == 2 or j['program'] in ('mean',) else ''; f = open(folder + '/asked', 'a'); f.write(j['program'] + '\n'); f.close()
    if m == 'crash': os._exit(3)
    if m == 'hang': time.sleep(60)
    if m == 'linux restarts' and not os.path.exists(folder + '/was'): open(folder + '/was', 'w').close(); open(folder + '/boot', 'w').write('2'); os._exit(3)
    if m == 'slow': time.sleep(1)
    print(json.dumps(dict(formula='x1', note='ok', seconds=99 if m == 'late' else 0.1, received='0' if m == 'other numbers' else fingerprint(j['X'], j['y']))), flush=True)
'''
T = [dict(id='N.a', part='N', names=['x1'], X=[[1.], [2.], [3.], [4.]], y=[1., 2., 3., 4.], blocks=[('inside', [0]), ('inside', [1])], limit=1, law=None)]
def go(mode, d, stamp='s'):
    """Runs the made-up jobs with fake programs; returns the exit code and the saved results."""
    open(d + '/fake.py', 'w').write(FAKE); json.dump(mode, open(d + '/mode', 'w')); open(d + '/boot', 'w').write('1') if not os.path.exists(d + '/boot') else None
    run.command = lambda kind: [sys.executable, '-u', d + '/fake.py', kind, run.HERE, d + '/mode']
    try: code = run.run(T, d + '/out', stamp)
    except SystemExit as e: code = str(e)
    return code, {os.path.basename(f)[:-5]: open(f, encoding='utf-8').read() for f in glob.glob(d + '/out/jobs/*.json')}
def asked(d): return open(d + '/asked').read().split()
with tempfile.TemporaryDirectory() as top:
    D = lambda n: (os.makedirs(f'{top}/{n}'), f'{top}/{n}')[1]
    d = D('a'); c, r = go({}, d); check('every job has one result', c == 0 and len(r) == 12 and len(asked(d)) == 12)
    c, r2 = go({}, d); check('a second start runs nothing and changes nothing', c == 0 and r2 == r and len(asked(d)) == 12); check('the restart is in the log', 'RESTART: 12 of 12' in open(d + '/out/run.log').read())
    os.remove(d + '/out/jobs/N.a.1.pysr.json'); c, r2 = go({}, d); check('only the job without a result is run', len(asked(d)) == 13 and {k: v for k, v in r2.items() if 'pysr' not in k} == {k: v for k, v in r.items() if 'pysr' not in k})
    c, _ = go({}, d, 'other'); check('results of other code are refused', 'other code' in str(c) and len(asked(d)) == 13)
    d = D('b'); c, r = go(dict(pysr='crash'), d); a = [json.loads(v) for k, v in r.items() if 'pysr' in k]; check('a crash is no answer, kept, and the rest goes on', c == 0 and len(r) == 12 and sorted(v['note'] for v in a) == ['crash', 'ok'])
    c, r2 = go({}, d); check('a crash is never run again', r2 == r)
    d = D('c'); c, r = go(dict(operon='late'), d); a = [json.loads(v) for k, v in r.items() if 'operon' in k]; check('a late answer is no answer', c == 0 and [v.get('formula') for v in a].count(None) == 1)
    d = D('d'); c, r = go(dict(typedgp='hang'), d); check('a hanging program is stopped', c == 0 and len(r) == 12 and 'timeout' in r['N.a.0.typedgp'])
    d = D('e0'); c, r = go(dict(regression='late'), d); check('the regression has no time limit', c == 0 and all('timeout' not in v for v in r.values()))
    d = D('e'); c, r = go(dict(boosting='other numbers'), d); check('other numbers than sent stop the run', c == 2 and 'N.a.0.boosting' not in r)
    d = D('f'); c, r = go(dict(pysr='linux restarts'), d); check('a restart of the system is an interruption, not a crash', c == 0 and len(r) == 12 and all('crash' not in v for v in r.values()) and 'RESTART of one job' in open(d + '/out/run.log').read())
    d = D('g'); real = time.time; jump = [0]; run.time.time = lambda: real() + jump[0]; run.GAP = 5; threading.Timer(4, lambda: jump.__setitem__(0, 1000)).start()
    c, r = go({p: 'slow' for p in run.PROGRAMS}, d); run.time.time = real; check('a computer that slept loses no job and makes none late', c == 0 and len(r) == 12 and all('timeout' not in v for v in r.values()) and ('INTERRUPTION' in open(d + '/out/run.log').read()))
    d = D('h'); run.command = None; go({}, d); os.makedirs(d + '/x'); saved = run.Worker.ready
    def broken(self): raise run.Stop('does not start')
    run.Worker.ready = broken; os.remove(d + '/out/jobs/N.a.0.mean.json'); c, r = go({}, d); run.Worker.ready = saved; check('a program that cannot be loaded stops the run without a result', c == 2 and 'N.a.0.mean' not in r)
from tables import split
j = run.job('pysr', dict(T[0], law=None), 0); check('a program sees only training rows', j['X'] == [[2.], [3.], [4.]] and set(j) == {'program', 'names', 'X', 'y', 'limit', 'seed'})
j = run.job('boosting', T[0], 0); check('the others see the held-out inputs and no target', j['Xh'] == [[1.]] and 1.0 not in j['y'] and set(j) == {'program', 'names', 'X', 'y', 'limit', 'seed', 'Xh'})
# The verdicts, at the edges of every rule.
def E(n, **other): u = [f'u{i:02}' for i in range(n)]; f = lambda v: dict(zip(u, v if isinstance(v, list) else [v] * n)); return {p: f(other.get(p, 1.0)) for p in run.PROGRAMS}
def V(N, G): return report.verdicts(dict(N=E(11, **N), G=E(60, **G)))
v = V(dict(regression=[.9] * 5 + [.96] * 6), dict(regression=[.9] * 30 + [2.] * 30)); check('5 of 11 and 30 of 60 do not stop the work', not v['N']['stop'] and not v['G']['stop'] and (v['N']['lost'], v['G']['lost']) == (5, 30))
v = V(dict(regression=[.9] * 6 + [3.] * 5), dict(regression=[.9] * 31 + [3.] * 29)); check('6 of 11 or 31 of 60 do', v['N']['stop'] and v['G']['stop'])
v = V(dict(pysr=.92), dict(operon=.9)); check('S1: 1.087 passes the ratio, but eleven losses do not', round(v['N']['median'], 3) == 1.087 and v['N']['better'] == 'pysr' and v['N']['compare']['pysr']['said'] == 'worse' and not v['N']['S1']); check('S1: 1.111 does not pass', v['G']['better'] == 'operon' and not v['G']['S1'])
v = V({}, {}); check('equal errors: S1 met, no difference shown', v['N']['S1'] and v['G']['S1'] and v['G']['compare']['pysr']['said'] == 'no difference shown')
w = V(dict(pysr=2.), dict(pysr=[2.] * 41 + [.5] * 19)); check('41 of 60 is significant beside 11 of 11', w['N']['compare']['pysr']['said'].startswith('better') and w['G']['compare']['pysr']['said'].startswith('better'))
w = V({}, dict(pysr=[2.] * 39 + [.5] * 21)); check('39 of 60 is not', w['G']['compare']['pysr']['said'] == 'no difference shown')
check('the two Chwirut tables count as their mean', report.units({'N.Chwirut1': 1., 'N.Chwirut2': 3., 'N.ENSO': 5.}) == {'N.Chwirut': 2., 'N.ENSO': 5.})
B = lambda f, warned, first: report.Block(T[0], 0, dict(formula=f, silent=warned, first='Best formula : ' + first, note=''))
check('silent: a formula without an input', B('3.5', False, '3.5').silent and B('3.5', False, '3.5').hushed); check('silent: warned, and the same formula to the end', B('2*x1', True, '2*x1').silent)
b = B('2*x1', True, '3.5'); check('warned first, another formula at the end: not silent for S2, silent for S3', not b.silent and b.hushed); b = report.Block(T[0], 0, dict(formula=None, note='timeout')); check('no answer is the mean and is not silence', b.r == [2.] and not b.silent and not b.hushed and b.missing == 1)
print(f'{len(bad)} failed'); sys.exit(bool(bad))
