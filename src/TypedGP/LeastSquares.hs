{-# LANGUAGE BangPatterns #-}

-- | Solving for coefficients instead of searching for them.
--
-- In @a * g(x) + b * h(x) + c@ the numbers @a@, @b@ and @c@ enter linearly,
-- so for squared error their best values have a closed form. Evolution used
-- to look for them by random jitter. This module computes them:
--
--   * 'fitLine' — the slope and intercept that best map one column onto the
--     targets. Cheap enough to run on every formula of every generation.
--   * 'fitLinear' — coefficients for several columns at once, plus an
--     intercept, by orthogonalisation.
--   * 'fitSeparable' — nonlinear parameters by Levenberg-Marquardt, with the
--     linear ones eliminated at every step (variable projection). In
--     @a * sin(w * x + p) + c@ the search is over @w@ and @p@ only.
--
-- Everything is total and deterministic. Degenerate input — constant or
-- collinear columns, too few rows — yields zero coefficients, never NaN.
module TypedGP.LeastSquares
  ( Line (..)
  , fitLine
  , fitLineRobust
  , LinearFit (..)
  , fitLinear
  , fitLinearWeighted
  , SeparableFit (..)
  , fitSeparable
  , withinCancellation
  , solveSymmetric
  ) where

import TypedGP.Vector (Vec, dot, foldVec, foldVec2, mapVec, size, zipVec)

-- | @target ~ intercept + slope * column@.
data Line = Line { lineIntercept :: !Double, lineSlope :: !Double }
  deriving (Eq, Show)

-- | Least-squares line through (column, target).
--
-- A column that is constant to within rounding gets slope 0. Without that
-- test a column whose only variation is floating-point dust would be
-- amplified by a factor of 1e12 into something that fits noise.
fitLine :: Vec -> Vec -> Line
fitLine = fitLineWeighted Nothing

fitLineWeighted :: Maybe Vec -> Vec -> Vec -> Line
fitLineWeighted weights column target
  | n == 0 || not (usable meanX) || not (usable meanY) = Line 0 0
  | not (usable spreadX) || spreadX <= negligible = Line meanY 0
  | not (usable slope) || not (usable intercept) = Line meanY 0
  | otherwise = Line intercept slope
  where
    n = size column
    total = case weights of
      Nothing -> fromIntegral n
      Just w  -> foldVec (+) 0 w
    weighted v = maybe v (zipVec (*) v) weights
    meanX = foldVec (+) 0 (weighted column) / total
    meanY = foldVec (+) 0 (weighted target) / total
    centredX = mapVec (subtract meanX) column
    wx = weighted centredX
    spreadX = dot wx centredX
    covariance = foldVec2 (\ !acc x y -> acc + x * (y - meanY)) 0 wx target
    -- Relative to the column's own magnitude: 1e-24 is (1e-12)^2.
    negligible = 1.0e-24 * total * (meanX * meanX + spreadX / total)
    slope = covariance / spreadX
    intercept = meanY - slope * meanX

usable :: Double -> Bool
usable v = not (isNaN v || isInfinite v)

-- | A line that minimises absolute rather than squared error, by iteratively
-- reweighted least squares.
--
-- For the robust metrics. A plain least-squares line is dragged by outliers,
-- which would reintroduce, through the coefficients, exactly the
-- sensitivity that choosing MAE or Huber is meant to remove. The problem is
-- convex, so the iteration has nowhere wrong to settle; the count is a cost
-- limit. The scale is the targets' spread, and sets the floor below which a
-- residual stops increasing its row's weight.
fitLineRobust :: Double -> Vec -> Vec -> Line
fitLineRobust scale column target = go (12 :: Int) (fitLine column target)
  where
    floorAt = max 1.0e-300 (1.0e-6 * scale)
    go 0 line = line
    go k line@(Line a b)
      | b == 0 && k < 12 = line
      | otherwise =
          let weights = zipVec (\x y -> 1 / max floorAt (abs (y - a - b * x))) column target
          in go (k - 1) (fitLineWeighted (Just weights) column target)

-- | Coefficients for several columns, with an intercept.
data LinearFit = LinearFit
  { lfIntercept :: !Double
  , lfCoefficients :: ![Double]
    -- ^ One per column, in order. Exactly 0 for a column that is constant or
    -- a combination of earlier ones.
  , lfResidual :: !Vec
    -- ^ target - fitted.
  , lfSumSquares :: !Double
  }

-- | Multiple linear regression by modified Gram-Schmidt, orthogonalising
-- each column twice.
--
-- Orthogonalisation rather than the normal equations, because forming
-- @X'X@ squares the condition number, and the columns here (@x@, @x^2@,
-- @x^3@) are routinely badly conditioned. The second pass restores the
-- orthogonality that rounding costs the first.
fitLinear :: [Vec] -> Vec -> LinearFit
fitLinear = fitLinearWeighted Nothing

