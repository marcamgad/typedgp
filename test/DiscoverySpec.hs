-- | Grammar rules, corners and jumps, the optional search operators, formula
-- families and the study of a result.
module DiscoverySpec (tests) where

import Data.Either (isLeft)

import TypedGP.Config
import TypedGP.Data.Dataset
import TypedGP.Eval (eval)
import TypedGP.Evolution
import TypedGP.Expr
import TypedGP.Family
import TypedGP.Gen.Grow (Method (..), genExpr)
import TypedGP.Grammar
import TypedGP.Parse (parseFormula)
import TypedGP.Pieces
import TypedGP.Population (Individual (..), Population, initPopulation, nextGeneration, populationIndividuals)
import TypedGP.Random (Seed, mkSeed)
import TypedGP.Spectral (frequencyTable)
import TypedGP.Study

parsed :: String -> Expr
parsed = either error id . parseFormula ["x", "y"]

config :: Config
config = defaultConfig { cfgVariables = ["x", "y"], cfgPopulationSize = 60, cfgGenerations = 6, cfgRefineCount = 5 }

table :: (Double -> Double -> Double) -> Dataset
table f = either error id (mkDataset ["x", "y"] [ ([x, y], f x y) | i <- [0 .. 59 :: Int]
  , let { x = 1 + fromIntegral (i * 7 `mod` 60) / 15; y = 1 + fromIntegral (i * 23 `mod` 60) / 15 } ])

