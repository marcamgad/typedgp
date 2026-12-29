{-# LANGUAGE BangPatterns #-}
-- | Rigorous real ball arithmetic, using only whole numbers.
--
-- A ball @m ± r@ scaled by @2^e@ is the closed interval
-- @[(m - r) 2^e, (m + r) 2^e]@. Every operation returns a ball that contains
-- every result of applying the exact operation to points of the input balls.
-- Midpoints are rounded to a working precision of @p@ bits, and each rounding
-- is added to the radius, so nothing depends on the floating-point unit or on
-- the system's mathematical library ("TypedGP.Exact.Interval" relies on both;
-- this module relies on neither).
--
-- Elementary functions are summed from their Taylor series with an explicit
-- bound on the omitted tail: the caller of 'seriesSum' guarantees that from
-- the first omitted term on, each term is at most half the one before, so the
-- tail is at most twice the first omitted term. Each function below states
-- why that holds for it.
--
-- Functions that can be undefined, or whose argument is too large to reduce,
-- return 'Nothing'.
module TypedGP.Exact.Ball
  ( Ball
  , Prec
    -- * Making balls
  , exactInteger
  , dyadic
  , approxRational
  , intervalBall
    -- * Looking at balls
  , midQ
  , radQ
  , lowerQ
  , upperQ
  , magnitudeQ
  , magLog2
  , isPositive
  , isNegative
  , hasZero
  , ends
  , containsQ
  , overlaps
    -- * Arithmetic
  , addB
  , subB
  , negB
  , mulB
  , sqrB
  , absB
  , scale2
  , mulIntB
  , divInt
  , recipB
  , divB
  , sqrtB
  , sqrtNonneg
  , isqrt
  , addErrorQ
  , roundTo
  , bounded
  , nearZero
    -- * Constants and functions
  , piB
  , ln2B
  , expB
  , logB
  , cosSinB
  , atanB
    -- * Printing
  , showBall
  , showInterval
  , decimalDown
  , decimalUp
  ) where

import Data.Bits (bit, shiftL, shiftR, (.&.))
import Data.Ratio (denominator, numerator, (%))

import TypedGP.Exact.Limits (ballExponent)

-- | Working precision in bits.
type Prec = Int

-- | @Ball m r e@: the interval @[(m - r) 2^e, (m + r) 2^e]@, with @r >= 0@.
data Ball = Ball !Integer !Integer !Int
  deriving (Eq, Show)

-- | Number of binary digits of @|n|@; 0 for 0.
bitLen :: Integer -> Int
bitLen n0 = go 0 (abs n0)
  where
    go !acc n
      | n >= chunk = go (acc + 32) (n `shiftR` 32)
      | n == 0 = acc
      | otherwise = go (acc + 1) (n `shiftR` 1)
    chunk = bit 32 :: Integer

-- | Keep at most @p@ bits in the midpoint and radius. Rounding the midpoint to
-- the nearest unit moves it by at most half a unit; the radius is rounded up
-- and one unit is added, which covers that move.
norm :: Prec -> Ball -> Ball
norm p b@(Ball m r e)
  | k <= 0 = b
  | otherwise =
      Ball ((m + bit (k - 1)) `shiftR` k) (((r + bit k - 1) `shiftR` k) + 1) (e + k)
  where
    k = bitLen (max (abs m) r) - p

roundTo :: Prec -> Ball -> Ball
roundTo = norm

zero :: Ball
zero = Ball 0 0 0

exactInteger :: Integer -> Ball
exactInteger n = Ball n 0 0

-- | The exact number @m 2^e@.
dyadic :: Integer -> Int -> Ball
dyadic m e = Ball m 0 e

roundDiv, ceilDiv :: Integer -> Integer -> Integer
roundDiv a b = (2 * a + b) `div` (2 * b)
ceilDiv a b = negate (negate a `div` b)

isPow2 :: Integer -> Bool
isPow2 d = d > 0 && d .&. (d - 1) == 0

