-- | Exact decisions about rational functions of one variable.
--
-- A claim in one real variable built from numbers, the four operations and
-- whole powers, with assumptions of the same kind, is decided exactly: every
-- polynomial in it is reduced to its distinct real roots, isolated between
-- rationals by Sturm sequences, and the signs of everything are read off on
-- each piece of the line between and at those roots. Nothing is rounded.
--
-- For a variable over the naturals or integers the same polynomials bound
-- where signs can change, and every whole number up to that bound is checked
-- exactly; beyond it nothing changes.
module TypedGP.Exact.Univariate
  ( Poly
  , RatFun
  , toRatFun
  , evalPoly
  , decideUnivariate
  , Decision (..)
  , realRoots
  , Root (..)
  ) where

import Data.List (nub)

import TypedGP.Exact.Term

-- | Coefficients from the constant up, with no trailing zeros.
type Poly = [Rational]

-- | Numerator and denominator.
type RatFun = (Poly, Poly)

data Decision
  = Holds
  | Fails String
    -- ^ Where.
  | Unknown String
  deriving (Eq, Show)

trim :: Poly -> Poly
trim = reverse . dropWhile (== 0) . reverse

pAdd, pSub, pMul :: Poly -> Poly -> Poly
pAdd a b = trim (zipLong a b)
  where
    zipLong (x : xs) (y : ys) = (x + y) : zipLong xs ys
    zipLong xs [] = xs
    zipLong [] ys = ys
pSub a b = pAdd a (map negate b)
pMul [] _ = []
pMul _ [] = []
pMul (a : as) b = trim (pAdd (map (a *) b) (0 : pMul as b))

degree :: Poly -> Int
degree p = length (trim p) - 1

lead :: Poly -> Rational
lead p = case reverse (trim p) of
  (c : _) -> c
  [] -> 0

evalPoly :: Poly -> Rational -> Rational
evalPoly p x = foldr (\c acc -> c + x * acc) 0 p

-- | Quotient and remainder.
pDivMod :: Poly -> Poly -> (Poly, Poly)
pDivMod a b
  | null (trim b) = ([], a)
  | otherwise = go [] (trim a)
  where
    db = degree b
    lb = lead b
    go q r
      | null r || degree r < db = (trim q, r)
      | otherwise =
          let k = degree r - db
              c = lead r / lb
              term = replicate k 0 ++ [c]
          in go (pAdd q term) (trim (pSub r (pMul term b)))

pGcd :: Poly -> Poly -> Poly
pGcd a b
  | null (trim b) = monic (trim a)
  | otherwise = pGcd b (snd (pDivMod a b))
  where
    monic p = if null p then p else map (/ lead p) p

derivative :: Poly -> Poly
derivative p = trim (zipWith (*) (map fromIntegral [1 :: Int ..]) (drop 1 p))

squarefree :: Poly -> Poly
squarefree p
  | degree p <= 0 = p
  | otherwise = fst (pDivMod p (pGcd p (derivative p)))

-- Term to rational function ---------------------------------------------------------

-- | Only numbers, the variable, the four operations and whole powers.
toRatFun :: String -> Term -> Maybe RatFun
toRatFun v t = case t of
  Num r -> Just ([r], [1])
  Var w | w == v -> Just ([0, 1], [1])
  Neg a -> (\(p, q) -> (map negate p, q)) <$> go a
  Add a b -> combine pAdd a b
  Sub a b -> combine pSub a b
  Mul a b -> do { (p, q) <- go a; (r, s) <- go b; Just (pMul p r, pMul q s) }
  Div a b -> do { (p, q) <- go a; (r, s) <- go b; if null (trim r) then Nothing else Just (pMul p s, pMul q r) }
  Pow a k -> do
    (p, q) <- go a
    if abs k > 64 then Nothing
      else if k >= 0 then Just (iterate (pMul p) [1] !! fromInteger k, iterate (pMul q) [1] !! fromInteger k)
      else if null (trim p) then Nothing
      else Just (iterate (pMul q) [1] !! fromInteger (negate k), iterate (pMul p) [1] !! fromInteger (negate k))
  _ -> Nothing
  where
    go = toRatFun v
    combine op a b = do { (p, q) <- go a; (r, s) <- go b; Just (op (pMul p s) (pMul r q), pMul q s) }

-- Roots -----------------------------------------------------------------------------

data Root
  = ExactRoot Rational
  | Between Rational Rational
    -- ^ Exactly one root, strictly between, and neither end a root.
  deriving (Eq, Show)

-- | The Sturm sequence of a polynomial.
sturm :: Poly -> [Poly]
sturm p = go (trim p) (derivative p)
  where
    go a b
      | null (trim b) = [a]
      | otherwise = a : go b (map negate (snd (pDivMod a b)))

variations :: [Poly] -> Rational -> Int
variations ps x = changes (filter (/= 0) [ signum (evalPoly p x) | p <- ps ])
  where
    changes (a : b : rest) = (if a /= b then 1 else 0) + changes (b : rest)
    changes _ = 0

-- | Distinct real roots in (lo, hi], for a square-free polynomial.
countIn :: [Poly] -> Rational -> Rational -> Int
countIn seqs lo hi = variations seqs lo - variations seqs hi

