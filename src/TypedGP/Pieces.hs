-- | Laws that change where an input crosses a threshold.
--
-- A tree of smooth functions can only imitate a corner or a jump, and does it
-- with something steep. Here the rows are split at a threshold, an ordinary law
-- is found by regression on each side, and the two are joined:
--
-- * if they meet, as @max(L, R)@ or @min(L, R)@, which need no threshold;
-- * if not, as a jump, @L@ below and @R@ above.
--
-- No new kind of expression is needed: @max(a, b) = (a + b + |a - b|) / 2@, and
-- a step at @c@ is @(1 + (v - c) / |v - c|) / 2@. So the evaluator, the solver
-- and the checkpoints know nothing about it.
module TypedGP.Pieces
  ( Pieces (..)
  , piecewise
  , joined
  , renderPieces
  ) where

import Data.List (sort, sortOn)

import TypedGP.Canonical (canonicalise)
import TypedGP.Columns (predictions)
import TypedGP.Config (Config (..))
import TypedGP.Data.Dataset (DataPoint (..), Dataset, datasetPoints, datasetSize, datasetTargets, datasetVariables, mkDataset)
import TypedGP.Eval (eval)
import TypedGP.Expr (Expr (..))
import TypedGP.Fitness (descriptionLength)
import TypedGP.LeastSquares (LinearFit (..), fitLinear)
import TypedGP.Links (linked)
import TypedGP.Pretty (pretty)
import TypedGP.Simplify (simplify)
import TypedGP.Solve (roundConstants, solveConstants)
import TypedGP.Vector (toList)

data Pieces = Pieces
  { pcQuantity :: !Expr
    -- ^ What crosses the threshold: an input, or a product or ratio of two.
  , pcThreshold :: !Double
    -- ^ The shortest number in 'pcGap'. The data cannot tell it from any other
    -- number in there.
  , pcGap :: !(Double, Double)
    -- ^ The nearest rows on either side.
  , pcBelow :: !Expr
  , pcAbove :: !Expr
  } deriving (Eq, Show)

-- | Rows a side needs before a law is looked for on it.
smallestSide :: Int
smallestSide = 8

