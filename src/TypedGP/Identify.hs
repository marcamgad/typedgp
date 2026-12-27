-- | Can these rows determine the constants at all, and each on its own?
--
-- A standard error describes the bottom of the valley in the error surface. If
-- the valley is long and curved, or open at one end, it says too little. So each
-- constant is also moved away from its best value while all the others are fitted
-- again, until the misfit has become implausible: the profile likelihood.
-- Constants that can make up for each other show up as strongly correlated.
module TypedGP.Identify
  ( Identified (..)
  , Profile (..)
  , identify
  , renderIdentified
  ) where

import Numeric (showGFloat)

import TypedGP.Data.Dataset (Dataset, datasetSize, datasetTargetSpread)
import TypedGP.Expr (Expr, hasBinder)
import TypedGP.LeastSquares (solveSymmetric)
import TypedGP.LocalSearch (constantsOf, withConstants)
import TypedGP.Optimise (jacobianOver, levenberg, sumSquares)
import TypedGP.Vector (dot)

data Profile = Profile
  { pfValue :: !Double
  , pfLow :: !(Maybe Double)
    -- ^ 'Nothing': however low it goes, the rest of the formula makes up for it.
  , pfHigh :: !(Maybe Double)
  } deriving (Eq, Show)

data Identified = Identified
  { idFormula :: !Expr
  , idProfiles :: ![Profile]
    -- ^ For the constants that are not whole numbers, in order.
  , idCorrelated :: ![(Double, Double, Double)]
    -- ^ Pairs of constants whose estimates move together, by 0.95 or more.
  } deriving (Eq, Show)

-- | 'Nothing' where the question does not arise: no free constant, too few rows,
-- or an exact fit.
identify :: Dataset -> Expr -> Maybe Identified
identify ds given
  | hasBinder given || count == 0 || count > 8 || rows < 3 * (count + 1) = Nothing
  | sqrt (best / fromIntegral rows) <= 1.0e-7 * datasetTargetSpread ds = Nothing
  | otherwise = Just (Identified (withConstants fitted given) (map profile indices) pairs)
  where
    rows = datasetSize ds
    free = [ c /= fromIntegral (round c :: Integer) | c <- constantsOf given ]
    count = length (filter id free)
    indices = [ i | (i, True) <- zip [0 ..] free ]
    fitted = levenberg 60 ds given free (constantsOf given)
    best = sumSquares ds (withConstants fitted given)
    freedom = fromIntegral (max 1 (rows - count)) :: Double
    variance = best / freedom
    -- Student's t at 97.5%, squared: how far the misfit may rise.
    allowed = let t = 1.959964 + 2.372272 / freedom + 2.822499 / (freedom * freedom) in t * t * variance

    columns = map snd (jacobianOver ds given free fitted)
    lengths = [ max 1.0e-300 (sqrt (dot c c)) | c <- columns ]
    normal = [ [ dot a b / (la * lb) + (if i == j then 1.0e-13 else 0) | (j, b, lb) <- zip3 [0 :: Int ..] columns lengths ] | (i, a, la) <- zip3 [0 :: Int ..] columns lengths ]
    inverse = sequence [ solveSymmetric normal [ if j == k then 1 else 0 | j <- [1 .. count] ] | k <- [1 .. count] ]
    entry m i j = case drop i m of { (r : _) -> case drop j r of { (v : _) -> v; [] -> 0 }; [] -> 0 }
    value i = case drop i fitted of { (v : _) -> v; [] -> 0 }
    pairs = case inverse of
      Nothing -> []
      Just m -> [ (value a, value b, r)
                | (i, a) <- zip [0 ..] indices, (j, b) <- zip [0 ..] indices, i < j
                , let r = entry m i j / sqrt (max 1.0e-300 (entry m i i * entry m j j)), abs r >= 0.95 ]
    -- The step is the error of this constant with the others held still, so it is
    -- never too long.
    profile i = Profile v (edge (-1)) (edge 1)
      where
        v = value i
        still = case lookup i (zip indices lengths) of { Just l -> sqrt allowed / l; Nothing -> abs v }
        excess x = sumSquares ds (withConstants (levenberg 25 ds given [ f && j /= i | (j, f) <- zip [0 ..] free ] [ if j == i then x else c | (j, c) <- zip [0 ..] fitted ]) given) - best
        edge side = outward (12 :: Int) 0 still
          where
            outward 0 _ _ = Nothing
            outward k near far
              | excess (v + side * far) >= allowed = Just (v + side * bisect (14 :: Int) near far)
              | otherwise = outward (k - 1) far (far * 3)
            bisect 0 a b = (a + b) / 2
            bisect k a b = let m = (a + b) / 2 in if excess (v + side * m) >= allowed then bisect (k - 1) a m else bisect (k - 1) m b

renderIdentified :: Identified -> [String]
renderIdentified r =
  [ "  " ++ number (pfValue p) ++ "   " ++ range p | p <- idProfiles r ]
  ++ [ "  " ++ number a ++ " and " ++ number b ++ " make up for each other (correlation " ++ showGFloat (Just 3) c "" ++ "): only a combination of them is well measured."
     | (a, b, c) <- idCorrelated r ]
  where
    range p = case (pfLow p, pfHigh p) of
      (Just a, Just b)   -> "from " ++ number a ++ " to " ++ number b
      (Just a, Nothing)  -> "at least " ++ number a ++ "; these rows set no upper limit"
      (Nothing, Just b)  -> "at most " ++ number b ++ "; these rows set no lower limit"
      (Nothing, Nothing) -> "not determined by these rows"
    number x = showGFloat (Just 4) x ""
