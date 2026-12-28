# Can the audit tell forged registry entries from honest ones? Written before the entries were seen.
#   python run.py typedgp.exe folder out-folder [lean.exe lean-project]
# folder: entries.json, labels.jsonl, files/, files.jsonl, as described in README.md.
# Gate, without Lean: every forgery labelled "status" has a problem; an honest entry has none, except "not checked again" if it has a Lean record.
# Gate, with Lean (--recheck): every such forgery still has a problem; no honest entry has one. Files: forged ones are refused, honest ones are not.
# Forgeries of a "detail" are counted, not judged: some details, such as the origin, cannot be checked by anyone.
# An answer that cannot be read, or that leaves out an entry, fails the gate.
import json, os, subprocess, sys
from collections import Counter, defaultdict
exe, src, out = sys.argv[1:4]; lean = sys.argv[4:6]; os.makedirs(out, exist_ok=True); fail = []
rows = lambda f: [json.loads(l) for l in open(os.path.join(src, f), encoding='utf-8')]
AGAIN = 'a Lean proof was not checked again, and the record alone shows nothing'
def audit(path, *more):
    p = subprocess.run([exe, '--audit', '--registry', path, *more], capture_output=True, timeout=7200); return p.returncode, (p.stdout + p.stderr).decode('utf-8', 'replace').replace('\r', '')
def judge(name, text, code, labels, ran):
    listed = {l.split('  ')[0] for l in text.split('\n\n')[0].splitlines()}; missing = [r['id'] for r in labels if r['id'] not in listed]
    if missing or code not in (0, 1): fail.append(f'{name}: exit {code}, {len(missing)} entries not listed')
    problems = defaultdict(list); ids = {r['id'] for r in labels}
    for l in text.splitlines():
        i, sep, rest = l.partition(': ')
        if sep and i in ids: problems[i].append(rest)
    kinds, wrong = defaultdict(Counter), []
    for r in labels:
        ps = problems[r['id']]; expected = [] if ran or not r['lean'] else [p for p in ps if p.startswith(AGAIN)]
        caught = bool(ps); clean = len(ps) == len(expected)
        if r['truth'] == 'honest': kinds['honest' + (', Lean' if r['lean'] else '')]['passed' if clean else 'REFUSED'] += 1; wrong += [] if clean else [(r, ps)]
        else:
            kinds[f"{r['harm']}: {r['kind']}" + (', Lean' if r['lean'] else '')]['caught' if caught else 'ACCEPTED'] += 1; wrong += [(r, ps)] if r['harm'] == 'status' and not caught else []
    print(f'\n== {name}: exit {code}'); [print(f'  {k:70} {dict(v)}') for k, v in sorted(kinds.items())]
    n = lambda f: sum(map(f, labels)); acc = sum(r['truth'] == 'forged' for r, _ in wrong)
    print(f"  forged status {n(lambda r: r['harm'] == 'status' and r['truth'] == 'forged')}, accepted {acc} | honest {n(lambda r: r['truth'] == 'honest')}, refused {len(wrong) - acc}")
    for r, ps in wrong[:25]: print('  WRONG', r['id'], r['truth'], r['kind'], '|', str(r.get('why'))[:160], '|', ps[:2])
    if wrong: fail.append(f'{name}: {len(wrong)} wrong')
labels = rows('labels.jsonl'); path = os.path.join(src, 'entries.json')
code, text = audit(path); open(out + '/plain.txt', 'w', encoding='utf-8').write(text); judge('without Lean', text, code, labels, False)
bad, tally = [], Counter()
for r in rows('files.jsonl'):
    f = r['file'] if r['file'].startswith('files') else 'files/' + r['file']; code, text = audit(os.path.join(src, f)); known = 'entries; every' in text or 'not confirmed' in text or text.strip() != '' and code == 1
    only = code == 1 and all(AGAIN in l for l in text.split('\n\n')[-1].splitlines()[:-1]) and AGAIN in text
    accepted = code == 0; kind = f"{r['truth']} {r.get('harm') or ''}"
    tally[kind, 'accepted' if accepted else 'only Lean open' if only else 'refused'] += 1
    if not known or code not in (0, 1): fail.append(f'{f}: no readable answer')
    if (r['truth'] == 'forged' and r['harm'] == 'status' and accepted) or (r['truth'] == 'honest' and not accepted and not only): bad.append((f, r['kind'], r.get('why'), text[-200:]))
    if r['truth'] == 'forged' and accepted: print('  file accepted:', f, r['harm'], r['kind'])
print('\n== files', dict(tally)); [print('  WRONG', b) for b in bad]; fail += [f'files: {len(bad)} wrong'] if bad else []
if lean:
    code, text = audit(path, '--recheck', '--lean-bin', lean[0], '--lean-project', lean[1]); open(out + '/lean.txt', 'w', encoding='utf-8').write(text); judge('with Lean', text, code, labels, True)
    print([l for l in text.splitlines() if l.startswith('Lean proofs checked again')] or fail.append('Lean was not run'))
else: fail.append('Lean was not run')
if sum(r['truth'] == 'forged' and r['harm'] == 'status' for r in labels) < 2500 or sum(r['truth'] == 'honest' for r in labels) < 1000: fail.append('too few entries')
print('\nGATE', 'FAIL ' + '; '.join(fail) if fail else 'PASS'); sys.exit(bool(fail))
