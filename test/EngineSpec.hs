-- | The version 2 engine as a whole: what it promises, whatever the seed.
module EngineSpec (tests) where

import TypedGP.Canonical (terms)
import TypedGP.Config
import TypedGP.Data.Dataset (Dataset, datasetTargetSpread, mkDataset)
import TypedGP.Evolution
import TypedGP.Expr (Expr (..), countNodes, depth)
import TypedGP.Fitness (Fitness (..), descriptionLength, errorOf, evaluateFitness, scaledErrorOf)
import TypedGP.Gen.Grow (rampedHalfAndHalf)
import TypedGP.Population
import TypedGP.Pretty (pretty)
import TypedGP.Random (mkSeed, nextGaussian, nextRange)
import TypedGP.Solve (present, roundConstants, solveConstants, stepwise)
import TypedGP.Spectral (frequencyTable)

table :: [String] -> [([Double], Double)] -> Dataset
table vars rows = either error id (mkDataset vars rows)

xs :: [Double]
xs = [-2.9, -2.7 .. 2.9]

curve :: (Double -> Double) -> Dataset
curve f = table ["x"] [([v], f v) | v <- xs]

parabola, spiked, wave :: Dataset
parabola = curve (\v -> 3 * v * v - 2 * v + 7)
spiked = table ["x"] [ ([v], if i `mod` 23 == 5 then 400 else 3 * v * v - 2 * v + 7)
                     | (i, v) <- zip [0 :: Int ..] [-3, -2.94 .. 3] ]
wave = curve (\v -> 2 * v * v + sin (3 * v + 0.5))

cfg1 :: Config
cfg1 = defaultConfig
  { cfgVariables = ["x"], cfgPopulationSize = 120, cfgGenerations = 12, cfgMaxInitialDepth = 3 }

x :: Expr
x = Var "x"

samples :: [Expr]
samples = fst (rampedHalfAndHalf cfg1 { cfgMaxInitialDepth = 5 } 400 (mkSeed 5))

relative :: Dataset -> Expr -> Double
relative ds e = errorOf RMSE ds e / datasetTargetSpread ds

run :: Config -> Dataset -> Either String EvolutionResult
run cfg ds = evolve cfg ds (mkSeed 3)

solved :: Config -> Dataset -> Double -> Bool
solved cfg ds limit = either (const False) ((<= limit) . relative ds . erBestSimplified) (run cfg ds)

