-- | Four ways to fit the constants of a formula, behind one interface, so that
-- they can be compared on the same problems.
--
-- The engine itself uses variable projection ("TypedGP.Solve"): constants that
-- multiply a term are calculated exactly at every step, and only the ones inside
-- functions are searched for. The other three are here because the choice should
-- rest on a measurement. @typedgp-bench --optimisers@ is that measurement.
module TypedGP.Optimise
  ( Method (..)
  , methodName
  , fitWith
  , sumSquares
    -- * Building blocks
  , jacobianOver
  , levenberg
  ) where

import Data.List (sortOn)

import TypedGP.Columns (predictions)
import TypedGP.Config (Config (..), defaultConfig)
import TypedGP.Data.Dataset (Dataset, datasetTargets, datasetVariables)
import TypedGP.Expr (Expr)
import TypedGP.LeastSquares (solveSymmetric)
import TypedGP.LocalSearch (constantsOf, withConstants)
import TypedGP.Random (Seed, nextGaussian)
import TypedGP.Solve (present, solveConstants)
import TypedGP.Vector (Vec, dot, zipVec)

data Method = Projection | Levenberg | Bfgs | CmaEs
  deriving (Eq, Show, Enum, Bounded)

methodName :: Method -> String
methodName m = case m of
  Projection -> "variable projection (the engine's)"
  Levenberg  -> "Levenberg-Marquardt, all constants"
  Bfgs       -> "BFGS"
  CmaEs      -> "CMA-ES"

sumSquares :: Dataset -> Expr -> Double
sumSquares ds e = let c = dot r r in if isNaN c then 1 / 0 else c
  where r = zipVec (-) (datasetTargets ds) (predictions ds e)

-- | Never returns a worse fit than it was given.
fitWith :: Method -> Seed -> Dataset -> Expr -> Expr
fitWith method seed ds start
  | null (constantsOf start) = start
  | sumSquares ds fitted <= sumSquares ds start = fitted
  | otherwise = start
  where
    c0 = constantsOf start
    settings = defaultConfig { cfgVariables = datasetVariables ds, cfgGrowTerms = False, cfgParsimony = 0, cfgMaxDepth = 1000 }
    cost cs = sumSquares ds (withConstants cs start)
    fitted = case method of
      -- Solved formulas come without their outer scale and offset; 'present' puts
      -- them back.
      Projection -> present settings ds (solveConstants settings 60 ds start)
      Levenberg  -> withConstants (levenberg 100 ds start (map (const True) c0) c0) start
      Bfgs       -> withConstants (bfgs cost c0) start
      CmaEs      -> withConstants (cmaes seed cost c0) start

-- | One column for each constant marked free: how the predictions move with it.
jacobianOver :: Dataset -> Expr -> [Bool] -> [Double] -> [(Int, Vec)]
jacobianOver ds e free cs =
  [ (i, zipVec (\u d -> (u - d) / (2 * h)) (at i (c + h)) (at i (c - h)))
  | (i, f, c) <- zip3 [0 ..] free cs, f, let h = 1.0e-5 * (if c == 0 then 1 else abs c) ]
  where at i v = predictions ds (withConstants [ if j == i then v else c | (j, c) <- zip [0 ..] cs ] e)

-- | Damped Gauss-Newton over the constants marked free.
levenberg :: Int -> Dataset -> Expr -> [Bool] -> [Double] -> [Double]
levenberg budget ds e free c0 = go budget 1.0e-3 c0 (cost c0)
  where
    cost cs = sumSquares ds (withConstants cs e)
    go k damping cs now
      | k <= 0 || damping > 1.0e10 || null js || now <= 0 = cs
      | otherwise = case solveSymmetric system rhs of
          Just step
            | next < now -> if now - next <= 1.0e-14 * now then moved else go (k - 1) (damping / 5) moved next
            where moved = [ maybe c (c +) (lookup i (zip (map fst js) step)) | (i, c) <- zip [0 ..] cs ]
                  next = cost moved
          _ -> go (k - 1) (damping * 8) cs now
      where
        js = jacobianOver ds e free cs
        r = zipVec (-) (datasetTargets ds) (predictions ds (withConstants cs e))
        system = [ [ dot a b * (if i == j then 1 + damping else 1) + (if i == j then 1.0e-300 else 0) | (j, b) <- js ] | (i, a) <- js ]
        rhs = [ dot a r | (_, a) <- js ]

inner :: [Double] -> [Double] -> Double
inner a b = sum (zipWith (*) a b)

bfgs :: ([Double] -> Double) -> [Double] -> [Double]
bfgs cost c0 = go (200 :: Int) identity c0 (cost c0) (gradient c0)
  where
    n = length c0
    identity = [ [ if i == j then 1 else 0 | j <- [1 .. n] ] | i <- [1 .. n] ]
    gradient cs = [ (cost (bump i h) - cost (bump i (-h))) / (2 * h)
                  | (i, c) <- zip [0 :: Int ..] cs, let h = 1.0e-6 * max 1.0e-3 (abs c)
                  , let bump j d = [ if k == j then v + d else v | (k, v) <- zip [0 ..] cs ] ]
      where _ = n
    go k h cs now g
      | k <= 0 || not (all finite g) || inner g g <= 1.0e-28 * (1 + now * now) = cs
      | otherwise = case search (40 :: Int) 1 of
          Nothing | h == identity -> cs
                  | otherwise -> go (k - 1) identity cs now g
          Just (next, value) ->
            let g' = gradient next
                s = zipWith (-) next cs
                y = zipWith (-) g' g
                sy = inner s y
            in if now - value <= 1.0e-15 * now then next else go (k - 1) (if sy > 1.0e-300 then update h s y sy else identity) next value g'
      where
        d = [ negate (inner row g) | row <- h ]
        slope = inner d g
        search 0 _ = Nothing
        search left t =
          let next = zipWith (\c u -> c + t * u) cs d
              value = cost next
          in if value <= now + 1.0e-4 * t * slope && value < now then Just (next, value) else search (left - 1) (t / 2.5)
    update h s y sy =
      let hy = [ inner row y | row <- h ]
          k = (1 + inner y hy / sy) / sy
      in [ [ hij + k * si * sj - (hi * sj + si * hj) / sy | (hij, sj, hj) <- zip3 row s hy ] | (row, si, hi) <- zip3 h s hy ]
    finite v = not (isNaN v || isInfinite v)

