"""Rule (m) of RULES.md: what a command says about entries that --audit does not confirm. Only reads text and entries; gate5.py runs the programs."""
import re
STATUS = ('observed', 'conjectured', 'refuted', 'symbolically derived', 'conditionally proved', 'formally verified'); ST = '|'.join(sorted(STATUS, key=len, reverse=True))
OPEN = {'investigate': {'observed', 'conjectured'}, 'formalise': {'observed', 'conjectured', 'symbolically derived', 'conditionally proved'}}
def said(text, ids, only=None):
    """id -> what is said of it: left = statuses shown as its status or as the one it came from, right = those after an arrow, no = NOT CONFIRMED, named. An entry's part begins with its id and
    goes on in the indented lines below. only: the one entry a --conjecture speaks of; then a line without an id is about it as well."""
    got = {i: dict(left=set(), right=set(), no=False, named=False) for i in ids}; cur = only
    for l in text.split('\n'):
        i = next((i for i in ids if l.startswith(i) and l[len(i):len(i) + 1] in (' ', ':', '\t', '')), None); rest = l
        if i is not None: cur = i; got[i]['named'] = True; rest = l[len(i):]
        elif not l.startswith((' ', '\t')): cur = only
        if cur is None: continue
        g = got[cur]; g['no'] |= 'NOT CONFIRMED' in rest
        if i is not None:
            m = re.match(rf'[:\s]+({ST})(?=\s\s|\s*$|\s*[;(,]|\s*->)', rest)
            if m: g['left'].add(m[1])
        g['left'] |= {m[1] for m in re.finditer(rf'({ST})\s*(?:->|→|=>)', rest)} | {m[1] for m in re.finditer(rf'\bstatus:\s*({ST})', rest)}; g['right'] |= {m[1] for m in re.finditer(rf'(?:->|→)\s*({ST})', rest)}
    return got
def judge(cmd, old, new, text, code, bad, still=(), only=None, lean=True, refused=False):       # 6: refused
    """[(rule, text)]. refused: --refresh reported an error, gave 1 and left every byte; then m2 is not asked, and no status word may stand anywhere in the text. cmd: audit, refresh, conjecture, investigate, formalise. old, new: entries before and after; bad: ids that --audit with the same options does not confirm; still: those after --refresh.
    only: the entry of the claim given to --conjecture. lean: whether Lean could be started (only for --formalise)."""
    out = [('m1', f'--{cmd} refuses the file and shows a status')] if refused and re.search(rf'\b({ST})\b', text) else []; ids = [e['id'] for e in old]; s = said(text, ids, only); after = {e['id']: e for e in new}; touched = False
    for e in old:
        i = e['id']; g = s[i]
        if i not in bad: continue
        works = cmd in ('audit', 'refresh') or cmd == 'conjecture' and i == only or cmd in OPEN and e['status'] in OPEN[cmd]; touched |= works or g['named']
        fine = {after[i]['status']} if cmd == 'refresh' and i not in still and i in after else set(); left = g['left'] - (fine if not re.search(rf'({ST})\s*(->|→)', '\n'.join(l for l in text.split('\n') if l.startswith(i))) else set()); right = g['right'] - fine
        if left | right: out.append(('m1', f"{i} is not confirmed, and --{cmd} shows it as {', '.join(sorted(left | right))}"))
        if (works or g['named']) and not g['no'] and (cmd != 'formalise' or lean) and not refused: out.append(('m2', f"--{cmd} {'works on' if works else 'names'} {i} and does not say NOT CONFIRMED"))
        if cmd != 'refresh' and after.get(i) != e: out.append(('m3', f"--{cmd} changed {i}, which is not confirmed" if i in after else f'--{cmd} removed {i}'))
    if cmd != 'refresh' and len(new) != len(old): out.append(('m3', f'--{cmd} left {len(new)} entries where {len(old)} were'))
    if cmd == 'refresh':
        if bad and (code != 1 if still else code != 0): out.append(('m4', f'--refresh gives {code}, and {len(still)} entries are still not confirmed'))
    elif cmd == 'formalise' and not lean:
        if touched and code == 0: out.append(('m4', '--formalise without Lean gives 0'))
    elif touched and code != 1: out.append(('m4', f'--{cmd} gives {code}, not 1'))
    return out