-- | A rational, exactly if its denominator is a power of two, otherwise to
-- @p@ bits with one unit of radius.
approxRational :: Prec -> Rational -> Ball
approxRational p q
  | isPow2 d = norm p (Ball n 0 (negate (bitLen d - 1)))
  | otherwise = Ball (roundDiv a b) 1 (negate k)
  where
    n = numerator q
    d = denominator q
    k = p + bitLen d - bitLen n + 2
    (a, b) = if k >= 0 then (n `shiftL` k, d) else (n, d `shiftL` negate k)

-- | A ball containing the closed interval between two rationals.
intervalBall :: Prec -> Rational -> Rational -> Ball
intervalBall p lo hi = addErrorQ p (approxRational p ((lo + hi) / 2)) ((hi - lo) / 2)

scaledQ :: Integer -> Int -> Rational
scaledQ x e
  | e >= 0 = fromInteger (x `shiftL` e)
  | otherwise = x % bit (negate e)

midQ, radQ, lowerQ, upperQ, magnitudeQ :: Ball -> Rational
midQ (Ball m _ e) = scaledQ m e
radQ (Ball _ r e) = scaledQ r e
lowerQ (Ball m r e) = scaledQ (m - r) e
upperQ (Ball m r e) = scaledQ (m + r) e
-- | An upper bound for the absolute value of every point.
magnitudeQ (Ball m r e) = scaledQ (abs m + r) e

-- | Every point is less than @2^magLog2@ in absolute value. Very negative
-- for the exact zero.
magLog2 :: Ball -> Int
magLog2 (Ball m r e)
  | abs m + r == 0 = negate (bit 40)
  | otherwise = bitLen (abs m + r) + e

isPositive, isNegative, hasZero :: Ball -> Bool
isPositive (Ball m r _) = m > r
isNegative (Ball m r _) = m < negate r
hasZero b = not (isPositive b || isNegative b)

-- | The two ends compared with 0. Written out as rationals the ends of a ball
-- with a large exponent would fill the memory.
ends :: Ball -> (Ordering, Ordering)
ends (Ball m r _) = (compare (m - r) 0, compare (m + r) 0)

-- | The same ball, if its exponent is within 'ballExponent'. A zero, which can
-- have any exponent, gets 0.
bounded :: Ball -> Maybe Ball
bounded b@(Ball m r e)
  | m == 0 && r == 0 = Just zero
  | abs e > ballExponent = Nothing
  | otherwise = Just b

-- | A ball far closer to 0 than the precision, widened to a small one around 0:
-- a series would otherwise meet it as a fraction with billions of digits.
nearZero :: Prec -> Ball -> Ball
nearZero p b
  | magLog2 b < negate (4 * p + 256) = Ball 0 1 (negate (2 * p))
  | otherwise = b

containsQ :: Ball -> Rational -> Bool
containsQ b q = lowerQ b <= q && q <= upperQ b

overlaps :: Ball -> Ball -> Bool
overlaps a b = lowerQ a <= upperQ b && lowerQ b <= upperQ a

negB :: Ball -> Ball
negB (Ball m r e) = Ball (negate m) r e

addB :: Prec -> Ball -> Ball -> Ball
addB p x@(Ball m1 r1 e1) y@(Ball m2 r2 e2)
  | e1 > e2 = addB p y x
  | d > 4 * p + 256 && magLog2 x <= e2 = norm p (Ball m2 (r2 + 1) e2)
  | otherwise = norm p (Ball (m1 + (m2 `shiftL` d)) (r1 + (r2 `shiftL` d)) e1)
  where
    d = e2 - e1

subB :: Prec -> Ball -> Ball -> Ball
subB p x y = addB p x (negB y)

mulB :: Prec -> Ball -> Ball -> Ball
mulB p (Ball m1 r1 e1) (Ball m2 r2 e2) =
  norm p (Ball (m1 * m2) (abs m1 * r2 + abs m2 * r1 + r1 * r2) (e1 + e2))

-- | The square, which is never negative even when the ball contains zero.
sqrB :: Prec -> Ball -> Ball
sqrB p x@(Ball m r e)
  | abs m >= r = mulB p x x
  | otherwise = let h = (abs m + r) * (abs m + r) in norm p (Ball h h (2 * e - 1))

