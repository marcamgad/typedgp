import shutil,subprocess,os,sys,json
from concurrent.futures import ThreadPoolExecutor
E='src/TypedGP/Exact/'
M=[ # name, file, old, new  (each makes the exact layer unsound)
('normal: sqrt(u)^2 = 2u','Normal.hs','Sqrt -> atom (KeyFun f u) (Just u)','Sqrt -> plus u u >>= atom (KeyFun f u) . Just'),
('normal: cos even becomes odd','Normal.hs','odd\' = f == Sin','odd\' = f `elem` [Sin, Cos]'),
('normal: divisor condition dropped','Normal.hs','Div a b -> go a ++ go b ++ [NonZero (base b)]','Div a b -> go a ++ go b'),
('normal: sqrt condition dropped','Normal.hs','Fn Sqrt a -> go a ++ [NonNegative a]','Fn Sqrt a -> go a'),
('normal: zeta condition dropped','Normal.hs','Fn Zeta a -> go a ++ [NonZero (Sub a (Num 1))]','Fn Zeta a -> go a'),
('normal: body conditions dropped','Normal.hs','[ c | c <- go body, k `notElem` conditionVariables c ]','[ c | c <- go body, k `notElem` conditionVariables c, False ]'),
('normal: denominators ignored in a sum','Normal.hs','| b == d = checked (addP a c, b)','| b == d || length (termsP b) > 3 = checked (addP a c, b)'),
('poly: wrong square of an atom','Poly.hs','rest `mulP` powP n (k `div` 2)','rest `mulP` powP n (k `div` 3)'),
('interval: product takes two corners','Interval.hs','ps = [a * c, a * d, b * c, b * d]','ps = [a * c, b * d]'),
('interval: exact is a point','Interval.hs','| toRational d < r = Interval d (nextUp d)','| toRational d < r = Interval d d'),
('interval: no outward step in +','Interval.hs','add (Interval a b) (Interval c d) = outward 1','add (Interval a b) (Interval c d) = outward 0'),
('interval: sine peak missed','Interval.hs','[ 1 | crosses top ]','[ 1 | crosses top, False ]'),
('interval: even power over 0','Interval.hs','| otherwise = Interval 0 (max (negate p) q)','| otherwise = Interval (min (negate p) q) (max (negate p) q)'),
('interval: 1/x across 0','Interval.hs','| c <= 0 && d >= 0 = Nothing','| c == 0 && d == 0 = Nothing'),
('ball: midpoint rounding not covered','Ball.hs','`shiftR` k) + 1) (e + k)','`shiftR` k)) (e + k)'),
('ball: product loses a radius term','Ball.hs','(abs m1 * r2 + abs m2 * r1 + r1 * r2)','(abs m1 * r2 + r1 * r2)'),
('ball: series tail dropped','Ball.hs','= addB wp acc (twiceMagnitude t)','= acc'),
('ball: log error over the ball dropped','Ball.hs','(if r == 0 then 0 else r % (m - r))','0'),
('ball decision: equality proved by overlap','BallEval.hs','    Equal -> Nothing\n','    Equal -> Just True\n'),
('zeta: remainder bound 10^20 too small','Zeta.hs','2 * (121 % 100) * (100 % 628) ^ (2 * m + 1)','(1 % 10 ^ (20 :: Int)) * (100 % 628) ^ (2 * m + 1)'),
('zeta: log gamma remainder dropped','Zeta.hs','* (1 / lw) ^ (2 * bigK + 1) * 2 ^ (bigK + 1)','* 0 * lw'),
('sturm: root on a boundary missed','Univariate.hs','badRoot = [ r | r <- roots, atRoot r == Just False ]','badRoot = [ r | r <- take 0 roots, atRoot r == Just False ]'),
('sturm: whole numbers up to half the bound','Univariate.hs','to = bound + 1','to = bound `div` 2'),
('prove: certificate without the strict part','Prove.hs','&& strictPart lambdas + c == 1','&& strictPart lambdas + c >= 0'),
('prove: no check that >= multipliers are positive','Prove.hs','positiveDens = nubOn fst (map snd clearedWith)','positiveDens = nubOn fst [ (d, []) | (_, (_, d)) <- factFracs ]'),
('prove: induction without the base case','Prove.hs','baseProof <- closeGoal (fuel - 1) baseGoal','baseProof <- Just (maybe [] id (closeGoal (fuel - 1) baseGoal))'),
('prove: induction ignores definedness','Prove.hs','_ <- mapM (closeGoal (fuel - 1) . conditionGoal) conditions','_ <- Just (map (closeGoal (fuel - 1) . conditionGoal) conditions)'),
('prove: range not shown nonnegative','Prove.hs','| Just (h, c) <- split hi, valid lo h ->','| Just (h, c) <- split hi ->'),
('prove: second case on abs skipped','Prove.hs','q <- closeGoal (fuel - 1) (branch Neg AtMost)','q <- Just (maybe [] id (closeGoal (fuel - 1) (branch Neg AtMost)))'),
('lean: divisor hypotheses dropped','Lean.hs','NonZero t -> leanTerm vars t ++ " ≠ 0"','NonZero _ -> "True"'),
('lean: sorry not noticed','Lean.hs','(null errors && not sorry && clean)','(null errors && clean)'),
('lean: axioms not checked','Lean.hs','clean = maybe False (all (`elem` standardAxioms)) axioms','clean = maybe True (const True) axioms'),
('lean: missing axiom report accepted','Lean.hs','clean = maybe False (all','clean = maybe True (all'),
('check: strict and non-strict swapped at 0','Check.hs','bounded t = or [ (o == Greater && k >= 0) || (o == AtLeast && k > 0)','bounded t = or [ (o == Greater && k >= 0) || (o == AtLeast && k >= 0)'),
('registry: proofs not replayed','Registry.hs','_ -> ["a recorded proof does not go through, or has other conditions"]','_ -> []'),
('decide: undefined point counts as failing','Univariate.hs','c : as) | defined && all ok as','c : as) | all ok as'),
]
def run(a):
    i,(n,f,o,w)=a; d=f'm{i}'; shutil.rmtree(d,ignore_errors=True); shutil.copytree('src',d+'/src'); shutil.copytree('o0',d+'/o',ignore=shutil.ignore_patterns('t.exe'))
    p=d+'/'+E+f; s=open(p,encoding='utf-8').read()
    if s.count(o)<1: return n,'NOT APPLIED',''
    open(p,'w',encoding='utf-8',newline='\n').write(s.replace(o,w,1))
    c=subprocess.run([r'D:\Stock\ghcup\bin\ghc.exe','-v0','-w','-j2','-O1','-itest',f'-i{d}/src','-outputdir',d+'/o','Only.hs','-o',d+'/o/t.exe'],capture_output=True,text=True,encoding='utf-8',errors='replace')
    if c.returncode or not os.path.exists(d+'/o/t.exe'): return n,'NOT COMPILED',(c.stderr or 'exit %d'%c.returncode)[:300]
    try: t=subprocess.run([os.path.abspath(d+'/o/t.exe')],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=200)
    except subprocess.TimeoutExpired: r=(n,'caught (hang)','')
    else: r=(n,'INVALID exit %d'%t.returncode if ' run, ' not in t.stdout else 'SURVIVED' if t.returncode==0 else 'caught',t.stdout.strip()[-170:])
    shutil.rmtree(d,ignore_errors=True); return r
done={l.split(' | ')[0] for f in ('first0.txt','first1.txt') for l in open(f,encoding='utf-8') if ' run, ' in l}
from concurrent.futures import as_completed
with ThreadPoolExecutor(3) as ex:
    fs=[ex.submit(run,(i,m)) for i,m in enumerate(M) if m[0] not in done]
    for f in as_completed(fs): print(' | '.join(f.result()).replace('\n',' '),flush=True)