-- | Every distinct real root, isolated, in increasing order.
realRoots :: Poly -> [Root]
realRoots p0
  | degree p <= 0 = []
  | otherwise = isolate (negate bound) bound
  where
    p = squarefree (trim p0)
    seqs = sturm p
    -- Cauchy's bound: every root is smaller in size.
    bound = 1 + maximum [ abs (c / lead p) | c <- p ]
    isolate lo hi
      | n == 0 = []
      | evalPoly p mid == 0 = isolate lo mid' ++ [ExactRoot mid] ++ isolate mid'' hi
      | n == 1 && evalPoly p hi /= 0 && evalPoly p lo /= 0 = [Between lo hi]
      | otherwise = isolate lo mid ++ isolate mid hi
      where
        n = countIn seqs lo hi
        mid = (lo + hi) / 2
        -- Around an exact root at mid, a small gap without other roots.
        gap = head' [ g | g <- iterate (/ 2) ((hi - lo) / 4), countIn seqs (mid - g) (mid + g) == 1
                        , evalPoly p (mid - g) /= 0, evalPoly p (mid + g) /= 0 ]
        mid' = mid - gap
        mid'' = mid + gap
        head' (x : _) = x
        head' [] = 0
    -- No end of an interval is ever a root: the first ends are beyond
    -- Cauchy's bound, and the ends made around an exact root are chosen so.

-- | Is a root of the polynomial @whole@, which @h@ divides into, a root of
-- @h@ too? @whole@ has only that root in the interval, so @h@ vanishes there
-- exactly when its common factor with @whole@ has a root in it.
vanishesAt :: Poly -> Poly -> Root -> Bool
vanishesAt whole h r = case r of
  ExactRoot q -> evalPoly h q == 0
  Between a b -> let g = squarefree (pGcd h whole) in degree g >= 1 && countIn (sturm g) a b >= 1

-- Deciding ---------------------------------------------------------------------------

-- | Decide a univariate claim: the variable, its domain, the assumptions and
-- the conclusion, as relations of terms.
decideUnivariate :: String -> Domain -> [Relation] -> Relation -> Decision
decideUnivariate v dom assumptions conclusion = case mapM rel (assumptions ++ [conclusion]) of
  Nothing -> Unknown "not a rational function of one variable"
  Just rels ->
    let polys = nub (filter ((>= 1) . degree) (concat [ [p, q] | (_, p, q) <- rels ]))
        product' = foldr pMul [1] polys
    in if dom `elem` [Naturals, Integers] then wholeNumbers rels polys else onTheLine rels product'
  where
    -- a op b as (op, numerator, denominator) of a - b.
    rel (Relation o a b) = do
      (p, q) <- toRatFun v (Sub a b)
      Just (o, trim p, trim q)
    holdsSign o s = case o of
      Equal -> s == 0
      Unequal -> s /= 0
      Less -> s < 0
      AtMost -> s <= 0
      Greater -> s > 0
      AtLeast -> s >= 0
    -- With the sign of every numerator and denominator at a point, given as a
    -- function, judge the point: Nothing if a denominator is zero or an
    -- assumption fails there, otherwise whether the conclusion holds.
    judgeWith sign rels =
      let signs = [ (o, sign p, sign q) | (o, p, q) <- rels ]
          defined = all (\(_, _, sq) -> sq /= 0) signs
          ok (o, sp, sq) = holdsSign o (sp * sq)
      in case reverse signs of
           (c : as) | defined && all ok as -> Just (ok c)
           _ -> Nothing
    -- Reals: one test point in each open piece, and every root.
    onTheLine rels product' =
      let roots = realRoots product'
          ends = concatMap endsOf roots
          bound = 1 + maximum (0 : map abs ends)
          gaps = gapPoints roots bound
          atPoint x = judgeWith (\p -> signum (evalPoly p x)) rels
          atRoot r = judgeWith (\p -> if vanishesAt product' p r then 0 else signum (evalPoly p (nearby r))) rels
          nearby r = case r of { ExactRoot q -> q; Between a _ -> a }
          badGap = [ x | x <- gaps, atPoint x == Just False ]
          badRoot = [ r | r <- roots, atRoot r == Just False ]
          domainOk = dom `elem` [Reals, Rationals]
      in case (badGap, badRoot) of
           (x : _, _) -> Fails (v ++ " = " ++ renderTerm (Num x))
           ([], r : _) | dom == Reals -> Fails ("at a root, " ++ describe r)
                       | otherwise -> Unknown ("fails only at a root, " ++ describe r ++ ", which may be irrational")
           ([], []) | domainOk -> Holds
                    | otherwise -> Unknown "not a variable over the reals"
    -- At an isolated root whose interval's left end is not itself a root, the
    -- signs of polynomials that do not vanish there are those just left of it,
    -- since no other root lies between: but the left end may be the previous
    -- gap point, so the sign is read at the left end, which has no root
    -- between it and the root.
    endsOf r = case r of { ExactRoot q -> [q]; Between a b -> [a, b] }
    gapPoints roots bound = case roots of
      [] -> [0]
      _ -> [negate bound - 1] ++ zipWith between roots (drop 1 roots) ++ [bound + 1]
    between r1 r2 = let hi1 = case r1 of { ExactRoot q -> q; Between _ b -> b }
                        lo2 = case r2 of { ExactRoot q -> q; Between a _ -> a }
                    in (hi1 + lo2) / 2
    describe r = case r of
      ExactRoot q -> v ++ " = " ++ renderTerm (Num q)
      Between a b -> "between " ++ renderTerm (Num a) ++ " and " ++ renderTerm (Num b)
    -- Whole numbers: every one up to the bound, then one past it. Lower bounds
    -- from the assumptions, or 0 for the naturals.
    wholeNumbers rels polys =
      let bound = ceiling (1 + maximum (0 : [ abs (c / lead p) | p <- polys, c <- p ])) :: Integer
          from = if dom == Naturals then 0 else negate bound - 1
          to = bound + 1
          points = [from .. to]
          bad = [ k | k <- points, judgeWith (\p -> signum (evalPoly p (fromInteger k))) rels == Just False ]
      in if to - from > 100000 then Unknown "the range of whole numbers to check is too large"
         else case bad of
           (k : _) -> Fails (v ++ " = " ++ show k)
           [] -> Holds
