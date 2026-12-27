-- | Two formulas for the same data: which do the data favour, and where would
-- a new measurement decide?
--
-- The usual second formula is the user's own, from theory or from an earlier
-- analysis. It is judged __as written__. Its constants are not refitted, since
-- that would be judging a different formula; if a refit would turn it into the
-- discovered one, the comparison level says so.
module TypedGP.Compare
  ( Versus (..)
  , versus
  , decisive
  , renderVersus
  , versusJson
  ) where

import Data.List (intercalate, maximumBy)
import Data.Ord (comparing)
import Numeric (showFFloat)

import TypedGP.Config (Config (..), ErrorMetric (..))
import TypedGP.Data.Dataset
import TypedGP.Equivalence (Comparison (..), Equivalence (..), compareLaws, equivalenceName)
import TypedGP.Eval (eval)
import TypedGP.Expr (Expr, VarName)
import TypedGP.Fitness (descriptionLength, errorOf, undefinedShare)
import TypedGP.Pretty (pretty, showConstant)
import TypedGP.Random (mkSeed, nextRange)
import TypedGP.Report (JsonValue (..))

data Versus = Versus
  { vsFound, vsOther :: !Expr
  , vsLevel :: !Equivalence
  , vsFoundError, vsOtherError :: !Double
    -- ^ Root mean square error on the training rows.
  , vsFoundHoldout, vsOtherHoldout :: !(Maybe Double)
  , vsEvidence :: !Double
    -- ^ Half the difference in description length: the logarithm of the odds
    -- for the found formula, positive if the data favour it. An approximation
    -- (that of the Bayesian information criterion), not a probability.
  , vsOtherUndefined :: !Double
    -- ^ Share of training rows on which the other formula is undefined.
  , vsDecisive :: !(Maybe ([(VarName, Double)], Double, Double))
    -- ^ Inside the range of the data, the inputs where the two differ most,
    -- and what each predicts there.
  } deriving (Eq, Show)

versus :: Config -> Dataset -> Maybe Dataset -> Expr -> Expr -> Versus
versus cfg training holdout found other = Versus
  { vsFound = found
  , vsOther = other
  , vsLevel = cmpLevel (compareLaws (training : beyond training) found other)
  , vsFoundError = errorOf RMSE training found
  , vsOtherError = errorOf RMSE training other
  , vsFoundHoldout = fmap (\h -> errorOf RMSE h found) holdout
  , vsOtherHoldout = fmap (\h -> errorOf RMSE h other) holdout
  , vsEvidence = (cost other - cost found) / 2
  , vsOtherUndefined = undefinedShare training other
  , vsDecisive = decisive training found other
  }
  where cost = descriptionLength cfg { cfgLinearScaling = False } training

-- | The same rows with every input moved half as far again from the middle of
-- its range. An input that is never negative (or never positive) in the data
-- stays that way: it may be a mass, and laws for masses need not agree on what
-- a negative one would do. Empty if the engine cannot represent the result.
beyond :: Dataset -> [Dataset]
beyond ds = either (const []) pure (mkDataset names (map move (datasetPoints ds)))
  where
    names = datasetVariables ds
    column n = [v | p <- datasetPoints ds, Just v <- [lookup n (dpInputs p)]]
    moves = [ (n, stretch (column n)) | n <- names ]
    move p = ([ maybe id id (lookup n moves) (maybe 0 id (lookup n (dpInputs p))) | n <- names ], 0)
    stretch vs v
      | null vs = v
      | oneSigned && further * v <= 0 = v / 1.5
      | otherwise = further
      where
        middle = (minimum vs + maximum vs) / 2
        further = middle + 1.5 * (v - middle)
        oneSigned = all (>= 0) vs || all (<= 0) vs

-- | Where, inside the range of the data, two formulas differ most, out of
-- 500 places. 'Nothing' if they agree there to a millionth of the spread.
decisive :: Dataset -> Expr -> Expr -> Maybe ([(VarName, Double)], Double, Double)
decisive ds a b
  | null points || null names = Nothing
  | gap best <= 1.0e-6 * spread = Nothing
  | otherwise = Just best
  where
    names = datasetVariables ds
    points = datasetPoints ds
    spread = let s = datasetTargetSpread ds in if s > 0 then s else 1
    ranges = [ (n, minimum vs, maximum vs)
             | n <- names, let vs = [v | p <- points, Just v <- [lookup n (dpInputs p)]], not (null vs) ]
    gap (_, u, v) = abs (u - v)
    judged env = (env, eval env a, eval env b)
    best = maximumBy (comparing gap) (map judged (map dpInputs points ++ places (500 :: Int) (mkSeed 1)))
    places 0 _ = []
    places k s = let (env, s') = draw ranges s in env : places (k - 1) s'
    draw [] s = ([], s)
    draw ((n, low, high) : rest) s =
      let (v, s1) = nextRange low high s
          (more, s2) = draw rest s1
      in ((n, v) : more, s2)

renderVersus :: Versus -> [String]
renderVersus v =
  [ ""
  , "Your formula against the one found:"
  , "  yours : " ++ pretty (vsOther v)
  , "  found : " ++ pretty (vsFound v)
  , "  relation       " ++ equivalenceName (vsLevel v)
  , "  training rmse  yours " ++ fixed (vsOtherError v) ++ ", found " ++ fixed (vsFoundError v)
  ]
  ++ [ "  holdout rmse   yours " ++ fixed o ++ ", found " ++ fixed f
     | Just o <- [vsOtherHoldout v], Just f <- [vsFoundHoldout v] ]
  ++ [ "  yours is undefined on " ++ showFFloat (Just 1) (100 * vsOtherUndefined v) "% of rows"
     | vsOtherUndefined v > 0 ]
  ++ [ "  evidence       " ++ verdict | vsLevel v > SameValues ]
  ++ [ "  they differ most, within the data's range, at " ++ place env
         ++ ": yours gives " ++ showConstant o ++ ", found gives " ++ showConstant f
         ++ ". A measurement there tells them apart best."
     | Just (env, f, o) <- [vsDecisive v] ]
  where
    fixed x = showFFloat (Just 6) x ""
    place env = intercalate ", " [ n ++ " = " ++ showConstant x | (n, x) <- env ]
    verdict
      | abs (vsEvidence v) < 1 = "about even"
      | vsEvidence v > 0 = strength ++ " for the one found"
      | otherwise = strength ++ " for yours"
    strength
      | abs (vsEvidence v) < 3 = "weak"
      | abs (vsEvidence v) < 7 = "strong"
      | otherwise = "very strong"

versusJson :: Versus -> JsonValue
versusJson v = JObj
  [ ("formula", JStr (pretty (vsOther v)))
  , ("relation", JStr (equivalenceName (vsLevel v)))
  , ("training_rmse", JNum (vsOtherError v))
  , ("found_training_rmse", JNum (vsFoundError v))
  , ("holdout_rmse", maybe JNull JNum (vsOtherHoldout v))
  , ("found_holdout_rmse", maybe JNull JNum (vsFoundHoldout v))
  , ("log_odds_for_found", JNum (vsEvidence v))
  , ("undefined_share", JNum (vsOtherUndefined v))
  , ("decisive", maybe JNull place (vsDecisive v))
  ]
  where
    place (env, f, o) = JObj
      [ ("inputs", JObj [(n, JNum x) | (n, x) <- env]), ("formula", JNum o), ("found", JNum f) ]