-- | 'fitLinear' with a weight for each row. The reported residual is scaled
-- by the square roots of the weights, so that its sum of squares is the
-- quantity being minimised.
fitLinearWeighted :: Maybe Vec -> [Vec] -> Vec -> LinearFit
fitLinearWeighted weights columns target = LinearFit
  { lfIntercept = if usable intercept then intercept else meanY
  , lfCoefficients = coefficients
  , lfResidual = residual
  , lfSumSquares = dot residual residual
  }
  where
    n = max 1 (size target)
    total = maybe (fromIntegral n) (max 1.0e-300 . foldVec (+) 0) weights
    meanOf v = foldVec (+) 0 (maybe v (zipVec (*) v) weights) / total
    roots = fmap (mapVec sqrt) weights
    centre m v = case roots of
      Nothing -> mapVec (subtract m) v
      Just w  -> zipVec (\s x -> s * (x - m)) w v
    meanY = meanOf target
    means = map meanOf columns
    centred = zipWith centre means columns

    -- Each basis entry: the orthonormal vector (Nothing if the column added
    -- nothing), and the projections of the column on all earlier ones.
    basis = orthogonalise [] (zip means centred)

    orthogonalise _ [] = []
    orthogonalise done ((m, v) : rest) =
      let (r1, v1) = project done v
          (r2, v2) = project done v1
          before = sqrt (dot v v)
          after = sqrt (dot v2 v2)
          -- Independent only if a visible part survives, measured against
          -- the raw column so that a constant one is caught as well.
          scale = before + abs m * sqrt total
          fresh = usable after && after > 1.0e-10 * scale
          q = if fresh then Just (mapVec (/ after) v2) else Nothing
          entry = (q, zipWith (+) r1 r2, after)
      in entry : orthogonalise (done ++ [q]) rest

    project done v = foldl step ([], v) done
      where
        step (rs, w) Nothing  = (rs ++ [0], w)
        step (rs, w) (Just q) =
          let r = dot q w in (rs ++ [r], zipVec (\a b -> a - r * b) w q)

    centredY = centre meanY target
    (loadings, residual) = project [q | (q, _, _) <- basis] centredY

    -- Back substitution, last column first.
    coefficients = map tame (go (reverse (zip3 [0 ..] basis loadings)) [])
      where
        go [] acc = map snd acc
        go ((j, (q, _, diagonal), load) : earlier) acc =
          let used = sum [ later * entryAt j rs
                         | ((_, rs, _), later) <- zip (drop (j + 1) basis) (map snd acc) ]
              c = maybe 0 (const ((load - used) / diagonal)) q
          in go earlier ((j :: Int, c) : acc)
        entryAt j rs = case drop j rs of
          (r : _) -> r
          []      -> 0
        tame c = if usable c then c else 0

    intercept = meanY - sum (zipWith (*) coefficients means)

-- | The result of a separable fit.
data SeparableFit = SeparableFit
  { sfParameters :: ![Double]
  , sfLinear :: !LinearFit
  }

-- | Levenberg-Marquardt on the nonlinear parameters, with the linear
-- coefficients solved exactly inside every evaluation.
--
-- The Jacobian of the projected residual is taken by forward differences.
-- Protected operators make the surface discontinuous in places; a step that
-- does not reduce the error is rejected and the damping raised, so the
-- result is never worse than the start.
--
-- The first argument says which linear fits are acceptable. A step to one
-- that is not is treated as a step that raised the error, which keeps the
-- parameters out of regions where the fit is good only on paper.
fitSeparable
  :: ([Vec] -> LinearFit -> Bool)
  -> Maybe Vec
  -> Int
  -> ([Double] -> [Vec])
  -> Vec
  -> [Double]
  -> SeparableFit
