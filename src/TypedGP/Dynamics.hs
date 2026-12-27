-- | Laws of change: differential equations and conserved quantities from
-- measurements over time.
--
-- Given @x1(t), x2(t), ...@ on a grid of times, find a sparse system
--
-- > dxi/dt = sum_k c_ik phi_k(x)
--
-- over products of powers of the state (the setting of SINDy, Brunton, Proctor
-- and Kutz 2016). Differentiating measurements magnifies their noise, so the
-- equation is integrated instead:
--
-- > xi(t) - xi(s) = sum_k c_ik * integral from s to t of phi_k(x)
--
-- Integrals average noise away. Over windows of several lengths this is an
-- ordinary linear regression, and the terms are chosen by the same kind of
-- criterion as everywhere else in this program.
--
-- The result is judged by what it predicts: it is fitted to the first part of
-- the series and then integrated forward through the rest.
module TypedGP.Dynamics
  ( Series (..)
  , mkSeries
  , Dynamics (..)
  , Equation (..)
  , Invariant (..)
  , discoverDynamics
  , discoverInvariant
  , simulate
  , smoothed
  , renderDynamics
  , sparseFit
  ) where

import Data.List (sortOn, subsequences, transpose)
import Numeric (showFFloat, showGFloat)

import TypedGP.Columns (predictions)
import TypedGP.Data.Dataset (Dataset, mkDataset)
import TypedGP.Eval (eval)
import TypedGP.Expr (Expr (..), VarName, countNodes)
import TypedGP.LeastSquares (solveSymmetric)
import TypedGP.Pretty (pretty)
import TypedGP.Vector (Vec, dot, foldVec, fromList, mapVec, size, toList, zipVec)

-- | Times, strictly increasing, and one column of measurements for each state.
data Series = Series
  { srTimes :: ![Double]
  , srStates :: ![(VarName, [Double])]
  } deriving (Eq, Show)

mkSeries :: [VarName] -> [[Double]] -> Either String Series
mkSeries names rows
  | length names < 2 = Left "a time series needs a time column and at least one measured column"
  | length rows < 20 = Left "a time series needs at least 20 rows"
  | any ((/= length names) . length) rows = Left "every row needs one value per column"
  | or (zipWith (>=) times (drop 1 times)) = Left "the times in the first column must increase from row to row"
  | otherwise = Right (Series times (drop 1 (zip names columns)))
  where
    columns = transpose rows
    times = concat (take 1 columns)

data Equation = Equation
  { eqState :: !VarName
  , eqRate :: !Expr
  , eqTerms :: ![(Double, Double, Expr)]
    -- ^ Coefficient, its standard error, and the term.
  } deriving (Eq, Show)

data Dynamics = Dynamics
  { dyEquations :: ![Equation]
  , dyForecast :: ![(VarName, Double)]
    -- ^ Error over the part of the series that was not used, integrating from
    -- its first row, as a share of the spread of the state.
  , dyBaseline :: ![(VarName, Double)]
    -- ^ The same for the forecast that nothing changes.
  , dyFitted :: !Int
  , dyHeldOut :: !Int
  } deriving (Eq, Show)

-- | A quantity that stays the same along the series.
data Invariant = Invariant
  { inQuantity :: !Expr
  , inVariation :: !Double
    -- ^ How much it varies on the rows that were not used to find it, relative
    -- to how much its terms vary. 0 is perfectly conserved.
  , inFittedVariation :: !Double
  , inElsewhere :: Double
    -- ^ The same along paths of the equations found, from three other starts.
  } deriving (Eq, Show)

-- | Share of the series, counted from the start, that equations are fitted to.
fittedShare :: Double
fittedShare = 0.75

-- | How many of the shortest windows fit side by side.
windowsPerSeries :: Num a => a
windowsPerSeries = 24

-- | Total degree of the products of states that are tried.
maxDegree :: Int
maxDegree = 3