-- | Evolution with an adapted covariance (Hansen), sampling through a Cholesky
-- factor. Steps start at half the size of each constant.
cmaes :: Seed -> ([Double] -> Double) -> [Double] -> [Double]
cmaes seed0 cost c0 = go (250 :: Int) seed0 zero 0.5 identity zeros zeros (zero, cost c0)
  where
    n = length c0
    dim = fromIntegral n :: Double
    size = [ max 0.1 (abs c) | c <- c0 ]
    real u = zipWith3 (\c s v -> c + s * v) c0 size u
    zero = zeros
    zeros = map (const 0) c0
    identity = [ [ if i == j then 1 else 0 | j <- [1 .. n] ] | i <- [1 .. n] ]
    lambda = 4 + floor (3 * log dim) :: Int
    mu = lambda `div` 2
    raw = [ log (fromIntegral mu + 0.5) - log (fromIntegral i) | i <- [1 .. mu] ] :: [Double]
    weights = map (/ sum raw) raw
    effective = 1 / sum (map (^ (2 :: Int)) weights)
    cs = (effective + 2) / (dim + effective + 5)
    ds = 1 + 2 * max 0 (sqrt ((effective - 1) / (dim + 1)) - 1) + cs
    cc = (4 + effective / dim) / (dim + 4 + 2 * effective / dim)
    c1 = 2 / ((dim + 1.3) ** 2 + effective)
    cmu = min (1 - c1) (2 * (effective - 2 + 1 / effective) / ((dim + 2) ** 2 + effective))
    expected = sqrt dim * (1 - 1 / (4 * dim) + 1 / (21 * dim * dim))
    go k seed mean sigma cov ps pc best@(bestAt, bestCost)
      | k <= 0 || sigma < 1.0e-13 || sigma > 1.0e8 || isNaN sigma = real bestAt
      | otherwise = go (k - 1) seed' mean' sigma' cov' ps' pc' best'
      where
        root = cholesky cov
        (draws, seed') = many lambda seed
        steps = [ (z, [ inner row z | row <- root ]) | z <- draws ]
        ranked = sortOn fst [ (cost (real at), (z, y, at)) | (z, y) <- steps, let at = zipWith (\m v -> m + sigma * v) mean y ]
        parents = zip weights (map snd ranked)
        combine f = foldr (zipWith (+)) zeros [ map (w *) (f p) | (w, p) <- parents ]
        zMean = combine (\(z, _, _) -> z)
        yMean = combine (\(_, y, _) -> y)
        mean' = zipWith (\m y -> m + sigma * y) mean yMean
        ps' = zipWith (\p z -> (1 - cs) * p + sqrt (cs * (2 - cs) * effective) * z) ps zMean
        norm = sqrt (inner ps' ps')
        sigma' = sigma * exp ((cs / ds) * (norm / expected - 1))
        steady = if norm < 2.5 * expected then 1 else 0
        pc' = zipWith (\p y -> (1 - cc) * p + steady * sqrt (cc * (2 - cc) * effective) * y) pc yMean
        cov' = [ [ (1 - c1 - cmu) * v + c1 * pi' * pj + cmu * sum [ w * yi * yj | (w, (_, y, _)) <- parents, (a, yi) <- zip [0 ..] y, a == i, (b, yj) <- zip [0 ..] y, b == j ]
                 | (j, v, pj) <- zip3 [0 :: Int ..] row pc' ] | (i, row, pi') <- zip3 [0 :: Int ..] cov pc' ]
        best' = case ranked of
          ((c, (_, _, at)) : _) | c < bestCost -> (at, c)
          _ -> best
    many 0 s = ([], s)
    many k s = let (z, s1) = vector n s; (rest, s2) = many (k - 1 :: Int) s1 in (z : rest, s2)
    vector 0 s = ([], s)
    vector k s = let (z, s1) = nextGaussian s; (rest, s2) = vector (k - 1 :: Int) s1 in (z : rest, s2)

-- | Lower triangular factor, padded with zeros. A direction that has collapsed
-- keeps a sliver of width.
cholesky :: [[Double]] -> [[Double]]
cholesky m = map pad (foldl row [] m)
  where
    n = length m
    pad r = r ++ replicate (n - length r) 0
    row done a =
      let i = length done
          entries = foldl (\known (aij, lj) -> let j = length known
                                                   d = case drop j lj of { (v : _) -> v; [] -> 1 }
                                               in known ++ [(aij - inner known lj) / d]) [] (zip (take i a) done)
          diagonal = case drop i a of { (v : _) -> v; [] -> 1 }
      in done ++ [entries ++ [sqrt (max 1.0e-20 (diagonal - inner entries entries))]]
