{-# LANGUAGE BangPatterns #-}
{-# LANGUAGE CPP #-}

-- | Scoring an expression against a dataset.
--
-- __Lower is better__ everywhere in this package. Selection, elitism and
-- the early-stopping check all assume it, so an accuracy-style score would
-- have to be negated here rather than special-cased downstream.
--
-- Fitness is @error + parsimony * size + domainPenalty * invalidFraction@.
-- Splitting those contributions into separate fields of 'Fitness' rather
-- than returning a bare 'Double' means the CLI can report "this formula has
-- RMSE 0.03 and is being charged 0.04 for its size" — which is the
-- difference between a tuning signal and a mystery number.
--
-- The domain term is weighted zero by default, so unless it is switched on
-- fitness is the same two-part sum it has always been.
module TypedGP.Fitness
  ( Fitness (..)
  , evaluateFitness
  , errorOf
  , scaledErrorOf
  , scaledPredictions
  , scalingLine
  , caseErrors
  , scaledCaseErrors
  , caseLoss
  , huberThresholdFor
  , predict
  , badFitness
  , invalidShare
  , undefinedShare
  , descriptionLength
  ) where

-- base 4.20 (GHC 9.10) moved foldl' into the Prelude. Before that it must
-- be imported; from that release on, importing it is a redundant import,
-- which -Werror rejects. The conditional satisfies both, which is what
-- lets the package build on GHC 9.4 through 9.10+ with no warnings on
-- either side of the split.
--
-- CPP is a language extension, not a package dependency, so this does not
-- touch the base-only constraint.
#if !MIN_VERSION_base(4,20,0)
import Data.List (foldl')
#endif

import TypedGP.Config (Config (..), ErrorMetric (..))
import TypedGP.Columns (predictions)
import TypedGP.Data.Dataset
  ( DataPoint (..)
  , Dataset
  , datasetPoints
  , datasetSize
  , datasetTargetSpread
  , datasetTargets
  )
import TypedGP.Eval (eval, evalDomain, isValid, magnitudeCap, sanitize)
import TypedGP.Expr (Expr (..), childrenOf, countNodes, flatten)
import TypedGP.LeastSquares (Line (..), fitLine, fitLineRobust, withinCancellation)
import TypedGP.Vector (Vec, foldVec2, mapVec, zipVec)
import qualified TypedGP.Vector as Vector

-- | A scored individual's fitness, decomposed.
data Fitness = Fitness
  { fitError :: !Double
    -- ^ Raw prediction error under 'cfgErrorMetric'.
  , fitPenalty :: !Double
    -- ^ Size penalty: @cfgParsimony * countNodes@.
  , fitDomainPenalty :: !Double
    -- ^ Domain penalty: @cfgDomainPenalty * fitInvalidFraction@.
  , fitInvalidFraction :: !Double
    -- ^ Share of training points on which the expression left its
    -- mathematical domain — divided by zero, took a log of a negative,
    -- saturated, and so on.
    --
    -- __Reads @0@ when 'cfgDomainPenalty' is @0@__, which is the default,
    -- because the traversal that would compute it is skipped entirely
    -- there. That is a deliberate cost decision rather than an oversight
    -- (see 'invalidFractionOf'), but it does mean this is not a free
    -- diagnostic: reading it requires paying for it.
  , fitTotal :: !Double
    -- ^ @fitError + fitPenalty + fitDomainPenalty@. The value selection
    -- actually compares. Under 'cfgRelativeFitness' the error enters this
    -- sum as a multiple of the targets' spread; 'fitError' itself is always
    -- in the target's own units.
  } deriving (Eq, Show)

-- | The score given to an individual that cannot be scored at all.
--
-- Pinned to 'magnitudeCap' rather than to @1/0@ so that it stays finite
-- and comparable: an infinity here would make @mean fitness@ statistics
-- infinite for the whole generation.
badFitness :: Double
badFitness = magnitudeCap

-- | Score an expression. Total, and guaranteed to return finite fields —
-- 'TypedGP.Eval.eval' cannot produce @NaN@, and the aggregation below is
-- re-sanitised on the way out.
evaluateFitness :: Config -> Dataset -> Expr -> Fitness
evaluateFitness cfg ds expr =
  let err = scaledErrorOf cfg ds expr
      penalty = sanitize (cfgParsimony cfg * fromIntegral (countNodes expr))
      invalid = invalidFractionOf cfg ds expr
      domainPenalty = sanitize (cfgDomainPenalty cfg * invalid)
      total = sanitize (relativeError cfg ds err + penalty + domainPenalty)
  in Fitness
       { fitError = err
       , fitPenalty = penalty
       , fitDomainPenalty = domainPenalty
       , fitInvalidFraction = invalid
       , fitTotal = total
       }

-- | The best intercept and slope to put around a formula's output.
--
-- Closed form for the squared metrics. For the robust ones the line
-- minimises absolute error, so that outliers cannot get in through it.
scalingLine :: Config -> Dataset -> Expr -> Line
scalingLine cfg ds expr = lineThrough cfg ds (predictions ds expr)

lineThrough :: Config -> Dataset -> Vec -> Line
lineThrough cfg ds column
  | withinCancellation (cfgMaxCancellation cfg) targets [column] [lineSlope line] = line
  -- The best line for a column that does not vary: the middle of the target.
  | otherwise = through (mapVec (const 0) column)
  where
    line = through column
    targets = datasetTargets ds
    through v = case cfgErrorMetric cfg of
      RMSE -> fitLine v targets
      MSE  -> fitLine v targets
      _    -> fitLineRobust (datasetTargetSpread ds) v targets

-- | What the search considers a formula to predict: its own output, or
-- under 'cfgLinearScaling' that output through its best line.
scaledPredictions :: Config -> Dataset -> Expr -> Vec
scaledPredictions cfg ds expr
  | cfgLinearScaling cfg =
      let column = predictions ds expr
          Line a b = lineThrough cfg ds column
      in mapVec (\v -> sanitize (a + b * v)) column
  | otherwise = predictions ds expr

-- | 'errorOf', of what 'scaledPredictions' predicts.
scaledErrorOf :: Config -> Dataset -> Expr -> Double
scaledErrorOf cfg ds expr = errorOfPredictions (cfgErrorMetric cfg) ds (scaledPredictions cfg ds expr)

-- | An error as a multiple of the targets' spread, so that 0.05 means the
-- same thing whether the target is in metres or in microns, and the size
-- penalty is weighed against something of a fixed scale.
--
-- The worst score stays the worst score: dividing it by a large spread
-- would turn "cannot be evaluated" into "fits well".
relativeError :: Config -> Dataset -> Double -> Double
relativeError cfg ds err
  | not (cfgRelativeFitness cfg) = err
  | err >= badFitness            = badFitness
  | datasetTargetSpread ds <= 0  = err
  | otherwise = case cfgErrorMetric cfg of
      RMSE    -> err / datasetTargetSpread ds
      MAE     -> err / datasetTargetSpread ds
      MSE     -> err / datasetTargetSpread ds / datasetTargetSpread ds
      Huber _ -> err / datasetTargetSpread ds / datasetTargetSpread ds

-- | Share of training points on which @expr@ left its mathematical domain.
--
-- __Short-circuits to @0@ at zero weight, and that is load-bearing.__ The
-- domain traversal is a second pass over every point of every individual of
-- every generation; running it to multiply the answer by zero would put a
-- permanent cost on the engine's hot loop in exchange for nothing. Skipping
-- it is also what keeps every Phase 1 and Phase 2 benchmark number
-- reproducible bit-for-bit rather than merely close, since the default
-- weight is zero and the default path is therefore untouched.
invalidFractionOf :: Config -> Dataset -> Expr -> Double
invalidFractionOf cfg ds expr
  | cfgDomainPenalty cfg <= 0.0 = 0.0
  | otherwise = invalidShare ds expr

-- | How many nats it takes to write down a formula and then the data given
-- the formula, doubled (so that it reads like BIC). Lower is better.
--
-- The size penalty used during the search charges the same for a node
-- whether there are thirty noisy rows or three thousand clean ones. That is
-- fine for steering a search and wrong for deciding whether a term is real.
-- Here a term has to shrink the unexplained error by a factor that depends
-- on how much data vouches for it: each node costs the choice of one symbol
-- among about nine, each constant half the logarithm of the row count.
--
-- Error below a ten-millionth of the targets' spread counts as zero, so
-- that exact formulas compete on simplicity and not on rounding dust.
descriptionLength :: Config -> Dataset -> Expr -> Double
descriptionLength cfg ds expr = misfit + 2 * log 9 * nodes + constants * log rows
  where
    rows = fromIntegral (max 1 (datasetSize ds)) :: Double
    nodes = fromIntegral (countNodes expr)
    constants = fromIntegral (length [() | Const _ <- flatten expr])
    err = scaledErrorOf cfg ds expr
    unit = if datasetTargetSpread ds > 0 then datasetTargetSpread ds else 1
    misfit = case cfgErrorMetric cfg of
      RMSE    -> 2 * rows * log (max 1.0e-7 (err / unit))
      MAE     -> 2 * rows * log (max 1.0e-7 (err / unit))
      MSE     -> rows * log (max 1.0e-14 (err / unit / unit))
      Huber _ -> rows * log (max 1.0e-14 (err / unit / unit))

-- | Share of rows on which a formula leaves its mathematical domain,
-- whatever the penalty is set to.
invalidShare :: Dataset -> Expr -> Double
invalidShare ds expr = case datasetPoints ds of
  [] -> 0.0
  points ->
    let count :: Int -> DataPoint -> Int
        count !acc p =
          if isValid (evalDomain (dpInputs p) expr) then acc else acc + 1
        bad = foldl' count 0 points
    in fromIntegral bad / fromIntegral (length points)

-- | Share of rows on which the formula, read as ordinary mathematics, is
-- undefined. Stricter than 'invalidShare': this engine's square root of a
-- negative number is the root of its magnitude, which it counts as defined,
-- but that is not what @sqrt(...)@ says on paper.
undefinedShare :: Dataset -> Expr -> Double
undefinedShare ds expr = case datasetPoints ds of
  [] -> 0.0
  points -> fromIntegral (length (filter broken points)) / fromIntegral (length points)
  where
    broken p = not (isValid (evalDomain (dpInputs p) expr)) || negativeRoot (dpInputs p) expr
    negativeRoot env e = case e of
      Sum {} -> False
      Sqrt a -> eval env a < 0 || negativeRoot env a
      _      -> any (negativeRoot env) (childrenOf e)

-- | Aggregate prediction error over a dataset.
--
-- An empty dataset scores 'badFitness' rather than dividing by zero: with
-- no evidence, no expression can be preferred to another, and returning
-- the worst possible score keeps the run from silently "converging" on the
-- first random tree.
errorOf :: ErrorMetric -> Dataset -> Expr -> Double
errorOf metric ds expr = errorOfPredictions metric ds (predictions ds expr)

errorOfPredictions :: ErrorMetric -> Dataset -> Vec -> Double
errorOfPredictions metric ds predicted
  | rows == 0 = badFitness
  | otherwise =
      let summed = foldVec2
            (\running value target -> running + contribution (value - target))
            0.0 predicted (datasetTargets ds)
          outcome = finish (summed / fromIntegral rows)
      -- NaN is the worst score, never the best. 'sanitize' maps it to 0,
      -- which is right for a value inside a formula and exactly wrong for an
      -- error. 'mkDataset' refuses the data that used to cause this; this
      -- line keeps the failure impossible for any other route.
      in if isNaN outcome then badFitness else sanitize outcome
 where
  rows :: Int
  rows = datasetSize ds

  contribution :: Double -> Double
  contribution = caseLoss metric huberThreshold

  huberThreshold :: Double
  huberThreshold = huberThresholdFor metric ds

  finish :: Double -> Double
  finish mean = case metric of
    RMSE -> sqrt (abs mean)  -- abs is belt-and-braces; a mean of squares is >= 0
    MSE  -> mean
    MAE  -> mean
    -- Reported as mean Huber loss, on its own scale rather than rescaled
    -- to look like an RMSE. Rescaling would make the number comparable at
    -- a glance and wrong in the tail, where the loss is deliberately no
    -- longer quadratic.
    Huber _ -> mean

-- | The loss a single residual contributes, under a metric and a
-- pre-resolved Huber threshold.
--
-- Factored out so that 'errorOf' and 'caseErrors' share the definition of
-- what a case costs. They differ only in how they traverse — 'errorOf'
-- folds strictly because it is the engine's hot path and must not allocate
-- an intermediate list per individual per generation, while 'caseErrors'
-- must produce that list because per-case errors are exactly what it is
-- for. Sharing the traversal instead of the loss would trade a correctness
-- risk for an allocation, which is the wrong way round.
caseLoss :: ErrorMetric -> Double -> Double -> Double
caseLoss metric threshold residual = case metric of
  RMSE -> residual * residual
  MSE  -> residual * residual
  MAE  -> abs residual
  -- Quadratic inside the threshold, linear outside it. The two pieces
  -- meet in both value and slope at |r| = threshold, which is what makes
  -- the loss smooth there and keeps the optimiser from seeing a kink.
  Huber _ ->
    let magnitude = abs residual
    in if magnitude <= threshold
         then 0.5 * residual * residual
         else threshold * (magnitude - 0.5 * threshold)

-- | Resolve the Huber threshold for a metric and dataset.
--
-- Returns the floor for every non-Huber metric, where it is unused. The
-- floor also keeps a degenerate constant-target dataset from collapsing
-- the threshold to zero, which would silently turn Huber into plain
-- absolute error.
huberThresholdFor :: ErrorMetric -> Dataset -> Double
huberThresholdFor metric ds = case metric of
  Huber multiple -> max huberFloor (multiple * datasetTargetSpread ds)
  _              -> huberFloor

-- | The error contributed by each individual training case, in dataset
-- order.
--
-- The per-case view that ε-lexicase selection needs. Aggregating this list
-- reproduces 'errorOf' up to the metric's final transformation, which is
-- the property that keeps the two definitions honest — 'FitnessSpec'
-- asserts it directly.
caseErrors :: ErrorMetric -> Dataset -> Expr -> [Double]
caseErrors metric ds expr = caseErrorsOf metric ds (predictions ds expr)

-- | 'caseErrors', of what 'scaledPredictions' predicts.
scaledCaseErrors :: Config -> Dataset -> Expr -> [Double]
scaledCaseErrors cfg ds expr = caseErrorsOf (cfgErrorMetric cfg) ds (scaledPredictions cfg ds expr)

caseErrorsOf :: ErrorMetric -> Dataset -> Vec -> [Double]
caseErrorsOf metric ds predicted =
  Vector.toList
    (zipVec (\value target -> caseLoss metric threshold (value - target))
       predicted (datasetTargets ds))
  where
    threshold :: Double
    threshold = huberThresholdFor metric ds

-- | Smallest Huber threshold that will ever be used.
--
-- Guards the degenerate case of a dataset whose targets are all identical,
-- where the spread is zero and an unfloored threshold would silently turn
-- Huber loss into absolute error.
huberFloor :: Double
huberFloor = 1.0e-12

-- | Predicted and actual value for every point, in dataset order.
--
-- Not used by the search; it exists so the CLI can show what a discovered
-- formula actually does, which is how you tell a real fit from a lucky
-- fitness number.
predict :: Dataset -> Expr -> [(Double, Double)]
predict ds expr =
  [ (eval (dpInputs point) expr, dpTarget point)
  | point <- datasetPoints ds
  ]
