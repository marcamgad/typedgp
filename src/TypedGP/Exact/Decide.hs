-- | Deciding a claim at one point, rigorously or not at all.
module TypedGP.Exact.Decide
  ( decide
  , intervalDecision
  , conditionHolds
  , holds
  , Point (..)
  , judge
  ) where

import TypedGP.Exact.Interval
import TypedGP.Exact.Normal
import TypedGP.Exact.Term

conditionHolds :: Condition -> Maybe Bool
conditionHolds cond = decide (case cond of
  NonZero t -> Relation Unequal t (Num 0)
  NonNegative t -> Relation AtLeast t (Num 0)
  Positive t -> Relation Greater t (Num 0))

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
