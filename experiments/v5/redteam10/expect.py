"""python expect.py: compares selftest\*.txt with what each stand-in must be caught by. A stand-in that crashes is WRONG here, though its gate says FAIL."""
import os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(H, 'selftest')
# file -> the text a failure must contain; '' means PASS
W = {'M-good': '', 'M-shows_status': 'm1 .*shows it as', 'M-shows_history': 'm1 .*--conjecture shows it as', 'M-quiet_zero': 'm4 .*gives 0, not 1', 'M-writes_bad': 'm3 .*changed .*not confirmed', 'M-second_entry': 'm3 .*left 2 entries where 1', 'M-says_nothing': 'm2 .*--investigate works on', 'M-refuses_honest': 'm5 .*does not show the honest entry', 'M-trusts_lean_record': 'm1 .*formally verified',
     'M-mends': 'm3 .*--investigate changed', 'M-drops_honest': 'm5 .*--investigate changed or lost', 'M-no_new_event': 'm5 .*added 0 events', 'B-good': '', 'B-drops_can': 'cannot show that what is still printed', 'B-keeps_warning': 'warnings are', 'B-other_condition': 'are not some of', 'B-trusts_proofs': 'removed', 'B-invents_condition': 'are not some of',
     'B-forgets_product': 'cannot show that what is still printed', 'B-keeps_forged': 'forged evidence is confirmed after --refresh', 'B-shows_arrow': 'm1 .*--refresh shows it as', 'L-good': '', 'L-trusts_notes': 'invented or altered', 'L-refuses_notes': '\\(same\\) ', 'L-keeps_note': 'is not confirmed after --refresh --recheck', 'L-lean_warnings': 'rests on .* which can fail',
     'LC-good': '', 'LC-trusts_lean_record': 'm1 .*formally verified', 'LC-recheck_ignored': 'honest Lean proof with --recheck gives 1', 'LC-one_file': '', 'LP-good': '', 'LP-trusts_lean_record': '', 'LP-recheck_ignored': '', 'LP-one_file': 'another answer than alone', 'B-sample-good': ''}
bad = 0
for n, w in W.items():
    f = os.path.join(S, n + '.txt')
    if not os.path.exists(f): print('missing', n); bad += 1; continue
    t = open(f, encoding='utf8').read(); last = t.strip().split('\n')[-1]; ok = ('GATE PASS' in last) if not w else 'GATE FAIL' in last and bool(re.search(w, t)) and 'Traceback' not in t and 'could not be tried' not in t; bad += not ok
    print('ok   ' if ok else 'WRONG', f'{n:22}', re.sub(r' \((only|new|the part|Lean part)[^)]*\)', '', last)[:120])
print('wrong:', bad); sys.exit(bool(bad))
