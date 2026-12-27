-- | A small neural network that looks at a table and guesses which functions its
-- law contains.
--
-- It only shifts the odds with which random formulas are built and mutated. Every
-- function stays possible, and what is reported is still a formula that was scored
-- on the data. It was trained on random formulas, never on a benchmark problem;
-- @typedgp-bench --train-guide@ makes the numbers in "TypedGP.GuideWeights" again.
--
-- 'evidence' turns a table of any size into a fixed list of numbers: how well the
-- targets, their logarithms and their inverses are explained by each kind of
-- function of single inputs. Then one hidden layer, and a probability for each
-- function.
module TypedGP.Guide
  ( Network (..)
  , operators
  , evidence
  , guess
  , guidance
  , trained
    -- * Training
  , lesson
  , train
  , discrimination
  , encode
  ) where

import Data.List (sortOn)

import TypedGP.Canonical (canonicalise)
import TypedGP.Columns (predictions)
import TypedGP.Config (Config (..), defaultConfig)
import TypedGP.Data.Dataset
import TypedGP.Expr (Expr (..), countNodes, flatten, freeVariables, opName)
import TypedGP.Fitness (undefinedShare)
import TypedGP.Gen.Grow (Method (..), genExpr)
import TypedGP.GuideWeights (encodedWeights)
import TypedGP.LeastSquares (LinearFit (..), fitLinear)
import TypedGP.Random (Seed, chance, nextGaussian, nextInt, nextRange)
import TypedGP.Simplify (simplify)
import TypedGP.Vector (Vec, dot, foldVec, fromList, generate, mapVec, size, toList, zipVec)
import qualified TypedGP.Vector as V

data Network = Network
  { nwHidden :: ![Vec]
    -- ^ One row for each hidden unit, its bias last.
  , nwOutput :: ![Vec]
  , nwCentre :: !Vec
  , nwWidth :: !Vec
  , nwBase :: ![Double]
    -- ^ How common each function was in training.
  }

operators :: [String]
operators = ["sin", "cos", "exp", "log", "sqrt", "tanh", "abs", "/", "^"]

hiddenUnits :: Int
hiddenUnits = 20

-- | Numbers between about 0 and 1, the same list for any table.
evidence :: Dataset -> [Double]
evidence ds = concat [ map (explained t) groups | t <- [y, logs, inverses] ] ++
  [ fromIntegral (length names) / 5, explained y [], negativeShare, min 1 (abs skew / 5) ]
  where
    names = datasetVariables ds
    y = datasetTargets ds
    n = max 1 (size y)
    logs = mapVec (\v -> log (max 1.0e-12 (abs v))) y
    inverses = mapVec (\v -> if abs v < 1.0e-9 then 0 else 1 / v) y
    linear = map Var names
    groups =
      [ linear, products, with (`Pow` Const 3)
      , with (Div (Const 1)), with Log, with Sqrt, with Exp ++ with (Exp . negative)
      , with Sin ++ with Cos, with (Sin . twice) ++ with (Cos . twice), with Tanh, with Abs ]
    with f = linear ++ map f linear
    products = linear ++ [ Mul a b | (i, a) <- zip [0 :: Int ..] linear, b <- drop i linear ]
    negative = Mul (Const (-1))
    twice = Mul (Const 2)
    -- How many digits of the target are explained, out of six.
    explained t cols =
      let columns = [ c | e <- cols, let c = predictions ds e, all finite (toList c), foldVec (\m v -> max m (abs v)) 0 c < 1.0e8 ]
          mean = foldVec (+) 0 t / fromIntegral n
          total = foldVec (\acc v -> acc + (v - mean) * (v - mean)) 0 t
          left = lfSumSquares (fitLinear columns t) / max 1.0e-300 total
      in if total <= 0 || not (finite left) || 2 * length columns > n then 0 else max 0 (min 1 (negate (logBase 10 (max 1.0e-12 left)) / 6))
    negativeShare = foldVec (\c v -> if v < 0 then c + 1 else c) 0 y / fromIntegral n
    skew = let m = foldVec (+) 0 y / fromIntegral n
               s = sqrt (foldVec (\a v -> a + (v - m) * (v - m)) 0 y / fromIntegral n)
           in if s > 0 then foldVec (\a v -> a + ((v - m) / s) ^ (3 :: Int)) 0 y / fromIntegral n else 0
    finite v = not (isNaN v || isInfinite v)