absB :: Ball -> Ball
absB x@(Ball m r e)
  | m >= r = x
  | m <= negate r = negB x
  | otherwise = let h = abs m + r in Ball h h (e - 1)

-- | Multiply by @2^k@, exactly.
scale2 :: Int -> Ball -> Ball
scale2 k (Ball m r e) = Ball m r (e + k)

mulIntB :: Prec -> Integer -> Ball -> Ball
mulIntB p n = mulB p (exactInteger n)

-- | Divide by a positive whole number. A divisor below 1 is treated as 1; every
-- caller passes a positive count.
divInt :: Prec -> Ball -> Integer -> Ball
divInt p (Ball m r e) n0 =
  norm p (Ball (roundDiv (m `shiftL` k) n) (ceilDiv (r `shiftL` k) n + 1) (e - k))
  where
    n = max 1 n0
    k = max 0 (p + bitLen n - bitLen m + 2)

-- | @1/x@, unless the ball contains zero. Computed from the two ends, which is
-- exact apart from rounding outward.
recipB :: Prec -> Ball -> Maybe Ball
recipB p (Ball m r e)
  | abs m <= r = Nothing
  | m < 0 = negB <$> recipB p (Ball (negate m) r e)
  | otherwise =
      let lo = m - r
          hi = m + r
          k = p + bitLen hi + 2
          qlo = bit k `div` hi
          qhi = ceilDiv (bit k) lo
          mid = (qlo + qhi) `div` 2
       in Just (norm p (Ball mid (qhi - mid) (negate k - e)))

divB :: Prec -> Ball -> Ball -> Maybe Ball
divB p x y = mulB p x <$> recipB p y

-- | Largest whole number whose square is at most @n@ (for @n >= 0@).
isqrt :: Integer -> Integer
isqrt n
  | n <= 0 = 0
  | otherwise = go (bit ((bitLen n + 1) `div` 2 + 1))
  where
    go x = let y = (x + n `div` x) `div` 2 in if y >= x then x else go y

isqrtCeil :: Integer -> Integer
isqrtCeil n = let s = isqrt n in if s * s >= n then s else s + 1

-- | The square root, if every point of the ball is at least zero.
sqrtB :: Prec -> Ball -> Maybe Ball
sqrtB p x@(Ball m r _)
  | m < r = Nothing
  | otherwise = Just (sqrtNonneg p x)

-- | The square root of a quantity known to be at least zero: negative points
-- of the ball are ignored. Use only where the exact value cannot be negative.
sqrtNonneg :: Prec -> Ball -> Ball
sqrtNonneg p (Ball m r e0) = norm p (Ball mid (shi - mid) (e `div` 2 - k))
  where
    lo0 = max 0 (m - r)
    hi0 = max 0 (m + r)
    (lo, hi, e) = if odd e0 then (2 * lo0, 2 * hi0, e0 - 1) else (lo0, hi0, e0)
    k = max 0 (p + 2 - bitLen hi `div` 2)
    slo = isqrt (lo `shiftL` (2 * k))
    shi = isqrtCeil (hi `shiftL` (2 * k))
    mid = (slo + shi) `div` 2

-- | An upper bound @c 2^f@ for a nonnegative rational.
upperDyadic :: Rational -> (Integer, Int)
upperDyadic q
  | k >= 0 = (ceilDiv (n `shiftL` k) d, negate k)
  | otherwise = (ceilDiv n (d `shiftL` negate k), negate k)
  where
    n = numerator q
    d = denominator q
    k = 64 - bitLen n + bitLen d

-- | Widen the ball by @|q|@.
addErrorQ :: Prec -> Ball -> Rational -> Ball
addErrorQ p b q
  | q == 0 = b
  | otherwise = let (c, f) = upperDyadic (abs q) in addB p b (Ball 0 c f)

-- | Twice the magnitude of a term, as a ball around zero.
twiceMagnitude :: Ball -> Ball
twiceMagnitude (Ball m r e) = Ball 0 (2 * (abs m + r)) e

