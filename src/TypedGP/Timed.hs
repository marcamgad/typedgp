-- | A search that ends in time, whatever the size of the table.
--
-- The search as it is looks at every row again and again, so its time grows with
-- the rows, and it has no clock. Here it is run on a few rows, then on more, and
-- last on all of them, until the time is over. Each run is the ordinary search,
-- unchanged. What it finds is judged on all rows, and the best is kept. So there
-- is an answer early, and it can only get better.
--
-- A search that is stopped by a clock can end elsewhere on another computer. The
-- result says so. A table small enough for one run that ends in time has the
-- same answer as without a limit.
module TypedGP.Timed
  ( Timed (..)
  , timedSearch
  , rowSteps
  ) where

import Control.Exception (evaluate)
import Data.IORef (modifyIORef', newIORef, readIORef, writeIORef)
import Data.List (sortOn)
import GHC.Clock (getMonotonicTime)
import System.Timeout (timeout)

import TypedGP.Config (Config (..))
import TypedGP.Data.Dataset
import TypedGP.Evolution
import TypedGP.Fitness (Fitness (..), errorOf, evaluateFitness)
import TypedGP.Population (Individual (..))
import TypedGP.Random (Seed, nextInt)
import TypedGP.Solve (present, solveConstants)

data Timed = Timed
  { timedResult :: EvolutionResult
    -- ^ The best, with its errors on all rows.
  , timedRows :: Int
    -- ^ The rows it was found on.
  , timedComplete :: Bool
    -- ^ The search on all rows ended by itself.
  }

-- | The sizes of the runs for a table of so many rows.
rowSteps :: Int -> [Int]
rowSteps n = [ k | k <- [100, 500, 2500], 2 * k <= n ] ++ [n]

-- | Search for at most this many seconds. 'Right Nothing' if they were not
-- enough for any answer.
timedSearch :: Double -> Config -> Dataset -> Maybe Dataset -> Seed -> IO (Either String (Maybe Timed))
timedSearch seconds cfg training holdout seed = do
  begun <- getMonotonicTime
  best <- newIORef Nothing
  -- A little is kept back to finish.
  let end = begun + max (0.8 * seconds) (seconds - 3)
      left = subtract <$> getMonotonicTime <*> pure end
      go [] = pure (Right ())
      go (k : more) = do
        spare <- left
        champion <- newIORef Nothing
        r <- if spare <= 0 then pure Nothing else timeout (micro spare) (do
          let rows = if k == datasetSize training then training else someRows k
          outcome <- evolveIOOn cfg rows holdout (StartFresh seed) (\stats _ -> modifyIORef' champion (Just . keep stats))
          case outcome of
            Left why -> pure (Left why)
            Right result -> do
              let done = if k == datasetSize training then result else onAll result (erBestSimplified result)
              _ <- evaluate (length (show done { erHistory = [] }))
              pure (Right (k, done)))
        case r of
          Just (Left why) -> pure (Left why)
          Just (Right (rows, done)) -> modifyIORef' best (Just . better (rows, done)) >> go more
          -- Out of time: the best formula of the run that was stopped can
          -- still be better than the one before.
          Nothing -> do
            partial <- readIORef champion
            before <- readIORef best
            case (before, partial) of
              (_, Just stats) -> do
                let begunWith = maybe (firstOf stats) snd before
                now <- timeout (micro (0.4 * (seconds - (end - begun)))) (do
                  let new = onAll begunWith (gsBestSimplified stats)
                  _ <- evaluate (length (show new { erHistory = [] }))
                  pure new)
                maybe (pure ()) (\new -> writeIORef best (Just (better (k, new) before))) now
              _ -> pure ()
            pure (Right ())
  ended <- go (rowSteps (datasetSize training))
  found <- readIORef best
  spare <- left
  pure (case ended of
    Left why -> Left why
    Right () -> Right (fmap (\(rows, done) -> Timed done rows (spare > 0 && rows == datasetSize training)) found))
  where
    micro s = max 1 (ceiling (1000000 * s)) :: Int
    keep stats old = case old of
      Just o | gsBestFitness o <= gsBestFitness stats -> o
      _ -> stats
    better new old = case old of
      Just o | score o <= score new -> o
      _ -> new
    score (_, r) = fitTotal (indFitness (erBest r))
    -- What is known of a first run that was stopped.
    firstOf stats = EvolutionResult
      { erBest = gsBest stats, erBestSimplified = gsBestSimplified stats, erHistory = []
      , erGenerationsRun = gsGeneration stats, erFinalSeed = gsSeed stats, erTargetReached = False
      , erTrainingSize = datasetSize training, erHoldoutSize = maybe 0 datasetSize holdout, erHoldoutError = Nothing
      , erWarnings = [], erConstants = Nothing, erParetoFront = [] }
    -- The formula with its constants solved again on all rows, if that helps.
    onAll result formula =
      let again = present cfg training (solveConstants cfg 2 training formula)
          errorHere = errorOf (cfgErrorMetric cfg) training
          chosen = if errorHere again <= errorHere formula then again else formula
          fit = evaluateFitness cfg training chosen
      in result
           { erBest = (erBest result) { indExpr = chosen, indFitness = fit }
           , erBestSimplified = chosen
           , erTargetReached = fitTotal fit <= cfgTargetFitness cfg
           , erTrainingSize = datasetSize training
           , erHoldoutError = fmap (\h -> errorOf (cfgErrorMetric cfg) h chosen) holdout
           }
    -- Rows drawn with the seed, in their old order.
    someRows k = withPoints training (map snd (sortOn fst (take k (map snd (sortOn fst (keys seed (zip [0 :: Int ..] (datasetPoints training))))))))
    keys _ [] = []
    keys s (p : ps) = let (r, s') = nextInt maxBound s in (r, p) : keys s' ps
