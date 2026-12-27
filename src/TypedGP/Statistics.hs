-- | Comparing two versions of an engine on the same problems.
--
-- The unit is the problem, not the run: ten seeds of one problem are not ten
-- independent observations.
module TypedGP.Statistics
  ( Paired (..)
  , paired
  , signTest
  , holm
  ) where

import Data.List (sort, sortOn)

import TypedGP.Random (Seed, mkSeed, nextInt)
import TypedGP.Vector (fromList, size)
import qualified TypedGP.Vector as V

data Paired = Paired
  { paDifference :: !Double
  , paLow :: !Double
  , paHigh :: !Double
    -- ^ 95% interval of the mean difference, resampling problems.
  , paBetter :: !Int
  , paWorse :: !Int
  , paP :: !Double
    -- ^ Two-sided sign test.
  } deriving (Eq, Show)

-- | Differences, one for each problem.
paired :: [Double] -> Paired
paired [] = Paired 0 0 0 0 0 1
paired ds = Paired (mean ds) (at 0.025) (at 0.975) better worse (signTest better worse)
  where
    better = length (filter (> 1.0e-12) ds)
    worse = length (filter (< -1.0e-12) ds)
    mean xs = sum xs / fromIntegral (max 1 (length xs))
    v = fromList ds
    n = size v
    samples = 5000 :: Int
    means = sort (go samples (mkSeed 1))
    go :: Int -> Seed -> [Double]
    go 0 _ = []
    go k s = let (total, s') = draw n 0 s in total / fromIntegral n : go (k - 1) s'
    draw :: Int -> Double -> Seed -> (Double, Seed)
    draw 0 acc s = (acc, s)
    draw k acc s = let (i, s') = nextInt n s; acc' = acc + maybe 0 id (V.at v i) in acc' `seq` draw (k - 1) acc' s'
    at q = case drop (floor (q * fromIntegral samples :: Double)) means of { (x : _) -> x; [] -> 0 }

-- | The chance of a split at least this uneven if better and worse were equally
-- likely. Ties do not count.
signTest :: Int -> Int -> Double
signTest a b
  | n == 0 = 1
  | otherwise = min 1 (2 * sum [ fromIntegral (choose n k) | k <- [0 .. min a b] ] / 2 ^^ n)
  where
    n = a + b
    choose m k = product [ toInteger (m - k + 1) .. toInteger m ] `div` product [ 1 .. toInteger k ] :: Integer

-- | Holm's correction for having looked at several things, in the given order.
holm :: [Double] -> [Double]
holm ps = map snd (sortOn fst (zip (map fst ordered) (scanl1 max corrected)))
  where
    ordered = sortOn snd (zip [0 :: Int ..] ps)
    m = length ps
    corrected = [ min 1 (fromIntegral (m - k) * p) | (k, (_, p)) <- zip [0 ..] ordered ]
