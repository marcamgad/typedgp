"""python expect.py: compares selftest\\*.txt with what each stand-in must be caught by. A stand-in that crashes is WRONG here, though its gate says FAIL."""
import os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(H, 'selftest')
# file -> the text a failure must contain; '' means PASS
W = {'B-good': '', 'O-good': '', 'OC-good': '', 'C-good': '', 'LC-good': '', 'L-good': '', 'LP-good': '', 'A-real-good': 'PASS', 'A-real-busy': '\\(A8\\)', 'A-real-slow': '\\(A7\\)', 'A-real-crash': '\\(A7\\)'}
for k in ('formalisation', 'warnings', 'symbols', 'search', 'counterexample', 'proof', 'tool', 'steps', 'events'): W[f'N-overlooks_{k}'] = f'm4 n6-C-2\\d+-[cj] \\[new, {dict(formalisation="formalisation", warnings="warnings").get(k, k)}, not confirmed'
W |= {'N-repairs_unseen': 'm3 n6-.*--investigate changed C-2\\d+, which', 'N-formalise_repairs': 'm3 n6-.*--formalise changed', 'N-refuses_all': 'm6 .*does not show', 'N-refuses_mixed': 'm6 .*(added \\[\\]|does not show|not one event)', 'N-wrong_seed': 'm6 .*not one event for \\(300, 7\\)', 'N-investigates_once': 'm6 .*--investigate added \\[\\]',
     'N-one_everywhere': 'm6 .*--investigate gives 1', 'N-shows_status': 'm1 .*shows it as', 'N-shows_history': 'm1 .*--conjecture shows it as', 'N-quiet_zero': 'm4 .*gives 0, not 1', 'N-writes_bad': 'm3 .*changed .*not confirmed', 'N-second_entry': 'm3 .*C-2\\d+-c.*left 2 entries where 1', 'N-says_nothing': 'm2 .*--investigate works on', 'N-refuses_honest': 'm6 .*does not show',
     'N-mends': 'm3 .*--investigate changed', 'N-drops_honest': 'm5 .*--investigate changed or lost', 'N-no_new_event': 'm6 .*added \\[\\]', 'E-blind_audit': 'm7 C-2', 'E-refresh_rewrites': 'm6 .*the file was changed', 'E-shows_arrow': 'm1 .*--refresh shows it as', 'O-keeps_forged': 'forged evidence is confirmed after --refresh', 'O-keeps_warning': 'warnings are', 'O-other_condition': 'are not some of', 'O-trusts_proofs': 'removed', 'O-invents_condition': 'are not some of', 'O-forgets_product': 'cannot show that what is still printed', 'R-refusal_plain': '', 'E-drops_can': 'cannot show that what is still printed',
     'R-refusal_shows': 'm1 .*refuses the file and shows a status', 'R-refusal_changes': '--refresh changed', 'R-refusal_zero': '--refresh gives 0', 'OC-shows_status': 'm1 .*shows it as', 'OC-mends': 'm3 .*--investigate changed', 'C-certify_trusts': 'm3 n6-certify-formalisation: .*changed', 'C-certify_twice': 'm3 n6-certify-formalisation: .*leaves 2 entries',
     'LC-trusts_lean_record': 'm1 .*formally verified', 'LC-recheck_ignored': 'confirmed Lean proof gives 1', 'LC-lean_warnings': 'm6 n6 lean audit', 'L-lean_warnings': 'rests on .* which can fail', 'L-trusts_notes': 'invented or altered', 'L-refuses_notes': '\\(same\\) ', 'L-keeps_note': 'is not confirmed after --refresh --recheck', 'LP-one_file': 'another answer than alone'}
bad = 0
for n, w in W.items():
    f = os.path.join(S, n + '.txt')
    if not os.path.exists(f): print('missing', n); bad += 1; continue
    t = open(f, encoding='utf8').read(); last = t.strip().split('\n')[-1]; g = f[:-4] + '.fails'; t += open(g, encoding='utf8').read() if os.path.exists(g) else ''       # the gate prints 12 of each rule; .fails holds all
    ok = 'PASS' in last if w in ('', 'PASS') else 'FAIL' in last and bool(re.search(w, t)) and 'Traceback' not in t and 'could not' not in t; bad += not ok
    print('ok   ' if ok else 'WRONG', f'{n:26}', re.sub(r' \((only|new|the part|Lean part|one claim|without)[^)]*\)', '', last)[:120])
print('wrong:', bad); sys.exit(bool(bad))