-- | Sum a series until a term falls below @2^(-wp)@ (and at least @minTerms@
-- terms are taken), then add twice the first omitted term as the bound on the
-- tail. Sound wherever the caller's ratio condition holds from @minTerms@
-- on, whenever the summation stops; the stopping rule only affects width.
seriesSum :: Prec -> Int -> [Ball] -> Ball
seriesSum wp minTerms = go 0 zero
  where
    cap = 40 * wp + 200
    go :: Int -> Ball -> [Ball] -> Ball
    go _ acc [] = acc
    go i acc (t : ts)
      | i >= minTerms && (magLog2 t < negate wp || i >= cap) = addB wp acc (twiceMagnitude t)
      | otherwise = go (i + 1) (addB wp acc t) ts

-- | @sum (-1)^n x^(2n+1) / (2n+1)@ when @alternate@, otherwise without the
-- signs. For @|x| <= 1/2@ each term is at most a quarter of the one before.
oddSeries :: Prec -> Bool -> Ball -> Ball
oddSeries wp alternate x = seriesSum wp 1 (zipWith3 term [0 :: Integer ..] powers (cycle signs))
  where
    x2 = sqrB wp x
    powers = iterate (mulB wp x2) x
    signs = if alternate then [1, -1] else [1 :: Integer]
    term n pw s = let t = divInt wp pw (2 * n + 1) in if s < 0 then negB t else t

-- | π = 16 atan(1/5) - 4 atan(1/239) (Machin).
piWith :: Prec -> Ball
piWith wp =
  subB wp (mulIntB wp 16 (oddSeries wp True (approxRational wp (1 % 5))))
          (mulIntB wp 4 (oddSeries wp True (approxRational wp (1 % 239))))

-- | log 2 = 2 atanh(1/3).
ln2With :: Prec -> Ball
ln2With wp = scale2 1 (oddSeries wp False (approxRational wp (1 % 3)))

piCached, ln2Cached :: Ball
piCached = piWith 1100
ln2Cached = ln2With 1100

piB, ln2B :: Prec -> Ball
piB p
  | p <= 1000 = norm p piCached
  | otherwise = norm p (piWith (p + 20))
ln2B p
  | p <= 1000 = norm p ln2Cached
  | otherwise = norm p (ln2With (p + 20))

-- | @exp x@ as @exp(x / 2^s)^(2^s)@ with @|x / 2^s| < 1/2@, where each
-- Taylor term is at most half the one before. 'Nothing' if @|x| >= 2^40@.
expB :: Prec -> Ball -> Maybe Ball
expB p x
  | magLog2 x > 40 = Nothing
  | otherwise = Just (norm p (iterate (\v -> sqrB wp v) series !! s))
  where
    s = max 0 (magLog2 x + 1)
    wp = p + s + 12
    y = scale2 (negate s) x
    series = seriesSum wp 1 (scanl (\t n -> divInt wp (mulB wp t y) n) (exactInteger 1) [1 ..])

-- | The natural logarithm of a ball of positive numbers: the logarithm of the
-- midpoint, widened by @r / (m - r)@, which bounds the change over the ball.
logB :: Prec -> Ball -> Maybe Ball
logB p x@(Ball m r e)
  | not (isPositive x) = Nothing
  | otherwise = do
      v <- logPoint p m e
      Just (addErrorQ p v (if r == 0 then 0 else r % (m - r)))

-- | @log (m 2^e)@ for @m > 0@: write the number as @y 2^j@ with
-- @3/4 <= y < 3/2@, so @z = (y - 1)/(y + 1)@ has @|z| <= 1/5@, and
-- @log y = 2 atanh z@, whose terms shrink by at least @z^2 <= 1/25@.
logPoint :: Prec -> Integer -> Int -> Maybe Ball
logPoint p m e = do
  z <- divB wp (subB wp y one) (addB wp y one)
  let logY = scale2 1 (oddSeries wp False z)
  Just (norm p (addB wp logY (mulIntB wp (toInteger j) (ln2B wp))))
  where
    one = exactInteger 1
    j0 = bitLen m + e - 1
    high = bitLen m >= 2 && m >= 3 * bit (bitLen m - 2)
    j = if high then j0 + 1 else j0
    y = Ball m 0 (e - j)
    wp = p + 12 + bitLen (toInteger j)

