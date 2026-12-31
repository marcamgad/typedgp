-- | A search with a time limit (W29): the limit is kept on a large table, and
-- on a small one the answer is that of the search without one.
module TimedSpec (tests) where

import GHC.Clock (getMonotonicTime)

import TypedGP.Config
import TypedGP.Data.Dataset
import TypedGP.Evolution
import TypedGP.Fitness (errorOf)
import TypedGP.Random (mkSeed)
import TypedGP.Timed

tests :: IO [(String, Bool)]
tests = do
  start <- getMonotonicTime
  large <- timedSearch 12 defaultConfig (table 10000) Nothing (mkSeed 1)
  mid <- getMonotonicTime
  tiny <- timedSearch 0.05 defaultConfig (table 10000) Nothing (mkSeed 1)
  end <- getMonotonicTime
  small <- timedSearch 100 defaultConfig (table 60) Nothing (mkSeed 1)
  let plain = evolve defaultConfig (table 60) (mkSeed 1)
      found r = case r of { Right (Just t) -> Just (timedResult t); _ -> Nothing }
  pure
    [ ("10,000 rows end inside the limit of 12 seconds", mid - start < 13.5)
    , ("with a formula that fits all of them", maybe False (\r -> errorOf RMSE (table 10000) (erBestSimplified r) < 0.1 && erTrainingSize r == 10000) (found large))
    , ("a limit too short for anything is kept, too", end - mid < 2)
    , ("and gives no formula, or a formula, but no error", either (const False) (const True) tiny)
    , ("a small table has the answer it has without a limit", fmap erBestSimplified (found small) == either (const Nothing) (Just . erBestSimplified) plain)
    , ("and says that the search was complete", either (const False) (maybe False timedComplete) small)
    , ("few rows first, then more, then all", map rowSteps [60, 1000, 10000] == [[60], [100, 500, 1000], [100, 500, 2500, 10000]])
    ]
  where
    table n = fst (sampleDataset ["x", "y", "z"] (-3, 3) n (\e -> let v k = maybe 0 id (lookup k e) in 2 * v "x" * v "y" + sin (v "z")) (mkSeed 7))
