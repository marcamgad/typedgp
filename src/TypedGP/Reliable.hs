-- | Is there a law in the table at all?
--
-- The search always ends with some formula. On a random walk, or on noise with a
-- few enormous values, that formula describes this one table and nothing else.
-- Two signs give it away, and neither is used by the search:
--
--   * __Dependent rows.__ In the order of the table, or of an input, what the
--     formula leaves over moves slowly, and the formula does not explain the
--     steps from row to row. Then the rows are not separate witnesses.
--   * __A few rows carry it.__ Without the twentieth of the rows that lie
--     furthest out, the formula is hardly better than one number.
--
-- This is a verdict on a finished formula. It changes no formula, and silence is
-- no proof that a law is there.
module TypedGP.Reliable
  ( doubts
  ) where

import Data.List (sort, sortOn)

import TypedGP.Columns (predictions)
import TypedGP.Data.Dataset 
  (Dataset, datasetColumn, datasetPoints, datasetSize, datasetTargets, datasetVariables, withPoints)
import TypedGP.Expr (Expr (..), flatten)
import TypedGP.Vector (toList)

-- | The reasons not to rely on this formula; none if nothing speaks against it.
-- The rows should be in the order in which they were measured. Of a very large
-- table the first 5,000 are looked at.
doubts :: Dataset -> Expr -> [String]
doubts table formula
  | n < 20 || scatter <= 0 || total left <= 1.0e-3 * scatter = []
  | null [ () | Var _ <- flatten formula ] = [ "No formula that uses an input is worth its length: the inputs explain nothing." ]
  | otherwise =
      [ "The rows depend on each other: in the order of " ++ name ++ ", what the formula leaves over moves slowly, and the formula does not explain the steps from one row to the next. A random walk looks like this."
      | (name, _) <- take 1 [ o | o <- orders, creeping (snd o) ] ]
      ++ [ "A few rows carry the formula: without the twentieth of them that lies furthest out, it is hardly better than one number."
         | evidence < 15 ]
  where
    ds | datasetSize table > 5000 = withPoints table (take 5000 (datasetPoints table))
       | otherwise = table
    ys = toList (datasetTargets ds)
    left = zipWith (-) ys (toList (predictions ds formula))
    n = length ys
    total = sum . map abs
    middle vs = case drop (length vs `div` 2) (sort vs) of { (v : _) -> v; [] -> 0 }
    scatter = let m = middle ys in total (map (subtract m) ys)

    orders = ("the table", [0 .. fromIntegral n - 1])
      : [ (v, toList c) | v <- datasetVariables ds, Just c <- [datasetColumn v ds] ]

    -- Neighbours in this order leave over nearly the same, which rows on their
    -- own do by chance once in thousands of tables.
    creeping key =
      let along vs = map snd (sortOn fst (zip key vs))
          es = along left
          mean = sum es / fromIntegral n
          centred = map (subtract mean) es
          squares = sum . map (\v -> v * v)
          steps vs = zipWith (-) (drop 1 vs) vs
          likeness = sum (zipWith (*) centred (drop 1 centred)) / max 1.0e-300 (squares centred)
          explained = 1 - squares (steps es) / max 1.0e-300 (squares (steps (along ys)))
      in likeness * sqrt (fromIntegral n) > 3.5 && explained < 0.4

    evidence =
      let m = middle ys
          kept = take (n - n `div` 20) (sortOn (\(y, _) -> abs (y - m)) (zip ys left))
          inner = map fst kept
          c = middle inner
      in 2 * fromIntegral (length kept) * log (total (map (subtract c) inner) / max 1.0e-300 (total (map snd kept)))