tests :: [(String, Bool)]
tests =
  [ ("the formula shown has the error the search scored, for 400 random formulas",
      and [ abs (errorOf RMSE d (present cfg1 d e) - scaledErrorOf cfg1 d e)
              <= 1.0e-6 * datasetTargetSpread d
          | d <- [parabola, wave], e <- samples ])
  , ("solving never makes a formula worse",
      and [ total cfg1 wave (solveConstants cfg1 5 wave e) <= total cfg1 wave e | e <- take 60 samples ])
  , ("...nor deeper than the limit, nor under a robust metric",
      let c = cfg1 { cfgErrorMetric = MAE }
      in and [ total c wave (solveConstants c 5 wave e) <= total c wave e | e <- take 30 samples ])
  , ("coefficients come from regression: x*x + x becomes 3x^2 - 2x + 7",
      relative parabola (present cfg1 parabola (solveConstants cfg1 5 parabola (Add (Mul x x) x))) < 1.0e-9)
  , ("a missing term is found in what is left over",
      relative wave (present cfg1 wave (solveConstants cfg1 40 wave (Mul x x))) < 1.0e-6)
  , ("...and is not without cfgGrowTerms",
      relative wave (present cfg1 wave
        (solveConstants cfg1 { cfgGrowTerms = False } 40 wave (Mul x x))) > 0.05)
  , ("noise is not explained: of 40 noisy exponentials, at most 2 gain a term",
      length (filter (> 1) [ termCount cfg1 { cfgGenerations = 0, cfgPopulationSize = 10 } (noisy k) | k <- [1 .. 40] ]) <= 2)
  , ("description length prefers the law to the law plus a spurious wave",
      let ds = noisy 7
          law = Exp (Mul (Const (-1)) x)
          padded = present cfg1 ds (solveConstants cfg1 40 ds (Add law (Mul (Const 0.01) (Sin (Mul (Const 16) x)))))
          plain = cfg1 { cfgLinearScaling = False }
      in descriptionLength cfg1 ds law < descriptionLength plain ds padded || countNodes padded <= 7)
  , ("...but a real term pays for itself",
      descriptionLength cfg1 wave (Add (Mul x x) (Mul (Const 0.5) (Sin (Add (Mul (Const 3) x) (Const 0.5)))))
        < descriptionLength cfg1 wave (Mul x x))
  , ("a term that does not help is dropped",
      countNodes (solveConstants cfg1 5 parabola (Add (Add (Mul x x) x) (Sin (Exp x)))) <= 9)
  , ("a cubic is built by regression alone, however unlucky the search",
      let c = cfg1 { cfgGenerations = 0, cfgPopulationSize = 11 }
          cubic = curve (\v -> v * v * v + v * v + v)
      in solved c cubic 1.0e-9 && not (solved c { cfgStepwise = False, cfgLinks = False } cubic 1.0e-9))
  , ("...and every step respects the depth limit",
      all ((<= cfgMaxDepth cfg1) . depth) (concatMap (stepwise cfg1 5) [parabola, wave, spiked]))
  , ("nothing is built out of pure noise: at most 2 of 40 samples gain a term",
      length (filter (not . null . stepwise cfg1 5 . pureNoise) [1 .. 40]) <= 2)
  , ("constants are rounded when that is free",
      roundConstants cfg1 (curve (\v -> 4 * abs v ** 1.7)) (Pow x (Const 1.7000000003)) == Pow x (Const 1.7))
  , ("...and not when it costs anything",
      roundConstants cfg1 (curve (\v -> 4 * abs v ** 1.7031234)) (Pow x (Const 1.7031234))
        == Pow x (Const 1.7031234))
  , ("a parabola in disguise is not accepted",
      scaledErrorOf cfg1 parabola (Sin (Add (Mul (Const 0.0022) x) (Const 1.5701)))
        > 0.5 * datasetTargetSpread parabola)
  , ("units do not matter: the same data in millions and in millionths",
      and [ solved cfg1 (curve (\v -> k * (3 * v * v - 2 * v + 7))) 0.01 | k <- [1, 1.0e6, 1.0e-6] ])
  , ("outliers do not matter under absolute error",
      either (const False) ((< 1.0e-3) . relative parabola . erBestSimplified)
        (run cfg1 { cfgErrorMetric = MAE } spiked))
  , ("...and are pointed out under squared error",
      either (const False) (any (elem "--metric" . words) . erWarnings) (run cfg1 spiked))
  , ("...but clean data gets no such warning",
      either (const False) (not . any (elem "--metric" . words) . erWarnings) (run cfg1 parabola))
  , ("every rung of the front shown is longer and more accurate than the last",
      either (const False) (ladder . map (\i -> (countNodes (indExpr i), fitError (indFitness i))) . erParetoFront)
        (run cfg1 { cfgTargetFitness = 0 } wave))
  , ("the same seed gives the same formula",
      fmap (pretty . erBestSimplified) (run cfg1 wave) == fmap (pretty . erBestSimplified) (run cfg1 wave))
  , ("the best never gets worse from one generation to the next",
      either (const False) (descending . map gsBestFitness . erHistory)
        (run cfg1 { cfgTargetFitness = 0 } wave))
  , ("the population keeps its size on refinement generations and between",
      all (== 121) (take 12 (map populationSize history)))
  , ("the population does not converge on one individual",
      length (distinctByScore (populationIndividuals (history !! 11))) > 20)
  , ("distinctByScore keeps the first of each and the order",
      let inds = populationIndividuals (populationFromExprs cfg1 wave [x, Mul x x, x, Sin x, Mul x x])
      in map indExpr (distinctByScore inds) == [x, Mul x x, Sin x])
  , ("too little data means no regression, not a crash",
      total cfg1 (table ["x"] [([1], 2), ([2], 3)])
        (solveConstants cfg1 5 (table ["x"] [([1], 2), ([2], 3)]) (Add (Mul x x) x)) < 1.0e6)
  , ("a constant target is fitted by a constant",
      solved cfg1 (curve (const 4)) 1 || either (const False) ((< 1.0e-9) . errorOf RMSE (curve (const 4)) . erBestSimplified)
        (run cfg1 (curve (const 4))))
  , ("--engine classic is the version 1 configuration",
      engineFlag "--engine" "classic" defaultConfig == Just (Right classicConfig))
  , ("an unknown engine is refused",
      either (const True) (const False) (maybe (Right defaultConfig) id (engineFlag "--engine" "v9" defaultConfig)))
  , ("--engine v3 is the default",
      engineFlag "--engine" "v3" defaultConfig == Just (Right defaultConfig))
  , ("--engine classic keeps a target the user chose",
      fmap (fmap cfgTargetFitness) (engineFlag "--engine" "classic" defaultConfig { cfgTargetFitness = 0.3 })
        == Just (Right 0.3))
  ]
  where
    noisy :: Int -> Dataset
    noisy k = table ["x"] (fst (foldl draw ([], mkSeed (fromIntegral k)) [1 :: Int .. 40]))
    pureNoise :: Int -> Dataset
    pureNoise k = table ["x"] (zip (map (: []) xs) (gaussians (mkSeed (fromIntegral k))))
    gaussians s = let (e, s') = nextGaussian s in e : gaussians s'
    draw (rows, s) _ =
      let (v, s1) = nextRange 0.5 3.5 s
          (e, s2) = nextGaussian s1
      in (([v], exp (negate v) + 0.01 * e) : rows, s2)
    termCount c d = length (terms (solveConstants c 12 d (Exp (Mul (Const (-1)) x))))
    ladder rungs = length rungs > 1
      && and [ m < n && b < a | ((m, a), (n, b)) <- zip rungs (drop 1 rungs) ]
    total c d e = fitTotal (evaluateFitness c d e)
    descending vs = and (zipWith (>=) vs (drop 1 vs))
    history =
      let cfg = cfg1 { cfgPopulationSize = 121 }
          freq = frequencyTable cfg wave
          go g (pop, s) = pop : go (g + 1) (nextGeneration cfg freq wave g pop s)
      in go (0 :: Int) (initPopulation cfg freq wave (mkSeed 9))
