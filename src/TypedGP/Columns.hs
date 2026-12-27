-- | Evaluating a formula on every row of a dataset at once.
--
-- 'TypedGP.Eval.eval' walks the tree once per row and finds each variable by
-- comparing strings against an association list. Here the tree is walked
-- once, each node producing a whole column, and a variable is looked up
-- once per occurrence instead of once per occurrence per row.
--
-- __The contract is bit-for-bit equality with 'eval'__, not closeness: every
-- node applies the same protected function in the same order, so switching
-- between them can never change a search. @ColumnsSpec@ checks it on
-- thousands of random formulas, hostile inputs included.
module TypedGP.Columns
  ( Column (..)
  , evalColumn
  , columnVec
  , predictions
  ) where

import TypedGP.Data.Dataset
  (DataPoint (..), Dataset, datasetColumn, datasetPoints, datasetSize)
import TypedGP.Eval
  ( eval
  , protectedDiv
  , protectedExp
  , protectedGamma
  , protectedLog
  , protectedPow
  , protectedSqrt
  , protectedZeta
  , sanitize
  )
import TypedGP.Expr (Expr (..))
import TypedGP.Vector (Vec, fromList, generate, mapVec, zipVec)

-- | One value per row, or one value for all of them.
--
-- Keeping constants scalar means @2 * x@ allocates one column, not two, and
-- a constant subtree costs the same however many rows there are.
data Column
  = Scalar !Double
  | Column !Vec

-- | The formula's value on every row.
predictions :: Dataset -> Expr -> Vec
predictions ds = columnVec (datasetSize ds) . evalColumn ds

columnVec :: Int -> Column -> Vec
columnVec n (Scalar c) = generate n (const c)
columnVec _ (Column v) = v

evalColumn :: Dataset -> Expr -> Column
evalColumn ds = go
  where
    go :: Expr -> Column
    go expr = case expr of
      Const c -> Scalar (sanitize c)
      Var v   -> maybe (Scalar 0.0) Column (datasetColumn v ds)
      Add a b -> binary (\x y -> sanitize (x + y)) (go a) (go b)
      Sub a b -> binary (\x y -> sanitize (x - y)) (go a) (go b)
      Mul a b -> binary (\x y -> sanitize (x * y)) (go a) (go b)
      Div a b -> binary protectedDiv (go a) (go b)
      Pow a b -> binary protectedPow (go a) (go b)
      Sin a   -> unary (sanitize . sin) (go a)
      Cos a   -> unary (sanitize . cos) (go a)
      Exp a   -> unary protectedExp (go a)
      Log a   -> unary protectedLog (go a)
      Sqrt a  -> unary protectedSqrt (go a)
      Tanh a  -> unary (sanitize . tanh) (go a)
      Abs a   -> unary (sanitize . abs) (go a)
      Gamma a -> unary protectedGamma (go a)
      Zeta a  -> unary protectedZeta (go a)
      -- A binder's bounds may differ from row to row, so its body has no
      -- single column shape. Rare, and off by default: row by row is fine.
      Sum {}  -> Column (fromList [eval (dpInputs p) expr | p <- datasetPoints ds])

unary :: (Double -> Double) -> Column -> Column
unary f column = case column of
  Scalar x -> Scalar (f x)
  Column v -> Column (mapVec f v)
{-# INLINE unary #-}

binary :: (Double -> Double -> Double) -> Column -> Column -> Column
binary f left right = case (left, right) of
  (Scalar x, Scalar y) -> Scalar (f x y)
  (Scalar x, Column v) -> Column (mapVec (f x) v)
  (Column v, Scalar y) -> Column (mapVec (\x -> f x y) v)
  (Column v, Column w) -> Column (zipVec f v w)
{-# INLINE binary #-}
