-- | Deciding a claim at one point, rigorously or not at all.
module TypedGP.Exact.Decide
  ( decide
  , intervalDecision
  , conditionHolds
  , holds
  , Point (..)
  , judge
  ) where

import Data.Ratio (denominator, numerator)

import TypedGP.Exact.Interval
import TypedGP.Exact.Limits
import TypedGP.Exact.Normal
import TypedGP.Exact.Term

-- | Decide a condition without variables; one about the range of a sum says
-- that it is not empty.
conditionHolds :: Condition -> Maybe Bool
conditionHolds = fst . conditionWithin (valueWork `div` 5)

-- | The answer, and what is left of the work allowed; 'Nothing' if that runs
-- out.
conditionWithin :: Int -> Condition -> (Maybe Bool, Int)
conditionWithin allowed cond = case cond of
  NonZero t -> one [t] (decide (Relation Unequal t (Num 0)))
  NonNegative t -> one [t] (decide (Relation AtLeast t (Num 0)))
  Positive t -> one [t] (decide (Relation Greater t (Num 0)))
  Whole t -> one [t] ((\r -> denominator r == 1) <$> exactValue [] t)
  -- For every index, one after another; without an answer for long ranges.
  Within k lo hi c -> case (exactValue [] lo, exactValue [] hi) of
    (Just a, Just b)
      | denominator a /= 1 || denominator b /= 1 -> (Nothing, left)
      | k `notElem` conditionVariables c -> if a > b then (Just True, left) else conditionWithin left c
      | b - a >= fromInteger indexLimit -> (Nothing, left)
      | otherwise -> each (Just True) left [ substituteCondition [(k, fromInteger i)] c | i <- [numerator a .. numerator b] ]
      where left = allowed - workOf [] lo - workOf [] hi
    _ -> (Nothing, allowed - 1)
  MayBeEmpty _ lo hi -> one [lo, hi] (decide (Relation AtLeast hi lo))
  where
    one ts answer = let left = allowed - sum (map (workOf []) ts) in (if left < 0 then Nothing else answer, left)
    -- One that does not hold settles it, also after one without an answer.
    each found left cs = case cs of
      [] -> (found, left)
      (c : rest)
        | left <= 0 -> (Nothing, 0)
        | otherwise -> case conditionWithin left c of
            (Just False, left') -> (Just False, left')
            (Nothing, left') -> each Nothing left' rest
            (Just True, left') -> each found left' rest

-- | Decide a relation without variables, rigorously, if possible.
decide :: Relation -> Maybe Bool
decide r@(Relation o a b)
  | Just x <- exactValue [] a, Just y <- exactValue [] b = Just (holds o (compare x y))
  | otherwise = intervalDecision r

intervalDecision :: Relation -> Maybe Bool
intervalDecision (Relation o a b) = do
  x <- evalInterval [] a
  y <- evalInterval [] b
  let lt = certainlyLess x y
      gt = certainlyLess y x
      le = certainlyAtMost x y
      ge = certainlyAtMost y x
  case o of
    Less | lt -> Just True | ge -> Just False
    AtMost | le -> Just True | gt -> Just False
    Greater | gt -> Just True | le -> Just False
    AtLeast | ge -> Just True | lt -> Just False
    Equal | lt || gt -> Just False
    Unequal | lt || gt -> Just True
    _ -> Nothing

holds :: Op -> Ordering -> Bool
holds o ord = case o of
  Equal -> ord == EQ
  Unequal -> ord /= EQ
  Less -> ord == LT
  AtMost -> ord /= GT
  Greater -> ord == GT
  AtLeast -> ord /= LT

-- | What a claim says at one assignment of its variables.
data Point
  = Inadmissible
    -- ^ An assumption fails or cannot be decided, or a side of the conclusion
    -- is not defined or cannot be shown to be. Such a point says nothing.
  | Holds
    -- ^ Admissible, and the conclusion holds, decided rigorously.
  | Unclear
    -- ^ Admissible, and the conclusion could not be decided.
  | Fails String
    -- ^ Admissible, and the conclusion fails, decided rigorously; how.
  deriving (Eq, Show)

judge :: Claim -> [(String, Rational)] -> Point
judge c env
  | not (all ((== Just True) . decide . at) (claimAssumptions c)) = Inadmissible
  | not (all ((== Just True) . conditionHolds) (conditionsOf a ++ conditionsOf b)) = Inadmissible
  | otherwise = case (exactValue [] a, exactValue [] b) of
      (Just x, Just y) -> if holds o (compare x y) then Holds else Fails "exact arithmetic"
      _ -> case intervalDecision r of
        Just True -> Holds
        Just False -> Fails "interval arithmetic"
        Nothing -> Unclear
  where
    at (Relation p u w) = Relation p (substitute env u) (substitute env w)
    r@(Relation o a b) = at (claimConclusion c)
