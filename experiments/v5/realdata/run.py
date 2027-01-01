"""Runs the real-data study. Rules: docs/REAL_DATA_STUDY.md.
  python run.py real            the study, or the rest of it after an interruption
  python run.py dry OUT SECONDS [TABLES]  made-up tables with a short limit
One file for each finished job; it is never replaced. Only jobs without a file are run. It prints progress and failures, never a formula, a value or an error.
If anything but a program fails, everything stops (exit code 2). Ctrl-C is an interruption: unfinished jobs leave no file."""
import collections, hashlib, json, os, queue, random, subprocess, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = 'D:/Stock/realdata'; EXE = ROOT + '/program/typedgp.exe'; LINUX = '/mnt/d/Stock/realdata/operon/bin/python'
PROGRAMS = ['typedgp', 'pysr', 'operon', 'regression', 'boosting', 'mean', 'law']; GAP = 60
SLOTS = 4; COPIES = dict(light=4, pysr=2, operon=2)  # four jobs at a time; never more than two of PySR or two of Operon, for the memory
ENV = dict(JULIA_DEPOT_PATH='D:\\Stock\\sr\\julia', PYTHON_JULIAPKG_PROJECT='D:\\Stock\\sr\\juliaproj', PYTHON_JULIAPKG_OFFLINE='yes', PYTHON_JULIACALL_THREADS='1', JULIA_NUM_THREADS='1',
           OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', PYTHONUTF8='1', TMP='D:\\Stock\\sr\\tmp', TEMP='D:\\Stock\\sr\\tmp')
sys.path.insert(0, HERE)
from programs import HARD, fingerprint

def sha(path):
    """Text with Unix line ends, so that the hash is the one of the published file."""
    b = open(path, 'rb').read(); return hashlib.sha256(b.replace(b'\r\n', b'\n') if path.endswith(('.py', '.txt', '.md', '.toml')) else b).hexdigest()
def tree(folder):
    """One hash for all files of an installed program, but for what Python and Julia compile by themselves."""
    out = []
    for d, ds, fs in os.walk(folder):
        ds[:] = [x for x in ds if x != '__pycache__']; out += [os.path.join(d, f) for f in fs if not f.endswith('.pyc')]
    h = hashlib.sha256()
    for f in sorted(out, key=lambda f: os.path.relpath(f, folder).replace('\\', '/')): h.update(os.path.relpath(f, folder).replace('\\', '/').encode() + b'\0' + hashlib.sha256(open(f, 'rb').read()).digest())
    return h.hexdigest()
def check_hashes():
    """Every line of RUN_HASHES.txt must hold: code, programs, data. So must the hash of the rules."""
    if sha(os.path.join(HERE, '../../../docs/REAL_DATA_STUDY.md')) != open(os.path.join(HERE, 'RULES_SHA256')).read().split()[0]: raise SystemExit('The rules are not the published ones. Nothing was run.')
    for l in open(os.path.join(HERE, 'RUN_HASHES.txt'), encoding='utf-8'):
        if l.strip():
            h, f = l.split(maxsplit=1); f = f.strip(); p = f if os.path.isabs(f) else os.path.join(HERE, f)
            if (tree(p[:-2]) if p.endswith('/*') else sha(p)) != h: raise SystemExit(f'{f} is not the published file. Nothing was run.')
    return sha(os.path.join(HERE, 'RUN_HASHES.txt'))

def command(kind):
    code = os.path.join(HERE, 'programs.py')
    if kind != 'operon': return [sys.executable, '-u', code, kind, EXE]
    return ['wsl.exe', '--', 'env', 'OMP_NUM_THREADS=1', 'OPENBLAS_NUM_THREADS=1', LINUX, '-u', '/mnt/' + code[0].lower() + code[2:].replace('\\', '/'), kind]

class Stop(Exception): pass
class Died(Exception): pass
class Late(Exception): pass
class Worker:
    """One process that answers jobs, loaded and compiled before its first job."""
    def __init__(self, kind, log):
        self.kind, self.log = kind, log; cmd = command(kind)
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=open(log, 'ab'), env={**os.environ, **ENV}, text=True, encoding='utf-8', cwd=HERE)
        self.q = queue.Queue(); threading.Thread(target=self.read, daemon=True).start()
    def read(self):
        for l in self.p.stdout: self.q.put(l)
        self.q.put(None)
    def get(self, limit, stop=lambda: False):
        end = time.time() + limit
        while True:
            try: l = self.q.get(timeout=0.25)
            except queue.Empty:
                if stop(): raise KeyboardInterrupt
                if time.time() > end: raise Late
                continue
            if l is None: raise Died
            return json.loads(l)
    def ready(self):
        try: a = self.get(900)
        except (Died, Late): raise Stop(f'{self.kind} does not start')
        self.pid, self.boot = a['pid'], a['boot']; return self
    def ask(self, job, limit, stop):
        try: self.p.stdin.write(json.dumps(job) + '\n'); self.p.stdin.flush()
        except OSError: raise Died
        return self.get(limit, stop)
    def kill(self):
        if self.kind == 'operon' and hasattr(self, 'pid'): subprocess.run(['wsl.exe', '--', 'kill', '-9', str(self.pid)], capture_output=True)
        if self.p.poll() is None: subprocess.run(['taskkill', '/T', '/F', '/PID', str(self.p.pid)], capture_output=True)

