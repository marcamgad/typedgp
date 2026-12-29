-- | Intervals that are guaranteed to contain the true value.
--
-- Every operation rounds its lower end down and its upper end up, by moving one
-- unit in the last place outward after the ordinary, correctly rounded result.
-- That is rigorous for @+ - * /@ and @sqrt@, which IEEE 754 requires to be
-- correctly rounded. For @exp@, @log@, @sin@ and @cos@ the ends move four units
-- outward, which is rigorous provided the system's mathematical library errs by
-- less than three units in the last place. That is an assumption, stated here
-- and in docs/MATHEMATICAL_FOUNDATIONS.md, not a proof.
--
-- An evaluation returns 'Nothing' unless the term is defined at every point of
-- the intervals given: a division by an interval containing zero, a root of
-- something that may be negative, a logarithm of something that may not be
-- positive.
module TypedGP.Exact.Interval
  ( Interval (..)
  , point
  , exact
  , width
  , contains
  , evalInterval
  , certainlyLess
  , certainlyAtMost
  , nextUp
  , nextDown
  ) where

import GHC.Float (castDoubleToWord64, castWord64ToDouble)

import TypedGP.Exact.Limits
import TypedGP.Exact.Term
import qualified TypedGP.Exact.Ball as B
import TypedGP.Exact.Complex (CBall (..))
import qualified TypedGP.Exact.Zeta as Z

-- | Both ends included. Ends may be infinite.
data Interval = Interval !Double !Double
  deriving (Eq, Show)

nextUp, nextDown :: Double -> Double
nextUp x
  | isNaN x || x == 1 / 0 = x
  | x == 0 = castWord64ToDouble 1
  | x > 0 = castWord64ToDouble (castDoubleToWord64 x + 1)
  | otherwise = castWord64ToDouble (castDoubleToWord64 x - 1)
nextDown x = negate (nextUp (negate x))

everything :: Interval
everything = Interval (-1 / 0) (1 / 0)

-- | Build from two rounded ends, moving each outward. A NaN means nothing is
-- known.
outward :: Int -> Double -> Double -> Interval
outward k lo hi
  | isNaN lo || isNaN hi = everything
  | otherwise = Interval (iterate nextDown lo !! k) (iterate nextUp hi !! k)

point :: Double -> Interval
point x = Interval x x

-- | The smallest interval of doubles around a rational. Beyond the largest
-- double 'fromRational' gives an infinity, and 'toRational' of an infinity is
-- the finite number 2^1024, so an infinite @d@ must never be compared: all that
-- is known is that the number lies beyond the largest double.
exact :: Rational -> Interval
exact r
  | isInfinite d = if r > 0 then Interval (nextDown d) d else Interval d (nextUp d)
  | toRational d == r = point d
  | toRational d < r = Interval d (nextUp d)
  | otherwise = Interval (nextDown d) d
  where d = fromRational r :: Double

width :: Interval -> Double
width (Interval a b) = b - a

-- | Compared exactly, without rounding.
contains :: Interval -> Rational -> Bool
contains (Interval a b) r = below a && above b
  where
    below x = isInfinite x && x < 0 || (not (isInfinite x) && toRational x <= r)
    above x = isInfinite x && x > 0 || (not (isInfinite x) && toRational x >= r)

certainlyLess, certainlyAtMost :: Interval -> Interval -> Bool
certainlyLess (Interval _ b) (Interval c _) = b < c
certainlyAtMost (Interval _ b) (Interval c _) = b <= c

add, sub, mul :: Interval -> Interval -> Interval
add (Interval a b) (Interval c d) = outward 1 (a + c) (b + d)
sub (Interval a b) (Interval c d) = outward 1 (a - d) (b - c)
mul (Interval a b) (Interval c d)
  | any isNaN ps = everything
  | otherwise = outward 1 (minimum ps) (maximum ps)
  where ps = [a * c, a * d, b * c, b * d]

divide :: Interval -> Interval -> Maybe Interval
divide x (Interval c d)
  | c <= 0 && d >= 0 = Nothing
  | otherwise = Just (mul x (outward 1 (1 / d) (1 / c)))

power :: Interval -> Integer -> Maybe Interval
power x n
  | n == 0 = Just (point 1)
  | n < 0 = power x (negate n) >>= divide (point 1)
  | even n = Just (ups (magnitude x) n)
  | otherwise = Just (ups x n)
  where
    magnitude (Interval p q)
      | p >= 0 = Interval p q
      | q <= 0 = Interval (negate q) (negate p)
      | otherwise = Interval 0 (max (negate p) q)
    -- For a nonnegative base, or an odd power, x^n is increasing.
    ups (Interval p q) k = let Interval lo _ = go p k; Interval _ hi = go q k in Interval lo hi
    go v k
      | k <= 64 = foldl (\acc _ -> mul acc (point v)) (point v) [2 .. k]
      -- By squares, so that the number of steps is that of the digits of k.
      | even k = let h = go v (k `div` 2) in mul h h
      | otherwise = mul (go v (k - 1)) (point v)

