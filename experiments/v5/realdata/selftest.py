"""Made-up tables only; no real data. python selftest.py  (about 1 minute)"""
import sys, numpy as np
from splits import blocks, groups, even, order
from judge import *
bad = []
def check(name, ok): print('ok  ' if ok else 'FAIL', name); bad.append(name) if not ok else None
x = [5, 1, 1, 2, 3, 4, 6, 7, 8, 9, 10, 10]; b = blocks(x)
check('every row is held out once', sorted(i for _, r in b for i in r) == list(range(12)))
check('equal inputs stay together', all(len({j for j, (_, r) in enumerate(b) if i in r} | {j for j, (_, r) in enumerate(b) if k in r}) == 1 for i in range(12) for k in range(12) if x[i] == x[k]))
check('blocks do not overlap along the input', all(max(x[i] for i in b[j][1]) < min(x[i] for i in b[j + 1][1]) for j in range(4)))
check('three blocks inside, two at the ends', [k for k, _ in b] == ['end', 'inside', 'inside', 'inside', 'end'])
g = groups(list('aabbccddeeffgg')); check('groups stay together', all(len(r) % 2 == 0 for _, r in g) and sorted(i for _, r in g for i in r) == list(range(14)))
check('the order depends on names only', order(['b', 'a', 'c']) == order(['c', 'b', 'a']))
X = {'x': np.linspace(0.5, 8, 200)}; T = '2.5*(1 - exp(-0.6*x))'
cases = [('the same, other numbers', '7*(1-exp(-0.2*x))', 'SAME'), ('the same, written apart', '3 - 2*exp(-0.4*x)', 'CONTAINS'), ('written apart, equal numbers', '3 - 3.0000001*exp(-0.4*x)', 'SAME'),
 ('the 1 replaced', '2.5*(1.3 - exp(-0.6*x))', 'CONTAINS'),
 ('caret, brackets', '((-3.1)*(exp((-0.5)*x) - 1))', 'SAME'), ('exp as a root', '4*(1 - 0.7^x)', 'SAME'), ('a tiny extra offset', '2.5*(1-exp(-0.6*x)) + 0.0004', 'SAME + SMALL'), ('a tiny extra term', '2.5*(1-exp(-0.6*x)) + 0.0002*x', 'SAME + SMALL'),
 ('a large extra term', '2.5*(1-exp(-0.6*x)) + 0.2*x', 'CONTAINS'), ('a fraction instead', '3*x/(1.5+x)', 'DIFFERENT'), ('a polynomial', '0.1+1.2*x-0.17*x**2+0.008*x**3', 'DIFFERENT'), ('a constant', '2.2', 'DIFFERENT'), ('not readable', 'foo(x)', 'DIFFERENT'), ('no answer', '', 'DIFFERENT')]
for n, a, want in cases: got = form(a, T, ['x'], X, 0.02); check(f'form: {n} -> {want}' + ('' if got == want else f' (got {got})'), got == want)
check('a whole exponent is part of the form', form('2*x^3', '5.0*x^2', ['x'], X, .01) == 'DIFFERENT' and form('2*x^2', '5.0*x^2', ['x'], X, .01) == 'SAME')
check('a fitted exponent is free', form('2*x^1.9', '3.0*x^0.7', ['x'], X, .01) == 'SAME')
v, k = predict('1/(x-2)', ['x'], {'x': np.array([1., 2, 3])}, 9.); check('a row without a value counts as the mean', list(v) == [-1, 9, 1] and k == 1)
v, k = predict('import os', ['x'], {'x': np.array([1., 2])}, 9.); check('no formula counts as the mean', list(v) == [9, 9] and k == 2)
v, k = predict('__import__("os").getcwd()', ['x'], {'x': np.array([1.])}, 9.); check('text is never executed', k == 1)
c = compare([1, 1, 1, 1.02, 3], [2, 2, 2, 1, 1]); check('wins, losses, ties', (c['wins'], c['losses'], c['ties']) == (3, 1, 1))
check('comparing is symmetric', compare([1, 5, 2], [2, 1, 2])['p'] == compare([2, 1, 2], [1, 5, 2])['p'] and compare([0], [0])['ties'] == 1)
check('the stop rule counts only more than 5% lower', lost([1, 1, 1, 1, 0], [.94, .96, .95, 2, 0]) == 1)
check('Holm', holm([.01, .04, .03, .005]) == [True, False, False, True])
print(f'{len(bad)} failed'); sys.exit(bool(bad))
