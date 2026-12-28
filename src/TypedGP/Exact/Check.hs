-- | What can be said about a claim, and how it was established.
--
-- Three answers, and only three:
--
-- * 'Proved': by exact arithmetic, by the normal form of "TypedGP.Exact.Normal",
--   or, for a claim without variables, by interval arithmetic. The conditions
--   under which the sides are defined are listed, apart from those that follow
--   from the assumptions, and so are sums that may have no terms. A claim is
--   never proved unless it speaks of some value ("TypedGP.Exact.Standing").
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

import Data.List (intercalate, isInfixOf)
import Data.Ratio (denominator, numerator)
import Data.Word (Word64)
import Numeric (showGFloat)

import TypedGP.Exact.Decide
import TypedGP.Exact.BallEval (ballDecision)
import TypedGP.Exact.Interval
import TypedGP.Exact.Search
import TypedGP.Exact.Normal
import TypedGP.Exact.Standing
import TypedGP.Exact.Term

data Verdict
  = Proved String [Condition]
    -- ^ How, the conditions for being defined that the assumptions do not
    -- already give, and the conventions used.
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
    | not (and held) -> Undecided "the assumptions are false, so the claim says nothing"
    | otherwise -> case conclusion (claimConclusion c) of
        Proved how _ -> established c how
        v -> v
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
            defined = all (isShown c) (conditionsOf a ++ conditionsOf b)
    agreement x y = "the two sides agree to about " ++ digits x y ++ " digits; that is not a proof"
    digits (Interval p q) (Interval r s) =
      let spread = maximum [q, s] - minimum [p, r]
          size = maximum (map abs [p, q, r, s])
      in if spread <= 0 || size == 0 then "16" else showGFloat (Just 0) (min 16 (logBase 10 (size / spread))) ""

-- | Proved in this way, with what the proof rests on; or not, if the claim says
-- nothing.
established :: Claim -> String -> Verdict
established c how = case standing c of
  SaysNothing why -> Undecided why
  Under conds -> Proved how conds

-- Proofs ---------------------------------------------------------------------------

proof :: Claim -> Maybe Verdict
proof c = case claimConclusion c of
  Relation Equal a b | Same <- compareTerms a b -> Just (established c "normal form")
  Relation Unequal a b | Differ k <- compareTerms a b, k /= 0 -> Just (established c "normal form: the difference is a nonzero constant")
  Relation o a b | o `elem` [Less, AtMost, Greater, AtLeast], Differ k <- compareTerms a b, holds o (compare k 0) ->
    Just (established c "normal form: the difference is a constant")
  _ -> Nothing

renderVerdict :: Verdict -> [String]
renderVerdict v = case v of
  Proved how conds -> renderUnder ("Proved (" ++ how ++ ")") "." conds
  Refuted how [] -> ["False (" ++ how ++ ")."]
  Refuted how env -> ["False (" ++ how ++ "): it fails at " ++ intercalate ", " [ n ++ " = " ++ plain r | (n, r) <- env ] ++ "."]
  Undecided why -> ["Not decided: " ++ why ++ "."]

  where
    plain r = show (numerator r) ++ (if denominator r == 1 then "" else "/" ++ show (denominator r))