monotone :: (Double -> Double) -> Interval -> Interval
monotone f (Interval a b) = outward 4 (f a) (f b)

-- | A sine or cosine: the values at the ends, and 1 or -1 wherever a peak may
-- lie between them. Including a peak that is not there only widens the answer.
wave :: (Double -> Double) -> Double -> Double -> Interval -> Interval
wave f top bottom (Interval a b)
  | isInfinite a || isInfinite b || b - a >= 7 || abs a > 1.0e4 || abs b > 1.0e4 = Interval (-1) 1
  | otherwise = clamp (outward 4 (minimum ends) (maximum ends) `hull` peaks)
  where
    ends = [f a, f b]
    margin = 1.0e-9
    crosses c = let k = fromIntegral (ceiling ((a - c) / (2 * pi) - margin) :: Integer)
                in c + 2 * pi * k <= b + margin
    peaks = [ 1 | crosses top ] ++ [ -1 | crosses bottom ]
    hull (Interval p q) vs = Interval (minimum (p : vs)) (maximum (q : vs))
    clamp (Interval p q) = Interval (max (-1) p) (min 1 q)

-- | 'Nothing' if any variable is missing or the term may be undefined somewhere
-- in the intervals.
evalInterval :: [(String, Interval)] -> Term -> Maybe Interval
evalInterval env whole
  | workOf [ (v, toRational a) | (v, Interval a b) <- env, a == b ] whole > valueWork = Nothing
  | otherwise = unlimited env whole

unlimited :: [(String, Interval)] -> Term -> Maybe Interval
unlimited env = go
  where
    go t = case t of
      Num r -> Just (exact r)
      Pi -> Just (Interval (nextDown pi) (nextUp pi))
      Euler -> Just (Interval (nextDown (exp 1)) (nextUp (exp 1)))
      Var v -> lookup v env
      Neg a -> (\(Interval p q) -> Interval (negate q) (negate p)) <$> go a
      Add a b -> add <$> go a <*> go b
      Sub a b -> sub <$> go a <*> go b
      Mul a b -> mul <$> go a <*> go b
      Div a b -> do { x <- go a; y <- go b; divide x y }
      Pow a n -> go a >>= \x -> power x n
      Fn f a -> go a >>= function f
      -- Only with whole-number bounds known exactly, term by term.
      Big op k lo hi body -> do
        Interval p p' <- go lo
        Interval q q' <- go hi
        -- 'round' of an infinity is the finite number 2^1024, too.
        if p /= p' || q /= q' || isInfinite p || isInfinite q || p /= fromInteger (round p) || q /= fromInteger (round q) || q - p + 1 > fromInteger bigLimit
          then Nothing
          else do
            parts <- mapM (\i -> unlimited ((k, exact (fromInteger i)) : env) body) [round p .. round q :: Integer]
            Just (case op of
              SumOf -> foldl add (exact 0) parts
              ProductOf -> foldl mul (exact 1) parts)
    function f x@(Interval a b) = case f of
      Abs | a >= 0 -> Just x
          | b <= 0 -> Just (Interval (negate b) (negate a))
          | otherwise -> Just (Interval 0 (max (negate a) b))
      Sqrt | a >= 0 -> Just (outward 1 (sqrt a) (sqrt b))
           | otherwise -> Nothing
      Log | a > 0 -> Just (monotone log x)
          | otherwise -> Nothing
      Exp -> Just (let Interval p q = monotone exp x in Interval (max 0 p) q)
      Sin -> Just (wave sin (pi / 2) (negate pi / 2) x)
      Cos -> Just (wave cos 0 pi x)
      -- From the ball arithmetic of "TypedGP.Exact.Zeta", which needs no
      -- assumption about the system library; the ends are rounded outward.
      Zeta
        | isInfinite a || isInfinite b || a <= 1 && b >= 1 || abs a > 1000 || abs b > 1000 || b - a > 100 -> Nothing
        | otherwise -> do
            CBall re _ <- Z.zeta 60 (CBall (B.intervalBall 60 (toRational a) (toRational b)) (B.exactInteger 0))
            let Interval lo _ = exact (B.lowerQ re)
                Interval _ hi = exact (B.upperQ re)
            Just (Interval lo hi)
