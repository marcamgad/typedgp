-- | What is told about a result: settings, studies, comparisons, reports, units
-- and the tables the benchmark runs on. The words are checked for the numbers
-- and names in them, not letter by letter.
module ResultsSpec (tests) where

import Data.Either (isLeft)
import Data.List (isInfixOf, isPrefixOf, nub, sort)
import Data.Maybe (isJust, isNothing)

import TypedGP.Benchmark
import TypedGP.Compare
import TypedGP.Config
import TypedGP.Consensus
import TypedGP.Constants (ConstantReport (..), Estimate (..), Simplification (..))
import TypedGP.Data.Dataset
import TypedGP.Dynamics (Series (..))
import TypedGP.Equivalence (Comparison (..), Equivalence (..))
import TypedGP.Eval (eval)
import TypedGP.Evolution (evolve)
import TypedGP.Expr (Expr (..))
import TypedGP.Family
import TypedGP.Fields
import TypedGP.Parse (parseFormula)
import TypedGP.Pretty (pretty)
import TypedGP.Random (Seed, mkSeed, nextGaussian, nextRange)
import TypedGP.Report
import TypedGP.Study
import TypedGP.Symmetry
import TypedGP.Systems
import TypedGP.UnitSearch
import TypedGP.Units
import TypedGP.Uncertainty (BootstrapResult (..), ConstantEstimate (..))

parsed :: String -> Expr
parsed = either error id . parseFormula ["x", "y", "m", "v", "t", "g", "l"]

table :: [String] -> [[Double]] -> ([Double] -> Double) -> Dataset
table names rows f = either error id (mkDataset names [ (r, f r) | r <- rows ])

says :: String -> [String] -> Bool
says text = all (`isInfixOf` text)