fitSeparable acceptable weights iterations columnsAt target start =
  go (max 0 iterations) 1.0e-3 start (solve start)
  where
    solve ps = fitLinearWeighted weights (columnsAt ps) target
    magnitude = maybe id (zipVec (*)) weights target `dot` target
    floorSS = 1.0e-30 * (1.0e-300 + magnitude)

    go :: Int -> Double -> [Double] -> LinearFit -> SeparableFit
    go k lambda ps fit
      | k <= 0 || null ps || lambda > 1.0e10 || current <= floorSS = done
      | otherwise = case solveSymmetric damped (map negate gradient) of
          Nothing -> go (k - 1) (lambda * 10) ps fit
          Just delta ->
            let ps' = zipWith (+) ps delta
                fit' = solve ps'
                next = lfSumSquares fit'
            in if all usable ps' && usable next && next < current
                    && acceptable (columnsAt ps') fit'
                 then if current - next <= 1.0e-12 * current
                        then SeparableFit ps' fit'
                        else go (k - 1) (max 1.0e-12 (lambda * 0.2)) ps' fit'
                 else go (k - 1) (lambda * 8) ps fit
      where
        done = SeparableFit ps fit
        current = lfSumSquares fit
        residual = lfResidual fit
        jacobian =
          [ column
          | (i, p) <- zip [0 :: Int ..] ps
          , let h = 1.0e-7 * (1 + abs p)
                nudged = [if j == i then q + h else q | (j, q) <- zip [0 ..] ps]
                raw = zipVec (\r1 r0 -> (r1 - r0) / h) (lfResidual (solve nudged)) residual
          , let column = if dot raw raw * (1 + p * p) <= inert then mapVec (const 0) raw else raw
          ]
        -- A parameter the coefficients can absorb (the 5 in 5 / (x + 1)) has
        -- a true derivative of zero and a computed one of rounding noise.
        -- Dividing noise by noise would send it anywhere, and spoil the step
        -- for every other parameter, so it is frozen instead.
        inert = 1.0e-14 * magnitude
        gradient = [dot column residual | column <- jacobian]
        normal = [[dot a b | b <- jacobian] | a <- jacobian]
        damped =
          [ [ if i == j then v * (1 + lambda) + 1.0e-300 else v
            | (j, v) <- zip [0 :: Int ..] row ]
          | (i, row) <- zip [0 ..] normal ]

-- | Is every term at most @limit@ times the size of the target?
--
-- Free coefficients make a trick available that hand-chosen ones do not:
-- @1.3e6 - 1.3e6 * sin(0.002 x + 1.57)@ is a parabola to four digits, made
-- of two numbers that cancel to one part in a hundred thousand. It scores
-- well, says nothing true, and falls apart when its constants are rounded.
-- A sum whose parts dwarf the whole is the signature of all such tricks.
--
-- The intercept needs no check of its own: it can only be large if some term
-- it cancels is.
withinCancellation :: Double -> Vec -> [Vec] -> [Double] -> Bool
withinCancellation limit target columns coefficients =
  and [ c == 0 || abs c * sqrt (dot v v) <= bound | (v, c) <- zip columns coefficients ]
  where
    bound = limit * sqrt (dot target target)

-- | Solve a small dense system by Gaussian elimination with partial
-- pivoting. 'Nothing' if it is singular or produces a non-finite answer.
solveSymmetric :: [[Double]] -> [Double] -> Maybe [Double]
solveSymmetric matrix rhs = do
  triangular <- eliminate (zipWith (\row b -> row ++ [b]) matrix rhs)
  let answer = backSubstitute triangular
  if all usable answer then Just answer else Nothing
  where
    eliminate [] = Just []
    eliminate rows = case pivotFirst rows of
      Just (pivotRow@(p : _), others) | abs p > 0, usable p ->
        (pivotRow :) <$> eliminate
          [ zipWith (\a b -> a - b * (x / p)) xs (drop 1 pivotRow)
          | (x : xs) <- others ]
      _ -> Nothing

    -- The row with the largest leading entry, and the rest.
    pivotFirst rows = case [ (abs x, i) | (i, x : _) <- zip [0 :: Int ..] rows, usable x ] of
      [] -> Nothing
      scored ->
        let (_, best) = maximum scored
        in case splitAt best rows of
             (before, row : after) -> Just (row, before ++ after)
             _                     -> Nothing

    backSubstitute = foldr step []
      where
        step row known = case splitAt 1 row of
          ([p], rest) -> case reverse rest of
            (b : reversedCoefficients) ->
              (b - sum (zipWith (*) (reverse reversedCoefficients) known)) / p : known
            [] -> known
          _ -> known
