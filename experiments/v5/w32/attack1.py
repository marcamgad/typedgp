"""The 12 failures of the first attack (redteam12), and the readable files it saw refused. python attack1.py TYPEDGP.exe
want: rows; or REFUSE; or (rows, words the notes must hold)."""
import os, subprocess, sys, tempfile
exe = os.path.abspath(sys.argv[1]); d = tempfile.mkdtemp(); NO = 'REFUSE'
C = [
 ('F1', 'a,b,y\n1,2,3\n#N/A,5,6\n7,8,9\n', '', NO), ('F1 drop', 'a,b,y\n1,2,3\n#N/A,5,6\n7,8,9\n', '--drop-missing', ([[1,2,3],[7,8,9]], 'Left out 1 of 3')), ('F1 div', 'a;b;y\n#DIV/0!;5;6\n7;8;9\n', '', NO),
 ('F1 id', 'a,b\n1,2\n#3,4\n5,6\n', '', NO), ('struck out', 'a,b\n1,2\n# 3,4\n5,6\n', '', NO), ('F2', 'a,b,y\n1,2,1.#QNAN\n4,5,6\n', '', NO), ('F2b', '1 2 -1.#IND\n4 5 6\n', '', NO), ('F2c', '1 2 1.#INF\n4 5 6\n', '--drop-missing', NO), ('F2 drop', 'a,b,y\n1,2,1.#QNAN\n4,5,6\n', '--drop-missing', ([[4,5,6]], 'Left out 1 of 2')),
 ('F3', '# y x z\n1 2 3\n4 5 6\n', '--vars x,z', NO), ('F3b', '# y x z\n1 2 3\n4 5 6\n', '', NO), ('F3c', '#,x,y\n1,10,20\n2,30,40\n', '', NO), ('F3 same order', '# m v E\n1 2 3\n4 5 6\n', '--vars m,v', [[1,2,3],[4,5,6]]),
 ('F4', '"2019","2020","2021"\n0.5,0.6,0.7\n0.8,0.9,0.1\n', '', NO), ('F4 said', '"2019","2020","2021"\n0.5,0.6,0.7\n0.8,0.9,0.1\n', '--skip 1 --names a,b,c', [[.5,.6,.7],[.8,.9,.1]]), ('F4b', '0,1,2\n0.51,0.62,0.73\n0.84,0.95,0.16\n', '', NO), ('pandas names', ',0,1\n0,0.5,0.6\n1,0.7,0.8\n', '--drop-missing', NO), ('whole numbers', '1,2,3\n4,5,6\n', '', ([[1,2,3],[4,5,6]], 'No header line')), ('nil', 'nil,nil\n1,2\n', '', NO), ('part in quotes', '"24,5";"25,4"\n348;34\n"3,5";"4,5"\n', '', NO), ('blank cell', '1.0       3.0  4.0\n5.0  6.0       7.0\n', '', NO), ('wide', '1    2.5    3\n1.25    2    3.5\n', '', NO), ('wide, said', '1    2.5    3\n1.25    2    3.5\n', '--separator blanks --names a,b,c', [[1,2.5,3],[1.25,2,3.5]]),
 ('F5', 'a;y\n12.500;1,5\n8.000;2,5\n', '', NO), ('F5 mirror', 'a;y\n12.500;2\n8.000;3\n', '', NO), ('F6', '1\t2,5\n3\t4,5\n', '', NO), ('F6 right', '1\t2,5\n3\t4,5\n', '--vars x', NO), ('F6 said', '1\t2,5\n3\t4,5\n', '--vars x --decimal comma', ([[1,2.5],[3,4.5]], 'decimal commas')), ('F6b', '1,5 2\n3,5 4\n', '', NO), ('F6c', '1 234,5,6\n', '--vars a,b,c', NO),
 ('F7', '1\t\t3\t4\n5\t6\t\t7\n', '', NO), ('F7 drop', '1\t\t3\n5\t6\t7\n', '--drop-missing', ([[5,6,7]], 'Left out 1 of 2')), ('F8', ',x,2020\n0,1.5,10\n1,2.5,20\n', '--drop-missing', NO), ('F9', '-nan -nan -nan\n1 2 3\n4 5 6\n', '', NO), ('F9 drop', '-nan -nan -nan\n1 2 3\n4 5 6\n', '--drop-missing', ([[1,2,3],[4,5,6]], 'Left out 1 of 3')),
 ('F10', 'a,b,y\n1,"1" 5,3\n', '', NO), ('F10b', 'a,b,y\n1,"5"6,3\n', '', NO), ('F11', 'a,b,y\n1,--5,3\n', '', NO), ('F12', 'a,b,y,note\n1,2,3,"x\n4,5,6,y"\n7,8,9,z\n', '--vars a,b --target-column y', NO),
 ('N1 CR', 'a,b,y\r1,2,3\r4,5,6\r', '', [[1,2,3],[4,5,6]]), ('N4', 'a\tb\ty\n1,5\t2,5\t3,5\n', '', NO), ('N4 said', 'a\tb\ty\n1,5\t2,5\t3,5\n', '--decimal comma', [[1.5,2.5,3.5]]), ('N5 sep=', 'sep=;\na;b;y\n1;2;3\n', '', [[1,2,3]]), ('N7 Fortran', 'a,b,y\n1,1.5D+02,3\n', '', [[1,150,3]]), ('N9', 'a,b,y\n1," 5",3\n', '', [[1,5,3]]),
 ('N10', 'a, m\tb, m\ty, J\n1\t2\t3\n', '', [[1,2,3]]), ('N13 Ctrl-Z', '1 2 3\n4 5 6\n\x1a', '', [[1,2,3],[4,5,6]]), ('N14', 'a,b,y\n,,\n', '--drop-missing', NO), ('N15 empty', '', '', NO),
 # the same mistakes in places the attack did not name
 ('quoted decimal comma beside 12.500', 'a,y\n12.500,"1,5"\n', '', NO), ('no-break space', 'a;y\n1\xa0234;5\n', '', NO), ('no-break space, no header', '1\xa0234 5\n', '', NO), ('space lines and 3,5', '1 2\n3,5\n', '--vars x', NO), ('separator changes', '1\t2\n3,5\n', '--vars x', NO),
 ('word beside a gap', 'a,b,y\nTotal,,9\n1,2,3\n', '--drop-missing', NO), ('total line', 'k,b,y\np,2,3\nq,4,5\nTotal,6,8\n', '--vars b --target-column y', ([[2,3],[4,5],[6,8]], 'Total')), ('NUL', 'a,y\n1,2\x00\n', '', NO), ('tabs under spaces', 'a b y\n1\t\t3 4\n', '', NO), ('#3 is no comment', '1 2 #3\n4 5 #6\n', '--vars x', NO),
]
bad = 0
for name, text, opts, want in C:
    p = os.path.join(d, 'm.dat'); open(p, 'wb').write(text.encode('utf-8'))
    r = subprocess.run([exe, '--data', p, '--dump-data'] + opts.split(), capture_output=True, timeout=30); out = r.stdout.decode('utf-8', 'replace'); err = r.stderr.decode('utf-8', 'replace')
    try: got = [[float(x) for x in l.split()] for l in out.splitlines() if l and l[0] != '#'] if r.returncode == 0 else NO
    except ValueError: got = out
    rows, words = want if isinstance(want, tuple) else (want, '')
    if got != rows or words not in err or 'HasCallStack' in out + err: bad += 1; print('FAIL', name, repr(text)[:60], '->', str(got)[:70], '|', (out if got == NO else err).strip().replace('\r', '').replace('\n', ' / ')[:170])
print(f'{len(C) - bad} of {len(C)}'); sys.exit(bool(bad))
