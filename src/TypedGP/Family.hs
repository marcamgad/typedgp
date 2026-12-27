-- | What kind of formula is it?
--
-- A label for a reader, read off the canonical form. It says how a formula is
-- written and not that two formulas are equal: for that see
-- "TypedGP.Equivalence".
module TypedGP.Family
  ( Family (..)
  , familyOf
  , familyName
  ) where

import TypedGP.Canonical (Term (..), terms)
import TypedGP.Expr (Expr (..), childrenOf)

-- | From the most special to the most general.
data Family
  = Constant
  | Linear
  | PowerLaw
    -- ^ One product of powers of the inputs.
  | Polynomial !Int
  | Rational
  | Radical
    -- ^ Sums of powers of which some are not whole.
  | Exponential
  | Logarithmic
  | Trigonometric
  | Piecewise
    -- ^ With a corner or a jump: the magnitude of something that changes sign.
  | Special
  | Mixed
    -- ^ More than one of the last five.
  deriving (Eq, Show)

familyName :: Family -> String
familyName f = case f of
  Constant      -> "constant"
  Linear        -> "linear"
  PowerLaw      -> "power law (one product of powers)"
  Polynomial n  -> "polynomial of degree " ++ show n
  Rational      -> "rational (a ratio of polynomials)"
  Radical       -> "radical (roots or fractional powers of sums)"
  Exponential   -> "exponential"
  Logarithmic   -> "logarithmic"
  Trigonometric -> "trigonometric"
  Piecewise     -> "piecewise (a corner or a jump)"
  Special       -> "special functions"
  Mixed         -> "mixed (several kinds of function)"

familyOf :: Expr -> Family
familyOf e = case kinds of
  _ : _ : _ -> Mixed
  [k]       -> k
  []        -> algebraic (terms e)
  where
    kinds = [ k | (k, present) <-
      [ (Exponential, any isExp nodes), (Logarithmic, any isLog nodes), (Trigonometric, any isWave nodes)
      , (Piecewise, any isCorner nodes), (Special, any isSpecial nodes) ], present ]
    nodes = every e
    every x = x : concatMap every (childrenOf x)
    isExp x = case x of { Exp _ -> True; Tanh _ -> True; Pow _ p -> not (isNumber p); _ -> False }
    isLog x = case x of { Log _ -> True; _ -> False }
    isWave x = case x of { Sin _ -> True; Cos _ -> True; _ -> False }
    isSpecial x = case x of { Gamma _ -> True; Zeta _ -> True; Sum {} -> True; _ -> False }
    -- The magnitude of a single product only fixes a sign, and is how the
    -- program writes ordinary powers.
    isCorner x = case x of { Abs a -> length (terms a) > 1; _ -> False }
    isNumber x = case x of { Const _ -> True; _ -> False }

algebraic :: [Term] -> Family
algebraic ts
  | all (null . termFactors) ts = Constant
  | plain && whole = if degree <= 1 then Linear else case ts of
      [t] | length (termFactors t) > 1 || degree > 1 -> PowerLaw
      _ -> Polynomial (round degree)
  | [_] <- ts, plain = PowerLaw
  | fractional = Radical
  | otherwise = Rational
  where
    factors = concatMap termFactors ts
    plain = all (simple . fst) factors
    simple b = case b of { Var _ -> True; Abs (Var _) -> True; _ -> False }
    whole = all (\(_, p) -> p > 0 && isWhole p) factors
    fractional = any (not . isWhole . snd) factors || any (hasRoot . fst) factors
    hasRoot x = case x of { Sqrt _ -> True; Pow _ (Const p) | not (isWhole p) -> True; _ -> any hasRoot (childrenOf x) }
    degree = maximum (0 : [ sum (map snd (termFactors t)) | t <- ts ]) :: Double
    isWhole p = abs p < 1.0e6 && p == fromIntegral (round p :: Integer)
