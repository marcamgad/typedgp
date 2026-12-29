-- | Values of functions worked out here, by other methods than the library's, to
-- compare its enclosures with. Fixed point, 'unit' to 1; every result is right to
-- far better than 'slack', which the comparisons allow.
module Known
  ( Fixed, unit, fixed, value, slack
  , holds, holdsBetween
  , piK, expK, logK, sinK, cosK, atanK
  , zetaK, logGammaK, thetaK, bern
  ) where

import Data.Ratio (denominator, numerator, (%))

type Fixed = Integer

unit :: Integer
unit = 2 ^ (400 :: Int)

fixed :: Rational -> Fixed
fixed q = (numerator q * unit) `div` denominator q

value :: Fixed -> Rational
value x = x % unit

slack :: Rational
slack = 1 % (2 ^ (240 :: Int))

-- | Is the value in the interval, but for 'slack'?
holds :: (Rational, Rational) -> Fixed -> Bool
holds (lo, hi) x = lo - slack * size <= v && v <= hi + slack * size
  where v = value x; size = 1 + abs v

holdsBetween :: (Rational, Rational) -> [Fixed] -> Bool
holdsBetween = all . holds

times, over :: Fixed -> Fixed -> Fixed
times a b = (a * b) `div` unit
over a b = (a * unit) `div` b

-- | Add terms until they vanish.
total :: [Fixed] -> Fixed
total = sum . takeWhile ((> 1) . abs)

piK, ln2 :: Fixed
piK = 4 * (atanK (unit `div` 2) + atanK (unit `div` 3))
ln2 = logSmall (2 * unit)

expK :: Fixed -> Fixed
expK x
  | x < 0 = over unit (expK (negate x))
  | otherwise = iterate (\v -> times v v) (total (scanl (\t n -> times t y `div` n) unit [1 ..])) !! halvings
  where
    halvings = length (takeWhile (> unit `div` 16) (iterate (`div` 2) x))
    y = x `div` (2 ^ halvings)

-- | By 2 atanh((y - 1)/(y + 1)), for 1/2 <= y <= 2.
logSmall :: Fixed -> Fixed
logSmall y = 2 * total (zipWith (\p n -> p `div` n) (iterate (`times` times z z) z) [1, 3 ..])
  where z = over (y - unit) (y + unit)

logK :: Fixed -> Fixed
logK x
  | x > 2 * unit = ln2 + logK (x `div` 2)
  | x < unit = negate ln2 + logK (2 * x)
  | otherwise = logSmall x

-- | Taylor series at the argument less a whole number of turns.
sinK, cosK :: Fixed -> Fixed
sinK = wave 1
cosK = wave 0

wave :: Int -> Fixed -> Fixed
wave from x = total (every (drop from terms))
  where
    y = x - ((x + piK) `div` (2 * piK)) * 2 * piK
    -- The first terms may be small: none is dropped before the tenth.
    terms = zipWith (\n t -> if n < (10 :: Int) && abs t <= 1 then 2 else t) [0 ..] (scanl (\t n -> times t y `div` n) unit [1 ..])
    every (t : _ : rest) = t : map negate (every' rest)
    every _ = []
    every' (t : _ : rest) = t : map negate (every rest)
    every' _ = []

atanK :: Fixed -> Fixed
atanK x
  | x < 0 = negate (atanK (negate x))
  | x > unit = piK `div` 2 - atanK (over unit x)
  | 2 * x > unit + 2 = piK `div` 4 + atanK (over (x - unit) (x + unit))
  | otherwise = total (zipWith (\p n -> p `div` n) (iterate (\p -> negate (times p (times x x))) x) [1, 3 ..])

type C = (Fixed, Fixed)

plusC, minusC, timesC, overC :: C -> C -> C
plusC (a, b) (c, d) = (a + c, b + d)
minusC (a, b) (c, d) = (a - c, b - d)
timesC (a, b) (c, d) = (times a c - times b d, times a d + times b c)
overC z (c, d) = let n = times c c + times d d; (a, b) = timesC z (c, negate d) in (over a n, over b n)

expC, logC :: C -> C
expC (a, b) = let r = expK a in (times r (cosK b), times r (sinK b))
logC (a, b) = (logK (times a a + times b b) `div` 2, angle)
  where
    angle | a > 0 = atanK (over b a)
          | b > 0 = piK `div` 2 - atanK (over a b)
          | otherwise = negate (piK `div` 2) - atanK (over a b)

-- | By Borwein's alternating sum, not by Euler and Maclaurin, for
-- @Re s > -20@, @|Im s| < 60@ and s not near 1.
zetaK :: Rational -> Rational -> C
zetaK a b = overC (sumC [ scale (sign k * (d k - d count)) (power (k + 1)) | k <- [0 .. count - 1] ])
                  (scaleBy (negate (d count)) (minusC (unit, 0) (expC (timesC (minusC (unit, 0) s) (ln2, 0)))))
  where
    s = (fixed a, fixed b)
    count = 170 :: Integer
    sign k = if even k then 1 else -1
    power n = expC (timesC (negate (fst s), negate (snd s)) (logK (n * unit), 0))
    scale = scaleBy
    scaleBy c (x, y) = (c * x, c * y)
    sumC = foldr plusC (0, 0)
    d k = sum (take (fromInteger k + 1) ds)
    -- n (n+i-1)! 4^i / ((n-i)! (2i)!)
    ds = [ numerator t | t <- scanl (\t i -> t * fromInteger (4 * (count + i) * (count - i)) / fromInteger ((2 * i + 1) * (2 * i + 2))) 1 [0 .. count] ]

-- | By Stirling's series at a point 200 further, for @Re z > 0@.
logGammaK :: Rational -> Rational -> C
logGammaK a b = foldl minusC stirling [ logC (fixed (a + fromInteger j), fixed b) | j <- [0 .. shift - 1] ]
  where
    shift = 200 :: Integer
    w = (fixed (a + fromInteger shift), fixed b)
    one = (unit, 0)
    half = (unit `div` 2, 0)
    inverse = overC one w
    squared = timesC inverse inverse
    stirling = foldl plusC (minusC (timesC (minusC w half) (logC w)) w)
                 ((logK (2 * piK) `div` 2, 0) : zipWith (\k p -> timesC (fixed (bern (2 * k) / fromIntegral (2 * k * (2 * k - 1))), 0) p) [1 .. 45] (iterate (timesC squared) inverse))

-- | Bernoulli numbers by Akiyama and Tanigawa's triangle; B_1 is not used.
bern :: Int -> Rational
bern n = case iterate row [ 1 % (k + 1) | k <- [0 .. toInteger n] ] !! n of
  (x : _) -> x
  [] -> 0
  where row xs = zipWith3 (\k x y -> fromInteger k * (x - y)) [1 ..] xs (drop 1 xs)

thetaK :: Rational -> Fixed
thetaK t = snd (logGammaK (1 % 4) (t / 2)) - times (fixed (t / 2)) (logK piK)
