# Independent judge: rules (written 2026-12-27, before the first run)
Input: compare/results/answers.csv (all 2,100 answers), laws typed again by hand from the statements in Feynman.hs and
checked against the clean tables. No TypedGP code is used.
1. Parse with SymPy. `^` is an ordinary power, functions have their ordinary meaning (abs as written). Input columns are declared
   positive when every value in the table is positive, else real.
2. As SRBench (symbolic_utils.round_floats): pi = 3.1415926535; every decimal constant is rounded to 3 decimals, below 1e-4
   it becomes 0; in the answer, in the law, and again in the difference and ratio.
3. A = SRBench definition 4.1: the answer is not a constant, and law - answer is a constant or law / answer is a nonzero
   constant, after simplify. Deviation from SRBench's code: the ratio is simplified too, as the paper's definition intends.
4. SRBench's gate: R2 > 0.5 on the table's rows, else not a solution.
5. N = the same definition checked numerically instead of by simplify, on the table's inputs with the rounded constants: the difference (or
   ratio) has standard deviation at most 1e-3 of the law's own (of the ratio's mean). Covers simplify's failures.
6. E = exact: N, and the ratio's mean is within 0.5% of 1 with the difference's mean within 0.5% of the law's spread.
7. No answer, unparsable, or simplify over 20 s = not a solution under A; counted and shown by system.
Primary number: A, recommended ("tuned") settings, clean tables. Noisy tables are shown separately. Sign test and bootstrap by problem,
as in compare/score.py. This does not replace the frozen judge.