-- | The probability of each function.
guess :: Network -> [Double] -> [(String, Double)]
guess net xs = zip operators (snd (forward net (prepared net xs)))

prepared :: Network -> [Double] -> Vec
prepared net xs = fromList ([ (x - m) / w | (x, m, w) <- zip3 xs (toList (nwCentre net)) (toList (nwWidth net)) ] ++ [1])

forward :: Network -> Vec -> (Vec, [Double])
forward net x = (h, [ logistic (dot row h) | row <- nwOutput net ])
  where h = fromList ([ tanh (dot row x) | row <- nwHidden net ] ++ [1])

logistic :: Double -> Double
logistic v = 1 / (1 + exp (negate (max (-30) (min 30 v))))

-- | How much more, or less, often to try each function, between a quarter and four
-- times. Functions that training never showed (a square root is rewritten as a power
-- there) are left alone.
guidance :: Dataset -> [(String, Double)]
guidance ds = [ (op, max 0.25 (min 4 (p / base))) | ((op, p), base) <- zip (guess trained (evidence ds)) (nwBase trained), base > 0.01 ]

-- Training ---------------------------------------------------------------------

-- | A random law, a table made from it, and which functions it has.
lesson :: Seed -> (([Double], [Double]), Seed)
lesson s0
  | length vars == length names && nodes >= 3 && nodes <= 25 && undefinedShare clean law == 0 && spread > 1.0e-6 && largest < 1.0e6 =
      ((evidence noisy, [ if op `elem` present then 1 else 0 | op <- operators ]), s6)
  | otherwise = lesson s6
  where
    (extra, s1) = nextInt 4 s0
    names = take (1 + extra) ["a", "b", "c", "d"]
    cfg = defaultConfig { cfgVariables = names }
    (depth, s2) = nextInt 3 s1
    (raw, s3) = genExpr cfg Grow (2 + depth) s2
    law = simplify (canonicalise raw)
    vars = freeVariables law
    nodes = countNodes law
    present = map opName (flatten law)
    (low, s4) = nextRange (-3) 1.5 s3
    (rows, s5) = many (60 :: Int) s4
    many 0 s = ([], s)
    many k s = let (r, s') = row names s; (rest, s'') = many (k - 1) s' in (r : rest, s'')
    row [] s = ([], s)
    row (_ : ns) s = let (v, s') = nextRange low (low + 4) s; (rest, s'') = row ns s' in (v : rest, s'')
    clean = table [ 0 | _ <- rows ]
    values = toList (predictions clean law)
    spread = datasetTargetSpread (table values)
    largest = maximum (0 : map abs values)
    table ys = either (const empty) id (mkDataset names (zip rows ys))
    empty = withPoints (either error id (mkDataset names [ (map (const 0) names, 0) ])) []
    (noisy, s6) = let (loud, s) = chance 0.5 s5
                      (es, s') = draws (length rows) s
                  in (table (if loud then zipWith (\v e -> v + 0.05 * spread * e) values es else values), s')
    draws 0 s = ([], s)
    draws k s = let (e, s') = nextGaussian s; (rest, s'') = draws (k - 1 :: Int) s' in (e : rest, s'')

-- | Gradient descent with momentum on the cross-entropy, one lesson at a time.
train :: Int -> [([Double], [Double])] -> Seed -> Network
train rounds lessons s0 = strictly epoch start [0 .. rounds - 1]
  where
    count = fromIntegral (max 1 (length lessons)) :: Double
    columns = strictly (zipWith (+)) (repeat 0) . map id
    centre = map (/ count) (columns (map fst lessons))
    width = [ max 1.0e-3 (sqrt v) | v <- map (/ count) (columns [ zipWith (\x m -> (x - m) * (x - m)) xs centre | (xs, _) <- lessons ]) ]
    base = map (/ count) (columns (map snd lessons))
    inputs = length centre + 1
    (hidden, s1) = matrix hiddenUnits inputs (1 / sqrt (fromIntegral inputs)) s0
    (output, _) = matrix (length operators) (hiddenUnits + 1) 0.1 s1
    start = Network hidden output (fromList centre) (fromList width) base
    ready = [ (prepared start xs, ys) | (xs, ys) <- lessons ]
    epoch net k = strictly (step (0.03 / (1 + 0.25 * fromIntegral k))) net ready
    step rate net (x, ys) =
      let (h, ps) = forward net x
          errors = zipWith (-) ps ys
          output' = [ force (zipVec (\w v -> w - rate * (e * v + 1.0e-5 * w)) row h) | (e, row) <- zip errors (nwOutput net) ]
          back j = sum [ e * entryOf row j | (e, row) <- zip errors (nwOutput net) ] * (1 - entryOf h j * entryOf h j)
          hidden' = [ force (let d = back j in zipVec (\w v -> w - rate * (d * v + 1.0e-5 * w)) row x) | (j, row) <- zip [0 ..] (nwHidden net) ]
      in foldr seq (foldr seq net { nwHidden = hidden', nwOutput = output' } output') hidden'
    force v = size v `seq` v
    matrix 0 _ _ s = ([], s)
    matrix r c scale s = let (row, s') = gaussians c s; (more, s'') = matrix (r - 1 :: Int) c scale s' in (fromList (map (scale *) row) : more, s'')
    gaussians 0 s = ([], s)
    gaussians k s = let (g, s') = nextGaussian s; (more, s'') = gaussians (k - 1 :: Int) s' in (g : more, s'')

-- | For each function, the chance that a law with it is given a higher probability
-- than a law without it. One half is guessing.
discrimination :: Network -> [([Double], [Double])] -> [(String, Double)]
discrimination net lessons = [ (op, area [ (p, l) | (ps, ls) <- scored, (j, p, l) <- zip3 [0 :: Int ..] ps ls, j == i ]) | (i, op) <- zip [0 ..] operators ]
  where
    scored = [ (map snd (guess net xs), ls) | (xs, ls) <- lessons ]
    area pairs =
      let ranks = zip [1 :: Double ..] (sortOn fst pairs)
          yes = [ r | (r, (_, l)) <- ranks, l > 0.5 ]
          a = fromIntegral (length yes)
          b = fromIntegral (length pairs) - a
      in if a == 0 || b == 0 then 0.5 else (sum yes - a * (a + 1) / 2) / (a * b)

-- | As whole thousandths.
encode :: Network -> [Int]
encode net = map thousandths (concatMap toList (nwHidden net) ++ concatMap toList (nwOutput net) ++ toList (nwCentre net) ++ toList (nwWidth net) ++ nwBase net)
  where thousandths v = round (1000 * v)

-- | The network that ships with the engine.
trained :: Network
trained = Network (rows inputs hidden) (rows (hiddenUnits + 1) output) (fromList centre) (fromList (map (max 1.0e-3) width)) base
  where
    values = map (\w -> maybe 0 (/ 1000) (whole w)) (words encodedWeights) :: [Double]
    outputs = length operators
    -- hidden * inputs + outputs * (hidden + 1) + 2 * (inputs - 1) + outputs
    inputs = (length values - outputs * (hiddenUnits + 1) - outputs + 2) `div` (hiddenUnits + 2)
    (hidden, r1) = splitAt (hiddenUnits * inputs) values
    (output, r2) = splitAt (outputs * (hiddenUnits + 1)) r1
    (centre, r3) = splitAt (inputs - 1) r2
    (width, base) = splitAt (inputs - 1) r3
    rows _ [] = []
    rows k vs = let (a, b) = splitAt (max 1 k) vs in fromListLazy a : rows k b
    fromListLazy a = let v = fromList a in generate (size v) (entryOf v)
    whole w = case reads w of { [(n, "")] -> Just (fromIntegral (n :: Int)); _ -> Nothing }

entryOf :: Vec -> Int -> Double
entryOf v i = maybe 0 id (V.at v i)

-- | A strict left fold, by a name that no version of base exports.
strictly :: (b -> a -> b) -> b -> [a] -> b
strictly _ acc [] = acc
strictly f acc (x : xs) = let acc' = f acc x in acc' `seq` strictly f acc' xs
