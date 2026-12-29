-- | Do the enclosures hold the value? Balls, complex balls, intervals and zeta
-- against values worked out by other methods ("Known"), on balls that are wide as
-- well as narrow, at low precision as well as high: a bound that is too small
-- shows only where it is most of the radius.
module GuardNumbers (tests, picks, rationalsFrom) where

import Data.List (isInfixOf)
import Data.Maybe (isJust, isNothing)
import Data.Ratio (denominator, numerator, (%))

import Known
import TypedGP.Exact.Ball
import TypedGP.Exact.BallEval (ballDecision, evalBall)
import TypedGP.Exact.Complex
import TypedGP.Exact.Decide (intervalDecision)
import TypedGP.Exact.Interval
import TypedGP.Exact.Term
import TypedGP.Exact.Zeta
import TypedGP.Exact.ZetaZeros (publishedZeros)
import TypedGP.Random (Seed, mkSeed, nextInt)

-- Random values -------------------------------------------------------------------------

-- | Numbers from 0 to below the bound.
picks :: Int -> Int -> [Int]
picks bound seed = go (mkSeed (fromIntegral seed))
  where
    go :: Seed -> [Int]
    go s = let (i, s') = nextInt bound s in i : go s'

-- | Fractions of many sizes, some of them short in binary.
rationalsFrom :: Int -> [Rational]
rationalsFrom seed = go (picks 1000003 seed)
  where
    go (a : b : c : rest) = (toRational' (a - 500001) / size b c) : go rest
    go _ = []
    toRational' = fromIntegral :: Int -> Rational
    size b c = if even c then 2 ^ (b `mod` 24) else fromIntegral (1 + b `mod` (10 ^ (c `mod` 7)))

data Wide = Wide { ball :: Ball, inner :: [Rational] }

-- | Balls with points inside them: the ends, the middle and two between.
wides :: Prec -> (Rational -> Bool) -> Int -> Int -> [Wide]
wides p ok n seed = take n [ Wide (intervalBall p lo hi) [lo, hi, (lo + hi) / 2, (3 * lo + hi) / 4, (lo + 9 * hi) / 10]
                           | (q, k) <- zip (rationalsFrom seed) (picks 9 (seed + 1)), let x = q / 1000, let w = widths k * (abs x + 1 / 1000)
                           , let lo = x - w; hi = x + w, ok lo, ok hi ]
  where
    widths k = case drop k [0, 0, 1 / 2 ^ (60 :: Int), 1 / 2 ^ (30 :: Int), 1 / 1000, 1 / 100, 1 / 10, 1 / 2, 2 :: Rational] of
      (w : _) -> w
      [] -> 0

precisions :: [Prec]
precisions = [6, 10, 24, 53, 128]

range :: Ball -> (Rational, Rational)
range b = (lowerQ b, upperQ b)

has :: Ball -> Fixed -> Bool
has = holds . range

-- | A function of balls against one of numbers: every point's value is held, and
-- there is an answer for most of them.
encloses :: (Prec -> Ball -> Maybe Ball) -> (Rational -> Fixed) -> (Rational -> Bool) -> Bool
encloses f g ok = and [ all (has r . g) (inner w) | (_, w, Just r) <- cases ] && 10 * length [ () | (_, _, Just _) <- cases ] >= 7 * length cases
  where cases = [ (p, w, f p (ball w)) | p <- precisions, w <- wides p ok 60 (p + 100) ]

-- | Points a hair from where a series stops early.
tiny :: [Rational]
tiny = [ s * m / 2 ^ k | k <- [2 .. 30 :: Int], m <- [1, 3 / 2], s <- [1, -1] ]

-- | At a point given exactly, at low precision.
atTiny :: (Prec -> Ball -> Maybe Ball) -> (Rational -> Fixed) -> Bool
atTiny f g = and [ maybe False (`has` g q) (f p (approxRational 60 q)) | p <- [4, 6, 8, 12, 16, 24], q <- tiny ]

exactly :: (Rational -> Rational) -> Rational -> Fixed
exactly f = fixed . f

anywhere, above0, atLeast0 :: Rational -> Bool
anywhere = const True
above0 = (> 0)
atLeast0 = (>= 0)

-- | A bound on the width: twice the change over the ball, and the rounding.
tight :: (Prec -> Ball -> Maybe Ball) -> (Rational -> Fixed) -> (Rational -> Bool) -> Bool
tight f g ok = and [ radQ r <= 256 / 2 ^ p * (1 + abs (midQ r)) | p <- precisions, q <- take 60 (filter ok (map (/ 1000) (rationalsFrom (p + 3)))), abs q < 30, Just r <- [f p (approxRational (p + 10) q)], has r (g q) ]

-- Balls -------------------------------------------------------------------------------------

balls :: [(String, Bool)]
balls =
  [ ("exp holds its values over a ball", encloses expB (expK . fixed) (\q -> abs q < 100))
  , ("log", encloses logB (logK . fixed) above0)
  , ("cos", encloses (\p b -> fst <$> cosSinB p b) (cosK . fixed) (\q -> abs q < 300))
  , ("sin", encloses (\p b -> snd <$> cosSinB p b) (sinK . fixed) (\q -> abs q < 300))
  , ("atan", encloses atanB (atanK . fixed) anywhere)
  , ("square root", and [ lowerQ r * abs (lowerQ r) <= q && q <= upperQ r * upperQ r && upperQ r >= 0 | p <- precisions, w <- wides p atLeast0 60 (p + 7), Just r <- [sqrtB p (ball w)], q <- inner w ]
      && all (\p -> all (\w -> isPositive (ball w) <= isJust (sqrtB p (ball w))) (wides p atLeast0 60 (p + 7))) precisions)
  , ("a root of a ball that reaches below 0 is refused, or takes only what is not", isNothing (sqrtB 30 (intervalBall 30 (-1) 4))
      && (let r = sqrtNonneg 30 (intervalBall 30 (-1) 4) in containsQ r 0 && containsQ r 2 && upperQ r < 2.01))
  , ("reciprocal", encloses recipB (exactly recip) (/= 0) || encloses recipB (exactly recip) above0)
  , ("and of a negative ball", all (\p -> maybe False (\r -> containsQ r (-1 / 3) && containsQ r (-1 / 5) && upperQ r < 0) (recipB p (intervalBall p (-5) (-3)))) precisions)
  , ("square, never below 0", encloses (\p b -> Just (sqrB p b)) (exactly (\q -> q * q)) anywhere && lowerQ (sqrB 30 (intervalBall 30 (-3) 2)) >= -1 / 10 ^ (6 :: Int) && upperQ (sqrB 30 (intervalBall 30 (-3) 2)) >= 9)
  , ("absolute value", encloses (const (Just . absB)) (exactly abs) anywhere && lowerQ (absB (intervalBall 30 (-3) 2)) >= 0 && lowerQ (absB (intervalBall 30 (-3) (-2))) > 1)
  , ("sum, difference and product over two balls", and
      [ all (\(q, r) -> containsQ (addB p (ball v) (ball w)) (q + r) && containsQ (subB p (ball v) (ball w)) (q - r) && containsQ (mulB p (ball v) (ball w)) (q * r)) [ (q, r) | q <- inner v, r <- inner w ]
      | p <- precisions, (v, w) <- zip (wides p anywhere 120 (p + 11)) (wides p anywhere 120 (p + 12)) ])
  , ("quotient over two balls", and [ containsQ r (a / b) | p <- precisions, (v, w) <- zip (wides p anywhere 60 (p + 13)) (wides p above0 60 (p + 14)), Just r <- [divB p (ball v) (ball w)], a <- inner v, b <- inner w ])
  , ("sums of balls of very different size", and [ containsQ (addB p (dyadic m e) (dyadic n f)) (fromInteger m * two e + fromInteger n * two f)
      | p <- [2, 10, 40], (m, e) <- [(1, 0), (-3, 200), (5, -700)], (n, f) <- [(1, 900), (-7, 0), (1, -500), (3, 350)] ])
  , ("division by a whole number", and [ all (\q -> containsQ (divInt p (ball w) n) (q / fromInteger n)) (inner w) | p <- precisions, n <- [1, 2, 3, 7, 1000003], w <- wides p anywhere 25 (p + 15) ])
  , ("product with a whole number and a power of two", and [ all (\q -> containsQ (mulIntB p n (ball w)) (q * fromInteger n) && containsQ (scale2 5 (ball w)) (32 * q) && containsQ (scale2 (-3) (ball w)) (q / 8) && containsQ (negB (ball w)) (negate q)) (inner w)
      | p <- precisions, n <- [0, -4, 3, 999], w <- wides p anywhere 25 (p + 16) ])
  , ("a number to few digits", and [ containsQ (approxRational p q) q && containsQ (roundTo p (approxRational 90 q)) q && radQ (approxRational p q) <= abs q / 2 ^ (p - 2) | p <- [3, 6, 10, 30, 80], q <- take 200 (rationalsFrom (p + 21)) ])
  , ("a ball widened by an error", and [ containsQ (addErrorQ p b (e)) (q + abs e) && containsQ (addErrorQ p b e) (q - abs e) | p <- [4, 20, 60], (q, e) <- zip (take 150 (rationalsFrom (p + 31))) (map (/ 77777) (rationalsFrom (p + 32))), let b = approxRational 50 q ])
  , ("widened by no more than that", radQ (addErrorQ 60 (exactInteger 5) (1 / 3)) < 0.334)
  -- Where a series ends early, the terms left out are most of the error.
  , ("exp just beside 0", atTiny expB (expK . fixed))
  , ("log just beside 1", and [ maybe False (`has` logK (fixed (1 + q))) (logB p (approxRational 60 (1 + q))) | p <- [4, 6, 8, 12, 16, 24], q <- tiny, q > -1 ])
  , ("sin and cos just beside 0", atTiny (\p b -> snd <$> cosSinB p b) (sinK . fixed) && atTiny (\p b -> fst <$> cosSinB p b) (cosK . fixed))
  , ("atan just beside 0", atTiny atanB (atanK . fixed))
  , ("sin beside a multiple of pi, cos beside its peaks", and [ maybe False (\(c, s) -> has c (cosK x) && has s (sinK x)) (cosSinB p (approxRational 80 q))
      | p <- [5, 10, 20, 60], k <- [-9 .. 9 :: Integer], d <- [0, 1 / 1024, -1 / 1024], let q = fromInteger k * 1.5707963267948966 + d, let x = fixed q ])
  , ("pi and log 2 at every precision", and [ has (piB p) piK && has (ln2B p) (logK (2 * unit)) | p <- [2 .. 60] ++ [990, 999, 1000, 1001, 1100] ] && radQ (piB 1100) < 1 / 2 ^ (1000 :: Int) && radQ (ln2B 1100) < 1 / 2 ^ (1000 :: Int))
  , ("no more width than the precision calls for", tight expB (expK . fixed) (\q -> abs q < 5) && tight logB (logK . fixed) (> 1 / 10) && tight atanB (atanK . fixed) anywhere && tight (\p b -> fst <$> cosSinB p b) (cosK . fixed) anywhere)
  , ("nothing where there is no value", isNothing (logB 30 (exactInteger (-2))) && isNothing (logB 30 (intervalBall 30 0 1)) && isNothing (recipB 30 (exactInteger 0)) && isNothing (recipB 30 (intervalBall 30 0 1)) && isNothing (divB 30 (exactInteger 1) (intervalBall 30 (-1) 1))
      && isNothing (sqrtB 30 (exactInteger (-1))) && isNothing (expB 30 (scale2 60 (exactInteger 1))) && isNothing (cosSinB 30 (scale2 60 (exactInteger 1))))
  -- Looking at balls.
  , ("signs, ends and sizes", and [ isPositive b == (lo > 0) && isNegative b == (hi < 0) && hasZero b == (lo <= 0 && hi >= 0) && ends b == (compare lo 0, compare hi 0) && magnitudeQ b == max (abs lo) (abs hi)
                                    && (midQ b, radQ b) == ((lo + hi) / 2, (hi - lo) / 2) && (magnitudeQ b == 0 || magnitudeQ b < two (magLog2 b) && 2 * magnitudeQ b >= two (magLog2 b))
      | w <- wides 20 anywhere 200 41, b <- [ball w, negB (ball w), exactInteger 0, exactInteger 1, dyadic 1 7], let (lo, hi) = range b ]
      && ends (addErrorQ 9 (exactInteger 2) 2) == (compare (lowerQ (addErrorQ 9 (exactInteger 2) 2)) 0, GT))
  , ("ends at exactly 0", let b = absB (intervalBall 30 (-3) 2) in ends b == (EQ, GT) && hasZero b && not (isPositive b) && ends (negB b) == (LT, EQ) && not (isNegative (negB b)))
  , ("containing and overlapping", let b = intervalBall 40 1 2; c = intervalBall 40 2 3; d = intervalBall 40 4 5 in containsQ b 1 && containsQ b 2 && not (containsQ b 3) && not (containsQ b 0) && overlaps b c && overlaps c b && not (overlaps b d) && not (overlaps d b) && overlaps (exactInteger 3) (exactInteger 3))
  , ("a ball far from 1 is given up, 0 is not", bounded (scale2 (2 ^ (51 :: Int)) (exactInteger 0)) == Just (exactInteger 0) && isNothing (bounded (scale2 (2 ^ (51 :: Int)) (exactInteger 1))) && isNothing (bounded (scale2 (negate (2 ^ (51 :: Int))) (exactInteger 1))) && bounded (exactInteger 5) == Just (exactInteger 5))
  , ("a ball very near 0 is widened around it", let b = nearZero 10 (dyadic 3 (-900)) in containsQ b (3 / 2 ^ (900 :: Int)) && containsQ b 0 && nearZero 10 (exactInteger 3) == exactInteger 3)
  , ("whole square roots", and [ let s = isqrt n in s * s <= n && (s + 1) * (s + 1) > n | n <- [0 .. 300] ++ [ 10 ^ k + d | k <- [5 .. 40 :: Int], d <- [-1, 0, 1] ] ++ [ m * m + d | m <- [10 ^ (9 :: Int), 2 ^ (40 :: Int)], d <- [-1, 0, 1] ] ])
  -- Printing.
  , ("decimals are rounded down and up", and [ let (lo, hi) = (decimalDown d q, decimalUp d q); (l, h) = (readDecimal lo, readDecimal hi) in l <= q && q <= h && h - l <= 1 / 10 ^ d && (h == l) == (denominator (q * 10 ^ d) == 1) && (d == 0 || length (drop 1 (dropWhile (/= '.') lo)) == d)
      | d <- [0, 1, 3, 12], q <- [0, 1, -1, 1 / 8, -1 / 1000, 9.9996, -9.9996] ++ take 60 (rationalsFrom 51) ])
  , ("a printed interval holds the ball", and [ let s = showInterval 6 b; (l, r) = break (== ',') (drop 1 s) in readDecimal l <= lowerQ b && readDecimal (takeWhile (/= ']') (drop 2 r)) >= upperQ b | w <- wides 40 anywhere 100 52, let b = ball w ])
  , ("a printed ball holds the ball", and [ case words (showBall 6 b) of
      [m, _, r] -> let mid = readDecimal m; rad = readSmall r in mid - rad <= lowerQ b && upperQ b <= mid + rad
      _ -> False
      | w <- wides 40 anywhere 100 53 ++ wides 6 anywhere 50 54, let b = ball w ] && showBall 2 (exactInteger 3) == "3.00 \177 0")
  ]
  where two e = if e >= 0 then 2 ^ e else 1 / 2 ^ negate e :: Rational

readDecimal, readSmall :: String -> Rational
readDecimal ('-' : s) = negate (readDecimal s)
readDecimal s = let (a, b) = break (== '.') s; f = drop 1 b in fromInteger (read a) + (if null f then 0 else read f % 10 ^ length f)
readSmall s = case break (== 'e') s of
  (a, 'e' : k) -> fromInteger (read a) * 10 ^^ (read k :: Int)
  (a, _) -> fromInteger (read a)

-- Complex balls ---------------------------------------------------------------------------------

type Point = (Rational, Rational)

data Box = Box { box :: CBall, corners :: [Point] }

boxes :: Prec -> Int -> Int -> [Box]
boxes p n seed = [ Box (CBall (ball v) (ball w)) [ (a, b) | a <- take 3 (inner v), b <- take 3 (inner w) ] | (v, w) <- take n (zip (wides p anywhere n seed) (wides p anywhere n (seed + 50))) ]

inC :: CBall -> Point -> Bool
inC (CBall a b) (x, y) = containsQ a x && containsQ b y

inK :: CBall -> (Fixed, Fixed) -> Bool
inK (CBall a b) (x, y) = has a x && has b y

complexes :: [(String, Bool)]
complexes =
  [ ("complex sum, difference and product", and [ inC (addC p (box u) (box v)) (a + c, b + d) && inC (subC p (box u) (box v)) (a - c, b - d) && inC (mulC p (box u) (box v)) (a * c - b * d, a * d + b * c) && inC (negC (box u)) (negate a, negate b)
      | p <- [8, 53], (u, v) <- zip (boxes p 60 (p + 1)) (boxes p 60 (p + 2)), (a, b) <- corners u, (c, d) <- corners v ])
  , ("complex quotient and reciprocal", and [ maybe True (\r -> inC r (a / n, negate b / n)) (recipC p (box u)) && maybe True (\r -> inC r ((a + 2 * b) / n, (2 * a - b) / n)) (divC p (exactC p 1 2) (box u))
      | p <- [8, 53], u <- boxes p 80 (p + 3), (a, b) <- corners u, let n = a * a + b * b, n /= 0 ] && isNothing (recipC 53 (CBall (intervalBall 53 (-1) 1) (intervalBall 53 (-1) 1))) && isJust (recipC 53 (exactC 53 0 1)))
  , ("a real times a complex", and [ all (\(a, b) -> inC (scaleC p (approxRational p 3.7) (box u)) (3.7 * a, 3.7 * b)) (corners u) | p <- [8, 53], u <- boxes p 60 (p + 4) ])
  , ("complex exp", and [ maybe False (`inK` (timesK (expK (fixed a)) (cosK (fixed b)), timesK (expK (fixed a)) (sinK (fixed b)))) (expC p (exactC p a b)) | p <- [10, 60], (a, b) <- plane ])
  , ("argument and logarithm in every quadrant", and [ maybe False (`has` argument a b) (argC p (exactC p a b)) && maybe False (`inK` (logK (fixed (a * a + b * b)) `div` 2, argument a b)) (logC p (exactC p a b)) | p <- [10, 60], (a, b) <- plane ])
  , ("no argument across the cut, nor at 0", isNothing (argC 50 (CBall (exactInteger (-1)) (intervalBall 50 (-1) 1))) && isNothing (logC 50 (exactC 50 0 0)) && isNothing (argC 50 (exactC 50 (-1) 0)))
  , ("the half-plane named holds the box", and [ maybe (inC (box u) (0, 0) || hasZeroC (box u)) (\q -> all (\(a, b) -> facing q a b > 0) (corners u)) (halfPlane (box u)) | u <- boxes 30 300 61 ])
  , ("the argument on a branch", and [ case argIn 60 q (exactC 60 a b) of
      Just t -> facing q a b > 0 && any (\k -> has t (argument a b + 2 * k * piK)) [-1, 0, 1] && abs (midQ t - fromIntegral q * 1.5707963) < 1.5708
      Nothing -> facing q a b <= 0
      | (a, b) <- plane, q <- [0 .. 3] ])
  , ("bounds on the size of a complex ball", and [ magnitudeUpperC (box u) ^ (2 :: Int) >= n && magnitudeLowerC (box u) ^ (2 :: Int) <= n | u <- boxes 30 300 62, (a, b) <- corners u, let n = a * a + b * b ]
      && magnitudeLowerC (exactC 30 3 (-4)) == 4 && magnitudeLowerC (exactC 30 (-5) 4) == 5 && magnitudeLowerC (CBall (intervalBall 30 (-1) 1) (intervalBall 30 (-1) 1)) == 0)
  , ("a box around 0", hasZeroC (exactC 30 0 0) && not (hasZeroC (exactC 30 0 1)) && not (hasZeroC (exactC 30 1 0)) && realC (exactInteger 2) == exactC 30 2 0)
  ]
  where
    plane = [ (a, b) | a <- [1, 3 / 7, -2, -1 / 9, 0, 11], b <- [1, -1, 5 / 3, -7, 1 / 50] ]
    timesK a b = (a * b) `div` unit
    argument a b | a > 0 = atanK (fixed (b / a))
                 | b > 0 = piK `div` 2 + atanK (fixed (negate a / b))
                 | otherwise = negate (piK `div` 2) + atanK (fixed (negate a / b))
    facing :: Int -> Rational -> Rational -> Rational
    facing q a b = case q `mod` 4 of { 0 -> a; 1 -> b; 2 -> negate a; _ -> negate b }

-- Zeta ---------------------------------------------------------------------------------------------

zetas :: [(String, Bool)]
zetas =
  [ ("zeta over the plane", and [ maybe False (`inK` zetaK a b) (zeta p (exactC (p + 40) a b)) | (a, b) <- plane, p <- [30, 80] ])
  -- With few terms the remainder is most of the error, and a bound that is too small does not hold the value.
  , ("zeta's remainder, with few terms", and [ maybe False (`inK` zetaK a b) (zetaWith m n 90 (exactC 130 a b)) | (a, b) <- plane, m <- [1, 2, 4], n <- [2, 3, 6], a > fromInteger (-2 * m) ])
  , ("and no answer where the bound does not hold", isNothing (zetaWith 1 5 60 (exactC 60 (-2) 1)) && isNothing (zetaWith 2 5 60 (exactC 60 (-9 / 2) 1)) && isNothing (zetaWith 0 5 60 (exactC 60 2 0)) && isNothing (zetaWith 3 1 60 (exactC 60 2 0)))
  , ("a remainder no larger than it should be", maybe False (\(CBall re _) -> radQ re < 1 / 1000) (zetaWith 2 5 60 (exactC 60 2 0)))
  , ("zeta over a box", and [ maybe False (\z -> all (inK z . uncurry zetaK) [(a, b), (a + w, b), (a, b + w), (a + w, b + w)]) (zeta 60 (CBall (intervalBall 60 a (a + w)) (intervalBall 60 b (b + w))))
      | (a, b) <- [(2, 0), (1 / 2, 14), (3 / 4, 3), (5, 7)], w <- [1 / 100, 1 / 100000] ])
  , ("log gamma over the right half-plane", and [ maybe False (`inK` logGammaK a b) (logGamma p (exactC (p + 40) a b)) | (a, b) <- right, p <- [30, 80] ])
  , ("log gamma's remainder, with few terms", and [ maybe False (`inK` logGammaK a b) (logGammaWith k r 90 (exactC 130 a b)) | (a, b) <- right, k <- [1, 2, 3], r <- [1, 2, 5], a >= 1 / 3 ])
  , ("a remainder no larger than it should be, again", maybe False (\(CBall re _) -> radQ re < 1 / 10000) (logGammaWith 2 10 60 (exactC 60 3 0)) && isNothing (logGammaWith 0 10 60 (exactC 60 3 0)))
  , ("log gamma is refused left of 0", isNothing (logGamma 60 (exactC 60 0 1)) && isNothing (logGamma 60 (exactC 60 (-1 / 2) 1)))
  , ("the theta function", and [ maybe False (`has` thetaK t) (theta 60 (approxRational 90 t)) | t <- [0, 1, 5, 17.8, 50, 333] ])
  , ("Z has the size of zeta, and no imaginary part", and [ case hardyZ 60 (approxRational 90 t) of
      Just (z, i) -> let (a, b) = zetaK (1 / 2) t in containsQ i 0 && radQ i < 1 / 10 ^ (9 :: Int) && has (sqrB 60 z) ((a * a + b * b) `div` unit)
      Nothing -> False
      | t <- [1, 10, 14, 17, 30, 45] ])
  -- Z is negative from 0 to the first zero, and changes sign at each.
  , ("the sign of Z between the zeros", map (fmap fst . zSign 60) [1, 10, 17, 23, 27, 31] == map Just [LT, LT, GT, LT, GT, LT])
  , ("the count of zeros at many heights", and [ maybe False (\(b, _) -> containsQ b n && radQ b < 1 / 4) (countZeros 40 t) | (t, n) <- [(10, 0), (15, 1), (22, 2), (31, 4), (50, 10)] ])
  , ("each zero found is the published one, in order", let r = findZeros 60 4 (1 / 10 ^ (8 :: Int)) in length (zrEnclosures r) == 4 && zrComplete r && maybe False (`containsQ` 4) (zrCount r)
      && and [ lo - 1 / 10 ^ (9 :: Int) <= z && z <= hi + 1 / 10 ^ (9 :: Int) && hi - lo <= 1 / 10 ^ (8 :: Int) && fmap fst (zSign 90 lo) /= fmap fst (zSign 90 hi) | (i, (lo, hi)) <- zip [1 ..] (zrEnclosures r), let z = firstZero i ])
  , ("no zeros asked for, none claimed", let r = findZeros 60 0 (1 / 1000) in null (zrEnclosures r) && isNothing (zrCount r))
  , ("Bernoulli numbers by another method", and [ bernoulli n == (if n == 1 then -1 / 2 else bern n) | n <- [0 .. 40] ] && bernoulli (-1) == 0)
  ]
  where
    plane = [(2, 0), (3, 0), (1 / 2, 14.1), (1 / 2, 25), (-1 / 2, 3), (-3 / 2, 0), (0, 5), (3 / 2, -8), (4, 1), (1 / 10, -20)]
    right = [(1 / 3, 0), (1, 0), (5, 0), (1 / 4, 7), (1 / 2, -3), (9, 20), (1 / 50, 1 / 2)]
    firstZero :: Int -> Rational
    firstZero i = case drop (i - 1) publishedZeros of
      (z : _) -> toRational z
      [] -> 0

-- Intervals ------------------------------------------------------------------------------------------

intervals :: [(String, Bool)]
intervals =
  [ ("an interval holds the value at every point of a wide box", and [ contains iv v | (t, iv, env) <- wide, Just v <- [exactValue env t] ] && length wide > 3000)
  , ("a wide interval of each function", and
      [ maybe (f == Zeta || null pts) (\iv -> all (\(_, x) -> holds (rangeI iv) (g x)) pts) (evalInterval [("x", iv0)] (Fn f (Var "x")))
      | (f, g, ok) <- functions, (iv0, qs) <- ranges, all ok qs, let pts = [ (q, fixed q) | q <- qs ] ])
  , ("its ends at a point, to the last digit", and [ maybe False (\iv -> holds (rangeI iv) (g (fixed q)) && widthOf iv <= 1.0e-13 * (1 + abs (toRational' iv))) (evalInterval [("x", exact q)] (Fn f (Var "x"))) | (f, g, ok) <- functions, q <- take 150 (map (/ 10000) (rationalsFrom 71)), ok q, abs q < 90 ])
  , ("nothing where a function has no value", and [ evalInterval [("x", iv)] t == Nothing | (t, iv) <- [ (Fn Log (Var "x"), Interval 0 1), (Fn Log (Var "x"), Interval (-1) 1), (Fn Sqrt (Var "x"), Interval (-1) 1), (Div (Num 1) (Var "x"), Interval 0 1), (Div (Num 1) (Var "x"), Interval (-1) 0), (Pow (Var "x") (-2), Interval (-1) 1), (Fn Zeta (Var "x"), Interval 0 2), (Fn Zeta (Var "x"), Interval 1 2), (Fn Zeta (Var "x"), Interval 0 1), (Var "y", Interval 0 1) ] ])
  , ("sums and products of intervals, term by term", evalInterval [("x", Interval 1 2)] (Big SumOf "k" (Num 1) (Num 3) (Mul (Var "k") (Var "x"))) `covers` [6, 9, 12] && evalInterval [("x", Interval 1 2)] (Big ProductOf "k" (Num 1) (Num 3) (Add (Var "k") (Var "x"))) `covers` [24, 60]
      && evalInterval [] (Big SumOf "k" (Num 3) (Num 1) Pi) `covers` [0] && evalInterval [] (Big ProductOf "k" (Num 3) (Num 1) Pi) `covers` [1] && evalInterval [("n", exact (1 / 2))] (Big SumOf "k" (Num 0) (Var "n") (Num 1)) == Nothing)
  , ("pi and e", evalInterval [] Pi `covers'` piK && evalInterval [] Euler `covers'` expK unit)
  , ("next above and below", and [ nextUp x > x && nextDown x < x && nextDown (nextUp x) == x && not (any (\y -> x < y && y < nextUp x) [(x + nextUp x) / 2]) | x <- [1, -1, 0.1, -0.1, 1.0e300, 1.0e-300, 2, 0.5] ] && nextUp (1 / 0) == 1 / 0 && nextDown (-1 / 0) == -1 / 0)
  , ("the least interval around a fraction", and [ contains (exact q) q && (width (exact q) == 0) == (toRational (fromRational q :: Double) == q) | q <- take 500 (rationalsFrom 72) ] && not (contains (exact (1 / 3)) (1 / 3 + 1 / 10 ^ (15 :: Int))) && contains (Interval (-1 / 0) 0) (-10 ^ (400 :: Int)) && not (contains (Interval 0 1) 2) && not (contains (Interval 0 1) (-1)) && contains (Interval 0 1) 0 && contains (Interval 0 1) 1 && point 3 == Interval 3 3)
  , ("certainly less, and at most", certainlyLess (Interval 0 1) (Interval 2 3) && not (certainlyLess (Interval 0 2) (Interval 2 3)) && certainlyAtMost (Interval 0 2) (Interval 2 3) && not (certainlyAtMost (Interval 0 2.5) (Interval 2 3)))
  , ("each relation decided by intervals", and
      [ intervalDecision (Relation o a b) `agreesWith` truth o v | (a, b, v) <- [(Pi, Num 3, GT), (Num 3, Pi, LT), (Euler, Pi, LT), (Pi, Euler, GT)], o <- [minBound .. maxBound] ])
  , ("each relation decided by balls", and
      [ ballDecision (Relation o a b) `agreesWith` truth o v | (a, b, v) <- [(Pi, Num 3, GT), (Num 3, Pi, LT), (Euler, Pi, LT), (Pi, Euler, GT), (Num (355 / 113), Pi, GT)], o <- [minBound .. maxBound] ])
  , ("two equal sides are not decided by intervals but for what holds", and [ intervalDecision (Relation o (Fn Sin Pi) (Fn Sin Pi)) == Nothing | o <- [minBound .. maxBound] ])
  , ("at a shared end, only what is certain", ballDecision (Relation AtLeast (Fn Abs (Fn Sin Pi)) (Num 0)) == Just True && ballDecision (Relation Greater (Fn Abs (Fn Sin Pi)) (Num 0)) == Nothing && ballDecision (Relation Less (Fn Abs (Fn Sin Pi)) (Num 0)) == Just False
      && ballDecision (Relation AtMost (Neg (Fn Abs (Fn Sin Pi))) (Num 0)) == Just True && ballDecision (Relation Greater (Neg (Fn Abs (Fn Sin Pi))) (Num 0)) == Just False && ballDecision (Relation Less (Neg (Fn Abs (Fn Sin Pi))) (Num 0)) == Nothing)
  , ("terms in ball arithmetic", and [ maybe False (`has` v) (evalBall p t) | p <- [30, 100, 256], (t, v) <- groundTerms ])
  , ("and those without a value", and [ isNothing (evalBall 100 t) | t <- [ Fn Log (Num 0), Fn Log (Num (-1)), Fn Sqrt (Num (-1)), Div Pi (Num 0), Pow (Num 0) (-1), Var "x", Fn Zeta (Num 1), Big SumOf "k" (Num 0) (Num (1 / 2)) (Num 1), Big SumOf "k" (Num 0) (Num 3) (Div (Num 1) (Var "k")) ] ])
  ]
  where
    toRational' (Interval a b) = if isInfinite a || isInfinite b then 0 else toRational (max (abs a) (abs b))
    widthOf (Interval a b) = if isInfinite a || isInfinite b then 10 ^ (400 :: Int) else toRational b - toRational a
    rangeI (Interval a b) = (if isInfinite a then -10 ^ (400 :: Int) else toRational a, if isInfinite b then 10 ^ (400 :: Int) else toRational b)
    covers iv qs = maybe False (\i -> all (contains i) qs) iv
    covers' iv x = maybe False (\i -> holds (rangeI i) x) iv
    agreesWith got want = got == Just want
    truth o v = case o of { Equal -> v == EQ; Unequal -> v /= EQ; Less -> v == LT; AtMost -> v /= GT; Greater -> v == GT; AtLeast -> v /= LT }
    functions = [ (Exp, expK, \q -> abs q < 200), (Log, logK, (> 0)), (Sin, sinK, anywhere), (Cos, cosK, anywhere), (Abs, abs, anywhere)
                , (Sqrt, \x -> isqrt (x * unit), (>= 0)), (Zeta, \x -> fst (zetaK (value x) 0), \q -> q > 1.5 && q < 20) ]
    ranges = [ (Interval (down lo) (up hi), [lo, hi, (lo + hi) / 2, (3 * lo + hi) / 4, (lo + 5 * hi) / 6]) | (q, k) <- zip (take 250 (rationalsFrom 73)) (picks 6 74), let lo = q / 30000; hi = lo + fromIntegral k ^ (2 :: Int) / 5 ]
    down q = let Interval a _ = exact q in a
    up q = let Interval _ b = exact q in b
    wide = [ (t, iv, [("x", x), ("y", y)]) | (t, (a : b : c : d : _)) <- zip (cycle shapes) (chunks (map (/ 50000) (take 4000 (rationalsFrom 75))))
           , let (x0, x1) = (min a b, max a b); (y0, y1) = (min c d, max c d)
           , Just iv <- [evalInterval [("x", Interval (down x0) (up x1)), ("y", Interval (down y0) (up y1))] t]
           , x <- [x0, x1, (x0 + x1) / 2], y <- [y0, y1, (2 * y0 + y1) / 3] ]
    chunks xs = case splitAt 4 xs of { (_, []) -> []; (a, rest) -> a : chunks rest }
    (vx, vy) = (Var "x", Var "y")
    shapes = [ Mul vx vy, Add vx vy, Sub vx vy, Div vx vy, Pow vx 2, Pow vx 3, Pow vx 4, Pow vx (-1), Pow vx (-2), Neg vx, Fn Abs vx, Mul (Sub vx vy) (Add vx vy), Div (Num 1) (Mul vx vy), Pow (Sub vx vy) 6, Pow vx 65, Pow vx 70, Sub (Mul vx vx) (Mul vy vy) ]
    groundTerms = [ (Add Pi Euler, piK + expK unit), (Sub Pi Euler, piK - expK unit), (Mul Pi Euler, (piK * expK unit) `div` unit), (Div Pi Euler, (piK * unit) `div` expK unit), (Neg Pi, negate piK)
                  , (Pow Pi 3, piK ^ (3 :: Int) `div` unit ^ (2 :: Int)), (Pow Pi (-2), unit ^ (3 :: Int) `div` piK ^ (2 :: Int)), (Pow (Neg Pi) 5, negate (piK ^ (5 :: Int) `div` unit ^ (4 :: Int))), (Fn Sin (Num 1), sinK unit), (Fn Cos (Num 1), cosK unit)
                  , (Fn Exp (Num (-2)), expK (-2 * unit)), (Fn Log (Num 7), logK (7 * unit)), (Fn Sqrt (Num 2), isqrt (2 * unit * unit)), (Fn Abs (Sub Euler Pi), piK - expK unit), (Fn Zeta (Num 3), fst (zetaK 3 0)), (Num (22 / 7), fixed (22 / 7))
                  , (Big SumOf "k" (Num 1) (Num 4) (Fn Log (Var "k")), logK (24 * unit)), (Big ProductOf "k" (Num 1) (Num 4) (Fn Exp (Var "k")), expK (10 * unit)), (Fn Log (Num (1 / 10 ^ (30 :: Int))), negate (30 * logK (10 * unit))) ]

tests :: [(String, Bool)]
tests = balls ++ complexes ++ zetas ++ intervals ++ [ ("numbers printed whole", "." `isInfixOf` decimalDown 2 (numerator 3 % 1) && decimalDown 0 5 == "5") ]
