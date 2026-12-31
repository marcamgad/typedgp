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
  , rationalRoots
  , Root (..)
  ) where

import Data.List (nub)
import Data.Ratio (denominator, numerator)

import TypedGP.Exact.Limits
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
  | otherwise = pGcd b (primitive (snd (pDivMod a b)))
  where
    monic p = if null p then p else map (/ lead p) p

-- | Times a positive number, so that the coefficients are whole and have no
-- common factor: the same roots and signs, and much shorter numbers in a
-- sequence of remainders.
primitive :: Poly -> Poly
primitive p
  | null p = p
  | otherwise = map (/ content) p
  where
    content = fromInteger (foldr (gcd . numerator) 0 p) / fromInteger (foldr (lcm . denominator) 1 p)

derivative :: Poly -> Poly
derivative p = trim (zipWith (*) (map fromIntegral [1 :: Int ..]) (drop 1 p))

squarefree :: Poly -> Poly
squarefree p
  | degree p <= 0 = p
  | otherwise = fst (pDivMod p (pGcd p (derivative p)))

-- Term to rational function ---------------------------------------------------------

-- | Only numbers, the variable, the four operations and whole powers; and only
-- polynomials within 'degreeLimit' and 'valueBits'.
toRatFun :: String -> Term -> Maybe RatFun
toRatFun v t = case t of
  Num r -> Just ([r], [1])
  -- A number written as a large power, such as 7^806.
  Pow a k | abs k > 64, null (termVariables a) -> (\r -> ([r], [1])) <$> exactValue [] t
  Var w | w == v -> Just ([0, 1], [1])
  Neg a -> (\(p, q) -> (map negate p, q)) <$> go a
  Add a b -> combine pAdd a b
  Sub a b -> combine pSub a b
  Mul a b -> do { (p, q) <- go a; (r, s) <- go b; (,) <$> within p r <*> within q s }
  Div a b -> do { (p, q) <- go a; (r, s) <- go b; if null (trim r) then Nothing else (,) <$> within p s <*> within q r }
  Pow a k -> do
    (p, q) <- go a
    if abs k > 64 then Nothing
      else if k >= 0 then (,) <$> raised p k <*> raised q k
      else if null (trim p) then Nothing
      else (,) <$> raised q (negate k) <*> raised p (negate k)
  _ -> Nothing
  where
    go = toRatFun v
    raised p k = foldr (\_ acc -> acc >>= within p) (Just [1]) [1 .. k]
    -- The size of the product, before it is worked out.
    within p q
      | degree p + degree q > degreeLimit || longest p + longest q > valueBits = Nothing
      | otherwise = Just (pMul p q)
    longest p = maximum (0 : map bitsOf p)
    combine op a b = do { (p, q) <- go a; (r, s) <- go b; (,) <$> (op <$> within p s <*> within r q) <*> within q s }

-- Roots -----------------------------------------------------------------------------

data Root
  = ExactRoot Rational
  | Between Rational Rational
    -- ^ Exactly one root, strictly between, and neither end a root.
  deriving (Eq, Show)

-- | The Sturm sequence of a polynomial.
sturm :: Poly -> [Whole]
sturm p = map wholeCoefficients (go (trim p) (derivative p))
  where
    go a b
      | null (trim b) = [a]
      | otherwise = a : go b (primitive (map negate (snd (pDivMod a b))))

-- | A polynomial times a positive number, with whole coefficients, from the
-- constant up.
type Whole = [Integer]

wholeCoefficients :: Poly -> Whole
wholeCoefficients = map numerator . primitive

-- | The sign at a fraction, by whole numbers only: the value times a power of
-- the denominator, which is positive.
signAt :: Whole -> Rational -> Int
signAt cs x = fromInteger (signum (fst (foldr next (0, 1) cs)))
  where
    n = numerator x
    d = denominator x
    next c (acc, scale) = (acc * n + c * scale, scale * d)

signOf :: Poly -> Rational -> Int
signOf = signAt . wholeCoefficients

variations :: [Whole] -> Rational -> Int
variations ps x = changes (filter (/= 0) [ signAt p x | p <- ps ])
  where
    changes (a : b : rest) = (if a /= b then 1 else 0) + changes (b : rest)
    changes _ = 0

-- | Distinct real roots in (lo, hi], for a square-free polynomial.
countIn :: [Whole] -> Rational -> Rational -> Int
countIn seqs lo hi = variations seqs lo - variations seqs hi

