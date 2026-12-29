-- | Values of terms without variables in ball arithmetic on whole numbers
-- ("TypedGP.Exact.Ball"), and the decision of relations between them.
--
-- "TypedGP.Exact.Interval" works in 'Double' and assumes the system's
-- elementary functions are accurate to three units in the last place. This
-- evaluator assumes nothing about them and can work at any precision, so it
-- settles comparisons that are too close for doubles, such as
-- @zeta(3) < 1.2020569032@. An equation between different-looking terms is
-- never proved this way, only refuted when the two values are apart.
module TypedGP.Exact.BallEval
  ( evalBall
  , ballDecision
  , ballPrecision
  ) where

import Data.Ratio (denominator, numerator)

import TypedGP.Exact.Ball
import TypedGP.Exact.Complex (CBall (..))
import TypedGP.Exact.Limits
import TypedGP.Exact.Term
import qualified TypedGP.Exact.Zeta as Z

-- | The working precision of 'ballDecision', in bits.
ballPrecision :: Prec
ballPrecision = 256

-- | 'Nothing' for a term with variables, and where a part is undefined or
-- cannot be shown to be defined, or is beyond the limits.
evalBall :: Prec -> Term -> Maybe Ball
evalBall p whole
  | workOf [] whole > valueWork = Nothing
  | otherwise = go whole
  where
    go t = step t >>= bounded
    zero = exactInteger 0
    plus x y
      | x == zero = y
      | y == zero = x
      | otherwise = addB p x y
    step t = case t of
      Num r -> Just (approxRational p r)
      Pi -> Just (piB p)
      Euler -> expB p (exactInteger 1)
      Var _ -> Nothing
      Neg a -> negB <$> go a
      Add a b -> plus <$> go a <*> go b
      Sub a b -> (\x y -> plus x (negB y)) <$> go a <*> go b
      Mul a b -> mulB p <$> go a <*> go b
      Div a b -> do { x <- go a; y <- go b; divB p x y }
      Pow a n -> go a >>= \x -> power x n
      Fn f a -> go a >>= function f
      Big op k lo hi body -> do
        from <- exactValue [] lo
        to <- exactValue [] hi
        if denominator from /= 1 || denominator to /= 1 || numerator to - numerator from + 1 > bigLimit
          then Nothing
          else do
            parts <- mapM (\i -> go (substitute [(k, fromInteger i)] body)) [numerator from .. numerator to]
            foldl (\acc b -> acc >>= \a -> bounded (case op of { SumOf -> addB p a b; ProductOf -> mulB p a b }))
                  (Just (exactInteger (case op of { SumOf -> 0; ProductOf -> 1 }))) parts
    power x n
      | n == 0 = Just (exactInteger 1)
      | n < 0 = power x (negate n) >>= recipB p
      | even n = sqrB p <$> power x (n `div` 2) >>= bounded
      | otherwise = mulB p x <$> power x (n - 1) >>= bounded
    function f x0 = let x = nearZero p x0 in case f of
      Sin -> snd <$> cosSinB p x
      Cos -> fst <$> cosSinB p x
      Exp -> expB p x
      Log -> logB p x0
      Sqrt -> sqrtB p x0
      Abs -> Just (absB x0)
      -- The number of terms grows with the argument.
      Zeta | magLog2 x > 13 -> Nothing
      Zeta -> do
        CBall re _ <- Z.zeta p (CBall x (exactInteger 0))
        Just re

-- | @Just True@ or @Just False@ where the enclosure of the difference of the two
-- sides decides the relation; an equality can only be refuted.
ballDecision :: Relation -> Maybe Bool
ballDecision (Relation o a b) = do
  x <- evalBall ballPrecision a
  y <- evalBall ballPrecision b
  let (lo, hi) = ends (if y == exactInteger 0 then x else subB ballPrecision x y)
  case o of
    Less | hi == LT -> Just True
         | lo /= LT -> Just False
    AtMost | hi /= GT -> Just True
           | lo == GT -> Just False
    Greater | lo == GT -> Just True
            | hi /= GT -> Just False
    AtLeast | lo /= LT -> Just True
            | hi == LT -> Just False
    Equal | lo == GT || hi == LT -> Just False
    Unequal | lo == GT || hi == LT -> Just True
    Equal -> Nothing
    Unequal -> Nothing
    _ -> Nothing