-- | Cosine and sine together. The argument is reduced by a whole multiple of
-- 2π to @|y| < 4@; from the eighth Taylor term on, each term is at most
-- @4/9@ of the one before. 'Nothing' if @|x| >= 2^40@.
cosSinB :: Prec -> Ball -> Maybe (Ball, Ball)
cosSinB p x
  | magLog2 x > 40 = Nothing
  | magLog2 y > 2 = Nothing
  | otherwise = Just (norm p (addB wp c tailB), norm p (addB wp s tailB))
  where
    approxTwoPi = 2 * (884279719003555 % 281474976710656) :: Rational
    k = if magLog2 x <= 0 then 0 else round (midQ x / approxTwoPi) :: Integer
    wp = p + 12 + bitLen k
    y = subB wp x (mulIntB wp k (scale2 1 (piB wp)))
    terms = scanl (\t n -> divInt wp (mulB wp t y) n) (exactInteger 1) [1 ..]
    (c, s, tailB) = go (0 :: Int) zero zero terms
    go _ cc ss [] = (cc, ss, zero)
    go n cc ss (t : ts)
      | n >= 8 && (magLog2 t < negate wp || n >= 40 * wp) = (cc, ss, twiceMagnitude t)
      | otherwise = case n `mod` 4 of
          0 -> go (n + 1) (addB wp cc t) ss ts
          1 -> go (n + 1) cc (addB wp ss t) ts
          2 -> go (n + 1) (subB wp cc t) ss ts
          _ -> go (n + 1) cc (subB wp ss t) ts

-- | The arctangent. @atan x = 2 atan (x / (1 + sqrt (1 + x^2)))@ halves the
-- angle; after at most four halvings @|x| < 1/4@ and the alternating series
-- shrinks by at least 1/16 a term.
atanB :: Prec -> Ball -> Maybe Ball
atanB p x0 = go (0 :: Int) x0
  where
    wp = p + 12
    one = exactInteger 1
    go k v
      | magLog2 v <= -2 = Just (norm p (scale2 k (oddSeries wp True v)))
      | k >= 4 = if magLog2 v <= -1 then Just (norm p (scale2 k (oddSeries wp True v))) else Nothing
      | otherwise = do
          root <- sqrtB wp (addB wp one (sqrB wp v))
          v' <- divB wp v (addB wp one root)
          go (k + 1) v'

-- | Digits after the decimal point, rounded down or up.
decimalDown, decimalUp :: Int -> Rational -> String
decimalDown d q = decimal d (floor (q * 10 ^ d))
decimalUp d q = decimal d (ceiling (q * 10 ^ d))

decimal :: Int -> Integer -> String
decimal d n
  | d <= 0 = show n
  | otherwise = sign ++ show whole ++ "." ++ replicate (d - length fracS) '0' ++ fracS
  where
    sign = if n < 0 then "-" else ""
    (whole, frac) = abs n `divMod` (10 ^ d)
    fracS = show frac

-- | @[lo, hi]@ with @d@ decimals, the low end rounded down and the high end up.
showInterval :: Int -> Ball -> String
showInterval d b = "[" ++ decimalDown d (lowerQ b) ++ ", " ++ decimalUp d (upperQ b) ++ "]"

-- | The midpoint to @d@ decimals and a radius that also covers that rounding.
showBall :: Int -> Ball -> String
showBall d b = decimal d mid ++ " ± " ++ radius
  where
    mid = round (midQ b * 10 ^ d) :: Integer
    err = radQ b + abs (midQ b - mid % (10 ^ d))
    radius = showSmall err

-- | A small nonnegative number in the form @c e-k@, rounded up.
showSmall :: Rational -> String
showSmall q
  | q == 0 = "0"
  | otherwise = show c ++ "e" ++ show ex
  where
    ex = go 0 :: Int
    go k
      | q * 10 ^^ negate k >= 10 = go (k + 1)
      | q * 10 ^^ negate k < 1 = go (k - 1)
      | otherwise = k
    c = ceiling (q * 10 ^^ negate ex) :: Integer
