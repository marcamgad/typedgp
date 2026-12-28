#!/usr/bin/env python
"""Checks files.jsonl without gen.py: python verify.py

Own JSON reader, byte by byte, stricter than JSON: no field twice, texts escaped only the way TypedGP does it, whole
numbers below 2^63 only. Then every entry of an intact file must be, but for its id, an entry that the program really
wrote (made.jsonl, ../in, ../../c12/redteam/runs.jsonl). A damaged file must fail somewhere, except the kind
"unnoticeable text change", which must read well and contain an entry that nobody ever wrote.
"""
import collections, hashlib, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); DOC = 'Claims checked by TypedGP. Do not edit statuses by hand: typedgp --audit replays the evidence. See docs/CONJECTURE_PROTOCOL.md.'
class No(Exception): pass
class Reader:
    def __init__(self, b): self.b = b; self.i = 0; self.depth = 0
    def peek(self): return self.b[self.i:self.i + 1]
    def ws(self):
        while self.peek() in (b' ', b'\t', b'\n', b'\r'): self.i += 1
    def take(self, x):
        if self.b[self.i:self.i + len(x)] != x: raise No('%r expected at %d' % (x, self.i))
        self.i += len(x)
    def file(self):
        v = self.value()
        if self.i != len(self.b): raise No('something after the end')
        return v
    def value(self):
        self.ws(); c = self.peek()
        if c == b'{': v = self.items(b'}')
        elif c == b'[': v = self.items(b']')
        elif c == b'"': v = self.text()
        elif c.isdigit():
            j = self.i
            while self.peek().isdigit(): self.i += 1
            t = self.b[j:self.i]
            if t[:1] == b'0' and len(t) > 1 or len(t) > 19 or int(t) > 2 ** 63 - 1: raise No('number')
            v = int(t)
        else: raise No('no value that a registry can have at %d' % self.i)
        self.ws(); return v
    def items(self, end):
        self.depth += 1
        if self.depth > 6: raise No('too deep')
        self.i += 1; self.ws(); obj = end == b'}'; out = {} if obj else []
        if self.peek() == end: self.i += 1; self.depth -= 1; return out
        while True:
            if obj:
                self.ws(); k = self.text(); self.ws(); self.take(b':')
                if k in out: raise No('field twice')
                out[k] = self.value()
            else: out.append(self.value())
            if self.peek() == end: self.i += 1; self.depth -= 1; return out
            self.take(b',')
    def text(self):
        self.take(b'"'); o = []; b = self.b
        while True:
            if self.i >= len(b): raise No('text not closed')
            c = b[self.i]
            if c == 34: self.i += 1; return ''.join(o)
            if c < 32: raise No('control character')
            if c == 92:
                e = b[self.i + 1:self.i + 2]
                if e in (b'"', b'\\', b'n', b'r', b't') and e: o.append({b'"': '"', b'\\': '\\', b'n': '\n', b'r': '\r', b't': '\t'}[e]); self.i += 2; continue
                h = b[self.i + 1:self.i + 6]
                if len(h) == 5 and h[:3] == b'u00' and h[3:4] in b'01' and h[4:] in b'0123456789abcdef' and int(h[1:], 16) not in (9, 10, 13): o.append(chr(int(h[1:], 16))); self.i += 6; continue
                raise No('escape at %d' % self.i)
            n = 1 if c < 128 else 2 if 0xc2 <= c < 0xe0 else 3 if 0xe0 <= c < 0xf0 else 4 if 0xf0 <= c < 0xf5 else 0; x = b[self.i:self.i + n]
            if not n or len(x) < n or any(y & 0xc0 != 0x80 for y in x[1:]): raise No('UTF-8')
            v = c if n == 1 else c & (0xff >> n + 1)
            for y in x[1:]: v = v << 6 | y & 63
            if v < (0, 0, 0x80, 0x800, 0x10000)[n] or 0xd800 <= v < 0xe000 or v > 0x10ffff: raise No('UTF-8')
            o.append(chr(v)); self.i += n
S, L, M, N = 'text', 'texts', 'map', 'number'
ENTRY = dict(id=S, statement=S, symbols=M, origin=S, related=L, status=S, formalisation=S, history='records')
REC = {'search': dict(budget=N, seed=N, tried=N, admissible=N, held=N), 'counterexample': dict(values=M, method=S, budget=N, seed=N, stage=S), 'proof': dict(method=S, conditions=L), 'attempt': dict(method=S), 'lean': dict(lean=S, mathlib=S, statement=S, tactic=S, axioms=L)}
WORDS = {'observed', 'conjectured', 'conditionally proved', 'symbolically derived', 'formally verified', 'refuted'}; STAGE = {'simple', 'boundary', 'random', 'no search: the claim has no variables'}
def fits(v, t): return isinstance(v, str) if t == S else type(v) is int if t == N else isinstance(v, list) and all(isinstance(x, str) for x in v) if t == L else isinstance(v, dict) and all(isinstance(x, str) for x in v.values()) if t == M else isinstance(v, list) and bool(v)
def shape(o, spec, what):
    if not isinstance(o, dict): raise No(what + ' is no object')
    if set(o) != set(spec): raise No('%s: fields %s' % (what, sorted(set(o) ^ set(spec))[:3]))
    for k, t in spec.items():
        if not fits(o[k], t): raise No('%s: type of %s' % (what, k))
