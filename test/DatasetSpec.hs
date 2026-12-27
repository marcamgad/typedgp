-- | Validation and fingerprinting of training data.
--
-- The validation cases exist because of one defect: a @NaN@ target was
-- accepted, the evaluator's NaN guard turned the aggregated error into 0,
-- and every formula therefore scored as perfect.
module DatasetSpec (tests) where

import Data.List (isInfixOf)

import TypedGP.Config (ErrorMetric (..), classicConfig)
import TypedGP.Data.Dataset
  (Dataset, datasetFingerprint, datasetSize, mkDataset, parseDataset, sampleDataset)
import TypedGP.Expr (Expr (..))
import TypedGP.Fitness (Fitness (..), badFitness, errorOf, evaluateFitness)
import TypedGP.Random (mkSeed)

rejects :: String -> Either String a -> Bool
rejects needle result = case result of
  Left message -> needle `isInfixOf` message
  Right _      -> False

printOf :: [String] -> [([Double], Double)] -> Either String Integer
printOf names rows = fmap (toInteger . datasetFingerprint) (mkDataset names rows)

-- | Built through 'sampleDataset', which does not validate, so the fitness
-- function's own guard is exercised rather than the parser's.
nanTargets :: Dataset
nanTargets = fst (sampleDataset ["x"] (0, 1) 10 (const (0 / 0)) (mkSeed 1))

tests :: [(String, Bool)]
tests =
  [ ("a NaN target is refused, naming the row",
      rejects "row 2: the target is NaN" (parseDataset ["x"] "1 2\n3 NaN\n"))
  , ("a NaN input is refused, naming the column",
      rejects "x is NaN" (parseDataset ["x"] "NaN 2\n"))
  , ("an infinite target is refused",
      rejects "Infinity" (parseDataset ["x"] "1 Infinity\n"))
  , ("a negative infinite input is refused",
      rejects "Infinity" (parseDataset ["x"] "-Infinity 1\n"))
  , ("a value the evaluator would clamp is refused",
      rejects "rescale" (parseDataset ["x"] "1 2e12\n"))
  , ("the largest representable magnitude is accepted",
      fmap datasetSize (parseDataset ["x"] "1e12 -1e12\n") == Right 1)
  , ("NaN targets score worst, never best, under every metric",
      and [ errorOf m nanTargets (Var "x") == badFitness
          | m <- [RMSE, MSE, MAE, Huber 0.1] ])
  , ("NaN targets cannot produce a good total fitness",
      fitTotal (evaluateFitness classicConfig nanTargets (Var "x")) >= badFitness)
  , ("equal data has equal fingerprints",
      printOf ["x"] [([1], 2)] == printOf ["x"] [([1], 2)])
  , ("one changed value changes the fingerprint",
      printOf ["x"] [([1], 2)] /= printOf ["x"] [([1], 2.0000000000000004)])
  , ("row order changes the fingerprint",
      printOf ["x"] [([1], 2), ([3], 4)] /= printOf ["x"] [([3], 4), ([1], 2)])
  , ("column names are fingerprinted unambiguously",
      printOf ["ab", "c"] [([1, 1], 2)] /= printOf ["a", "bc"] [([1, 1], 2)])
  ]
