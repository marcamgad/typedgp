-- | What the data say about a formula's constants.
--
-- A fit to noisy data returns @0.9907 * x1 * x2 + 0.0025@. Is that @x1 * x2@?
-- The number of digits printed does not say. This module works out how
-- precisely each constant is known, and which simple values fit as well.
--
-- __Precision.__ Near the best fit the error is a paraboloid in the constants,
-- and its curvature gives their covariance: @s^2 (J'J)^-1@, with @J@ the
-- change of the predictions with each constant. This is the standard
-- approximation for nonlinear regression. It assumes independent errors of
-- one size, and it speaks only about __this__ formula: if the structure is
-- wrong, the intervals are narrow and mean nothing.
--
-- __Simple values.__ That an interval contains a simple number proves little,
-- since a wide interval always does. So simplicity is judged by odds. Suppose
-- the constant is either a fraction with a small denominator or an arbitrary
-- number, and both are equally likely beforehand. A fit at distance @t@
-- standard errors from a fraction then favours it over an arbitrary number by
--
-- > share * exp (-t^2 / 2) / (sqrt (2 pi) * standard error)
--
-- where the share is what that fraction has of the belief in simple numbers,
-- per unit: most for whole numbers, least for tenths. A constant known to
-- within 0.01 that lands on 3 is probably 3. One known to within 1 lands near
-- a whole number always, and the odds stay below one. For an added constant
-- zero is a candidate too, with the odds of the Bayesian information criterion,
-- @sqrt n * exp (-t^2 / 2)@. The odds reported count all rival simple values
-- as well. Checked against 8000 laws with known constants, they are slightly
-- optimistic: offers at odds of 3 to 9 were right 76% of the time, above 9
-- 93%. Below 3 they were much too generous, so nothing is offered there.
--
-- __Nothing is replaced silently.__ The fitted formula stands as it is; the
-- simplified one is reported next to it, with its odds and its error.
module TypedGP.Constants
  ( ConstantReport (..)
  , Estimate (..)
  , Simplification (..)
  , analyseConstants
  ) where

import Data.List (sortOn)

import TypedGP.Columns (predictions)
import TypedGP.Data.Dataset (Dataset, datasetSize, datasetTargetSpread, datasetTargets)
import TypedGP.Expr (Expr (..), hasBinder)
import TypedGP.LeastSquares (solveSymmetric)
import TypedGP.LocalSearch (constantsOf, withConstants)
import TypedGP.Simplify (simplify)
import TypedGP.Vector (dot, zipVec)

data Estimate = Estimate
  { esValue :: !Double
  , esError :: !(Maybe Double)
    -- ^ Standard error. 'Nothing' if the data do not determine this constant
    -- on its own, because another can make up for any change in it.
  , esLow, esHigh :: !Double
    -- ^ A 95% interval; infinite where there is no standard error.
  } deriving (Eq, Show)

data Simplification = Simplification
  { siFrom, siTo :: !Double
  , siOdds :: !Double
    -- ^ In favour of the simple value, with the other constants free.
  } deriving (Eq, Show)

data ConstantReport = ConstantReport
  { crFormula :: !Expr
    -- ^ The formula the estimates refer to: the one given, term by term.
  , crEstimates :: ![Estimate]
    -- ^ One for each constant that is not already a whole number, in the
    -- order 'constantsOf' lists them.
  , crSimplest :: !Expr
    -- ^ With every simple value the data favour put in, the rest refitted.
  , crSimplifications :: ![Simplification]
    -- ^ In the order they were made. Empty if 'crSimplest' is the original.
  , crError, crSimplestError :: !Double
    -- ^ Root mean square errors.
  } deriving (Eq, Show)

-- | 'Nothing' where the question does not arise: an exact fit, no free
-- constant, or fewer than three rows for each.
analyseConstants :: Dataset -> Expr -> Maybe ConstantReport
analyseConstants ds given
  | hasBinder given || null free || rows < 3 * (length free + 1) = Nothing
  | rms (residual start) <= 1.0e-7 * datasetTargetSpread ds = Nothing
  | otherwise = Just ConstantReport
      { crFormula = build start
      , crEstimates = map estimate (errorsOf start)
      , crSimplest = if null made then build start else simplify (build final)
      , crSimplifications = made
      , crError = rms (residual start)
      , crSimplestError = rms (residual final)
      }
  where
    rows = datasetSize ds
    target = datasetTargets ds

    -- Every constant, whether it is still free, and whether it is added.

    constants = constantsOf given
    added = addedConstants given
    slots0 = [ Slot c (not (isWhole c)) a | (c, a) <- zip constants added ]
    free = filter slotFree slots0
    start = refit slots0
    build slots = withConstants (map slotValue slots) given
    residual slots = zipVec (-) target (predictions ds (build slots))
    rms r = sqrt (dot r r / fromIntegral (max 1 rows))

    (final, made) = simplifyAll start []

    -- The most certain replacement first, then refit and look again: fixing
    -- one constant usually sharpens the others.
    simplifyAll slots done = case sortOn (negate . third) (proposals slots) of
      ((i, simple, odds) : _)
        | odds > 3 ->
            let old = maybe 0 slotValue (nth i slots)
                fixed = [ if j == i then s { slotValue = simple, slotFree = False } else s
                        | (j, s) <- zip [0 ..] slots ]
            in simplifyAll (refit fixed) (done ++ [Simplification old simple odds])
      _ -> (slots, done)
    third (_, _, o) = o

    proposals slots =
      [ best
      | (i, value, Just se) <- errorsOf slots
      , Just slot <- [nth i slots]
      , best : _ <- [sortOn (negate . third) (candidates i slot value se)] ]

    -- Odds of each simple value against everything else: an arbitrary number,
    -- which has weight one, and all the other simple values.
    candidates i slot value se =
      [ (i, v, w / (1 + sum [u | (v', u) <- weighed, v' /= v])) | (v, w) <- weighed ]
      where
        weighed = [ (0, sqrt (fromIntegral rows) * likelihood 0) | slotAdded slot ] ++ fractions
        likelihood v = let t = (value - v) / se in exp (-0.5 * t * t)
        fractions =
          [ (v, share * likelihood v / (sqrt (2 * pi) * se))
          | (q, share) <- denominators, abs value < 1.0e6
          , let n = round (value * fromIntegral q) :: Integer
                v = fromIntegral n / fromIntegral q
          , n /= 0, gcd n q == 1 ]

    -- Free constants with their standard errors.
    errorsOf slots =
      let r = residual slots
          js = jacobian slots
          k = length js
          variance = dot r r / fromIntegral (max 1 (rows - k))
          scales = [ let s = sqrt (dot j j) in if s > 0 then s else 1 | (_, j) <- js ]
          normal = [ [ dot a b / (sa * sb) | ((_, b), sb) <- zip js scales ] | ((_, a), sa) <- zip js scales ]
          indices = [0 .. k - 1]
          diagonal m = do
            column <- solveSymmetric normal [if j == m then 1 else 0 | j <- indices]
            v <- nth m column
            -- A variance blown up a hundred million times over what the
            -- constant would have alone: it is not separately determined.
            if v > 0 && v < 1.0e8 then Just v else Nothing
      in [ (i, maybe 0 slotValue (nth i slots), fmap (\v -> sqrt (variance * v) / s) (diagonal m))
         | (m, (i, _), s) <- zip3 indices js scales ]

    jacobian slots =
      [ (i, zipVec (\up down -> (up - down) / (2 * h)) (at (c + h)) (at (c - h)))
      | (i, s) <- zip [0 :: Int ..] slots, slotFree s
      , let c = slotValue s
            h = 1.0e-5 * (if c == 0 then 1 else abs c)
            at v = predictions ds (build [if j == i then t { slotValue = v } else t | (j, t) <- zip [0 ..] slots]) ]

    -- Damped least squares over the free constants.
    refit slots = go (40 :: Int) 1.0e-3 slots (cost slots)
    cost slots = let r = residual slots in dot r r
    go k damping slots now
      | k <= 0 || damping > 1.0e8 || null js || now <= 0 = slots
      | otherwise = case solveSymmetric system rhs of
          Just step
            | next < now -> if now - next <= 1.0e-12 * now then moved else go (k - 1) (damping / 5) moved next
            where
              moved = shift (zip (map fst js) step)
              next = let c = cost moved in if isNaN c then 1 / 0 else c
          _ -> go (k - 1) (damping * 8) slots now
      where
        js = jacobian slots
        r = residual slots
        system = [ [ dot a b * (if i == j then 1 + damping else 1) + (if i == j then 1.0e-300 else 0)
                   | (j, b) <- js ] | (i, a) <- js ]
        rhs = [ dot a r | (_, a) <- js ]
        shift moves = [ maybe s (\d -> s { slotValue = slotValue s + d }) (lookup i moves)
                      | (i, s) <- zip [0 ..] slots ]

    estimate (_, value, se) = case se of
      Just e  -> Estimate value se (value - quantile * e) (value + quantile * e)
      Nothing -> Estimate value Nothing (-1 / 0) (1 / 0)
    -- Student's t at 97.5%, from its expansion about the normal value.
    quantile = 1.959964 + 2.372272 / freedom + 2.822499 / (freedom * freedom)
    freedom = fromIntegral (max 1 (rows - length free)) :: Double

-- | How believable a denominator is beforehand, spread over the fractions per
-- unit that have it in lowest terms. The shares add up to one.
denominators :: [(Integer, Double)]
denominators = [ (q, share / count) | (q, share, count) <-
  [(1, 0.4, 1), (2, 0.2, 1), (3, 0.1, 2), (4, 0.1, 2), (5, 0.1, 4), (10, 0.1, 4)] ]

data Slot = Slot
  { slotValue :: !Double
  , slotFree :: !Bool
  , slotAdded :: !Bool
  }

isWhole :: Double -> Bool
isWhole c = abs c < 1.0e9 && c == fromIntegral (round c :: Integer)

nth :: Int -> [a] -> Maybe a
nth i xs = case drop i xs of { (x : _) -> Just x; [] -> Nothing }

-- | For each constant, in the order of 'constantsOf': is it a term of its own
-- in a sum? For those zero means \"not there\", which is the simplest value.
addedConstants :: Expr -> [Bool]
addedConstants = go False
  where
    go inSum e = case e of
      Const _ -> [inSum]
      Var _   -> []
      Add a b -> go True a ++ go True b
      Sub a b -> go True a ++ go True b
      Mul a b -> go False a ++ go False b
      Div a b -> go False a ++ go False b
      Pow a b -> go False a ++ go False b
      Sin a   -> go False a
      Cos a   -> go False a
      Exp a   -> go False a
      Log a   -> go False a
      Sqrt a  -> go False a
      Tanh a  -> go False a
      Abs a   -> go False a
      Gamma a -> go False a
      Zeta a  -> go False a
      Sum _ a b c -> go False a ++ go False b ++ go False c