BASELINE = 4 * 3600  # seconds; the programs that do not search have no limit, but a process that hangs must end
def limit(program, t): return t['limit'] * HARD if program in PROGRAMS[:3] else BASELINE
def kind(program): return program if program in ('pysr', 'operon') else 'light'
def jobs(tables):
    """Every program on every held-out block, in one mixed order."""
    out = [(p, t['id'], b) for t in tables for b in range(len(t['blocks'])) for p in PROGRAMS if p != 'law' or t['law'] is not None]
    random.Random(1).shuffle(out); return out
def job(program, t, block):
    """What the program is given. Only the four programs without a formula see the held-out rows, and of those only the inputs."""
    from tables import split
    train, held = split(t, block); j = dict(program=program, names=t['names'], X=[t['X'][i] for i in train], y=[t['y'][i] for i in train], limit=t['limit'], seed=1)
    if kind(program) == 'light' and program != 'typedgp': j['Xh'] = [t['X'][i] for i in held]
    if program == 'law': j['law'] = {k: [v[i] for i in held] if k == 'speed' else v for k, v in t['law'].items()}
    return j

def run(tables, out, stamp):
    """Returns the number of finished jobs."""
    os.makedirs(out + '/jobs', exist_ok=True); T = {t['id']: t for t in tables}; order = jobs(tables); name = lambda j: f'{out}/jobs/{j[1]}.{j[2]}.{j[0]}.json'
    try: lock = open(out + '/lock', 'x')
    except FileExistsError:
        if subprocess.run(['tasklist', '/FI', 'PID eq ' + open(out + '/lock').read(), '/NH'], capture_output=True, text=True).stdout.lower().count('python'): raise SystemExit('a run is going on')
        lock = open(out + '/lock', 'w')
    lock.write(str(os.getpid())); lock.close(); log = open(out + '/run.log', 'a', encoding='utf-8'); mutex = threading.Lock()
    def say(text):
        with mutex: l = time.strftime('%Y-%m-%d %H:%M:%S ') + text; print(l, flush=True); log.write(l + '\n'); log.flush()
    done = [j for j in order if os.path.exists(name(j))]
    for j in done:
        if json.load(open(name(j), encoding='utf-8'))['stamp'] != stamp: raise SystemExit('a saved result belongs to other code. Nothing was run.')
    todo = collections.deque(j for j in order if not os.path.exists(name(j))); say(f"{'RESTART' if os.path.getsize(out + '/run.log') else 'start'}: {len(done)} of {len(order)} jobs have a result, {len(todo)} to do, code {stamp[:12]}")
    halt = threading.Event(); why = []; slept = [0.0]; count = [len(done)]; begun = time.time()
    try: import ctypes; ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)  # the computer stays awake while this process lives
    except Exception: pass
    free = {w: [] for w in COPIES}
    def slot(k):
        try:
            while not halt.is_set():
                with mutex:
                    if not todo: return
                    j = next((j for j in todo if free[kind(j[0])]), None)  # the first job in the order whose program is free
                    if j: todo.remove(j); w = free[kind(j[0])].pop()
                if j is None: time.sleep(0.1); continue
                p, tid, b = j; give = job(p, T[tid], b); t = time.time(); sent = time.strftime('%Y-%m-%d %H:%M:%S'); lost = None
                try: a = w.ask(give, limit(p, T[tid]) + 10, lambda: halt.is_set() or slept[0] > t)
                except Late: a = dict(note='timeout'); lost = 'late'
                except Died: a = dict(note='crash'); lost = 'died'
                except KeyboardInterrupt: a = None
                if halt.is_set(): return
                if lost or a is None or slept[0] > t:
                    boot = w.boot; w.kill(); W.remove(w); w = Worker(kind(p), w.log); W.append(w); w.ready()
                    if a is None or slept[0] > t or w.boot != boot:  # the computer slept, or Linux was restarted: no result, once more
                        say(f'RESTART of one job after an interruption: {tid} block {b} {p}')
                        with mutex: todo.appendleft(j); free[w.kind].append(w)
                        continue
                elif a['received'] != fingerprint(give['X'], give['y']): raise Stop('a program received other numbers than were sent')
                if a.get('seconds', 0) > limit(p, T[tid]): a = dict(note='timeout', late=a)
                f = name(j); tmp = f + '.part'
                with open(tmp, 'w', encoding='utf-8') as h: json.dump(dict(a, program=p, table=tid, block=b, stamp=stamp, start=sent, end=time.strftime('%Y-%m-%d %H:%M:%S'), slot=k), h); h.flush(); os.fsync(h.fileno())
                if os.path.exists(f): raise Stop('a result would have been replaced')
                os.rename(tmp, f)
                with mutex: count[0] += 1; free[w.kind].append(w)
                if a.get('formula') is None and a.get('values') is None and a['note'] != 'no law': say(f"no answer: {tid} block {b} {p}: {' '.join(a['note'].split())[-160:]}")
        except Stop as e: why.append(str(e)); halt.set()
        except Exception as e: why.append(f'{type(e).__name__}: {e}'); halt.set()
    W = []
    try:
        for w, n in COPIES.items(): W += [Worker(w, f'{out}/worker.{w}{i}.log') for i in range(n)]
        for w in W: w.ready(); free[w.kind].append(w)
        say('all programs are loaded'); S = [threading.Thread(target=slot, args=(k,)) for k in range(SLOTS)]; [s.start() for s in S]; last = shown = time.time()
        while any(s.is_alive() for s in S):
            time.sleep(1); now = time.time()
            if now - last > GAP: slept[0] = now; say(f'INTERRUPTION: the computer stood still for {now - last:.0f} seconds')
            last = now
            if now - shown > 600: shown = now; say(f'{count[0]} of {len(order)} jobs, {(now - begun) / 3600:.1f} h')
    except KeyboardInterrupt: why.append('stopped by hand')
    except Stop as e: why.append(str(e))
    finally:
        halt.set(); [s.join(900) for s in locals().get('S', [])]
        for w in list(W): w.kill()
        say(f"{'STOPPED: ' + '; '.join(why) if why else 'finished'}: {count[0]} of {len(order)} jobs have a result"); log.close(); os.remove(out + '/lock')
    return 2 if why else 0

if __name__ == '__main__':
    if sys.argv[1] == 'real':
        from tables import build
        raise SystemExit(run(build(ROOT), ROOT + '/results', check_hashes()))
    from madeup import build
    T = build(float(sys.argv[3])); T = [t for t in T if len(sys.argv) < 5 or t['id'] in sys.argv[4].split(',')]
    raise SystemExit(run(T, sys.argv[2], 'dry'))
