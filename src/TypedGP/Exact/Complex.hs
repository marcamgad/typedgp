-- | Rigorous complex arithmetic: a complex ball is a rectangle, a real ball
-- for each part. Every operation contains every exact result for points of
-- its inputs ("TypedGP.Exact.Ball").
module TypedGP.Exact.Complex
  ( CBall (..)
  , realC
  , exactC
  , addC
  , subC
  , negC
  , mulC
  , scaleC
  , recipC
  , divC
  , expC
  , logC
  , argC
  , halfPlane
  , argIn
  , magnitudeUpperC
  , magnitudeLowerC
  , hasZeroC
  ) where

import TypedGP.Exact.Ball

-- | Real and imaginary parts.
data CBall = CBall !Ball !Ball
  deriving (Eq, Show)

realC :: Ball -> CBall
realC b = CBall b (exactInteger 0)

exactC :: Prec -> Rational -> Rational -> CBall
exactC p a b = CBall (approxRational p a) (approxRational p b)

addC, subC, mulC :: Prec -> CBall -> CBall -> CBall
addC p (CBall a b) (CBall c d) = CBall (addB p a c) (addB p b d)
subC p (CBall a b) (CBall c d) = CBall (subB p a c) (subB p b d)
mulC p (CBall a b) (CBall c d) =
  CBall (subB p (mulB p a c) (mulB p b d)) (addB p (mulB p a d) (mulB p b c))

negC :: CBall -> CBall
negC (CBall a b) = CBall (negB a) (negB b)

-- | Multiply by a real ball.
scaleC :: Prec -> Ball -> CBall -> CBall
scaleC p k (CBall a b) = CBall (mulB p k a) (mulB p k b)

-- | @1/z = conj z / |z|^2@, unless the rectangle may contain zero.
recipC :: Prec -> CBall -> Maybe CBall
recipC p (CBall a b) = do
  inv <- recipB p (addB p (sqrB p a) (sqrB p b))
  Just (CBall (mulB p a inv) (negB (mulB p b inv)))

divC :: Prec -> CBall -> CBall -> Maybe CBall
divC p x y = mulC p x <$> recipC p y

expC :: Prec -> CBall -> Maybe CBall
expC p (CBall a b) = do
  ea <- expB p a
  (c, s) <- cosSinB p b
  Just (CBall (mulB p ea c) (mulB p ea s))

-- | The principal logarithm, with the argument in (-π, π]. 'Nothing' near zero
-- and where the rectangle meets the negative real axis, the branch cut.
logC :: Prec -> CBall -> Maybe CBall
logC p z@(CBall a b) = do
  l <- logB p (addB p (sqrB p a) (sqrB p b))
  t <- argC p z
  Just (CBall (scale2 (-1) l) t)

-- | The principal argument.
argC :: Prec -> CBall -> Maybe Ball
argC p (CBall a b)
  | isPositive a = divB p b a >>= atanB p
  | isPositive b = subB p halfPi <$> (divB p a b >>= atanB p)
  | isNegative b = (\t -> subB p (negB halfPi) t) <$> (divB p a b >>= atanB p)
  | otherwise = Nothing
  where
    halfPi = scale2 (-1) (piB p)

-- | An open half-plane that contains the whole rectangle, as a number of
-- quarter turns @q@: the half-plane of numbers whose argument is within π/2 of
-- @q π/2@. A rectangle that does not meet zero always lies in one.
halfPlane :: CBall -> Maybe Int
halfPlane (CBall a b)
  | isPositive a = Just 0
  | isPositive b = Just 1
  | isNegative a = Just 2
  | isNegative b = Just 3
  | otherwise = Nothing

-- | The argument on the branch that is continuous in half-plane @q@, with values
-- in @q π/2 + (-π/2, π/2)@. 'Nothing' unless the rectangle lies in that
-- half-plane. Along a path whose values stay in one half-plane, the change of
-- this argument is the change of the continuous argument.
argIn :: Prec -> Int -> CBall -> Maybe Ball
argIn p q (CBall a b)
  | isPositive x = do
      t <- divB p y x >>= atanB p
      Just (addB p t (mulIntB p (toInteger q) (scale2 (-1) (piB p))))
  | otherwise = Nothing
  where
    -- Rotate by -q quarter turns: multiplying by -i sends a + bi to b - ai.
    (x, y) = case q `mod` 4 of
      0 -> (a, b)
      1 -> (b, negB a)
      2 -> (negB a, negB b)
      _ -> (negB b, a)

-- | An upper bound for |z|, by |re| + |im|.
magnitudeUpperC :: CBall -> Rational
magnitudeUpperC (CBall a b) = magnitudeQ a + magnitudeQ b

-- | A lower bound for |z|, by the larger of the lower bounds of |re| and |im|.
magnitudeLowerC :: CBall -> Rational
magnitudeLowerC (CBall a b) = max (low a) (low b)
  where
    low x
      | isPositive x = lowerQ x
      | isNegative x = negate (upperQ x)
      | otherwise = 0

hasZeroC :: CBall -> Bool
hasZeroC (CBall a b) = hasZero a && hasZero b
