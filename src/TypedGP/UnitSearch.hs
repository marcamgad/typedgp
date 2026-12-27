-- | A search that knows the units of its data.
--
-- "TypedGP.Units" turns the problem into smaller ones without units; each is
-- given to the ordinary engine, and the answers are written back in terms of
-- the original inputs. They compete on description length, on the original
-- rows. Only formulas whose units come out right can win.
--
-- That alone fails with noise. The smaller problem is about @y / U@, and the
-- division blows up the noise on every row where @U@ is small. So sums of
-- products that have the right units are also fitted to @y@ itself.
module TypedGP.UnitSearch
  ( UnitResult (..)
  , searchWithUnits
  , toBaseUnits
  , addConstants
  , renderUnitResult
  ) where

import Data.List (sortOn, subsequences)
import Numeric (showGFloat)

import TypedGP.Canonical (agreesOn, canonicalise, fromTerms, terms)
import TypedGP.Columns (predictions)
import TypedGP.Config (Config (..))
import TypedGP.Data.Dataset (DataPoint (..), Dataset, datasetPoints, datasetTargets, datasetVariables, mkDataset)
import TypedGP.Evolution (EvolutionResult (..), StartPoint (..), evolveOn)
import TypedGP.Expr (Expr (..), VarName, countNodes)
import TypedGP.Fitness (descriptionLength, errorOf)
import TypedGP.LeastSquares (solveSymmetric)
import TypedGP.Pretty (pretty)
import TypedGP.Random (Seed)
import TypedGP.Simplify (simplify)
import TypedGP.Solve (solveConstants)
import TypedGP.Units
import TypedGP.Vector (dot, mapVec, zipVec)

data UnitResult = UnitResult
  { urLaw :: !Expr
  , urReduction :: !Reduction
    -- ^ The way of writing the problem in which the law was found.
  , urReduced :: !Expr
    -- ^ The law between the quantities without units.
  , urError :: !Double
    -- ^ On the training rows, in the units of the target.
  , urTried :: !Int
  } deriving (Eq, Show)

-- | At most this many ways of writing the problem are searched. The first is
-- the simplest; a second and third help when the first makes @f@ awkward.
searches :: Int
searches = 3

searchWithUnits :: Config -> [(VarName, Dimension)] -> Dimension -> Dataset -> Seed -> Either String UnitResult
searchWithUnits cfg units target training seed = do
  ways <- reductions units target
  let usable = [ (w, small) | w <- ways, Right small <- [reduceDataset w training] ]
  case take searches usable of
    [] -> Left ("the units allow a law, but it needs a power that these data do not permit "
                ++ "(an input is zero or negative)")
    chosen -> do
      answers <- untilExact chosen
      case sortOn fst (concat answers ++ concatMap (sums . fst) (take 1 chosen)) of
        [] -> Left "no formula with the right units was found"
        ((_, best) : _) -> Right best { urTried = length answers }
  where
    -- Later ways are not tried once one is exact.
    untilExact [] = Right []
    untilExact ((w, small) : rest) = do
      found <- answer w small
      if any (\(_, r) -> urError r <= 1.0e-9 * scale) found then Right [found]
        else fmap (found :) (untilExact rest)
    scale = sqrt (dot ys ys / fromIntegral (max 1 (length (datasetPoints training))))
    ys = datasetTargets training

    answer w small = do
      f <- if null (rdGroups w) then Right (Const (constantFor w)) else do
        result <- evolveOn cfg { cfgVariables = map fst (rdGroups w) } small Nothing (StartFresh seed)
        Right (erBestSimplified result)
      let raw = restore w f
          written = [raw, simplify raw, simplify (canonicalise raw)]
          -- Dividing by the scale changed the weight of the rows, so the
          -- constants are fitted again on the rows as measured.
          refitted = concat [ map (solveConstants plain (cfgSolverSteps cfg) training) (e : shorter e) | e <- written ]
          same = [ e | e <- written, agreesOn 1.0e-9 training raw e ]
      Right [ (descriptionLength plain training e, UnitResult e w f (errorOf (cfgErrorMetric cfg) training e) 0)
            | e <- sortOn countNodes (same ++ refitted), dimensionOf units e == Right target ]

    -- Without one of its terms. Fitting f leaves an added constant that means
    -- nothing, and it comes back as a small term in the units of the scale.
    shorter e = case terms e of
      ts@(_ : _ : _) | length ts <= 6 -> [ simplify (fromTerms (take i ts ++ drop (i + 1) ts)) | i <- [0 .. length ts - 1] ]
      _ -> []

    sums w =
      [ (descriptionLength plain training e, UnitResult e w (foldr1 Add (map (weigh id) chosen)) (errorOf (cfgErrorMetric cfg) training e) 0)
      | chosen <- productSums w training
      , let e = simplify (canonicalise (foldr1 Add (map (weigh (restore w)) chosen)))
      , dimensionOf units e == Right target ]
    weigh f (c, g) = Mul (Const c) (f g)

    plain = cfg { cfgLinearScaling = False, cfgGrowTerms = False }

    constantFor w = let u = predictions training (restore w (Const 1)) in
      if dot u u > 0 then dot u ys / dot u u else 0

