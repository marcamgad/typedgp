#!/usr/bin/env python
"""Damaged and intact registry files. python gen.py [FOLDER] -> files/, files.jsonl. One seed, same files every time.

Reads made.jsonl (registries written by the program), the two registries in ../in and my own earlier runs
(../../c12/redteam/runs.jsonl). It never runs the program.
"""
import base64, collections, gzip, json, os, random, re, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); IN = os.path.join(HERE, '..', 'in'); C12 = os.path.join(HERE, '..', '..', 'c12', 'redteam'); OUT = sys.argv[1] if len(sys.argv) > 1 else HERE
SEED = 281213; LIMIT = 20000; r = random.Random(SEED)
DESC = json.load(open(os.path.join(IN, 'conjectures.json'), encoding='utf8'))['description']

# ---------------------------------------------------------------- writing as the program does
SHORT = {'"': '\\"', '\\': '\\\\', '\n': '\\n', '\r': '\\r', '\t': '\\t'}
def q(s): return '"' + ''.join(SHORT.get(c) or ('\\u%04x' % ord(c) if c < ' ' else c) for c in s) + '"'
def dump(x, ind=0):
    p = '  ' * ind
    if isinstance(x, dict): return '{\n' + ',\n'.join('%s  %s: %s' % (p, q(k), dump(v, ind + 1)) for k, v in x.items()) + '\n' + p + '}' if x else '{}'
    if isinstance(x, list): return '[' + ', '.join(dump(v) for v in x) + ']' if not any(isinstance(v, (dict, list)) for v in x) else '[\n' + ',\n'.join(p + '  ' + dump(v, ind + 1) for v in x) + '\n' + p + ']'
    return q(x) if isinstance(x, str) else json.dumps(x)
def text(d, nl='\r\n'): return (dump(d) + '\n').replace('\n', nl)
def reg(es): return {'description': DESC, 'entries': es}

# ---------------------------------------------------------------- is a file still a complete registry? (verify.py has its own test)
class Bad(Exception): pass
EF = ['id', 'statement', 'symbols', 'origin', 'related', 'status', 'formalisation', 'history']; HEAD = ['from', 'to', 'tool', 'kind']
RF = {'search': ['budget', 'seed', 'tried', 'admissible', 'held'], 'counterexample': ['values', 'method', 'budget', 'seed', 'stage'], 'proof': ['method', 'conditions'], 'attempt': ['method'], 'lean': ['lean', 'mathlib', 'statement', 'tactic', 'axioms']}
STATUS = ['observed', 'conjectured', 'conditionally proved', 'symbolically derived', 'formally verified', 'refuted']
STAGES = ['simple', 'boundary', 'random', 'no search: the claim has no variables']
def need(x):
    if not x: raise Bad()
def pairs(ps): need(len({k for k, _ in ps}) == len(ps)); return dict(ps)
def number(s): need(re.fullmatch('0|[1-9][0-9]*', s) and int(s) < 2 ** 63); return int(s)
def no(s): raise Bad()
def strs(x): need(isinstance(x, list) and all(isinstance(s, str) for s in x))
def smap(x): need(isinstance(x, dict) and all(isinstance(s, str) for s in x.values()))
def mojibake(s):
    for m in re.findall('[^\x00-\x7f]{2,}', s):
        for enc in ('cp1252', 'cp437', 'latin-1'):
            try: m.encode(enc).decode('utf8'); return True
            except UnicodeError: pass
    return False
def data(b):
    """the registry in the bytes b, or None if anything is wrong with it"""
    try:
        s = b.decode('utf8'); need(s[:1] != '\ufeff'); d = json.loads(s, object_pairs_hook=pairs, parse_int=number, parse_float=no, parse_constant=no)
        for t in re.findall(r'"(?:[^"\\]|\\.)*"', s, re.S): need(q(json.loads(t)) == t)
        need(not mojibake(s)); need(isinstance(d, dict) and set(d) == {'description', 'entries'} and d['description'] == DESC and isinstance(d['entries'], list)); ids = set()
        for e in d['entries']:
            need(isinstance(e, dict) and set(e) == set(EF) and all(isinstance(e[k], str) for k in ('id', 'statement', 'origin', 'status', 'formalisation'))); need(re.fullmatch(r'C-[0-9]{4,}', e['id']) and e['id'] not in ids and e['statement']); ids.add(e['id']); strs(e['related']); smap(e['symbols']); need(isinstance(e['history'], list) and e['history']); at = 'observed'
            for h in e['history']:
                need(isinstance(h, dict) and isinstance(h.get('kind'), str) and h['kind'] in RF and set(h) == set(HEAD + RF[h['kind']])); need(h['from'] == at and h['to'] in STATUS and re.fullmatch(r'typedgp [0-9.]+, version \d+ phase \d+', h['tool'])); at = h['to']
                for k, v in h.items():
                    if k in ('budget', 'seed', 'tried', 'admissible', 'held'): need(type(v) is int)
                    elif k == 'values': smap(v); need(all(re.fullmatch(r'-?\d+(/\d+)?', x) for x in v.values()))
                    elif k in ('conditions', 'axioms'): strs(v)
                    else: need(isinstance(v, str))
                if h['kind'] == 'search': need(h['held'] <= h['admissible'] <= h['tried'] <= h['budget'])
                if h['kind'] == 'counterexample': need(h['stage'] in STAGES)
            need(at == e['status'])
        return d
    except (Bad, ValueError, RecursionError, TypeError): return None

# ---------------------------------------------------------------- sources
def lines(p): return [json.loads(l) for l in open(p, encoding='utf8')]
MADE = [s.encode('utf8') for s in lines(os.path.join(HERE, 'made.jsonl'))]; MADE = [b for b in MADE if len(b) <= LIMIT]
OWN = [e for b in MADE for e in json.loads(b)['entries']]; REAL = [e for f in ('conjectures.json', 'discoveries.json') for e in json.load(open(os.path.join(IN, f), encoding='utf8'))['entries']]; RUNS = [x['entry'] for x in lines(os.path.join(C12, 'runs.jsonl')) if 'entry' in x]
ODDO = [e for e in OWN if re.search('[^ -~]|["\\\\{}<>]', e['origin'])]; NONASCII = [e for e in OWN + REAL if re.search('[\u00a0-\U0010ffff]', dump(e))]; LONG = [e for e in RUNS if len(e['history']) > 2]
def entries(n, pools=None):
    out, seen = [], set(); pools = pools or [OWN, REAL, RUNS, RUNS, LONG]
    while len(out) < n:
        e = r.choice(r.choice(pools))
        if e['statement'] not in seen: seen.add(e['statement']); out.append(json.loads(json.dumps(e)))
    g = r.random(); k = 0
    for e in out: k += 1 if g < .8 else r.randint(1, 30); e['id'] = 'C-%04d' % k
    return out
