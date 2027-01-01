"""W32: common table files, read by the program itself.
usage: python check.py TYPEDGP.exe      (about 10 s; only --dump-data is used, no search)
Each case: file bytes, options, and either the rows that must come out or words the refusal must hold."""
import os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
exe = os.path.abspath(sys.argv[1]); d = tempfile.mkdtemp()
R = [[1, 2, 3], [4, 5.5, 6]]
S = [[2, 1, 3], [5.5, 4, 6]]          # the same with the inputs in the other order
V = ['--vars', 'm,v']
C = [
 # five common files, each with a header line
 ('five: comma', b'm,v,E\n1,2,3\n4,5.5,6\n', V, R),
 ('five: Excel, byte order mark, CRLF, quotes', b'\xef\xbb\xbf"m","v","E"\r\n"1","2","3"\r\n"4","5.5","6"\r\n', V, R),
 ('five: semicolon and decimal comma', b'm;v;E\r\n1,0;2,0;3,0\r\n4,0;5,5;6,0\r\n', V, R),
 ('five: tabs, names with spaces and units', b'Mass (kg)\tSpeed (m/s)\tEnergy (J)\n1\t2\t3\n4\t5.5\t6\n', ['--vars', 'Mass,Speed'], R),
 ('five: R, row numbers without a name', b'"","m","v","E"\n"1",1,2,3\n"2",4,5.5,6\n', [], R),
 # names decide, not places
 ('order of --vars differs from the file', b'v,m,E\n2,1,3\n5.5,4,6\n', V, R),
 ('target in front', b'E,m,v\n3,1,2\n6,4,5.5\n', V, R),
 ('names from the header', b'v,m,E\n2,1,3\n5.5,4,6\n', [], S),
 ('explicit target', b'E,note,m,v\n3,a,1,2\n6,b,4,5.5\n', V + ['--target-column', 'E'], R),
 ('explicit target, inputs from the header', b'E,m,v\n3,1,2\n6,4,5.5\n', ['--target-column', 'E'], R),
 # until the second attack, other names went by place; until then, too, blanks could stand anywhere
 ('new names are refused', b'mass,speed,energy\n1,2,3\n4,5.5,6\n', V, 'no such column: "m"'),
 ('spaces, one gap wider', b'm v E\n1 2 3\n4  5.5 6\n', V, 'line 3'),
 # since the third attack only a small format is read by itself; the rest is refused, and read when the user says what it is
 ('spaces between', b'm v E\n1 2 3\n4 5.5 6\n', V, 'line 1'),
 ('spaces between, said', b'm v E\n1 2 3\n4  5.5 6 \n', V + ['--separator', 'blanks', '--names', 'm,v,E', '--skip', '1'], R),
 ('spaces between, names in quotes', b'"m" "v" "E"\n1 2 3\n4 5.5 6\n', V, R),
 ('Latin-1 byte in a name', b'm,v,E\xb0\n1,2,3\n4,5.5,6\n', V, R),
 ('comma inside quotes', b'"m, first",v,E\n1,2,3\n4,5.5,6\n', ['--vars', 'm_first,v'], R),
 ('comments and blank lines', b'# made by hand\n\nm,v,E\n1,2,3 # first\n\n4,5.5,6\n', V, 'line 4'),
 ('comments above and blank lines', b'# made by hand\n\nm,v,E\n1,2,3\n\n4,5.5,6\n', V, R),
 ('1. as Fortran writes it', b'm,v,E\n1.,2.,3.\n4.,5.5,6.e0\n', V, R),
 # missing values: never silent
 ('missing refused', b'm,v,E\n1,2,3\n,7,8\n4,5.5,6\n', V, 'line 3'),
 ('NA refused', b'm,v,E\n1,2,3\n9,NA,8\n4,5.5,6\n', V, 'line 3'),
 ('missing left out on request', b'm,v,E\n1,2,3\n,7,8\n9,NA,8\n9,9,nan\n4,5.5,6\n', V + ['--drop-missing'], R),
 ('missing in a column not used', b'm,x,v,E\n1,,2,3\n4,NA,5.5,6\n', V + ['--target-column', 'E'], R),
 ('empty cell does not shift', b'1,2,3\n4,5.5,,6\n', V, 'line 2'),
 # what must be refused, with a reason
 ('one name wrong', b'm,w,E\n1,2,3\n', V, 'no such column: "v"'),
 ('only capitals differ', b'V,M,E\n1,2,3\n', V, 'capital'),
 ('extra column, no target named', b'm,v,a,b\n1,2,3,4\n', V, '--target-column'),
 ('same name twice', b'm,m,E\n1,2,3\n', ['--vars', 'm', '--target-column', 'E'], 'twice'),
 ('damaged first number is not a header', b'1.0O,2,3\n4,5.5,6\n', V, 'line 1'),
 ('all first numbers damaged', b'1.O,2.O,3.O\n4,5.5,6\n', V, 'line 1'),
 ('text in a used column', b'm,v,E\n1,2,3\nred,2,3\n', V, 'line 3'),
 ('ragged row', b'm,v,E\n1,2,3\n1,2\n', V, 'line 3'),
 ('thousands or decimals', b'm;v;E\n1,234;2,345;3,456\n', V, 'decimal'),
 ('point and comma', b'm;v;E\n1.234,5;2;3\n', V, 'line 2'),
 ('header only', b'm,v,E\n', V, 'no rows'),
 ('target column without a header', b'1,2,3\n', V + ['--target-column', 'E'], 'header'),
 ('unknown target column', b'm,v,E\n1,2,3\n', V + ['--target-column', 'F'], 'no such column: "F"'),
 ('target also an input', b'm,v,E\n1,2,3\n', V + ['--target-column', 'v'], 'also an input'),
 ('UTF-16 file', 'm,v,E\n1,2,3\n4,5.5,6\n'.encode('utf-16'), V, R),
 ('UTF-16, the other order, a letter beyond 16 bits', '\ufeffm\tv\tE\t\U0001d6fc\n1\t2\t3\ta\n4\t5.5\t6\tb\n'.encode('utf-16-be'), V + ['--target-column', 'E'], R),
 ('UTF-16, cut off', 'm,v,E\n1,2,3\n'.encode('utf-16')[:-1], V, 'damaged'),
 ('a byte order mark without a header', b'\xef\xbb\xbf1,2,3\n4,5.5,6\n', V, R),
 # as before
 ('no header, commas', b'1,2,3\n4,5.5,6\n', V, R),
 ('no header, mixed', b'# x y target\n1.0  2   3\n4, 5.5, 6\n', V, 'line 2'),
 ('no header, commas and spaces in one line', b'1, 2 3\n4 5.5,6\n', V, 'line 1'),
 ('no header, a comma at every end', b'1,2,3,\n4,5.5,6,\n', V, 'line 1'),
 ('no header, commas with a blank', b'1, 2, 3\n4, 5.5, 6\n', V, R),
]
def run(a):
    i, (name, raw, opts, want) = a; p = os.path.join(d, f'{i}.csv'); open(p, 'wb').write(raw)
    r = subprocess.run([exe, '--data', p, '--dump-data'] + opts, capture_output=True, timeout=60)
    out = r.stdout.decode('utf-8', 'replace').replace('\r', '')
    if isinstance(want, str): return r.returncode == 1 and out.startswith('error:') and want in out and 'HasCallStack' not in out, name, out[:300]
    try: got = [[float(x) for x in l.split()] for l in out.splitlines() if l and l[0] != '#']
    except ValueError: got = None
    return r.returncode == 0 and got == want, name, out[:300]
with ThreadPoolExecutor(4) as ex: res = list(ex.map(run, enumerate(C)))
for ok, name, out in res:
    if not ok: print('FAIL', name, '|', out.strip().replace('\n', ' / '))
five = [ok for ok, n, _ in res if n.startswith('five')]
print(f'five common files: {sum(five)} of 5 load; all cases: {sum(r[0] for r in res)} of {len(res)}')
sys.exit(not all(r[0] for r in res))