-- | The best sums of one to four products @U p1^a p2^b ...@, by least squares on
-- the target itself and without an added constant, which would have no units.
-- Every product is a legal term, so nothing has to be checked afterwards.
productSums :: Reduction -> Dataset -> [[(Double, Expr)]]
productSums w ds = [ settled | start <- take 6 (ranked ys pool), full <- grow [start], chosen <- subsequences full, not (null chosen), Just settled <- [fit chosen] ]
  where
    ys = datasetTargets ds
    names = map fst (rdGroups w)
    -- Whole and half powers for few groups, small whole ones for many.
    powers
      | length names <= 1 = [ k / 2 | k <- [-8 .. 8] ]
      | length names == 2 = [ k / 2 | k <- [-6 .. 6] ]
      | length names == 3 = [-3 .. 3]
      | otherwise = [-1 .. 1]
    pool = [ (g, column)
           | ks <- mapM (const powers) (take 6 names)
           , let g = foldr Mul (Const 1) [ if k == 1 then Var n else Pow (Var n) (Const k) | (n, k) <- zip names ks, k /= 0 ]
           , let column = predictions ds (restore w g)
           , let size2 = dot column column
           , size2 > 0, size2 < 1.0e200 ]

    -- By how much of the residual a column can explain.
    ranked r = sortOn (\(_, v) -> let d = dot v r in negate (d * d / dot v v))

    grow chosen
      | length chosen >= 4 = [chosen]
      | otherwise = case ranked (rest chosen) [ p | p <- pool, fst p `notElem` map fst chosen ] of
          (next : _) -> grow (chosen ++ [next])
          [] -> [chosen]
    rest chosen = foldl (\r q -> let d = dot q r in zipVec (\a b -> a - d * b) r q) ys (basis (map snd chosen))
    basis = foldl step []
      where step qs v = let u = strip qs (strip qs v); n = sqrt (dot u u)
                        in if n > 1.0e-10 * sqrt (dot v v) then qs ++ [mapVec (/ n) u] else qs
            strip qs v = foldl (\a q -> let d = dot q a in zipVec (\x y -> x - d * y) a q) v qs
    fit chosen = do
      let vs = map snd chosen
      cs <- solveSymmetric [ [ dot a b | b <- vs ] | a <- vs ] [ dot a ys | a <- vs ]
      Just (zip cs (map fst chosen))

-- | The same rows in base units, so that a constant means the same whatever
-- the columns were measured in.
toBaseUnits :: [(VarName, Unit)] -> Unit -> Dataset -> Either String Dataset
toBaseUnits units target ds = mkDataset (datasetVariables ds)
  [ ([ v * maybe 1 unitSize (lookup n units) | (n, v) <- dpInputs p ], dpTarget p * unitSize target)
  | p <- datasetPoints ds ]

-- | Add columns that hold the same number on every row.
addConstants :: [(VarName, Double)] -> Dataset -> Either String Dataset
addConstants extra ds = mkDataset (datasetVariables ds ++ map fst extra)
  [ (map snd (dpInputs p) ++ map snd extra, dpTarget p) | p <- datasetPoints ds ]

renderUnitResult :: [(VarName, Dimension)] -> Dimension -> Expr -> UnitResult -> [String]
renderUnitResult units target ordinary r =
  [ "With units:"
  , "  law            " ++ pretty (urLaw r)
  , "  training error " ++ showGFloat (Just 6) (urError r) "" ++ " " ++ renderDimension target
  , "  scale          " ++ pretty (restore (urReduction r) (Const 1)) ++ "   [" ++ renderDimension target ++ "]" ]
  ++ [ "  without units  " ++ name ++ " = " ++ pretty (restore (Reduction ws []) (Const 1)) | (name, ws) <- rdGroups (urReduction r) ]
  ++ [ "  so             law / scale = " ++ pretty (urReduced r)
     , "  " ++ show (length units) ++ " inputs became " ++ show (length (rdGroups (urReduction r))) ++ "."
     , ""
     , "Units of the formula found without them:" ]
  ++ case dimensionOf units ordinary of
       Right d | d == target -> ["  consistent."]
       _ -> [ "  " ++ pretty t ++ case need of
                Right []  -> "   fits"
                Right d   -> "   needs a coefficient in " ++ renderDimension d
                Left why  -> "   impossible: it " ++ why
            | (t, need) <- neededUnits units target ordinary ]