-- | Random rows, each value between 1 and 4.
draws :: Int -> Int -> Seed -> [[Double]]
draws n k s0 = take n (go s0)
  where
    go s = let (r, s') = row k s in r : go s'
    row :: Int -> Seed -> ([Double], Seed)
    row 0 s = ([], s)
    row i s = let { (a, s1) = nextRange 1 4 s; (r, s2) = row (i - 1) s1 } in (a : r, s2)

noise :: Seed -> [Double]
noise s = let (e, s') = nextGaussian s in e : noise s'

close :: Double -> Double -> Bool
close a b = abs (a - b) <= 1.0e-9 * (1 + abs a + abs b)

small :: Config
small = defaultConfig { cfgVariables = ["x"], cfgPopulationSize = 40, cfgGenerations = 2, cfgRefineCount = 4 }

-- Settings -------------------------------------------------------------------------------

settings :: [(String, Bool)]
settings =
  [ ("each setting out of range is refused, for its own reason", and [ either (\ps -> length ps == 1 && says (concat ps) [word]) (const False) (validateConfig (f defaultConfig)) | (f, word) <- wrong ])
  , ("and the reasons are given together", either length (const 0) (validateConfig (foldr fst defaultConfig (take 4 (drop 6 wrong)))) == 4)
  , ("settings at the ends of their ranges are taken", all (either (const False) (const True) . validateConfig)
      [ defaultConfig, classicConfig, defaultConfig { cfgHoldout = Just 0.5 }, defaultConfig { cfgErrorMetric = Huber 0.1 }, defaultConfig { cfgCrossoverRate = 1, cfgMutationRate = 0 }, defaultConfig { cfgGenerations = 0, cfgElitism = 0, cfgRefineCount = 0, cfgParsimony = 0, cfgConstRange = (1, 1), cfgSemanticShare = 1 } ])
  , ("each switch sets its own setting, and reads nothing but on and off", and
      [ fmap (fmap describeConfig) (engineFlag f "ON" defaultConfig) /= fmap (fmap describeConfig) (engineFlag f "off" defaultConfig)
        && oneLine [ either (const Nothing) (Just . changed) r | Just r <- [engineFlag f "off" defaultConfig, engineFlag f "on" defaultConfig] ] && maybe False isLeft (engineFlag f "maybe" defaultConfig)
      | f <- switches ])
  , ("each number is read, and nothing else is", and [ maybe False (either (const False) ((== want) . get)) (engineFlag f v defaultConfig) && maybe False isLeft (engineFlag f "x" defaultConfig) && maybe False isLeft (engineFlag f (v ++ "z") defaultConfig)
      | (f, v, get, want) <- [ ("--semantic-share", "0.25", cfgSemanticShare, 0.25), ("--max-cancellation", "7.5", cfgMaxCancellation, 7.5), ("--solver-steps", "9", fromIntegral . cfgSolverSteps, 9), ("--refine-count", "3", fromIntegral . cfgRefineCount, 3) ] ])
  , ("the engines, the solvers, weights and rules", and
      [ fmap (fmap describeConfig) (engineFlag "--engine" "classic" defaultConfig) == Just (Right (describeConfig classicConfig)), fmap (fmap describeConfig) (engineFlag "--engine" "V3" defaultConfig) == Just (Right (describeConfig defaultConfig))
      , fmap (fmap describeConfig) (engineFlag "--engine" "v2" defaultConfig) == Just (Right (describeConfig (version2Engine defaultConfig))), maybe False isLeft (engineFlag "--engine" "v9" defaultConfig)
      , fmap (fmap cfgSolver) (engineFlag "--solver" "simplex" defaultConfig) == Just (Right Simplex), fmap (fmap cfgSolver) (engineFlag "--solver" "Regression" classicConfig) == Just (Right Regression), maybe False isLeft (engineFlag "--solver" "guess" defaultConfig)
      , fmap (fmap cfgOperatorWeights) (engineFlag "--weights" "sin=0, exp=2" defaultConfig) == Just (Right [("sin", 0), ("exp", 2)]), maybe False isLeft (engineFlag "--weights" "sine=1" defaultConfig), maybe False isLeft (engineFlag "--weights" "sin" defaultConfig), maybe False isLeft (engineFlag "--weights" "sin=-1" defaultConfig)
      , fmap (fmap (length . cfgForbidden)) (engineFlag "--forbid" "sin in sin" defaultConfig) == Just (Right 1), isNothing (engineFlag "--unknown" "on" defaultConfig) ])
  , ("a target the user chose outlives the change of engine", fmap (fmap cfgTargetFitness) (engineFlag "--engine" "classic" defaultConfig { cfgTargetFitness = 0.3 }) == Just (Right 0.3) && cfgTargetFitness classicConfig == 0.05)
  , ("the weight of an operator", operatorFactor defaultConfig { cfgOperatorWeights = [("sin", 3)] } "sin" == 3 && operatorFactor defaultConfig "sin" == 1)
  , ("the help names every flag", all (`isInfixOf` unlines engineUsage) (switches ++ ["--engine", "--forbid", "--weights", "--semantic-share", "--solver", "--solver-steps", "--refine-count", "--max-cancellation"]))
  , ("the settings are listed with their values, each once", let ls = describeConfig defaultConfig; names = map (takeWhile (/= ':')) ls in length (nub names) == length names && length ls > 50 && says (unlines ls) ["population      : 600", "generations     : 60", "variables       : x y", "holdout         : none", "metric          : RMSE"])
  , ("those that are off unless asked for are listed when they are on", let ls = describeConfig defaultConfig { cfgPieces = True, cfgAdaptive = True, cfgDiverseElites = True, cfgSemanticShare = 0.5, cfgForbidden = [("sin", "exp")], cfgOperatorWeights = [("sin", 2)], cfgGuide = True, cfgHoldout = Just 0.25 } in
      length ls == length (describeConfig defaultConfig) + 7 && says (unlines ls) ["pieces", "adaptive", "diverse elites", ": 0.5", "sin-in-exp", "sin=2.0", "neural guide", ": 0.25"])
  , ("the names of the error measures and the ways to select", map parseErrorMetric ["RMSE", "mse", "mae", "huber", "r2"] == [Just RMSE, Just MSE, Just MAE, Just (Huber defaultHuberDelta), Nothing]
      && map parseSelectionStrategy ["tournament", "roulette", "fitnessproportional", "proportional", "Pareto", "nsga2", "lexicase", "epsilon-lexicase", "agefitness", "age-fitness", "afpo", "best"]
         == [Just Tournament, Just FitnessProportional, Just FitnessProportional, Just FitnessProportional, Just Pareto, Just Pareto, Just Lexicase, Just Lexicase, Just AgeFitness, Just AgeFitness, Just AgeFitness, Nothing])
  ]
  where
    switches = [ "--linear-scaling", "--relative-fitness", "--grow-during", "--grow-terms", "--distinct-elites", "--final-polish", "--stepwise", "--links", "--solve-first", "--clean-result", "--description-length", "--canonical", "--pieces", "--adaptive", "--diverse-elites", "--guide" ]
    changed c = length (filter (`notElem` describeConfig defaultConfig) (describeConfig c)) + length (filter (`notElem` describeConfig c) (describeConfig defaultConfig))
    -- One of the two values is the usual one, the other changes one line.
    oneLine rs = sort rs `elem` [[Just 0, Just 1], [Just 0, Just 2]]
    wrong =
      [ (\c -> c { cfgPopulationSize = 1, cfgElitism = 0, cfgRefineCount = 0 }, "population size"), (\c -> c { cfgGenerations = -1 }, "generation count"), (\c -> c { cfgMaxInitialDepth = 0 }, "initial depth"), (\c -> c { cfgMaxDepth = 1 }, "maximum depth"), (\c -> c { cfgCrossoverRate = -0.1 }, "crossover rate"), (\c -> c { cfgMutationRate = -0.1 }, "mutation rate")
      , (\c -> c { cfgCrossoverRate = 0.9 }, "must not exceed 1"), (\c -> c { cfgTournamentSize = 0 }, "tournament"), (\c -> c { cfgParsimony = -1 }, "parsimony"), (\c -> c { cfgDomainPenalty = -1 }, "domain penalty"), (\c -> c { cfgAgeInjection = -1 }, "age injection"), (\c -> c { cfgPointMutationShare = 0.95 }, "together"), (\c -> c { cfgPointMutationShare = -0.1 }, "point mutation"), (\c -> c { cfgHoistMutationShare = -0.1 }, "hoist mutation")
      , (\c -> c { cfgSemanticShare = 2 }, "semantic"), (\c -> c { cfgTerminalProb = 2 }, "terminal"), (\c -> c { cfgConstProb = 2 }, "constant probability"), (\c -> c { cfgElitism = -1 }, "elitism"), (\c -> c { cfgElitism = 600 }, "elitism"), (\c -> c { cfgBinderProb = 2 }, "binder probability"), (\c -> c { cfgBinderMaxTerms = 0 }, "binder term"), (\c -> c { cfgBinderDepthLimit = -1 }, "binder depth"), (\c -> c { cfgConstJitter = -1 }, "jitter")
      , (\c -> c { cfgConstRange = (1, 0) }, "constant range"), (\c -> c { cfgVariables = [] }, "at least one variable"), (\c -> c { cfgVariables = ["x", ""] }, "not be empty"), (\c -> c { cfgVariables = ["x", "x"] }, "distinct"), (\c -> c { cfgTargetFitness = -1 }, "target fitness"), (\c -> c { cfgParallelChunk = 0 }, "chunk"), (\c -> c { cfgBootstrapSamples = -1 }, "bootstrap"), (\c -> c { cfgFrequencySeedWeight = 2 }, "seed weight"), (\c -> c { cfgFrequencySeedTopK = 0 }, "top-k")
      , (\c -> c { cfgFrequencySignalThreshold = 0 }, "threshold"), (\c -> c { cfgFrequencyResolution = 0 }, "resolution"), (\c -> c { cfgLexicaseMaxCases = -1 }, "case cap"), (\c -> c { cfgRefineEvery = 0 }, "interval"), (\c -> c { cfgMaxCancellation = 0.5 }, "cancellation"), (\c -> c { cfgSolverSteps = -1 }, "solver step"), (\c -> c { cfgRefineCount = 600 }, "refinement count"), (\c -> c { cfgErrorMetric = Huber 0 }, "Huber"), (\c -> c { cfgRefineIterations = 0 }, "iteration budget")
      , (\c -> c { cfgHoldout = Just 0.6 }, "holdout"), (\c -> c { cfgHoldout = Just 0 }, "holdout") ]

-- A study ----------------------------------------------------------------------------------

-- | Forty rows of @3 x^2 + 1@ with noise, and twenty more.
measured, unseen :: Dataset
measured = noisy 40 1
unseen = noisy 20 2

noisy :: Int -> Int -> Dataset
noisy n s = either error id (mkDataset ["x"] [ ([x], 3 * x * x + 1 + 0.3 * e) | ([x], e) <- zip (draws n 1 (mkSeed (fromIntegral s))) (noise (mkSeed (fromIntegral (s + 50)))) ])

aStudy :: Either String Study
aStudy = study small measured unseen (mkSeed 4)

studies :: [(String, Bool)]
studies =
  [ ("the baselines are what they say", withStudy (\s -> [ n | (n, _, _) <- stBaselines s ] == ["mean", "linear regression", "quadratic regression"]
      && (case [ (a, b) | (_, a, b) <- stBaselines s ] of { [(a, a'), (b, b'), (c, c')] -> a > b && b > c && a' > b' && b' > c' && c < 0.5 && abs (a / datasetTargetSpread measured - 1) < 0.02; _ -> False })))
  , ("how far a prediction moves with its input", withStudy (\s -> case stAmplification s of { [("x", a)] -> a > 0.005 && a < 0.02; _ -> False }))
  , ("every repetition has an error where there are unseen rows", withStudy (\s -> [ (length (ckTrials c), length [ () | t <- ckTrials c, isJust (trError t) ]) | c <- stChecks s ] == [(12, 12), (6, 0), (6, 0), (2, 2)]))
  , ("the study in words has the law, its errors and every check", withStudy (\s -> let text = unlines (renderStudy small s) in
      says text (["## The law", pretty (stLaw s), "Fitted to 40 rows; 20 more", "| mean |", "| linear regression |", "Measured for x from", "An error of 1% of its spread in x", "## Settings", "population      : 40", "## Its constants"] ++ map ckName (stChecks s)) && not ("**Undefined" `isInfixOf` text)))
  , ("the share of repetitions decides the verdict", and [ withStudy (\s -> let s' = s { stChecks = [Check "c" "m" ([ Trial (stLaw s) (i <= k) (Just 0.02) | i <- [1 .. 10] ])] } in
        close (stability s') (fromIntegral k / 10) && says (unlines (renderStudy small s')) [verdict, record, show k ++ " of 10", "2.00%"])
      | (k, verdict, record) <- [(10 :: Int, "**The form is stable**", "21 times out of 23"), (9, "is stable", "21 times"), (7, "fairly stable", "8 times out of 9"), (5, "fairly stable", "8 times"), (2, "not settled by these data", "12 times out of 34")] ])
  , ("without repetitions nothing is stable", withStudy (\s -> stability s { stChecks = [] } == 0))
  , ("other laws are listed with who found them, and why they come second", withStudy (\s ->
      let other = (rival (parsed "15 x - 13") 2) { fnRegression = True }; c = stConsensus s
          text v = unlines (renderStudy small s { stConsensus = c { csFindings = take 1 (csFindings c) ++ [other] }, stRival = v })
          v0 = versus small measured (Just unseen) (stLaw s) (parsed "15 x - 13")
      in says (text (Just v0)) ["15 * x - 13", "2 of 6 searches and regression", "the first is preferred", "To tell them apart, measure at x = "] && says (text (Just v0 { vsEvidence = 1 })) ["2.7 to one", "too little to choose"] && says (text (Just v0 { vsEvidence = 30 })) ["more than a hundred million"] && not ("is preferred" `isInfixOf` text Nothing)
         && says (unlines (renderStudy small s { stConsensus = c { csFindings = take 1 (csFindings c) } })) ["No search returned another one."]))
  , ("where the law is not defined, and constants there are none of, it says so", withStudy (\s -> says (unlines (renderStudy small s { stLaw = parsed "sqrt(x - 2)", stConstants = Nothing })) ["**Undefined in ordinary arithmetic on", "nothing to estimate them from"]))
  , ("settings chosen inside every fold", case nestedCrossValidation [("wide", small), ("narrow", small { cfgStepwise = False, cfgLinks = False, cfgSolveFirst = False, cfgPopulationSize = 6, cfgGenerations = 0, cfgFinalPolish = False })] 3 2 measured (mkSeed 2) of
      Right n -> length (neInner n) == 3 && all (\(name, _, e) -> name == "wide" && e < 0.2) (neFolds n) && says (unlines (renderNested n)) ["fold 1  wide", "fold 3  wide", "error on unseen rows", "promised by the choice"]
      Left _ -> False)
  , ("and too few rows for that", isLeft (nestedCrossValidation [("a", small)] 20 2 measured (mkSeed 2)))
  -- Several searches.
  , ("agreement in words", says (unlines (renderConsensusText many)) ["Consensus of 6 independent searches: 8 distinct law(s)", "1. 2 * x", "support 5/6 and regression", "holdout error 0.250000", "agree to within 12.5%", "differs from 1 by", "beyond it", "over 10000%", "to tell them apart, measure at x = 3", "undefined in ordinary arithmetic on 25.0%", "... and 2 more"])
  , ("and as JSON", says (encodeJson (consensusJson many)) ["\"mode\": \"consensus\"", "\"runs\": 6", "\"training_size\": 40", "\"support\": 5", "\"constant_spread\": 0.125", "\"holdout_error\": null", "\"invalid_share\": 0.25"])
  , ("laws are grouped by their form, or their values", map length (groupByLaw id [measured] [parsed "2 x^2 + 1", parsed "x", parsed "3 x^2 + 2", parsed "x + 0 * x", parsed "exp(x)"]) == [2, 2, 1] && sameLaw [measured] (parsed "(x + 1)^2") (parsed "x^2 + 2 x + 1") && not (sameLaw [measured] (parsed "x^2") (parsed "x^3")))
  , ("a consensus needs a run", isLeft (consensus small measured Nothing []))
  -- A formula beside another.
  , ("two formulas in words", let v = versus small measured (Just unseen) (parsed "3 x^2 + 1") (parsed "15 x - 13") in says (unlines (renderVersus v)) ["yours : 15 * x - 13", "found : 3 * (x * x) + 1", "relation       different", "holdout rmse", "very strong for the one found", "A measurement there", "x = "]
      && and [ says (unlines (renderVersus v { vsEvidence = e, vsOtherUndefined = 0.5 })) [w, "undefined on 50.0% of rows"] | (e, w) <- [(0.2, "about even"), (2, "weak for the one found"), (-2, "weak for yours"), (-5, "strong for yours"), (-50, "very strong for yours")] ]
      && not (any ("evidence" `isInfixOf`) (renderVersus v { vsLevel = SameValues })))
  , ("and as JSON, too", let v = versus small measured (Just unseen) (parsed "3 x^2 + 1") (parsed "15 x - 13") in says (encodeJson (versusJson v)) ["\"relation\": \"different\"", "\"log_odds_for_found\"", "\"decisive\": {", "\"inputs\": {"] && says (encodeJson (versusJson v { vsDecisive = Nothing, vsOtherHoldout = Nothing })) ["\"decisive\": null", "\"holdout_rmse\": null"])
  , ("inputs of either sign, and of one, are stretched as they should be", all (\ds -> isJust (vsDecisive (versus small ds Nothing (parsed "x") (parsed "x^2 + 7")))) [ table ["x"] [ [s * k + d] | k <- [1 .. 20] ] sum | (s, d) <- [(1, 0), (-1, 0), (1, -10)] ])
  ]
  where
    withStudy f = either (const False) f aStudy
    rival law n = Finding { fnFormula = law, fnSupport = n, fnRegression = False, fnFitness = 1, fnTrainingError = 0.5, fnHoldoutError = Nothing, fnConstantSpread = Nothing, fnInvalidShare = 0, fnInside = 0.2, fnBeyond = Just 200, fnDecisive = Just ([("x", 3)], 6, 9) }
    many = Consensus 6 40 20 ((rival (parsed "2 x") 5) { fnRegression = True, fnHoldoutError = Just 0.25, fnConstantSpread = Just 0.125 } : [ (rival (parsed ("x^" ++ show k)) 1) { fnInvalidShare = if k == 3 then 0.25 else 0 } | k <- [2 .. 8 :: Int] ]) True

-- A report ----------------------------------------------------------------------------------

aReport :: Either String Report
aReport = fmap (buildReport cfg 5 1.25 (Just boot)) (either (Left . show) Right (evolve cfg measured (mkSeed 5)))
  where
    cfg = small { cfgHoldout = Just 0.25, cfgTargetFitness = 0 }
    boot = BootstrapResult { brExpr = parsed "3 x^2 + 1", brEstimates = [ConstantEstimate 0 3 3.01 0.05 2.9 3.1, ConstantEstimate 1 1 1.02 0.2 0.6 1.4], brSamples = 50, brSeed = mkSeed 1 }

reports :: [(String, Bool)]
reports =
  [ ("constants, warnings, the bootstrap and the front are all in the text", withReport (\r -> says (unlines (renderReportText (full r)))
      ["did not reach target 0.0000", "WARNING 1: ", "WARNING 2: second", "Constants, with 95% intervals", "not determined: another constant", "Simpler, and as likely", "over 1000 to 1", "odds 20 to 1", "Constant estimates (95% bootstrap", "#1", "[0.6000, 1.4000]", "Pareto front", "   3 nodes", "With bootstrap standard errors"]))
  , ("a long warning is broken into lines, with every word", withReport (\r -> let ls = renderReportText (full r); begin = dropWhile (not . isPrefixOf "WARNING 1") ls in length (takeWhile (not . isPrefixOf "WARNING 2") begin) > 1 && all ((<= 80) . length) (takeWhile (not . isPrefixOf "!!!") begin) && length (filter (== "word") (words (unlines begin))) == 40))
  , ("the verdicts", withReport (\r -> and [ says (unlines (renderReportText r { repTargetReached = True, repHoldoutError = h, repTrainingError = 1 })) ["converged", w] | (h, w) <- [(Nothing, "not measured"), (Just 2.5, "noticeably worse"), (Just 50, "far worse than training"), (Just (1 / 0), "Infinity"), (Just (0 / 0), "NaN")] ]))
  , ("without them it is shorter", withReport (\r -> let t = unlines (renderReportText r { repAnalysis = Nothing, repAnnotatedFormula = Nothing, repConstants = [], repParetoFront = [], repWarnings = [] }) in not (any (`isInfixOf` t) ["WARNING", "Constants, with", "bootstrap", "Pareto"])))
  , ("and in the JSON", withReport (\r -> says (renderReportJson (full r)) ["\"replacements\": [", "\"odds\": 20.0", "\"standard_error\": null", "\"standard_error\": 0.1", "\"bootstrap_mean\": 3.01", "\"ci_upper\": 1.4", "\"second\""] && says (renderReportJson (full r) { repHoldoutError = Nothing, repAnalysis = Nothing, repAnnotatedFormula = Nothing }) ["\"holdout_error\": null", "\"simplest\": null", "\"annotated_formula\": null"]))
  , ("every control character is escaped", escapeJsonString "\b\f\n\r\t\1\"\\" == "\"\\b\\f\\n\\r\\t\\u0001\\\"\\\\\"")
  , ("each family has a name of its own", [ familyOf (parsed f) | (f, _) <- families ] == map snd families && length (nub (map (familyName . snd) families)) == length families)
  , ("symmetries in words", [ any (w `isInfixOf`) (map renderSymmetry (symmetries ds law)) | (ds, law, w) <- symmetric ] == map (const True) symmetric)
  ]
  where
    withReport f = either (const False) f aReport
    full r = r { repWarnings = [unwords (replicate 40 "word"), "second"], repParetoFront = [FrontEntry 3 0.5 "x + 1", FrontEntry 5 0.25 "x * x + 1"], repTargetReached = False
               , repAnalysis = Just (ConstantReport (parsed "3.01 x^2 + 0.98") [Estimate 3.01 (Just 0.1) 2.8 3.2, Estimate 0.98 Nothing (-1 / 0) (1 / 0)] (parsed "3 x^2 + 1") [Simplification 3.01 3 5000, Simplification 0.98 1 20] 0.3 0.31) }
    families = [ ("4", Constant), ("2 x + 1", Linear), ("3 x^2 y", PowerLaw), ("x^3 + x", Polynomial 3), ("(x + 1) / (x + 2)", Rational), ("sqrt(x) + x", Radical), ("exp(x) + 1", Exponential), ("log(x)", Logarithmic), ("sin(x)", Trigonometric), ("abs(x - 1)", Piecewise), ("gamma(x)", Special), ("sin(x) + exp(x)", Mixed) ]
    plane = table ["x", "y"] [ [a, b] | a <- [-3, -2, -1, 1, 2, 3], b <- [-2.5, -1.5, 0.5, 1.7, 3.1] ]
    symmetric = [ (plane (const 0), parsed f, w) | (f, w) <- [("x y", "can be exchanged"), ("x^2 + y^2", "Turning the plane of"), ("x^2 + y", "sign of x does not matter"), ("x^3", "changes the sign of the result"), ("x - y", "Shifting: add"), ("x / y", "unchanged."), ("x^2 y", "multiplies the result by 4"), ("x + y", "multiplied by s^1") ] ]

-- Units --------------------------------------------------------------------------------------

unitTests :: [(String, Bool)]
unitTests =
  [ ("units that are the same", and [ sameUnit a b | (a, b) <-
      [ ("t", "Mg"), ("ohm", "V/A"), ("F", "C/V"), ("H", "ohm s"), ("Wb", "V s"), ("T", "Wb / m^2"), ("N", "kg m s^-2"), ("Hz", "s^-1"), ("Pa", "N/m^2"), ("W", "V*A"), ("km2", "km km"), ("1", "m/m"), ("m2", "m^2") ] ])
  , ("the size of each", and [ either (const False) (close s . unitSize) (parseUnit u) | (u, s) <- [("day", 86400), ("h", 3600), ("min", 60), ("bar", 1.0e5), ("ft", 0.3048), ("in", 0.0254), ("deg", pi / 180), ("rad", 1), ("eV", 1.602176634e-19), ("t", 1000), ("g", 1.0e-3), ("L", 1.0e-3), ("km/h", 1 / 3.6), ("uA", 1.0e-6), ("mV", 1.0e-3), ("cm", 0.01), ("nF", 1.0e-9), ("MW", 1.0e6), ("GHz", 1.0e9)] ])
  , ("a unit of one's own needs braces", fmap unitDimension (parseUnit "{dollar}/h") == Right [("dollar", 1), ("s", -1)] && either (`says` ["unknown unit", "{dollar}"]) (const False) (parseUnit "dollar"))
  , ("what is no unit", all (isLeft . parseUnit) ["", "m^x", "m//s", "{}", "furlong"] && isLeft (parseUnits "=m") && isLeft (parseUnits "x m"))
  , ("dimensions in words", [ either id (renderDimension . unitDimension) (parseUnit u) | u <- ["1", "N", "s^-1", "m^0.5", "J/K"] ] == ["1", "kg m s^-2", "s^-1", "m^(1/2)", "kg m^2 K^-1 s^-2"])
  , ("the constants of nature have units, and fit together", all (either (const False) (const True) . parseUnit . snd . snd) constantsOfNature && abs (nature "eps0" * nature "mu0" * nature "c" ^ (2 :: Int) - 1) < 1.0e-8 && abs (nature "h" / (2 * pi) / nature "hbar" - 1) < 1.0e-8 && abs (nature "R" / (nature "kB" * 6.02214076e23) - 1) < 1.0e-8
      && abs (2 * pi ^ (5 :: Int) * nature "kB" ^ (4 :: Int) / (15 * nature "h" ^ (3 :: Int) * nature "c" ^ (2 :: Int)) / nature "sigma" - 1) < 1.0e-8 && close (nature "g0") 9.80665 && nature "G" > 6.6e-11 && nature "qe" < 1.7e-19)
  , ("the units of a formula, or why it has none", and [ either (\why -> either (`isInfixOf` why) (const False) want) (\d -> want == Right (renderDimension d)) (dimensionOf units (parsed f)) | (f, want) <-
      [ ("x - 0", Right "m"), ("0 - x", Right "m"), ("x - t", Left "subtract m and s"), ("x + t", Left "add m and s"), ("abs(x)", Right "m"), ("sqrt(x)", Right "m^(1/2)"), ("sin(x)", Left "argument of a function"), ("sin(x/x)", Right "1"), ("x^t", Left "as an exponent"), ("x^0.123456", Left "not a simple fraction"), ("2^(t/t)", Right "1"), ("x^1.5", Right "m^(3/2)"), ("y", Left "no units were given for y"), ("x^5000", Left "not a simple fraction") ] ]
      && dimensionOf units (Sum "i" (Const 1) (Const 3) (Mul (Var "i") (Var "x"))) == dimensionOf units (Var "x") && isLeft (dimensionOf units (Sum "i" (Var "x") (Const 3) (Var "i"))))
  , ("no product with the right units, and a constant that would give one", either (`says` ["--constants"]) (const False) (reductions units (dim "kg")) && isLeft (reductions [] (dim "kg")))
  , ("a power that some row does not allow", case reductions [("x", dim "m"), ("g", dim "m/s^2")] (dim "s") of
      Right (r : _) -> isLeft (reduceDataset r (table ["x", "g"] [[-1, 2], [2, 2]] sum)) && isLeft (reduceDataset r (table ["x", "g"] [[0, 2], [2, 2]] sum)) && isJust' (reduceDataset r (table ["x", "g"] [[1, 2], [2, 2]] sum))
      _ -> False)
  -- A search with a group left over: y = 2 x + 3 v t has two terms.
  , ("a law found with units has them, and its values", either (const False) (\r -> dimensionOf motion (urLaw r) == Right (dim "m") && urError r < 1.0e-6 && urTried r >= 1) moved)
  , ("and in words", either (const False) (\r -> says (unlines (renderUnitResult motion (dim "m") (parsed "2 x + 3 v t") r)) ["With units:", "law / scale", "3 inputs became 1.", "without units  p1 = ", "consistent."]
      && says (unlines (renderUnitResult motion (dim "m") (parsed "2 x + 3 t + sin(x)") r)) ["fits", "needs a coefficient in m s^-1", "impossible: it uses m as the argument"]) moved)
  , ("a root law with units: the time a pendulum takes", either (const False) (\r -> urError r < 1.0e-6 && dimensionOf swing (urLaw r) == Right (dim "s")) (searchWithUnits unitConfig { cfgVariables = ["l", "g"] } swing (dim "s") pendulum (mkSeed 1)))
  , ("rows that do not allow the law", isLeft (searchWithUnits unitConfig { cfgVariables = ["l", "g"] } swing (dim "s") (table ["l", "g"] [ [-l, 9] | l <- [1 .. 20] ] sum) (mkSeed 1)))
  , ("columns of a constant, and rows in base units", fmap (map dpInputs . take 1 . datasetPoints) (addConstants [("g", 9.8)] measured) == Right [ dpInputs p ++ [("g", 9.8)] | p <- take 1 (datasetPoints measured) ]
      && either (const False) (\ds -> map dpTarget (datasetPoints ds) == map ((* 1000) . dpTarget) (datasetPoints measured) && map (map snd . dpInputs) (datasetPoints ds) == map (map snd . dpInputs) (datasetPoints measured)) (toBaseUnits [] (Unit 1000 []) measured))
  ]
  where
    isJust' = either (const False) (const True)
    sameUnit a b = case (parseUnit a, parseUnit b) of { (Right u, Right w) -> unitDimension u == unitDimension w && abs (unitSize u / unitSize w - 1) < 1.0e-9; _ -> False }
    dim = either error unitDimension . parseUnit
    units = [("x", dim "m"), ("t", dim "s")]
    nature n = maybe 0 fst (lookup n constantsOfNature)
    motion = [("x", dim "m"), ("v", dim "m/s"), ("t", dim "s")]
    swing = [("l", dim "m"), ("g", dim "m/s^2")]
    unitConfig = small { cfgVariables = ["x", "v", "t"] }
    moved = searchWithUnits unitConfig motion (dim "m") (table ["x", "v", "t"] (draws 40 3 (mkSeed 8)) (\r -> case r of { [x, v, t] -> 2 * x + 3 * v * t; _ -> 0 })) (mkSeed 1)
    pendulum = table ["l", "g"] (draws 40 2 (mkSeed 8)) (\r -> case r of { [l, g] -> 2 * pi * sqrt (l / g); _ -> 0 })

-- Tables to run on ---------------------------------------------------------------------------------

tablesToRunOn :: [(String, Bool)]
tablesToRunOn =
  [ ("each condition changes the rows as its name says", and [ either (const False) (check p) (fst (generateUnder c (applyVariant c p) 60 (mkSeed 3))) | p <- take 6 suite, (c, check) <- [(SmallSample, \_ ds -> datasetSize ds == 15), (NarrowRange, narrow), (LogSampled, inside), (Correlated, correlated), (NoisyInputs, \_ ds -> datasetSize ds == 60), (Censored, \_ ds -> datasetSize ds <= 60 && datasetSize ds >= 5), (NoiseLevel 10, inside), (Clean, inside)] ])
  , ("without noise the targets are the law's", and [ either (const False) (\ds -> and [ close (dpTarget r) (probTruth p (dpInputs r)) | r <- datasetPoints ds ]) (fst (generateUnder c p { probNoise = Noiseless } 40 (mkSeed 5))) | p <- take 8 suite, c <- [NarrowRange, LogSampled, Correlated, Clean] ])
  , ("noisy inputs move, and their targets do not", case (fst (generateUnder NoisyInputs law 40 (mkSeed 5)), fst (generateUnder Clean law 40 (mkSeed 5))) of
      (Right a, Right b) -> map dpTarget (datasetPoints a) == map dpTarget (datasetPoints b) && map dpInputs (datasetPoints a) /= map dpInputs (datasetPoints b)
      _ -> False)
  , ("the conditions and their names", map variantName conditions == ["noise1", "noise10", "noise20", "small", "narrow", "log", "correlated", "inputs", "censored"] && length (nub (map variantName (variants ++ conditions))) == length variants + length conditions)
  , ("a summary counts what its runs say", let s = summarise "p" "v" [run 1 True (Just SameForm), run 2 False (Just SameStructure), run 3 True Nothing, run 6 False (Just Different)] in
      (psRuns s, psRecoveryRate s, psExactRate s, psLawRate s, psStructureRate s) == (4, 0.5, 0.5, 0.25, 0.5) && (psSimplestRate s, psUndefinedRate s, psFalseDiscoveryRate s) == (0.5, 0.75, 0.5) && (psMedianTestNRmse s, psMedianExtrapNRmse s, psMedianComplexity s, psMedianSeconds s) == (2.5, 5, 25, 0.25) && psOperatorsUsed s == ["sin", "add"] && (psProblem s, psVariant s) == ("p", "v"))
  , ("a summary of nothing", let s = summarise "p" "v" [] in psRuns s == 0 && psRecoveryRate s == 0 && psMedianSeconds s == 0)
  , ("medians", map median [[], [3], [4, 1], [9, 1, 5]] == [0, 3, 2.5, 5])
  -- Along a path without noise nothing changes in what is said to be conserved.
  , ("what a system conserves stays the same", and [ either (const False) (\(series, _) -> let vs = [ eval (zip (map fst (srStates series)) row) law' | row <- columns (map snd (srStates series)) ] in length vs == 200 && maximum vs - minimum vs < 1.0e-3 * (1 + maximum (map abs vs))) (sampleSystem 0 2 s)
      | s <- developmentSystems ++ testSystems, Just q <- [syConserved s], let law' = either error id (parseFormula (map fst (syLaws s)) q) ] && length [ () | s <- developmentSystems ++ testSystems, isJust (syConserved s) ] >= 6)
  , ("the fields follow their equations", and [ either (const False) (\l -> sort [ t | (a, _, t) <- flTerms l, abs a > 0.05 ] == sort (map snd (fcLaw c)) && and [ abs (a - b) < 0.15 * abs b | (a, _, t) <- flTerms l, (b, t') <- fcLaw c, t == t' ]) (discoverField (sampleField 0 1 c)) | c <- developmentFields ++ testFields, fcName c /= "forced" ])
  ]
  where
    law = case suite of { (p : _) -> p; [] -> error "no problems" }
    columns cs = [ [ v | (v : _) <- map (drop i) cs ] | i <- [0 .. length (concat (take 1 cs)) - 1] ]
    inputs ds = [ v | r <- datasetPoints ds, (_, v) <- dpInputs r ]
    inside p ds = let (a, b) = probDomain p in all (\v -> v >= a - 1.0e-9 && v <= b + 1.0e-9) (inputs ds) && datasetSize ds == 60
    narrow p ds = let { (a, b) = probDomain p; w = (b - a) / 10 } in all (\v -> abs (v - (a + b) / 2) <= w + 1.0e-9) (inputs ds)
    correlated p ds = let (a, b) = probDomain p in all (\r -> case map snd (dpInputs r) of { (v : rest) -> all (\u -> abs (u - v) <= 0.3 * (b - a) + 1.0e-9) rest; [] -> False }) (datasetPoints ds)
    run k good level = ProblemResult
      { prProblem = "p", prVariant = "v", prSeed = 1, prRecovered = good, prExact = good, prTestNRmse = k, prTrainError = 0, prHoldoutError = Nothing, prExtrapNRmse = 2 * k, prComplexity = round (10 * k), prGenerations = 1, prSeconds = k / 10, prOperators = if good then ["sin"] else ["sin", "add"]
      , prFalseDiscovery = not good, prFormula = "x", prExpr = Var "x", prComparison = fmap (`Comparison` Nothing) level, prSimplestIsLaw = good, prUndefined = if k < 2 then 0 else 0.1 }

tests :: [(String, Bool)]
tests = settings ++ studies ++ reports ++ unitTests ++ tablesToRunOn