randomTrees :: [Expr]
randomTrees = go (60 :: Int) (mkSeed 5)
  where go 0 _ = []
        go n s = let (e, s') = genExpr config Grow 6 s in e : go (n - 1) s'

rules :: [Rule]
rules = either error id (parseRules "any in sin, exp in exp, log in exp")

run :: Config -> Seed -> EvolutionResult
run cfg = either error id . evolveOn cfg (table (\x y -> x * y + sin x)) Nothing . StartFresh

tests :: [(String, Bool)]
tests =
  [ ("rules are read", parseRules "sin in cos" == Right [("sin", "cos")])
  , ("any stands for every function", fmap length (parseRules "any in sin") == Right 9)
  , ("a misspelt function is refused", isLeft (parseRules "sine in cos"))
  , ("a rule needs both sides", isLeft (parseRules "sin"))
  , ("no rules allow everything", all (legal []) randomTrees)
  , ("nesting is seen through arithmetic", not (legal rules (parsed "sin(2 + 3 cos(x))")))
  , ("a repaired formula is legal", all (legal rules . repair rules) randomTrees)
  , ("and no larger", and [ countNodes (repair rules e) <= countNodes e | e <- randomTrees ])
  , ("a legal one is left alone", and [ repair rules e == e | e <- randomTrees, legal rules e ])
  , ("some of the test trees were illegal", not (all (legal rules) randomTrees))

  , ("max of two lines is found exactly", exact (\x _ -> max (x + 1) (3 * x - 4)))
  , ("min of a product and a constant", exact (\x y -> min (x * y) 6))
  , ("a jump is found exactly", exact (\x y -> if x > 3 then 2 * y + 5 else y))
  , ("too few rows give nothing", null (piecewise config (few 12)))
  , ("the threshold lies between the rows around it", and
      [ lo <= pcThreshold p && pcThreshold p < hi | (p, _) <- pieces (\x y -> if x > 3 then 2 * y + 5 else y), let (lo, hi) = pcGap p ])
  , ("both sides are shown", all ((== 3) . length . renderPieces . fst) (pieces (\x y -> if x > 3 then y else x)))

  , ("the options are off by default", not (cfgPieces defaultConfig || cfgAdaptive defaultConfig || cfgDiverseElites defaultConfig)
        && cfgSemanticShare defaultConfig == 0 && null (cfgForbidden defaultConfig))
  , ("adaptive search is repeatable", same config { cfgAdaptive = True })
  , ("diverse elites are repeatable", same config { cfgDiverseElites = True })
  , ("semantic crossover is repeatable", same config { cfgSemanticShare = 0.5, cfgAdaptive = True })
  , ("the population keeps its size", all ((== 60) . sizeAfter) [ config { cfgAdaptive = True }, config { cfgDiverseElites = True }, config { cfgSemanticShare = 0.5 } ])
  , ("nothing exceeds the depth limit", all (all ((<= cfgMaxDepth config) . depth) . final)
        [ (searchOnly config) { cfgAdaptive = True, cfgSemanticShare = 0.8 }, (searchOnly config) { cfgSemanticShare = 0.8 } ])
  , ("forbidden functions do not appear in a population", all (legal rules) (final (searchOnly config) { cfgForbidden = rules }))
  , ("the best never gets worse with diverse elites", let h = map gsBestFitness (erHistory (run (searchOnly config) { cfgDiverseElites = True, cfgAdaptive = True } (mkSeed 3)))
                                                     in and (zipWith (>=) h (drop 1 h)))

  , ("family: constant", family "3 + 4" == Constant)
  , ("family: linear", family "2 x - y + 1" == Linear)
  , ("family: power law", family "3 x^2 / sqrt(y)" == PowerLaw)
  , ("family: polynomial", family "x^2 y + x - 1" == Polynomial 3)
  , ("family: expanded before it is named", family "(x + 1) (x - 1)" == Polynomial 2)
  , ("family: rational", family "x / (y + 2)" == Rational)
  , ("family: radical", family "sqrt(x^2 + y^2)" == Radical)
  , ("family: exponential", family "2 exp(-x)" == Exponential)
  , ("family: logarithmic", family "x log(y)" == Logarithmic)
  , ("family: trigonometric", family "x sin(y)" == Trigonometric)
  , ("family: piecewise", family "abs(x - 2)" == Piecewise)
  , ("family: several at once", family "exp(-x) sin(y)" == Mixed)

  , ("a study of an exact law finds it stable", stable)
  , ("the held-out ends are outside what was fitted", either (const False) (any ((== "outside the range") . ckName) . stChecks) studied)
  , ("a study is repeatable", fmap stLaw studied == fmap stLaw studied')
  , ("nested validation fits every outer fold once", fmap (length . neFolds) nested == Right 4)
  , ("and needs something to choose from", isLeft (nestedCrossValidation [] 4 3 data' (mkSeed 1)))
  ]
  where
    family = familyOf . parsed
    pieces f = piecewise config (table f)
    few n = either error id (mkDataset ["x"] [ ([fromIntegral i], fromIntegral i) | i <- [1 .. n :: Int] ])
    exact f = any (\(_, e) -> and [ abs (eval (dpInputs p) e - dpTarget p) < 1.0e-6 | p <- datasetPoints (table f) ]) (pieces f)
    same cfg = erBest (run (searchOnly cfg) (mkSeed 9)) == erBest (run (searchOnly cfg) (mkSeed 9))
    searchOnly cfg = cfg { cfgSolveFirst = False, cfgStepwise = False, cfgLinks = False, cfgTargetFitness = 0 }
    -- Five generations by hand, to look at the whole population.
    final cfg = map indExpr (populationIndividuals (fst (go (0 :: Int) (initPopulation cfg frequencies ds (mkSeed 2)))))
      where
        ds = table (\x y -> x * y + sin x)
        frequencies = frequencyTable cfg ds
        go :: Int -> (Population, Seed) -> (Population, Seed)
        go 5 done = done
        go n (p, s) = go (n + 1) (nextGeneration cfg frequencies ds n p s)
    sizeAfter = length . final . searchOnly
    data' = table (\x y -> 2 * x * y + 1)
    studied = study config data' data' (mkSeed 4)
    studied' = study config data' data' (mkSeed 4)
    stable = either (const False) (all trSame . concatMap ckTrials . stChecks) studied
    nested = nestedCrossValidation [("a", config), ("b", config { cfgPieces = True })] 4 3 data' (mkSeed 1)