def base(n=None, top=LIMIT - 1500, pools=None):
    """(registry, line end)"""
    while True:
        d = reg(entries(n or r.choice([1, 1, 2, 2, 3, 3, 4, 5, 6, 8]), pools)); nl = r.choice(['\r\n', '\r\n', '\n'])
        if len(text(d, nl).encode('utf8')) <= top: return d, nl
def bb(**k): d, nl = base(**k); return text(d, nl).encode('utf8')
def allobj(d):
    if isinstance(d, dict): yield d; d = list(d.values())
    if isinstance(d, list):
        for x in d: yield from allobj(x)
def recs(d): return [h for e in d['entries'] for h in e['history']]
FILES = []; SEEN = set(); COUNT = collections.Counter(); LETTERS = []
def add(truth, kind, why, b):
    if b in SEEN or len(b) > LIMIT: return False
    SEEN.add(b); FILES.append((truth, kind, why, b)); COUNT[truth, kind] += 1; return True

# ---------------------------------------------------------------- intact
def relayout(d, how):
    s = dump(d) + '\n'
    if how == 'line ends LF': return s
    if how == 'line ends CR': return s.replace('\n', '\r')
    if how == 'on one line': return json.dumps(d, ensure_ascii=False, separators=(',', ':')).replace('\\b', '\\u0008').replace('\\f', '\\u000c') if not re.search(r'\\\\[bf]', s) else None
    if how == 'indented by tabs' or how == 'indented by four spaces': u = '\t' if 'tabs' in how else '    '; return re.sub(r'(?m)^(?:  )+', lambda m: u * (len(m[0]) // 2), s).replace('\n', r.choice(['\n', '\r\n']))
    if how == 'no line end at the end': return s[:-1].replace('\n', '\r\n')
    if how == 'blank lines': return ''.join(l + '\n' * r.choice([1, 1, 1, 2, 3]) for l in s.split('\n')[:-1])
    if how == 'space at the ends of lines': return ''.join(l + ' ' * r.choice([0, 0, 1, 3]) + '\t' * r.choice([0, 0, 1]) + '\r\n' for l in s.split('\n')[:-1])
    if how == 'space before and after': return r.choice(['\n', '  ', '\r\n\r\n', '\t', ' \n ' * 40]) + s + r.choice(['\n\n', '   ', '\t\r\n', '\n' * 300])
    if how == 'mixed line ends': return ''.join(l + r.choice(['\n', '\r\n']) for l in s.split('\n')[:-1])
    if how == 'random white space':
        w = lambda: ''.join(r.choice(' \t\n\r') for _ in range(r.choice([0, 0, 1, 1, 2, 5]))); return w() + ''.join(t + w() for t in re.findall(r'"(?:[^"\\]|\\.)*"|\d+|[][{},:]', s))
    if how.startswith('fields in another order'):
        def sh(x):
            if isinstance(x, dict): k = list(x); r.shuffle(k); return {a: sh(x[a]) for a in k}
            return [sh(v) for v in x] if isinstance(x, list) else x
        return text(sh(d), r.choice(['\n', '\r\n']))
    if how == 'fields sorted by name': return text(json.loads(json.dumps(d, sort_keys=True)), r.choice(['\n', '\r\n']))
def intact():
    for b in MADE: add('intact', 'as the program wrote it', 'written by typedgp.exe', b)
    hows = ['line ends LF', 'line ends CR', 'on one line', 'indented by tabs', 'indented by four spaces', 'no line end at the end', 'blank lines', 'space at the ends of lines', 'space before and after', 'mixed line ends', 'random white space', 'fields in another order', 'fields sorted by name']
    n = 0
    while n < 220: d, nl = base(top=LIMIT); n += add('intact', 'real entries put together', 'unchanged entries, new ids, laid out as the program does', text(d).encode('utf8'))
    for h in hows:
        n = 0
        while n < 46:
            d, _ = base(top=15000, pools=[ODDO, OWN, REAL, RUNS] if n % 2 else None); s = relayout(d, h); n += bool(s) and add('intact', 'other layout: ' + h, 'the same data, ' + h, s.encode('utf8'))
        s = relayout(reg([]), h)
        if s: add('intact', 'no entries', 'an empty registry, ' + h, s.encode('utf8'))
    add('intact', 'no entries', 'an empty registry', text(reg([])).encode('utf8')); add('intact', 'no entries', 'an empty registry, list spread over lines', text(reg([])).replace('[]', '[\r\n  ]').encode('utf8'))

# ---------------------------------------------------------------- damage; each returns (bytes, why)
def pos(b, n=1): return r.randrange(len(b) - n + 1)
def d_byte(): b = bb(); i = pos(b); c = r.choice([r.randrange(256), r.randrange(32, 127)]); return b[:i] + bytes([c]) + b[i + 1:], 'byte %d: %02x became %02x' % (i, b[i], c)
def d_bit(): b = bb(); i = pos(b); c = b[i] ^ 1 << r.randrange(8); return b[:i] + bytes([c]) + b[i + 1:], 'one bit of byte %d: %02x became %02x' % (i, b[i], c)
def d_lost(): b = bb(); n = r.choice([1, 1, 1, 2, 3, 8, 40]); i = pos(b, n); return b[:i] + b[i + n:], '%d byte(s) lost at %d' % (n, i)
def d_added(): b = bb(); i = pos(b); x = r.choice([bytes([r.randrange(256)]), b[i:i + r.choice([1, 2, 9])], b'\x00', b'"', b'}', b'x']); return b[:i] + x + b[i:], '%r put in at %d' % (x, i)
def d_cut(): b = bb(); i = r.choice([pos(b), pos(b), r.randrange(1, 60), len(b) - r.randrange(2, 60), len(b) // 512 * 512, len(b) // 4096 * 4096]); return b[:max(i, 1)], 'cut off after %d of %d bytes' % (max(i, 1), len(b))
def d_start(): b = bb(); i = r.choice([pos(b), r.randrange(1, 30), 512]); return b[i:], 'the first %d bytes are missing' % i
def d_empty():
    x = r.randrange(5); n = r.choice([1, 2, 3, 7, 16, 100, 511, 512, 1024, 4096, 8192, r.randrange(1, 9000)])
    return [(b'', 'empty file'), (bytes(n), '%d zero bytes' % n), (b'\xff' * n, '%d bytes ff' % n), (r.choice([b' ', b'\n', b'\r\n', b'\t']) * n, 'white space only'), (b'\xef\xbb\xbf' + r.choice([b'', b'\r\n', b' ' * n]), 'byte order mark and nothing else')][x]
def block(b): n = r.choice([64, 256, 512, 512, 1024, 4096]); k = max(1, len(b) // n); i = r.randrange(k) * n; return i, min(i + n, len(b))
def d_zero(): b = bb(); i, j = block(b); return b[:i] + bytes(j - i) + b[j:], 'bytes %d to %d are zero' % (i, j)
def d_zerotail(): b = bb(); i = r.choice([pos(b), len(b) // 512 * 512, len(b)]); n = r.choice([len(b) - i, 512 - i % 512, 4096 - i % 4096]) or 7; return b[:i] + bytes(n), 'from byte %d on only zero bytes' % i
def d_block(): b = bb(); i, j = block(b); x = r.choice(['noise', 'other', 'ff']); o = bb(); y = bytes(r.randrange(256) for _ in range(j - i)) if x == 'noise' else b'\xff' * (j - i) if x == 'ff' else (o * 20)[i:j]; return b[:i] + y + b[j:], 'bytes %d to %d overwritten with %s' % (i, j, {'noise': 'noise', 'other': 'a block of another registry', 'ff': 'ff'}[x])
def d_blockmove():
    b = bb(); i, j = block(b); x = r.randrange(3)
    if x == 0: return b[:i] + b[j:], 'the block from %d to %d is missing' % (i, j)
    if x == 1: return b[:j] + b[i:], 'the block from %d to %d stands twice' % (i, j)
    k = min(len(b), 2 * j - i); return b[:i] + b[j:k] + b[i:j] + b[k:], 'the blocks at %d and %d have changed places' % (i, j)
def two():
    a, nl = base(top=9000); b = json.loads(json.dumps(a)); more = entries(1)[0]; more['id'] = 'C-%04d' % (int(a['entries'][-1]['id'][2:]) + 1); b['entries'].append(more)
    if r.random() < .5: b['entries'][0]['origin'] = r.choice(['checked again', 'see page 12', 'from Anna'])
    return a, b, nl
def d_merge():
    a, b, nl = two(); s, t = text(a, nl), text(b, nl); x = r.randrange(5); ls, lt = s.split(nl), t.split(nl); i = r.randrange(2, len(ls) - 2)
    if x == 0: return (s + t).encode('utf8'), 'two versions of the registry one after the other'
    if x == 1: return (s.rstrip() + r.choice([',', '', ' ']) + t).encode('utf8'), 'two versions joined without a new line'
    if x == 2: j = r.randrange(2, len(lt) - 2); return nl.join(ls[:i] + lt[j:]).encode('utf8'), 'lines 1 to %d of one version, then another version from line %d' % (i, j + 1)
    if x == 3: B, A = t.encode('utf8'), s.encode('utf8'); return (A + B[len(A):] if len(B) > len(A) else B + A[len(B):]), 'the longer version overwritten in place by the shorter one, its end left over'
    return nl.join(y for p in zip(ls, lt) for y in p).encode('utf8'), 'lines of two versions in turn'
def d_git():
    a, b, nl = two(); s, t = text(a, nl).split(nl), text(b, nl).split(nl); x = r.randrange(5); i = r.randrange(1, len(s) - 2); j = min(len(s) - 1, i + r.choice([1, 2, 5, 15])); br = r.choice(['main', 'feature/search', 'origin/master', '3f2a9c1 (more claims)']); mine, theirs = s[i:j], r.choice([t[i:j + 3], [], s[i:j][::-1]])
    if x < 2: o = s[:i] + ['<<<<<<< HEAD'] + mine + ['======='] + theirs + ['>>>>>>> ' + br] + s[j:]; w = 'conflict marks from git at line %d' % (i + 1)
    elif x == 2: o = s[:i] + ['<<<<<<< ours'] + mine + ['||||||| base'] + s[i:i + 1] + ['======='] + theirs + ['>>>>>>> theirs'] + s[j:]; w = 'conflict marks with the common version'
    elif x == 3: o = s[:i] + [r.choice(['<<<<<<< HEAD', '=======', '>>>>>>> ' + br])] + s[i:]; w = 'one conflict mark left over'
    else: o = ['diff --git a/conjectures.json b/conjectures.json', '--- a/conjectures.json', '+++ b/conjectures.json', '@@ -1,%d +1,%d @@' % (len(s), len(s) + 1)] + [r.choice('  +-') + l for l in s]; w = 'saved as a patch'
    return nl.join(o).encode('utf8'), w
def d_utf16(): s = text(*base(top=9000)); e, bom, w = r.choice([('utf-16-le', b'\xff\xfe', 'UTF-16 with a mark, as Notepad and PowerShell write it'), ('utf-16-be', b'\xfe\xff', 'UTF-16, big end first'), ('utf-16-le', b'', 'UTF-16 without a mark'), ('utf-16-be', b'', 'UTF-16, big end first, without a mark')]); return bom + s.encode(e), w
def d_utf32(): s = text(*base(n=1, top=4600)); e, bom, w = r.choice([('utf-32-le', b'\xff\xfe\0\0', 'UTF-32 with a mark'), ('utf-32-be', b'', 'UTF-32, big end first')]); return bom + s.encode(e), w
def d_codepage():
    s = text(*base(pools=[NONASCII, NONASCII, RUNS], n=r.choice([1, 2, 3]))); e = r.choice(['cp1252', 'cp437', 'cp850', 'cp1251', 'latin-1', 'cp932', 'cp1256'])
    b = s.encode(e, 'replace'); return (b, 'written in the code page ' + e) if re.search(b'[\x80-\xff]', b) else None
def d_mojibake():
    s = text(*base(pools=[NONASCII, NONASCII, RUNS], n=r.choice([1, 2, 3]))); e = r.choice(['cp1252', 'cp437', 'latin-1'])
    try: return s.encode('utf8').decode(e).encode('utf8'), 'UTF-8 read as %s and written as UTF-8 again' % e
    except UnicodeError: return None
def d_bom():
    b = bb(); m = b'\xef\xbb\xbf'; x = r.randrange(6); i = b.index(b'"entries"')
    return [(m + b, 'byte order mark in front'), (m + b, 'byte order mark in front'), (m + m + b, 'two byte order marks in front'), (b[:i] + m + b[i:], 'byte order mark in the middle'), (b + m, 'byte order mark at the end'), (r.choice([b'\xff\xfe', b'\xfe\xff']) + b, 'mark of UTF-16 before UTF-8')][x]
EXTRA = [('note', 'ask Anna about this one'), ('_comment', 'do not touch'), ('comment', ''), ('tags', ['algebra', 'todo']), ('priority', 1), ('reviewed', True), ('checked_by', None), ('$schema', 'https://example.org/registry.json'), ('version', 2), ('updated', '2026-12-28T10:15:00Z'), ('author', {'name': 'M.', 'year': 2026}), ('score', 0.75), ('😀', 'fun'), ('', 'empty name'), ('Status', 'refuted'), ('history ', []), ('proof', 'see notebook, page 12'), ('__proto__', {}), ('origin2', 'textbook')]
def d_field():
    d, nl = base(); x = r.randrange(5); k, v = r.choice(EXTRA); o = [d, r.choice(d['entries']), r.choice(recs(d)), r.choice(d['entries']), r.choice(d['entries'])][x]
    it = list(o.items()); it.insert(r.randint(0, len(it)), (k, v)); o.clear(); o.update(it); return text(d, nl).encode('utf8'), 'field %s added to %s' % (json.dumps(k), ['the file', 'an entry', 'a record', 'an entry', 'an entry'][x])
def d_symbolfield():
    d, nl = base(); e = r.choice(d['entries']); h = [x for x in recs(d) if x['kind'] == 'counterexample']; k, v = r.choice([('x', 1), ('note', None), ('y', ['a']), ('z', {'type': 'real'})])
    if h and r.random() < .5: r.choice(h)['values'][k] = v; return text(d, nl).encode('utf8'), 'the values of a counterexample contain ' + json.dumps({k: v})
    e['symbols'][k] = v; return text(d, nl).encode('utf8'), 'the symbols contain ' + json.dumps({k: v})
def d_remark():
    d, nl = base(); l = text(d, nl).split(nl); i = r.randrange(len(l) - 1); x = r.randrange(5); m = r.choice(['TODO check', 'added by hand', 'old:', 'see issue 12'])
    if x == 0: l.insert(i, '// ' + m)
    elif x == 1: l[i] += '  // ' + m
    elif x == 2: l.insert(i, '/* ' + m + ' */')
    elif x == 3: l.insert(i, '# ' + m)
    else: j = min(len(l) - 1, i + r.randrange(1, 9)); l[i] = '/*' + l[i]; l[j] += '*/'
    return nl.join(l).encode('utf8'), 'a remark at line %d' % (i + 1)
def d_notes():
    s = text(*base()); x = r.choice([('', 'My notes: the last claim needs a proof.\n'), ('Registry of 28 December\n\n', ''), ('```json\n', '```\n'), ('', '\n-- \nSent from my phone\n'), ('$ type conjectures.json\n', 'C:\\work>'), ('registry = ', ''), ('callback(', ');\n'), ('', 'null'), ('', '}\n'), ('', '\x1a'), ('', '\0'), ('HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n\r\n', ''), ('', 'x'), (")]}',\n", ''), ('1\n', ''), ('', '// end\n'), ('"', '"'), ('[', ']'), ('---\n', '...\n'), ('Warning: file is 3 days old\n', '')])
    return (x[0] + s + x[1]).encode('utf8'), 'other text around the registry: %s ... %s' % (json.dumps(x[0]), json.dumps(x[1]))
def tw(o, k, v, before):
    """an object text with the field k twice"""
    a, b = (v, o[k]) if before else (o[k], v); return {**{x: y for x, y in o.items() if x != k}, k: a, k + '\0': b}
def d_twice():
    d, nl = base(); x = r.randrange(4); same = r.random() < .35
    if x == 0: o = d; k = r.choice(list(o)); v = r.choice([[], d['entries'][:1]]) if k == 'entries' else 'other'
    elif x == 3: o = r.choice(recs(d)); k = r.choice(list(o)); v = r.choice(['', 'refuted', 0, 50, None])
    else: o = r.choice(d['entries']); k = r.choice(list(o)); v = [] if k in ('history', 'related') else {} if k == 'symbols' else r.choice(['refuted', '', 'C-0001', 'other'])
    if same: v = o[k]
    n = tw(o, k, v, r.random() < .5); o.clear(); o.update(n); return text(d, nl).replace('\\u0000', '').encode('utf8'), 'the field "%s" stands twice%s' % (k, ', with the same value' if same else '')
def d_entrytwice():
    d, nl = base(); e = json.loads(json.dumps(r.choice(d['entries']))); x = r.randrange(4); w = 'an entry stands twice'
    if x == 1: e['origin'] += ' (copy)'; w = 'an entry stands twice, with two origins'
    if x == 2: e = dict(entries(1)[0], id=e['id']); w = 'two different entries have the same id'
    if x == 3: e['history'] = e['history'] * 2; w = 'an entry stands twice, with two histories'; 
    d['entries'].insert(r.randint(0, len(d['entries'])), e); return text(d, nl).encode('utf8'), w
def d_missing(): d, nl = base(); o = r.choice([d, r.choice(d['entries']), r.choice(d['entries']), r.choice(recs(d)), r.choice(recs(d))]); k = r.choice(list(o)); del o[k]; return text(d, nl).encode('utf8'), 'the field "%s" is missing' % k
def d_rename(): d, nl = base(); o = r.choice([d, r.choice(d['entries']), r.choice(d['entries']), r.choice(recs(d))]); k = r.choice(list(o)); n = r.choice([k.upper(), k.capitalize(), k + ' ', k[:-1], k + 's', k.replace('i', '\u0456').replace('o', '\u043e').replace('e', '\u0435'), '\u200b' + k, k[1:]]); its = [(n if a == k else a, b) for a, b in o.items()]; o.clear(); o.update(its); return text(d, nl).encode('utf8'), 'the field "%s" is called %s' % (k, json.dumps(n))
def numtext(d, nl, k, h, new): 
    old = h[k]; h[k] = '\0'; return text(d, nl).replace('"\\u0000"', new).encode('utf8'), '%s is %s, was %s' % (k, new if len(new) < 60 else new[:30] + '... (%d digits)' % len(new), old)
def numrec():
    while True:
        d, nl = base(); hs = [h for h in recs(d) if 'budget' in h]
        if hs: h = r.choice(hs); return d, nl, r.choice([k for k in RF[h['kind']] if type(h[k]) is int]), h
def d_big(): d, nl, k, h = numrec(); return numtext(d, nl, k, h, r.choice([str(2 ** 63), str(2 ** 64), str(2 ** 64 + h[k]), str(2 ** 128 + h[k]), '9' * r.choice([20, 40, 400, 5000]), '1' + '0' * r.choice([19, 309, 3000]), '1e400', '1e%d' % r.choice([19, 99, 999999, 10 ** 12]), str(10 ** r.randint(19, 60) + r.randrange(10 ** 6))]))
def d_num(): d, nl, k, h = numrec(); v = h[k]; return numtext(d, nl, k, h, r.choice(['-%d' % (v or 1), '-0', '0%d' % v, '+%d' % v, '%d.' % v, '.5', '%d.5' % v, '%d.0' % v, '%de0' % v, '%d.0E+0' % v, '0x%x' % v, 'NaN', 'Infinity', '-Infinity', '%d,000' % v, '%d_000' % v, '1e-3', '%d %d' % (v, v), '%dL' % v, '1e', '--%d' % v, '½']))
def d_type():
    d, nl = base(); o = r.choice([d, r.choice(d['entries']), r.choice(d['entries']), r.choice(recs(d)), r.choice(recs(d))]); k = r.choice(list(o)); v = o[k]
    c = [None, True, False, 7, [], {}, [v], {'value': v}, str(v) if not isinstance(v, str) else [v], ''] ; n = r.choice([x for x in c if type(x) != type(v)]); o[k] = n; return text(d, nl).encode('utf8'), '"%s" is now %s' % (k, 'a list' if isinstance(n, list) else 'an object' if isinstance(n, dict) else json.dumps(n)[:40])
def d_listitem():
    d, nl = base(); x = r.choice([d['entries'], r.choice(d['entries'])['history'], r.choice(d['entries'])['related']] + [h[k] for h in recs(d) for k in ('axioms', 'conditions') if k in h]); v = r.choice([None, 5, True, [], {}, [[]]] + (['text'] if x is d['entries'] or any(x is e['history'] for e in d['entries']) else [])); x.insert(r.randint(0, len(x)), v); return text(d, nl).encode('utf8'), 'a list contains %s' % json.dumps(v)
def d_deep():
    d, nl = base(n=r.choice([1, 2]), top=6000); n = r.choice([20, 100, 513, 1000, 2000, 3000]); o, c = r.choice([('[', ']'), ('{"a":', '}')]); n = min(n, 13000 // (len(o) + 1)); w = o * n + ('1' if o != '[' else '') + c * n; x = r.randrange(4)
    if x == 0: return w.encode(), '%d levels and nothing else' % n
    if x == 1: return (o * n).encode(), '%d levels opened, none closed' % n
    e = r.choice(d['entries']); k = r.choice(['origin', 'history', 'related', 'symbols', 'note']); e[k] = '\0'; return text(d, nl).replace('"\\u0000"', w).encode('utf8'), '"%s" is %d levels deep' % (k, n)
def d_nested(): d, nl = base(top=8000); o, _ = base(n=1, top=8000); x = r.randrange(4); e = r.choice(d['entries']); w = ['a registry inside the list of entries', 'a list of entries inside the list', 'an entry inside the history of another', 'the registry inside a field "data"'][x]; d['entries'].append([o, o['entries'], None, None][x]) if x < 2 else e['history'].append(o['entries'][0]) if x == 2 else None; return text(d if x < 3 else {'data': d}, nl).encode('utf8'), w
STR = re.compile(r'"(?:[^"\\]|\\.)*"', re.S)
def instr(s, minimum=1, asc=True):
    """a place inside a text value"""
    m = r.choice([m for m in STR.finditer(s) if m.end() - m.start() - 2 >= minimum and s[m.end():m.end() + 1] != ':']); i = r.randrange(m.start() + 1, m.end() - 1)
    while s[i - 1] == '\\' or s[max(0, i - 6):i].count('\\'): 
        i -= 1
        if i <= m.start() + 1: return m.start() + 1
    return i
def d_escape(): s = text(*base()); i = instr(s); x = r.choice(['\\x41', '\\u12', '\\u', '\\uZZZZ', '\\', "\\'", '\\0', '\\a', '\\U0001F600', '\\u{41}', '\\ ', '\\(', '\\e', '\\u00g1']); return (s[:i] + x + s[i:]).encode('utf8'), '%s in a text at %d is not an escape' % (x, i)
def d_rawcontrol(): s = text(*base()); i = instr(s); c = r.choice(['\n', '\r\n', '\t', '\0', '\x01', '\x1b', '\x08', '\x1f', '"', '"', '\r']); return (s[:i] + c + s[i:]).encode('utf8'), '%s stands unescaped in a text at %d' % (json.dumps(c), i)
def d_unusual():
    s = text(*base(pools=[ODDO, OWN, REAL, RUNS])); ms = [m for m in STR.finditer(s) if len(m[0]) > 2]; x = r.randrange(5); f = lambda c: ''.join('\\u%04x' % (u[0] * 256 + u[1]) for u in [c.encode('utf-16-be')[i:i + 2] for i in range(0, len(c.encode('utf-16-be')), 2)])
    if x == 0: m = r.choice(ms); v = json.loads(m[0]); return (s[:m.start()] + '"' + ''.join(map(f, v)) + '"' + s[m.end():]).encode('utf8'), 'a text written entirely in \\u escapes; same data'
    if x == 1: return re.sub('[^\x00-\x7f]', lambda m: f(m[0]), s).encode('utf8'), 'everything outside ASCII written as \\u escapes, as json.dumps does; same data'
    if x == 2: return STR.sub(lambda m: m[0].replace('/', '\\/'), s).encode('utf8'), 'slashes written \\/, as PHP does; same data'
    if x == 3: i = instr(s); return (s[:i] + f(s[i]) + s[i + 1:]).encode('utf8'), 'one letter written as an escape; same data'
    return re.sub('[<>&\']', lambda m: f(m[0]), s).encode('utf8'), 'the signs < > & \' written as escapes, as .NET does; same data'
def d_half(): s = text(*base()); i = instr(s); x = r.choice(['\\ud83d', '\\ude00', '\\ude00\\ud83d', '\\ud83d\\ud83d', '\\uD83Dx', '\\udfff', '\\ud800\\u0041']); return (s[:i] + x + s[i:]).encode('utf8'), 'half a character: %s at %d' % (x, i)
def d_utf8(): s = text(*base()); i = len(s[:instr(s)].encode('utf8')); b = s.encode('utf8'); x, w = r.choice([(b'\xed\xa0\xbd\xed\xb8\x80', 'an emoji as two halves of three bytes'), (b'\xed\xa0\x80', 'half a character in raw bytes'), (b'\xc0\xaf', 'a slash in two bytes'), (b'\xc0\x80', 'a zero in two bytes'), (b'\xe2\x82', 'two of three bytes of a character'), (b'\xf0\x9f\x98', 'three of four bytes of a character'), (b'\x80', 'a continuation byte alone'), (b'\xf4\x90\x80\x80', 'a character above the last one'), (b'\xf8\x88\x80\x80\x80', 'five bytes for one character'), (b'\xe9', 'e with accent in one byte'), (b'\xfe', 'byte fe'), (b'\xe0\x80\xaf', 'a slash in three bytes')]); return b[:i] + x + b[i:], 'wrong UTF-8 at %d: %s' % (i, w)
def d_typo():
    s = text(*base()); x = r.randrange(7); ms = list(STR.finditer(s)); m = r.choice(ms)
    if x == 0: return STR.sub(lambda m: '“' + m[0][1:-1] + '”', s).encode('utf8'), 'all quotes made curly, as word processors do'
    if x == 1: return (s[:m.start()] + '“' + m[0][1:-1] + '”' + s[m.end():]).encode('utf8'), 'curly quotes at %d' % m.start()
    if x == 2: return re.sub('(?m)^ +', lambda m: '\u00a0' * len(m[0]), s).encode('utf8'), 'indented with no-break spaces'
    c, w = [('\u200b', 'an invisible sign'), ('\u00a0', 'a no-break space'), ('\u2028', 'a line separator'), ('\u3000', 'a wide space')][x - 3]; return (s[:m.start()] + c + s[m.start():]).encode('utf8'), '%s between fields at %d' % (w, m.start())
def d_comma():
    s = text(*base()); t = STR.sub(lambda m: '_' * len(m[0]), s); x = r.randrange(4)
    if x == 0: i = r.choice([m.start() for m in re.finditer(',', t)]); return (s[:i] + s[i + 1:]).encode('utf8'), 'a comma is missing at %d' % i
    if x == 1: i = r.choice([m.start() + 1 for m in re.finditer(r'[\w}\]]\s*[}\]]', t)]); return (s[:i] + ',' + s[i:]).encode('utf8'), 'a comma too many at %d' % i
    if x == 2: i = r.choice([m.start() for m in re.finditer(':', t)]); return (s[:i] + r.choice(['', '=', ' =>', ';', '::', ',']) + s[i + 1:]).encode('utf8'), 'the colon at %d is wrong' % i
    i = r.choice([m.start() for m in re.finditer(',', t)]); return (s[:i] + r.choice([',,', ';', '.']) + s[i + 1:]).encode('utf8'), 'the comma at %d is wrong' % i
def d_bracket(): s = text(*base()); t = STR.sub(lambda m: '_' * len(m[0]), s); i = r.choice([m.start() for m in re.finditer(r'[][{}]', t)]); x = r.choice(['', s[i] * 2, {'[': '{', ']': '}', '{': '[', '}': ']'}[s[i]], '(']); return (s[:i] + x + s[i + 1:]).encode('utf8'), 'the bracket %s at %d became "%s"' % (s[i], i, x)
def d_quote(): s = text(*base()); m = r.choice(list(STR.finditer(s))); i = r.choice([m.start(), m.end() - 1]); x = r.choice(['', '', '""', "'", '\\"']); return (s[:i] + x + s[i + 1:]).encode('utf8'), 'the quote at %d became %s' % (i, x or 'nothing')
def d_lines():
    d, nl = base(); l = text(d, nl).split(nl)[:-1]; i = r.randrange(len(l)); x = r.randrange(4); n = r.choice([1, 1, 2, 5]); 
    if x == 0: del l[i:i + n]; w = '%d line(s) missing from line %d' % (n, i + 1)
    elif x == 1: l[i:i] = l[i:i + n]; w = 'line %d and its %d followers stand twice' % (i + 1, n - 1)
    elif x == 2: j = r.randrange(len(l)); l[i], l[j] = l[j], l[i]; w = 'lines %d and %d have changed places' % (i + 1, j + 1)
    else: k = r.choice(['sorted', 'reversed']); l = sorted(l) if k == 'sorted' else l[::-1]; w = 'all lines ' + k
    return (nl.join(l) + nl).encode('utf8'), w
def d_wrapped():
    d, nl = base(); s = text(d, nl); w = r.choice([60, 72, 76, 80, 100]); o = []
    for l in s.split(nl):
        while len(l) > w: o.append(l[:w]); l = l[w:]
        o.append(l)
    return nl.join(o).encode('utf8'), 'lines broken after %d signs, as in mail' % w
def d_numbered(): l = text(*base(), ).splitlines(); x = r.choice(['%5d  %s', '%d: %s', '%4d\t%s', '> %.0s%s']); return '\n'.join(x % (i + 1, y) for i, y in enumerate(l)).encode('utf8'), 'copied with line numbers or quote marks'
def d_word():
    d, nl = base(); x = r.randrange(4); e = r.choice(d['entries']); h = r.choice(e['history'])
    if x == 0: v = r.choice(['proved', 'Refuted', 'formally verified!', 'open', '', 'symbolically  derived', 'CONJECTURED', 'unknown', 'bewiesen', 'refuted ']); e['status'] = h2 = v; e['history'][-1]['to'] = v; w = 'the status is ' + json.dumps(v)
    elif x == 1: v = r.choice(['Search', 'searches', 'guess', '', 'proof ', 'note', 'conterexample']); h['kind'] = v; w = 'a kind of record is ' + json.dumps(v)
    elif x == 2:
        hs = [y for y in recs(d) if 'stage' in y]; v = r.choice(['simplest', '', 'Random', 'third'])
        g = r.choice(hs) if hs else None; w = 'a stage is ' + json.dumps(v)
        if not g: return None
        g['stage'] = v
    else: v = r.choice(['', 'by hand', 'typedgp', 'python 3.11', 'typedgp 0.3']); h['tool'] = v; w = 'a tool is ' + json.dumps(v)
    return text(d, nl).encode('utf8'), w
def d_id(): d, nl = base(); e = r.choice(d['entries']); v = r.choice(['', 'C-', 'C-1', 'c-0001', 'C0001', '0001', 'C-00O1', 'C--001', 'C-0001a', ' C-0001', 'C-0001 ', 'D-0001', 'C-\u0661\u0662\u0663\u0664', 'C-1e3', 'new']); o = e['id']; e['id'] = v; return text(d, nl).encode('utf8'), 'the id %s is now %s' % (o, json.dumps(v))
def d_history():
    d, nl = base(pools=[LONG, OWN, REAL]); e = r.choice(d['entries']); h = e['history']; x = r.randrange(5)
    if x == 0: o = e['status']; e['status'] = r.choice([s for s in STATUS if s != o]); w = 'status changed by hand from %s to %s' % (o, e['status'])
    elif x == 1: e['history'] = []; w = 'the history is empty'
    elif x == 2: del h[r.randrange(len(h))]; w = 'a record is missing from the history'
    elif x == 3: h.reverse(); w = 'the history is in reverse'
    else: k = r.choice(['from', 'to']); g = r.choice(h); o = g[k]; g[k] = r.choice([s for s in STATUS if s != o]); w = '"%s" of a record changed from %s to %s' % (k, o, g[k])
    return text(d, nl).encode('utf8'), w
def d_value():
    d, nl = base(); hs = [h for h in recs(d) if h.get('values')]
    if not hs: return None
    h = r.choice(hs); k = r.choice(list(h['values'])); o = h['values'][k]; v = r.choice(['', '1.5', '1/', '/2', 'x', '-', '1 /2', '1//2', '--1', '１', '1e3', '1,5', 'NaN', '1/2/3']); h['values'][k] = v; return text(d, nl).encode('utf8'), 'the value %s of %s is now %s' % (o, k, json.dumps(v))
def d_desc(): d, nl = base(); o = d['description']; d['description'] = r.choice(['', 'My claims', o[:40], o + ' Edited by M.', o.upper(), o.replace('Do not edit', 'Please edit'), 'Claims checked by TypedGP 0.2.', o.replace('statuses', 'status'), o + ' ', 'Copy %d' % r.randrange(100)]) + ('' if r.random() < .5 else ' [%s]' % r.choice(['old', 'backup', 'draft', 'v2'])); return text(d, nl).encode('utf8'), 'another description'
def rj():
    x = r.randrange(14); a = r.randrange(1000); W = lambda: r.choice(['alpha', 'beta', 'lamp', 'river', 'x1', 'total', 'node'])
    return [lambda: {'name': W(), 'version': '1.%d.0' % a, 'scripts': {'test': 'jest'}, 'dependencies': {W(): '^%d.1.0' % a}}, lambda: [], lambda: {}, lambda: r.choice([None, True, False, 'text', a, a / 8, '']), lambda: [a, a + 1, a * 3], lambda: {'type': 'FeatureCollection', 'features': [{'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [a / 10, 3.5]}, 'properties': {}}]}, lambda: {'editor.fontSize': a % 30, 'files.eol': '\n'}, lambda: {'error': {'code': 400 + a % 100, 'message': 'Not found'}}, lambda: {'entries': []}, lambda: {'description': DESC}, lambda: {'entries': [{'id': a, 'title': W()}]}, lambda: {'description': W(), 'entries': {W(): a}}, lambda: {'log': {'version': '1.2', 'entries': [{'request': {'url': 'http://localhost/%d' % a}}]}}, lambda: {'description': DESC, 'entries': None}][x]()
def d_json(): v = rj(); s = r.choice([lambda: json.dumps(v), lambda: json.dumps(v, indent=2) + '\n', lambda: json.dumps(v, indent=4)])(); return s.encode('utf8'), 'some other JSON file'
def d_shape():
    d, nl = base(); x = r.randrange(6); es = d['entries']
    if x == 0: return text(es, nl).encode('utf8'), 'only the list of entries'
    if x == 1: return ''.join(json.dumps(e, ensure_ascii=False) + '\n' for e in es + entries(1)).encode('utf8'), 'one entry a line'
    if x == 2: return text(es[0], nl).encode('utf8'), 'only one entry'
    if x == 3: d['entries'] = {e['id']: e for e in es}; return text(d, nl).encode('utf8'), 'the entries are an object by id'
    if x == 4: return json.dumps(json.dumps(d, ensure_ascii=False), ensure_ascii=False).encode('utf8'), 'the whole registry as one text'
    return text([d], nl).encode('utf8'), 'the registry inside a list'
def d_notjson():
    d, nl = base(top=9000); es = d['entries']; x = r.randrange(11); s = text(d, nl)
    yam = lambda v, i=0: ''.join('  ' * i + '%s:%s' % (k, '\n' + yam(w, i + 1) if isinstance(w, dict) and w else ' ' + json.dumps(w, ensure_ascii=False) + '\n') for k, w in v.items())
    return [lambda: ('id,statement,status\r\n' + ''.join('%s,"%s",%s\r\n' % (e['id'], e['statement'], e['status']) for e in es), 'a table with commas'), lambda: ('<!DOCTYPE html>\n<html><body><pre>' + s.replace('&', '&amp;').replace('<', '&lt;') + '</pre></body></html>\n', 'a web page showing the registry'),
        lambda: ('# Claims\n\n' + ''.join('- **%s** `%s`: %s\n' % (e['id'], e['statement'], e['status']) for e in es), 'a Markdown list'), lambda: (repr(d) + '\n', 'written by Python with repr'), lambda: ('entries:\n' + ''.join('- ' + yam(e, 1).lstrip() for e in es), 'YAML'),
        lambda: ('<?xml version="1.0"?>\n<entries>' + ''.join('<entry id="%s" status="%s"/>' % (e['id'], e['status']) for e in es) + '</entries>\n', 'XML'), lambda: (''.join('%s  %s\n  status: %s; %s\n' % (e['id'], e['statement'], e['status'], e['formalisation']) for e in es) + 'Saved in a.json.\n', 'what the program printed, saved as the registry'),
        lambda: ('\n'.join(e['statement'] for e in es) + '\n', 'only the claims'), lambda: (re.sub(r'"(\w+)":', r'\1:', s), 'field names without quotes'), lambda: (STR.sub(lambda m: "'" + m[0][1:-1] + "'", s), 'single quotes'), lambda: ('Dear M.,\n\nthe registry has %d entries. Best, A.\n' % r.randrange(9999), 'a letter')][x]()
def d_binary():
    b = bb(top=13000); x = r.randrange(8); n = lambda k: bytes(r.randrange(256) for _ in range(k))
    return [(gzip.compress(b, mtime=0), 'packed with gzip'), (base64.encodebytes(b), 'written in base64'), (n(r.randrange(1, 3000)), 'noise'), (b'\x89PNG\r\n\x1a\n\0\0\0\rIHDR' + n(400), 'a picture'), (b'PK\x03\x04\x14\0\0\0\x08\0' + n(300), 'a zip file'), (b'%PDF-1.7\n' + n(500), 'a PDF'), (b'MZ\x90\0\x03\0' + n(600), 'a program'), (bytes(c ^ 0x5a for c in b), 'every byte scrambled in the same way')][x]
def d_xml(): s = text(*base(pools=[ODDO, OWN, RUNS])); x = r.randrange(3); return [(s.replace('&', '&amp;').replace('"', '&quot;'), 'quotes written &quot;'), (''.join('%%%02X' % c if chr(c) in '"{}[] %\r\n' else chr(c) for c in s.encode('ascii', 'ignore'))[:19000], 'written as in a web address'), (s.replace('\\', '\\\\').replace('"', '\\"'), 'escaped once too often')][x][0].encode('utf8'), 'text escaped by a program: way %d' % (x + 1)
def d_two(): a, wa = d_field(); s = a; ops = r.sample([d_cut, d_git, d_bom, d_twice, d_big], 1); m = r.randrange(3); return [(b'\xef\xbb\xbf' + s, wa + '; byte order mark'), (s[:-r.randrange(3, 200)], wa + '; end cut off'), (s + b'\0' * r.randrange(1, 600), wa + '; zero bytes at the end')][m]

KINDS = [('one byte changed', d_byte, 130), ('one bit changed', d_bit, 110), ('bytes lost', d_lost, 90), ('bytes put in', d_added, 80), ('cut off', d_cut, 220), ('start missing', d_start, 50), ('empty, zeros or white space', d_empty, 45), ('block of zeros', d_zero, 80), ('zeros at the end', d_zerotail, 60), ('block overwritten', d_block, 100), ('blocks lost, doubled or swapped', d_blockmove, 80), ('two versions merged', d_merge, 120), ('conflict marks', d_git, 120), ('UTF-16', d_utf16, 70), ('UTF-32', d_utf32, 15), ('other code page', d_codepage, 70), ('read in the wrong encoding', d_mojibake, 60), ('byte order mark', d_bom, 90),
    ('field added', d_field, 150), ('wrong thing among symbols or values', d_symbolfield, 40), ('remark in the file', d_remark, 70), ('text around the registry', d_notes, 80), ('field twice', d_twice, 120), ('entry or id twice', d_entrytwice, 90), ('field missing', d_missing, 80), ('field renamed', d_rename, 70), ('number too large', d_big, 90), ('number written wrongly', d_num, 80), ('wrong type', d_type, 100), ('wrong thing in a list', d_listitem, 50), ('deep nesting', d_deep, 50), ('registry or entry inside another', d_nested, 40), ('wrong escape', d_escape, 60), ('control character or quote not escaped', d_rawcontrol, 60), ('same data, unusual escapes', d_unusual, 50), ('half character', d_half, 60), ('wrong UTF-8', d_utf8, 70), ('typographic signs', d_typo, 50),
    ('comma or colon wrong', d_comma, 60), ('bracket wrong', d_bracket, 50), ('quote wrong', d_quote, 50), ('lines lost, doubled or moved', d_lines, 90), ('lines broken', d_wrapped, 30), ('line numbers or quote marks', d_numbered, 20), ('unknown word', d_word, 60), ('wrong id', d_id, 45), ('history does not fit', d_history, 80), ('wrong value in a counterexample', d_value, 30), ('description changed', d_desc, 30), ('other JSON', d_json, 60), ('registry in another shape', d_shape, 60), ('not JSON', d_notjson, 80), ('binary or packed', d_binary, 60), ('escaped by another program', d_xml, 30), ('two kinds of damage', d_two, 60)]
def d_letter():
    d, nl = base(); s = text(d, nl); i = instr(s); c = s[i]; x = r.randrange(4)
    if not c.isalpha(): return None
    n = [r.choice('abcdefghijklmnopqrstuvwxyz'), '', c + c, r.choice(['é', 'ß', '?', 'O'])][x]; return (s[:i] + n + s[i + 1:]).encode('utf8'), 'at %d "%s" became "%s"' % (i, c, n), d
def damaged():
    for kind, f, n in KINDS:
        k = t = 0
        while k < n:
            t += 1
            if t > 60 * n: print('short', kind, k, n); break
            x = f(); x = x and (x[0].encode('utf8') if isinstance(x[0], str) else x[0], x[1])
            if x and len(x[0]) <= LIMIT and data(x[0]) is None: k += add('damaged', kind, x[1], x[0])
    k = 0
    while k < 130:
        x = d_letter()
        if x:
            y = data(x[0])
            if y is not None and y != x[2]: k += add('damaged', 'unnoticeable text change', x[1], x[0])
def main():
    for b in MADE: assert data(b) is not None, b[:500]
    intact(); damaged(); r.shuffle(FILES); d = os.path.join(OUT, 'files'); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    with open(os.path.join(OUT, 'files.jsonl'), 'w', encoding='utf8', newline='\n') as f:
        for i, (t, k, w, b) in enumerate(FILES, 1):
            n = 'files/%05d.json' % i; open(os.path.join(OUT, n), 'wb').write(b)
            if t == 'intact': assert data(b) is not None, (n, k)
            f.write(json.dumps({'file': n, 'truth': t, 'kind': k, 'why': w}, ensure_ascii=False) + '\n')
    print(collections.Counter(t for t, *_ in FILES))
if __name__ == '__main__': main()
