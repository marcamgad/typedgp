-- | Column-at-a-time evaluation must equal 'eval' bit for bit.
module ColumnsSpec (tests) where

import GHC.Float (castDoubleToWord64)

import TypedGP.Columns (predictions)
import TypedGP.Config (Config (..), defaultConfig)
import TypedGP.Data.Dataset (DataPoint (..), Dataset, datasetPoints, datasetSize, mkDataset)
import TypedGP.Eval (eval, sanitize)
import TypedGP.Expr (Expr (..), hasBinder)
import TypedGP.Gen.Grow (rampedHalfAndHalf)
import TypedGP.Random (mkSeed)
import qualified TypedGP.Vector as Vector

-- | Zeros, poles, clamped magnitudes and ordinary values, in combinations.
hostile :: Dataset
hostile = case mkDataset ["x", "y"] [([a, b], 0) | a <- values, b <- values] of
  Right ds -> ds
  Left why -> error why
  where
    values = [0, -0.0, 1, -1, 0.5, -2.5, 3, 1.0e-10, -1.0e-10, 1.0e12, -1.0e12, 170.6, -7.5]

identical :: Expr -> Bool
identical expr =
  map castDoubleToWord64 (Vector.toList (predictions hostile expr))
    == [castDoubleToWord64 (eval (dpInputs p) expr) | p <- datasetPoints hostile]

randomExprs :: Bool -> Int -> [Expr]
randomExprs binders count = fst (rampedHalfAndHalf cfg count (mkSeed 2024))
  where
    cfg = defaultConfig { cfgMaxInitialDepth = 6, cfgEnableBinders = binders }

-- | The definition 'sanitize' had before it was rewritten for speed.
referenceSanitize :: Double -> Double
referenceSanitize x
  | isNaN x = 0
  | isInfinite x = if x > 0 then 1.0e12 else -1.0e12
  | x > 1.0e12 = 1.0e12
  | x < -1.0e12 = -1.0e12
  | otherwise = x

tests :: [(String, Bool)]
tests =
  [ ("the hostile grid is complete", datasetSize hostile == 169)
  , ("2000 random formulas are bit-identical to eval",
      all identical (randomExprs False 2000))
  , ("binder sample actually contains binders",
      any hasBinder (randomExprs True 300))
  , ("random formulas with binders are bit-identical to eval",
      all identical (randomExprs True 300))
  , ("a constant formula fills every row", identical (Const 2.5))
  , ("an unbound variable is 0, as in eval", identical (Var "nowhere"))
  , ("sanitize is bit-identical to its slow definition",
      and [ castDoubleToWord64 (sanitize x) == castDoubleToWord64 (referenceSanitize x)
          | x <- [0, -0.0, 1, -1, 1.0e12, -1.0e12, 1.0000001e12, -1.0000001e12
                 , 1 / 0, -1 / 0, 0 / 0, 5.0e-324] ])
  , ("fromList and toList are inverse",
      Vector.toList (Vector.fromList [3, 1, 2]) == [3, 1, 2])
  , ("an empty vector is fine", Vector.toList (Vector.fromList []) == [])
  , ("a negative length generates nothing", Vector.size (Vector.generate (-3) fromIntegral) == 0)
  , ("indexing outside a vector is Nothing",
      (Vector.at v 3, Vector.at v (-1), Vector.at v 2) == (Nothing, Nothing, Just 2))
  , ("zipping stops at the shorter vector",
      Vector.toList (Vector.zipVec (+) v (Vector.fromList [10, 10])) == [10, 11])
  , ("dot product", Vector.dot v v == 5)
  ]
  where
    v = Vector.generate 3 fromIntegral