-- | Every distinct real root, isolated, in increasing order; 'Nothing' if that
-- would take more than 'isolationWork'. An interval is cut until it holds one
-- root: in the middle, or, where its ends are of very different sizes, in the
-- middle by the number of digits. So only roots very close together for their
-- size take a step for each binary digit. Where it is cut matters for the time
-- alone; what each piece holds is counted.
realRoots :: Poly -> Maybe [Root]
realRoots p0
  | degree p <= 0 = Just []
  | otherwise = fst <$> isolate isolationWork (negate bound) bound
  where
    p = squarefree (trim p0)
    seqs = sturm p
    sign = signOf p
    -- Cauchy's bound: every root is smaller in size. A power of two, to keep
    -- the numbers short.
    bound = 2 ^ bitsOf (fromInteger (ceiling (1 + maximum (0 : [ abs (c / lead p) | c <- p ])))) :: Rational
    -- Every root but 0 is larger in size than this: Cauchy's bound for 1/x.
    least = case dropWhile (== 0) p of
      cs@(c0 : _) -> 1 / 2 ^ bitsOf (fromInteger (ceiling (1 + maximum [ abs (c / c0) | c <- cs ]))) :: Rational
      [] -> 1
    cut lo hi
      | lo < 0 && hi > 0 = 0
      | hi <= 0 = negate (cut (negate hi) (negate lo))
      | lo < least && hi > 2 * least = least
      | lo > 0 && hi > 8 * lo = 2 ^^ ((logOf lo + logOf hi) `div` 2)
      | otherwise = (lo + hi) / 2
    logOf x = bitsOf (fromInteger (numerator x)) - bitsOf (fromInteger (denominator x))
    size = sum (map length seqs)
    longest = maximum (0 : [ bitsOf (fromInteger c) | cs <- seqs, c <- cs ])
    -- For the signs at x of the whole sequence.
    cost x =
      let short = 1 + bitsOf x `div` 64
          long = 1 + (length p * bitsOf x + longest) `div` 64
      in size * (8 + short * long)
    isolate allowed lo hi
      | allowed <= 0 = Nothing
      | n == 0 = Just ([], left)
      | sign mid == 0 = do
          (gap, left1) <- gapAround left (minimum ([(hi - mid) / 2, (mid - lo) / 2] ++ [ least | mid == 0 ]))
          (below, left2) <- isolate left1 lo (mid - gap)
          (above, left3) <- isolate left2 (mid + gap) hi
          Just (below ++ [ExactRoot mid] ++ above, left3)
      | n == 1 && sign hi /= 0 && sign lo /= 0 = Just ([Between lo hi], left)
      | otherwise = do
          (below, left1) <- isolate left lo mid
          (above, left2) <- isolate left1 mid hi
          Just (below ++ above, left2)
      where
        n = countIn seqs lo hi
        mid = let m = cut lo hi in if lo < m && m < hi then m else (lo + hi) / 2
        left = allowed - cost mid
        -- Around an exact root at mid, a small gap without other roots.
        gapAround spare g
          | spare <= 0 = Nothing
          | countIn seqs (mid - g) (mid + g) == 1, sign (mid - g) /= 0, sign (mid + g) /= 0 = Just (g, spare)
          | otherwise = gapAround (spare - cost (mid - g)) (g / 2)
    -- No end of an interval is ever a root: the first ends are beyond
    -- Cauchy's bound, and the ends made around an exact root are chosen so.

-- | Every rational root; 'Nothing' if that would take too much. With whole
-- coefficients and L the first of them, L times a rational root is a whole number
-- (it is a root of a polynomial that begins with 1), so each root is enclosed until
-- one whole number at most is left for it.
rationalRoots :: Poly -> Maybe [Rational]
rationalRoots p0
  | degree p0 <= 0 || degree p0 > 24 = if degree p0 == 0 then Just [] else Nothing
  | [c, b, a] <- trim p0 = Just (maybe [] (\s -> nub [(s - b) / (2 * a), (negate s - b) / (2 * a)]) (rationalRoot (b * b - 4 * a * c)))
  | [b, a] <- trim p0 = Just [negate b / a]
  | otherwise = concat <$> (realRoots p0 >>= mapM (rational (4 * valueBits)))
  where
    whole = squarefree (trim p0)
    l = abs (lead (primitive whole))
    sign = signOf whole
    rational fuel r = case r of
      ExactRoot q -> Just [q]
      Between a b
        | fuel <= (0 :: Int) -> Nothing
        | (b - a) * l < 1 -> Just [ q | k <- [ceiling (a * l) .. floor (b * l) :: Integer], let q = fromInteger k / l, sign q == 0 ]
        | sign m == 0 -> Just [m]
        | sign m == sign a -> rational (fuel - 1) (Between m b)
        | otherwise -> rational (fuel - 1) (Between a m)
        where m = (a + b) / 2

-- | Is a root of the polynomial @whole@, which @h@ divides into, a root of
-- @h@ too? @whole@ has only that root in the interval, so @h@ vanishes there
-- exactly when its common factor with @whole@ has a root in it.
vanishesAt :: Poly -> Poly -> Root -> Bool
vanishesAt whole h r = case r of
  ExactRoot q -> signOf h q == 0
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
        -- Degrees add up, and so do the lengths of coefficients, about.
        total = sum (map degree polys)
        long = sum [ maximum (0 : map bitsOf (primitive p)) | p <- polys ]
    in if dom `elem` [Naturals, Integers] then wholeNumbers rels polys
       else if toInteger total ^ (3 :: Int) * toInteger long > toInteger rootWork then Unknown "the polynomials are too large"
       else maybe (Unknown "the roots are too close together") (onTheLine rels product') (realRoots product')
  where
    -- a op b as (op, numerator, denominator) of a - b.
    rel (Relation o a b) = do
      (p, q) <- toRatFun v (Sub a b)
      -- Times a positive number: only signs matter.
      Just (o, primitive (trim p), primitive (trim q))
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
    onTheLine rels product' roots =
      let ends = concatMap endsOf roots
          bound = 1 + maximum (0 : map abs ends)
          gaps = gapPoints roots bound
          atPoint x = judgeWith (\p -> toRational (signOf p x)) rels
          atRoot r = judgeWith (\p -> if vanishesAt product' p r then 0 else toRational (signOf p (nearby r))) rels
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
          bad = [ k | k <- points, judgeWith (\p -> toRational (signOf p (fromInteger k))) rels == Just False ]
      in if to - from > 100000 then Unknown "the range of whole numbers to check is too large"
         -- Every polynomial at every number, by as many products as its degree,
         -- of numbers that grow as long.
         else if (to - from) * sum [ toInteger (degree p + 1) ^ (2 :: Int) | p <- polys ] > toInteger rootWork `div` 4 then Unknown "the polynomials are too large"
         else case bad of
           (k : _) -> Fails (v ++ " = " ++ show k)
           [] -> Holds
