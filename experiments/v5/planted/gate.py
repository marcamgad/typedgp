# Gate of step C1.6, written before the new bugs existed and before the new tests were written.
#   python gate.py bugs.jsonl SRC TEST WORK out.jsonl [workers]
# bugs.jsonl: one object a line: id, module, file (under src/), old, new, wrong (what goes wrong), imports (a list of modules),
# expr (a Haskell expression of type String that uses exported names only).
# A bug counts ("valid") if: `old` stands exactly once in the file; the changed program compiles; and `expr` gives one text in the
# original and another in the changed program (an exception, or no answer in 60 s where the original answers in 10 s, is another text).
# That is settled before the tests are run on it, and no bug is left out for any other reason, nor after its test result is known.
# A valid bug is CAUGHT if the tests of the exact layer (Suites.hs: every test of these specs, no others) report a failure or crash, or do
# not end within ten times the time of the unchanged program.
#   If every failing test is one of LimitSpec or takes a time limit, the bug is run again alone; it counts only if a test fails again.
# Controls: the unchanged program is run at the start, after every 10 bugs and at the end, under the same load. If a test fails in
# a control, the run is void.
# THE GATE IS MET IF: at least 40 bugs are valid, and at least 80% of the valid bugs are caught;
# AND, measured by hpc on the whole test program (typedgp-test, all shards): at least 90% of the expressions of all modules TypedGP.* of
# the library together are run, and at least 90% of those of the modules TypedGP.Exact.* and TypedGP.Files together. Every module below 90% is listed.
# If either part misses, stop and report. Tests may not be changed after the first look at bugs.jsonl.
import json, os, shutil, subprocess, sys, time, threading
from concurrent.futures import ThreadPoolExecutor
bugsfile, SRC, TEST, WORK, OUT = [os.path.abspath(p) for p in sys.argv[1:6]]; workers = int(sys.argv[6]) if len(sys.argv) > 6 else 3
GHC = r'D:\Stock\ghcup\bin\ghc.exe'; ENV = dict(os.environ, GHCUP_INSTALL_BASE_PREFIX=r'D:\Stock', TMP=r'D:\tmp\typedgp-work\tmp', TEMP=r'D:\tmp\typedgp-work\tmp')
HERE = os.path.dirname(os.path.abspath(__file__)); BASE = os.path.join(WORK, 'base')
def sh(a, t, cwd=None):
    s = time.time()
    p = subprocess.Popen(a, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=ENV, cwd=cwd)
    try: o = p.communicate(timeout=t)[0]
    except subprocess.TimeoutExpired:
        subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], capture_output=True); p.communicate(); return None, '', time.time() - s
    return p.returncode, o.decode('utf-8', 'replace').replace('\r', ''), time.time() - s
def compile_(d, main, exe, extra=()):
    return sh([GHC, '-v0', '-w', '-j2', '-O1', '-threaded', '-rtsopts', '-i' + TEST, '-i' + os.path.join(d, 'src'), '-outputdir', os.path.join(d, 'o'), *extra, main, '-o', exe], 1500)
def probe(d, b):
    f = os.path.join(d, 'Probe.hs')
    open(f, 'w', encoding='utf-8', newline='\n').write('module Main (main) where\nimport System.IO\n' + ''.join('import ' + m + '\n' for m in b['imports']) + 'main :: IO ()\nmain = hSetEncoding stdout utf8 >> putStrLn (' + b['expr'] + ')\n')
    rc, o, _ = sh([GHC, '-v0', '-w', '-O1', '-threaded', '-rtsopts', '-i' + os.path.join(d, 'src'), '-outputdir', os.path.join(d, 'p-' + b['id']), '-main-is', 'Main', f, '-o', os.path.join(d, b['id'] + '.exe')], 1500)
    if rc != 0: return 'NOT COMPILED ' + o[:300], 0
    rc, o, t = sh([os.path.join(d, b['id'] + '.exe'), '+RTS', '-M2000m'], 60)
    return ('no answer' if rc is None else o if rc == 0 else 'exception: ' + o)[:4000], t
def tests(d, limit):
    rc, o, t = sh([os.path.join(d, 't.exe'), '+RTS', '-N2', '-M3000m'], limit, d)
    failed = [l[5:] for l in o.splitlines() if l.startswith('FAIL ')]
    return rc, failed, t, 'DONE ' in o