discoverDynamics :: Series -> Either String Dynamics
discoverDynamics whole
  | any (isNaN . sum . snd) (srStates whole) = Left "the series contains values that are not numbers"
  | otherwise = do
      let cut = max 15 (floor (fittedShare * fromIntegral (length (srTimes whole))))
          early = takeRows cut whole
          clean = smoothed early
          columns = libraryOn clean
          equations = [ equation clean columns v | v <- map fst (srStates whole) ]
          late = dropRows (cut - 1) whole
          -- The forecast starts from the smoothed end of what was fitted.
          start = [ last' xs | (_, xs) <- srStates clean ]
          path = simulate equations (srTimes late) start
          errors predicted = [ (v, rms (zipWith (-) ys xs) / spread (columnOf v whole))
                             | ((v, xs), ys) <- zip (srStates late) (transpose predicted) ]
      Right Dynamics
        { dyEquations = equations
        , dyForecast = errors path
        , dyBaseline = errors (map (const start) (srTimes late))
        , dyFitted = cut
        , dyHeldOut = length (srTimes whole) - cut
        }
  where
    last' xs = case reverse xs of { (x : _) -> x; [] -> 0 }

columnOf :: VarName -> Series -> [Double]
columnOf v = maybe [] id . lookup v . srStates

takeRows, dropRows :: Int -> Series -> Series
takeRows n (Series ts xs) = Series (take n ts) (map (fmap (take n)) xs)
dropRows n (Series ts xs) = Series (drop n ts) (map (fmap (drop n)) xs)

-- | Every product of powers of the states up to the total degree, and the sine
-- and cosine of each state, with their values along the series.
libraryOn :: Series -> [(Expr, [Double])]
libraryOn s = [ (e, toList (predictions table e)) | e <- products ]
  where
    names = map fst (srStates s)
    products = powersOf ++ concat [ [Sin (Var n), Cos (Var n)] | n <- names ]
    powersOf = [ asExpr ks | ks <- mapM (const [0 .. maxDegree]) names, sum ks <= maxDegree ]
    asExpr ks = case concat (zipWith (\n k -> replicate k (Var n)) names ks) of
      [] -> Const 1
      vs -> foldr1 Mul vs
    table = tableOf s

tableOf :: Series -> Dataset
tableOf s = either (const empty) id (mkDataset (map fst (srStates s)) [ (row, 0) | row <- transpose (map snd (srStates s)) ])
  where empty = either error id (mkDataset ["x"] [])

-- | One equation of the system.
equation :: Series -> [(Expr, [Double])] -> VarName -> Equation
equation s library v = Equation v (total chosen) chosen
  where
    ts = srTimes s
    xs = columnOf v s
    n = length ts
    -- Windows of several lengths: short ones see fast terms, long ones are
    -- hardly touched by noise.
    widths = [ w | w <- [max 2 (n `div` windowsPerSeries), max 3 (n `div` 12), max 4 (n `div` 6)] ]
    windows :: [Double] -> Vec
    windows ys = fromList (concat [ zipWith (-) (drop w ys) ys | w <- widths ])
    target = windows xs
    columns = [ (e, windows (integral ts ys)) | (e, ys) <- library ]
    -- Windows overlap, so the rows are not independent. What counts as the
    -- number of observations is how many short ones fit side by side.
    count = fromIntegral n / fromIntegral (minimum widths) :: Double

    chosen = sparseFit 1.0e-10 count countNodes columns target

-- | The few columns whose combination describes the target in the fewest
-- symbols: coefficient, standard error and label of each. Takes the share of
-- the target's square below which a misfit is only the method's own error, the
-- number of independent observations, and the length of a label.
sparseFit :: Ord a => Double -> Double -> (a -> Int) -> [(a, Vec)] -> Vec -> [(Double, Double, a)]
sparseFit negligible count nodesOf columns target = chosen
  where
    usable = [ c | c@(_, u) <- columns, dot u u > 0 ]
    scale = max 1.0e-300 (dot target target / fromIntegral (max 1 (size target)))

    chosen = case sortOn fst [ (criterion set f, f) | set <- candidates, Just f <- [fitSet set] ] of
      ((_, f) : _) -> f
      [] -> []
    -- The best sets of one term, then the best of two that contain one of
    -- those, and so on. Following only the single best would be cheaper, and
    -- goes wrong as soon as one false term explains more than any true one.
    candidates = [] : concat (take 5 (iterate wider (best [ [c] | c <- usable ])))
    wider sets = best (distinct [ sortOn fst (c : set) | set <- sets, c <- usable, fst c `notElem` map fst set ])
    best sets = map snd (take 25 (sortOn fst [ (meanSquare set, set) | set <- sets ]))
    distinct = go []
      where go _ [] = []
            go seen (x : xs') | map fst x `elem` seen = go seen xs'
                              | otherwise = x : go (map fst x : seen) xs'
    residual set = case solve set of
      Just cs -> foldl (\r (c, (_, u)) -> zipVec (\a b -> a - c * b) r u) target (zip cs set)
      Nothing -> target
    solve set = solveSymmetric [ [ dot a b | (_, b) <- set ] | (_, a) <- set ] [ dot a target | (_, a) <- set ]

    meanSquare set = let r = residual set in dot r r / fromIntegral (max 1 (size target))
    fitSet [] = Just []
    fitSet set = do
      cs <- solve set
      let noise = meanSquare set * fromIntegral (size target) / max 1 (count - fromIntegral (length set))
          gram = [ [ dot a b | (_, b) <- set ] | (_, a) <- set ]
          errorAt i = maybe (1 / 0) (\column -> sqrt (max 0 (noise * (column !!! i))))
                        (solveSymmetric gram [ if j == i then 1 else 0 | j <- [0 .. length set - 1] ])
      Just [ (c, errorAt i, e) | (i, (c, (e, _))) <- zip [0 ..] (zip cs set) ]
    row !!! i = case drop i row of { (x : _) -> x; [] -> 0 }

    -- Description length, with the prices used everywhere else in the program:
    -- a symbol out of nine for every node, half the logarithm of the number of
    -- observations for every constant, doubled.
    criterion set _ = count * log (max negligible (meanSquare set / scale))
      + sum [ log count + 2 * log 9 * (3 + fromIntegral (nodesOf e)) | (e, _) <- set ]

total :: [(Double, Double, Expr)] -> Expr
total [] = Const 0
total ts = foldr1 Add [ if e == Const 1 then Const c else Mul (Const c) e | (c, _, e) <- ts ]

-- | The running integral by the trapezoid rule with the end correction of
-- Gregory's formula where the grid is even: fourth order instead of second.
integral :: [Double] -> [Double] -> [Double]
integral ts ys = scanl (+) 0 (piece (Nothing : map Just ys) (zip ts ys))
  where
    piece (before : rest) ((t0, y0) : more@((t1, y1) : later)) =
      let h = t1 - t0
          plain = h * (y0 + y1) / 2
          -- Third differences on both sides, when there are neighbours.
          bend = case (before, later) of
            (Just a, (t2, b) : _) | abs (t2 - t1 - h) < 1.0e-6 * h -> h * (a - y0 - y1 + b) / 24
            _ -> 0
      in (plain - bend) : piece rest more
    piece _ _ = []

-- | Runge-Kutta of fourth order through the given times, with steps no longer
-- than a quarter of the distance between them. A path that leaves every
-- reasonable range is held where it left it.
simulate :: [Equation] -> [Double] -> [Double] -> [[Double]]
simulate equations times start = go start times
  where
    names = map eqState equations
    rate xs = [ eval (zip names xs) (eqRate e) | e <- equations ]
    go xs (t0 : rest@(t1 : _)) = xs : go (advance (4 :: Int) ((t1 - t0) / 4) xs) rest
    go xs [_] = [xs]
    go _ [] = []
    advance 0 _ xs = xs
    advance k h xs
      | all ok next = advance (k - 1) h next
      | otherwise = xs
      where
        k1 = rate xs
        k2 = rate (move (h / 2) k1)
        k3 = rate (move (h / 2) k2)
        k4 = rate (move h k3)
        move s ds = zipWith (\x d -> x + s * d) xs ds
        next = [ x + h / 6 * (a + 2 * b + 2 * c + d) | (x, a, b, c, d) <- zip5 xs k1 k2 k3 k4 ]
    ok x = not (isNaN x || isInfinite x) && abs x < 1.0e9
    zip5 (a : as) (b : bs) (c : cs) (d : ds) (e : es) = (a, b, c, d, e) : zip5 as bs cs ds es
    zip5 _ _ _ _ _ = []

-- | Each state smoothed by a local cubic, with the width that predicts left-out
-- rows best. Without noise the best width is none, and nothing changes.
smoothed :: Series -> Series
smoothed s = s { srStates = [ (v, best xs) | (v, xs) <- srStates s ] }
  where
    ts = srTimes s
    best xs = case sortOn fst ((leaveOut 2 xs, xs) : [ (score w xs, smooth w xs) | w <- [3, 5, 8, 12] ]) of
      ((_, ys) : _) -> ys
      [] -> xs
    score w xs = leaveOut w xs
    leaveOut w xs = rms [ x - localFit True w i xs | (i, x) <- zip [0 ..] xs ]
    smooth w xs = [ localFit False w i xs | i <- [0 .. length xs - 1] ]
    localFit without w i xs =
      let from = max 0 (min (i - w) (length xs - 2 * w - 1))
          near = [ (t, x) | (j, t, x) <- zip3 [from ..] (drop from ts) (take (2 * w + 1) (drop from xs)), not (without && j == i) ]
          here = case drop i ts of { (t : _) -> t; [] -> 0 }
          width = maximum (1.0e-300 : [ abs (t - here) | (t, _) <- near ])
          basis = [ [ ((t - here) / width) ^ k | (t, _) <- near ] | k <- [0 .. 3 :: Int] ]
          inner a b = sum (zipWith (*) a b)
      in case solveSymmetric [ [ inner a b | b <- basis ] | a <- basis ] [ inner a (map snd near) | a <- basis ] of
           Just (c : _) -> c
           _ -> case drop i xs of { (x : _) -> x; [] -> 0 }

-- | The combination of a few products of states that varies least along the
-- series, judged on rows it was not fitted to.
--
-- A constant combination exists whenever the library is large enough, so the
-- search is over few terms, and the shortest one that is conserved to within
-- the noise wins. One series only shows that a quantity is constant along one
-- path, and on one path many are: anything times (energy - its value there).
-- So the equations found are run from other starts, and it has to stay constant
-- on those paths too. That is evidence and not a proof.
discoverInvariant :: [Equation] -> Series -> Maybe Invariant
discoverInvariant equations whole
  | length (srStates whole) < 2 = Nothing
  | otherwise = case [ c | c <- sortOn cost found, inVariation c < 0.02, inElsewhere c < 0.05 ] of
      (c : _) -> Just c
      [] -> Nothing
  where
    clean = smoothed whole
    -- Every other block, so that both halves see the whole path.
    blocks = [ (i `div` 8) `mod` 2 == (0 :: Int) | (i, _) <- zip [0 ..] (srTimes whole) ]
    kept want ys = [ y | (b, y) <- zip blocks ys, b == want ]
    library = [ (e, fromList (kept True ys), fromList (kept False ys)) | (e, ys) <- libraryOn clean ++ logarithms, e /= Const 1 ]
    logarithms = [ (Log (Var v), map log xs) | (v, xs) <- srStates clean, all (> 0) xs ]
    centred v = let m = foldVec (+) 0 v / fromIntegral (max 1 (size v)) in mapVec (subtract m) v
    norm v = sqrt (dot v v)

    -- One term set to 1, the others fitted to cancel its variation.
    found = [ Invariant (total ((1, 0, lead) : [ (c, 0, e) | (c, (e, _, _)) <- zip cs others ])) late early
                (maximum (0 : [ leftOver cs (centred (predictions p lead)) [ centred (predictions p e) | (e, _, _) <- others ] | p <- elsewhere ]))
            | (i, (lead, a, b)) <- indexed
            , others <- filter (within 3) (subsequences [ x | (j, x) <- indexed, j > i ])
            , not (null others)
            , let us = [ centred u | (_, u, _) <- others ]
            , let y = mapVec negate (centred a)
            , Just cs <- [solveSymmetric [ [ dot p q | q <- us ] | p <- us ] [ dot p y | p <- us ]]
            , all (\c -> abs c > 1.0e-3 && abs c < 1.0e3) cs
            , let early = leftOver cs (centred a) us
            , early < 0.05
            , leftOver cs (centred (offPath lead)) (map (centred . offPath . (\(e, _, _) -> e)) others) > 10 * early
            , let late = leftOver cs (centred b) [ centred u | (_, _, u) <- others ] ]
    elsewhere = [ tableOf clean { srStates = zip (map eqState equations) (transpose path) }
                | factors <- [[0.7, 0.8, 0.9], [1.25, 0.75, 1.1], [0.8, 1.3, 1.2]]
                , let start = [ k * x | (k, (_, x : _)) <- zip (cycle factors) (srStates clean) ]
                , let path = simulate equations (srTimes clean) start ]

    -- x - x^3/6 - sin(x) hardly varies either, but it hardly varies anywhere.
    -- A conserved quantity stays constant because of the motion, so it has to
    -- vary once the states are taken from different moments.
    offPath e = predictions scrambled e
    scrambled = tableOf clean { srStates = [ (v, rotate (k * length xs `div` 3 + 7 * k) xs) | (k, (v, xs)) <- zip [0 ..] (srStates clean) ] }
    rotate k xs = drop k xs ++ take k xs
    leftOver cs a us = norm (foldl (\r (c, u) -> zipVec (\p q -> p + c * q) r u) a (zip cs us))
      / max 1.0e-300 (norm a + sum (zipWith (\c u -> abs c * norm u) cs us))
    indexed = zip [0 :: Int ..] library
    within k xs = length (take (k + 1) xs) <= k
    -- Description length again; the squares double the logarithm.
    cost c = 2 * log 9 * fromIntegral (countNodes (inQuantity c))
      + 2 * windowsPerSeries * log (max 1.0e-6 (maximum [inVariation c, inFittedVariation c, inElsewhere c])) :: Double

rms, spread :: [Double] -> Double
rms xs = sqrt (sum [ x * x | x <- xs ] / fromIntegral (max 1 (length xs)))
spread xs = max 1.0e-300 (rms (map (subtract (sum xs / fromIntegral (max 1 (length xs)))) xs))

renderDynamics :: Dynamics -> Maybe Invariant -> [String]
renderDynamics d kept =
  [ "Equations of motion, fitted to the first " ++ show (dyFitted d) ++ " rows."
  , "The margins hold the true value in about 9 cases of 10, if the terms are right.", "" ]
  ++ concat [ ("  d" ++ eqState e ++ "/dt = " ++ pretty (eqRate e))
              : [ "      " ++ number c ++ " +/- " ++ number (1.96 * se) ++ "  on  " ++ pretty t | (c, se, t) <- eqTerms e ]
            | e <- dyEquations d ]
  ++ [ "", "Forecast of the " ++ show (dyHeldOut d) ++ " rows that were kept back, starting from the last fitted one:" ]
  ++ [ "  " ++ v ++ " is off by " ++ percent r ++ " of its spread (assuming no change: " ++ percent b ++ ")"
     | ((v, r), (_, b)) <- zip (dyForecast d) (dyBaseline d) ]
  ++ [ "  This is a poor forecast. The true equation may need a term that is not a product of"
       ++ "\n  powers up to degree " ++ show maxDegree ++ ", a sine or a cosine."
     | or [ r > 0.25 || r > b | ((_, r), (_, b)) <- zip (dyForecast d) (dyBaseline d) ] ]
  ++ [""]
  ++ case kept of
       Nothing -> ["Conserved quantity: none found among short sums of these terms."]
       Just q ->
         [ "Conserved quantity (checked numerically, not proved):"
         , "  " ++ pretty (inQuantity q)
         , "  varies by " ++ percent (inVariation q) ++ " on rows not used to find it, and by "
             ++ percent (inElsewhere q) ++ " along paths of these equations from other starts." ]
         ++ [ "  That is close but not constant, so it may only resemble the true one."
            | max (inVariation q) (inElsewhere q) > 1.0e-3 ]
  where
    number x = showGFloat (Just 4) x ""
    percent x = showFFloat (Just (if x < 0.001 then 5 else 2)) (100 * x) "%"
