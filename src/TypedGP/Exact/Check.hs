-- | What can be said about a claim, and how it was established.
--
-- Three answers, and only three:
--
-- * 'Proved': by exact arithmetic, by the normal form of "TypedGP.Exact.Normal",
--   or, for a claim without variables, by interval arithmetic. The conditions
--   under which the sides are defined are listed, apart from those that follow
--   from the assumptions.
-- * 'Refuted': with values at which the assumptions hold, both sides are defined,
--   and the relation fails. Found by trying values; checked exactly where
--   possible, otherwise with intervals.
-- * 'Undecided': everything else, with the reason. Values that agree to many
--   digits are reported as such and nothing more.
module TypedGP.Exact.Check
  ( Verdict (..)
  , check
  , checkText
  , renderVerdict
  , checkWith
  ) where

import Data.List (intercalate, isInfixOf, nub)
import Data.Ratio (denominator, numerator)
import Data.Word (Word64)
import Numeric (showGFloat)

import TypedGP.Exact.Decide
import TypedGP.Exact.BallEval (ballDecision)
import TypedGP.Exact.Interval
import TypedGP.Exact.Search
import TypedGP.Exact.Normal
import TypedGP.Exact.Term

data Verdict
  = Proved String [Condition]
    -- ^ How, and the conditions for being defined that the assumptions do not
    -- already give.
  | Refuted String [(String, Rational)]
    -- ^ How, and the values. No values for a claim without variables.
  | Undecided String
  deriving (Eq, Show)

checkText :: String -> Either String Verdict
checkText = fmap check . parseClaim

-- | With the default search: 'defaultBudget' values, seed 1.
check :: Claim -> Verdict
check = fst . checkWith defaultBudget 1

-- | With a given number of values to try and seed for the search. The report
-- is there when a search was run.
checkWith :: Int -> Word64 -> Claim -> (Verdict, Maybe SearchReport)
checkWith budget seed c
  | claimIsGround c = (ground c, Nothing)
  | Just v <- proof c = (v, Nothing)
  | otherwise = (verdictOf report, Just report)
  where
    report = search budget seed c
    verdictOf rep = case reportWitness rep of
      Just (env, how) -> Refuted how env
      Nothing -> Undecided ("no proof found, and no counterexample: " ++ describeSearch rep)

-- Claims without variables -------------------------------------------------------

ground :: Claim -> Verdict
ground c = case mapM decide (claimAssumptions c) of
  Nothing -> Undecided "an assumption could not be decided"
  Just held
    | not (and held) -> Proved "the assumptions are false" []
    | otherwise -> conclusion (claimConclusion c)
  where
    conclusion r@(Relation o a b)
      | Just x <- exactValue [] a, Just y <- exactValue [] b =
          if holds o (compare x y) then Proved exactly [] else Refuted exactly []
      | o `elem` [Equal, Unequal], Same <- compareTerms a b, defined =
          if o == Equal then Proved "normal form" [] else Refuted "normal form" []
      | Just True <- intervalDecision r = Proved "interval arithmetic" []
      | Just False <- intervalDecision r = Refuted "interval arithmetic" []
      | defined, Just True <- ballDecision r = Proved "ball arithmetic on whole numbers" []
      | defined, Just False <- ballDecision r = Refuted "ball arithmetic on whole numbers" []
      | not defined = Undecided "a side is not defined, or could not be shown to be"
      | Just x <- evalInterval [] a, Just y <- evalInterval [] b = Undecided (agreement x y)
      | otherwise = Undecided "could not be evaluated"
      where exactly = if hasZeta a || hasZeta b then "exact arithmetic, with zeta(-n) = -B_(n+1)/(n+1)" else "exact arithmetic"
            hasZeta t = "zeta(" `isInfixOf` renderTerm t
            defined = all (== Just True) (map conditionHolds (conditionsOf a ++ conditionsOf b))
    agreement x y = "the two sides agree to about " ++ digits x y ++ " digits; that is not a proof"
    digits (Interval p q) (Interval r s) =
      let spread = maximum [q, s] - minimum [p, r]
          size = maximum (map abs [p, q, r, s])
      in if spread <= 0 || size == 0 then "16" else showGFloat (Just 0) (min 16 (logBase 10 (size / spread))) ""