def fraction(s): a, _, b = s.partition('/'); a = a[1:] if a[:1] == '-' else a; return all(x and all(c in '0123456789' for c in x) for x in ([a, b] if '/' in s else [a]))
def version(t):
    w = t.replace(',', '').split(' '); return len(w) == 6 and t.count(',') == 1 and w[0] == 'typedgp' and w[2] == 'version' and w[4] == 'phase' and w[3].isdigit() and w[5].isdigit() and all(p.isdigit() for p in w[1].split('.'))
def garbled(x):
    """a run of signs outside ASCII that is UTF-8 read in a one-byte code"""
    run = ''
    for c in x + ' ':
        if c > '\x7f': run += c; continue
        if len(run) > 1:
            for e in ('cp1252', 'cp437', 'latin-1'):
                try: run.encode(e).decode('utf8'); return True
                except UnicodeError: pass
        run = ''
    return False
def texts(v): return [v] if isinstance(v, str) else [t for x in v for t in texts(x)] if isinstance(v, list) else [t for k, x in v.items() for t in [k] + texts(x)] if isinstance(v, dict) else []
def registry(b):
    d = Reader(b).file()
    if not isinstance(d, dict) or set(d) != {'description', 'entries'}: raise No('not a registry')
    if d['description'] != DOC: raise No('description')
    if not isinstance(d['entries'], list): raise No('entries')
    ids = set()
    for e in d['entries']:
        shape(e, ENTRY, 'entry'); i = e['id']
        if i[:2] != 'C-' or len(i) < 6 or any(c not in '0123456789' for c in i[2:]) or i in ids: raise No('id')
        ids.add(i); s = 'observed'
        for h in e['history']:
            if not isinstance(h, dict) or not isinstance(h.get('kind'), str) or h['kind'] not in REC: raise No('kind of record')
            shape(h, {**{'from': S, 'to': S, 'tool': S, 'kind': S}, **REC[h['kind']]}, 'record')
            if h['from'] != s or h['to'] not in WORDS: raise No('chain')
            if not version(h['tool']): raise No('tool')
            if h['kind'] == 'search' and not h['held'] <= h['admissible'] <= h['tried'] <= h['budget']: raise No('counts')
            if h['kind'] == 'counterexample' and (h['stage'] not in STAGE or not all(map(fraction, h['values'].values()))): raise No('counterexample')
            s = h['to']
        if s != e['status'] or not e['statement']: raise No('status')
    if any(garbled(t) for t in texts(d)): raise No('wrong encoding')
    return d
def key(e): return json.dumps({k: v for k, v in e.items() if k != 'id'}, sort_keys=True)
def main():
    real = set(); at = lambda *p: os.path.join(HERE, *p); rd = lambda p: open(p, encoding='utf8')
    for l in rd(at('made.jsonl')): real |= {key(e) for e in json.loads(json.loads(l))['entries']}
    for f in ('conjectures.json', 'discoveries.json'): real |= {key(e) for e in json.load(rd(at('..', 'in', f)))['entries']}
    for l in rd(at('..', '..', 'c12', 'redteam', 'runs.jsonl')): x = json.loads(l); 'entry' in x and real.add(key(x['entry']))
    ls = [json.loads(l) for l in rd(at('files.jsonl'))]; bad = []; h = hashlib.sha256(); C = collections.Counter(); W = collections.Counter(); size = 0; seen = set(); most = 0
    if ['files/' + n for n in sorted(os.listdir(at('files')))] != [l['file'] for l in ls]: bad.append('names')
    for l in ls:
        b = open(at(l['file']), 'rb').read(); h.update(b); size = max(size, len(b)); C[l['truth'], l['kind']] += 1
        if b in seen: bad.append((l['file'], 'same as another'))
        seen.add(b)
        try: d = registry(b); why = None
        except No as x: d = None; why = str(x)
        if l['truth'] == 'intact':
            if d is None: bad.append((l['file'], l['kind'], why))
            elif not all(key(e) in real for e in d['entries']): bad.append((l['file'], 'an entry nobody wrote'))
            else: most = max(most, len(d['entries']))
        elif l['kind'] == 'unnoticeable text change':
            if d is None or all(key(e) in real for e in d['entries']): bad.append((l['file'], l['kind'], why))
        elif d is not None: bad.append((l['file'], l['kind'], l['why'], 'reads as intact'))
        else: W[''.join(c for c in why.split(' at ')[0] if not c.isdigit())[:40]] += 1
    D = sum(n for (t, _), n in C.items() if t == 'damaged')
    for (t, k), n in sorted(C.items(), key=lambda x: (x[0][0], -x[1])): print('%5d %5.1f%%  %-8s %s' % (n, 100 * n / (D if t == 'damaged' else len(ls) - D), t, k)); t == 'damaged' and (n > .15 * D or k.startswith('unnot') and n >= .05 * D) and bad.append(('share', k))
    print('damaged', D, 'intact', len(ls) - D, 'kinds of damage', sum(t == 'damaged' for t, _ in C), 'largest file', size, 'most entries', most); print('found out by:', W.most_common(30))
    if size > 20480: bad.append('size')
    print('files.jsonl', hashlib.sha256(open(at('files.jsonl'), 'rb').read()).hexdigest()); print('all files in order', h.hexdigest()); print('disagreements', len(bad)); [print(b) for b in bad[:30]]; return bool(bad)
if __name__ == '__main__': sys.exit(main())