-- | The best few splits, each with every way of joining it that these rows
-- allow.
piecewise :: Config -> Dataset -> [(Pieces, Expr)]
piecewise cfg ds
  | datasetSize ds < 2 * smallestSide + 4 = []
  | otherwise =
      [ (p, e) | (_, v, c) <- take 4 (sortOn (\(s, _, _) -> s) screened)
      , Just p <- [laws v c], e <- joined ds p ++ shared p ]
  where
    plain = cfg { cfgLinearScaling = False, cfgGrowTerms = False }
    points = datasetPoints ds
    valueOf q p = eval (dpInputs p) q
    quantities = map Var inputs ++ [ g (Var a) (Var b) | (i, a) <- zip [1 :: Int ..] inputs, b <- drop i inputs, g <- [Mul, Div] ]
      where inputs = take 6 (datasetVariables ds)

    -- Every threshold is tried with a quadratic on both sides, which is cheap;
    -- only the best are given to the full regression.
    screened =
      [ (roughness below + roughness above, v, c)
      | v <- quantities
      , c <- thresholds (map (valueOf v) points)
      , Just (below, above) <- [divided v c] ]
    thresholds vs =
      let us = distinct (sort vs)
          middles = zipWith (\a b -> (a + b) / 2) us (drop 1 us)
          keep = max 1 (length middles `div` 60)
      in [ m | (i, m) <- zip [0 :: Int ..] middles, i `mod` keep == 0 ]
    distinct xs = case xs of { (a : b : r) | a == b -> distinct (b : r); (a : r) -> a : distinct r; [] -> [] }

    divided v c = case (side (<= c), side (> c)) of
      (Just a, Just b) -> Just (a, b)
      _ -> Nothing
      where side ok = let rows = [ (map snd (dpInputs p), dpTarget p) | p <- points, ok (valueOf v p) ]
                      in if length rows < smallestSide then Nothing
                           else either (const Nothing) Just (mkDataset (datasetVariables ds) rows)

    roughness part = lfSumSquares (fitLinear [ predictions part e | e <- quadratic part ] (datasetTargets part))
    quadratic part =
      let names = take 4 (datasetVariables part)
      in take (datasetSize part `div` 3)
           (map Var names ++ [ Mul (Var a) (Var b) | (i, a) <- zip [0 :: Int ..] names, b <- drop i names ])

    -- The same law on both sides, moved or stretched at the threshold. Fitting
    -- it to all rows at once spares the constants of the second side.
    shared (Pieces q c _ a b) =
      [ simplify (Add (Const c0) (Add (Mul (Const c1) law') (Mul (Const c2) extra)))
      | law' <- [a, b], extra <- [step q c, Mul (step q c) law']
      , let fit = fitLinear [ predictions ds law', predictions ds extra ] (datasetTargets ds)
      , let c0 = lfIntercept fit, [c1, c2] <- [lfCoefficients fit] ]

    laws v c = do
      (below, above) <- divided v c
      a <- law below
      b <- law above
      let gap = (maximum (filter (<= c) (columnAt v)), minimum (filter (> c) (columnAt v)))
      Just (Pieces v (shortest gap) gap a b)
    columnAt v = map (valueOf v) points
    law part =
      let level = lfIntercept (fitLinear [] (datasetTargets part))
          tried = Const level : [ roundConstants plain part (solveConstants plain (cfgSolverSteps cfg) part e) | e <- linked part ]
      in case sortOn fst [ (descriptionLength plain part e, e) | e <- tried ] of
           ((_, e) : _) -> Just e
           [] -> Nothing

-- | 0 below the threshold and 1 above it.
step :: Expr -> Double -> Expr
step q c = Add (Const 0.5) (Div (Mul (Const 0.5) (Sub q (Const c))) (Abs (Sub q (Const c))))

-- | The number with the fewest decimals from the first up to, but not
-- including, the second.
shortest :: (Double, Double) -> Double
shortest (low, high) = case [ x | d <- [-3 .. 12 :: Int], let size = 10 ** fromIntegral d
                                , let x = fromIntegral (floor (low * size) + 1 :: Integer) / size
                                -- Not a rounding error away from a row, which would then be on
                                -- neither side.
                                , x > low + margin, x < high - margin ] of
  (x : _) -> x
  [] -> (low + high) / 2
  where margin = 1.0e-3 * (high - low)

-- | The ways of writing both sides as one formula. The first two only where
-- they pick the right side on every row.
joined :: Dataset -> Pieces -> [Expr]
joined ds (Pieces v c _ a b) =
  [ simplify (canonicalise (half (Add (Add a b) gap)))  | fits (>=) ]
  ++ [ simplify (canonicalise (half (Sub (Add a b) gap))) | fits (<=) ]
  ++ [ simplify (Add a (Mul (simplify (Sub b a)) (step v c))) ]
  where
    half e = Mul (Const 0.5) e
    gap = Abs (simplify (canonicalise (Sub a b)))
    fits better = and [ if x > c then q `better` p else p `better` q
                      | (x, p, q) <- zip3 (toList (predictions ds v)) (toList (predictions ds a)) (toList (predictions ds b)) ]

renderPieces :: Pieces -> [String]
renderPieces p =
  [ "In pieces, before the last refit (the threshold can be anywhere from " ++ pretty (Const (fst (pcGap p))) ++ " to " ++ pretty (Const (snd (pcGap p))) ++ "):"
  , "  if " ++ pretty (pcQuantity p) ++ " > " ++ pretty (Const (pcThreshold p)) ++ "   " ++ pretty (pcAbove p)
  , "  otherwise" ++ replicate (length (pretty (pcQuantity p) ++ pretty (Const (pcThreshold p))) - 2) ' ' ++ "  " ++ pretty (pcBelow p) ]