def one(b, limit):
    d = os.path.join(WORK, b['id']); shutil.rmtree(d, ignore_errors=True); os.makedirs(d); r = dict(b, valid=False)
    try:
        shutil.copytree(SRC, os.path.join(d, 'src')); p = os.path.join(d, 'src', b['file']); s = open(p, encoding='utf-8', newline='').read().replace('\r\n', '\n')
        if s.count(b['old']) != 1: r['why'] = 'old text stands %d times' % s.count(b['old']); return r
        open(p, 'w', encoding='utf-8', newline='\n').write(s.replace(b['old'], b['new']))
        with lock: o0, t0 = probe(BASE, b)
        if o0.startswith(('NOT COMPILED', 'exception', 'no answer')) or t0 > 10: r['why'] = 'witness fails on the original: ' + o0[:200]; return r
        o1, _ = probe(d, b)
        if o1.startswith('NOT COMPILED'): r['why'] = o1; return r
        r['original'], r['changed'] = o0[:300], o1[:300]
        if o0 == o1: r['why'] = 'witness gives the same'; return r
        shutil.copytree(os.path.join(BASE, 'o'), os.path.join(d, 'o'))
        rc, o, _ = compile_(d, os.path.join(HERE, 'Suites.hs'), os.path.join(d, 't.exe'))
        if rc != 0: r['why'] = 'tests do not compile: ' + o[:300]; return r
        r['valid'] = True; rc, failed, t, done = tests(d, limit); r.update(rc=rc, failed=failed[:12], nfailed=len(failed), seconds=round(t, 1), ended=done, caught=bool(failed) or not done or rc != 0)
        r['again'] = bool(failed) and done and all(timed(f) for f in failed)
        if r['again']: shutil.copy(os.path.join(d, 't.exe'), os.path.join(WORK, b['id'] + '-t.exe'))
        return r
    except Exception as e: r['why'] = 'gate error ' + repr(e); r['gate_error'] = True; return r
    finally: shutil.rmtree(d, ignore_errors=True)
def timed(name): return name.startswith('Limit') or 'answered' in name or 'soon' in name
lock = threading.Lock()
if __name__ == '__main__':
    bugs = [json.loads(l) for l in open(bugsfile, encoding='utf-8')]; assert len({b['id'] for b in bugs}) == len(bugs)
    if not os.path.exists(os.path.join(BASE, 't.exe')):
        shutil.rmtree(BASE, ignore_errors=True); os.makedirs(BASE); shutil.copytree(SRC, os.path.join(BASE, 'src'))
        rc, o, _ = compile_(BASE, os.path.join(HERE, 'Suites.hs'), os.path.join(BASE, 't.exe')); assert rc == 0, o[:2000]
    rc, failed, t, done = tests(BASE, 900); print('control 0:', rc, failed, round(t, 1), 's', done, flush=True); assert rc == 0 and done and not failed
    limit = max(120, 10 * t); controls = [True]; res = []
    out = open(OUT, 'w', encoding='utf-8', newline='\n')
    def job(x):
        if x is None: rc, failed, t, done = tests(BASE, limit); ok = rc == 0 and done and not failed; controls.append(ok); print('control:', ok, failed[:3], round(t, 1), flush=True); return
        r = one(x, limit); res.append(r); out.write(json.dumps(r, ensure_ascii=False) + '\n'); out.flush()
        print(r['id'], r['module'], ('caught' if r['caught'] else 'SURVIVED') if r['valid'] else 'not valid: ' + r.get('why', '')[:160], r.get('nfailed', ''), (r.get('failed') or [''])[0][:90], flush=True)
    jobs = []
    for i, b in enumerate(bugs): jobs.append(b); (i % 10 == 9) and jobs.append(None)
    with ThreadPoolExecutor(workers) as ex: list(ex.map(job, jobs + [None]))
    for r in res:
        if r.get('again'):
            rc, o, t = sh([os.path.join(WORK, r['id'] + '-t.exe'), '+RTS', '-N2', '-M3000m'], limit); r['caught'] = rc != 0; print(r['id'], 'again, alone:', 'caught' if rc != 0 else 'SURVIVED', flush=True); os.remove(os.path.join(WORK, r['id'] + '-t.exe'))
    out.close(); open(OUT, 'w', encoding='utf-8', newline='\n').writelines(json.dumps(r, ensure_ascii=False) + '\n' for r in sorted(res, key=lambda r: r['id']))
    V = [r for r in res if r['valid']]; C = [r for r in V if r['caught']]
    print('bugs %d, valid %d, caught %d (%.1f%%); controls %s; gate errors %d' % (len(bugs), len(V), len(C), 100 * len(C) / max(1, len(V)), 'all clean' if all(controls) else 'FAILED: RUN VOID', sum(bool(r.get('gate_error')) for r in res)))
    print('GATE, PLANTED BUGS:', 'PASS' if all(controls) and len(V) >= 40 and len(C) >= 0.8 * len(V) and not any(r.get('gate_error') for r in res) else 'FAIL')