-- Proofs ---------------------------------------------------------------------------

proof :: Claim -> Maybe Verdict
proof c = case claimConclusion c of
  Relation Equal a b | Same <- compareTerms a b -> Just (Proved "normal form" (open a b))
  Relation Unequal a b | Differ k <- compareTerms a b, k /= 0 -> Just (Proved "normal form: the difference is a nonzero constant" (open a b))
  Relation o a b | o `elem` [Less, AtMost, Greater, AtLeast], Differ k <- compareTerms a b, holds o (compare k 0) ->
    Just (Proved "normal form: the difference is a constant" (open a b))
  _ -> Nothing
  where
    open a b = [ x | x <- nub (conditionsOf a ++ conditionsOf b), not (follows c x) ]

-- | Does a condition follow from the assumptions and the declared types? Only
-- plain cases are recognised: an assumption that says it outright, also about a
-- difference (`x /= 1` gives `x - 1 /= 0`), a bound by a constant (`x > 1` gives
-- `x > 0`), and terms that cannot be negative.
follows :: Claim -> Condition -> Bool
follows c cond = case cond of
  NonZero t -> obvious (Relation Unequal t zero) || positive t || negative t || said Unequal t
  NonNegative t -> obvious (Relation AtLeast t zero) || positive t || square t || natural t || said AtLeast t
  Positive t -> obvious (Relation Greater t zero) || positive t
  where
    zero = Num 0
    -- The assumptions, each written as something compared with 0 where possible.
    facts = concatMap asFacts (claimAssumptions c)
    asFacts (Relation o a b) = [(o, a, b), (flipped o, b, a)]
    flipped o = case o of { Less -> Greater; Greater -> Less; AtMost -> AtLeast; AtLeast -> AtMost; _ -> o }
    -- t compared with 0, or, for t = a - b, a compared with b.
    said o t = or [ fact o' && same | (o', a, b) <- facts
                  , let same = (a == t && b == zero) || (case t of { Sub p q -> a == p && b == q; _ -> False })
                  , let fact x = x == o || implies x o ]
    implies x o = (x, o) `elem` [(Greater, Unequal), (Less, Unequal), (Greater, AtLeast)]
    positive t = said Greater t || bounded t || case t of
      Fn Exp _ -> True
      Pi -> True
      Euler -> True
      _ -> False
    negative t = said Less t
    -- t > k with k >= 0, or t >= k with k > 0.
    bounded t = or [ (o == Greater && k >= 0) || (o == AtLeast && k > 0) | (o, a, b) <- facts, a == t, Just k <- [exactValue [] b] ]
    square t = case t of
      Pow _ n -> even n
      Fn Abs _ -> True
      Fn Sqrt _ -> True
      _ -> False
    natural t = case t of
      Var v -> lookup v (claimVariables c) == Just Naturals
      _ -> False
    obvious r@(Relation _ a b) = null (termVariables a ++ termVariables b) && decide r == Just True

renderVerdict :: Verdict -> [String]
renderVerdict v = case v of
  Proved how [] -> ["Proved (" ++ how ++ ")."]
  Proved how conds -> ("Proved (" ++ how ++ "), wherever these hold:") : [ "  " ++ renderCondition x | x <- conds ]
  Refuted how [] -> ["False (" ++ how ++ ")."]
  Refuted how env -> ["False (" ++ how ++ "): it fails at " ++ intercalate ", " [ n ++ " = " ++ plain r | (n, r) <- env ] ++ "."]
  Undecided why -> ["Not decided: " ++ why ++ "."]

  where
    plain r = show (numerator r) ++ (if denominator r == 1 then "" else "/" ++ show (denominator r))
