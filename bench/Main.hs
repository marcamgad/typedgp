-- | Benchmark runner.
--
-- Runs the family-spanning suite in "TypedGP.Benchmark" and reports the
-- metrics that distinguish a better search from a luckier one. As with the
-- main CLI, no search logic lives here: this drives 'evolve' and formats
-- what comes back.
--
-- Typical use is a before/after comparison across a change to the engine:
--
-- > typedgp-bench --seeds 5 --format json > before.json
-- > ...make a change...
-- > typedgp-bench --seeds 5 --format json > after.json
--
-- Everything is seeded explicitly, so two runs of the same command produce
-- byte-identical output and a diff means a real change.
module Main (main) where

import Control.Exception (evaluate)
import Control.Monad (forM, forM_, unless, when)
import Data.Maybe (isJust)
import Data.List (intercalate, isInfixOf, sort)
import Data.Word (Word64)
import GHC.Clock (getMonotonicTime)
import Numeric (showFFloat)
import System.CPUTime (getCPUTime)
import System.Environment (getArgs)
import System.Exit (exitFailure, exitSuccess)
import System.IO
  ( BufferMode (LineBuffering)
  , hFlush
  , hSetBuffering
  , hSetEncoding
  , stdout
  , utf8
  )

import TypedGP.Benchmark
  ( Problem (..)
  , ProblemResult (..)
  , ProblemSummary (..)
  , Variant (..)
  , applyVariant
  , generateClean
  , conditions
  , generateNoisy
  , generateUnder
  , normalisedRmse
  , problemsNamed
  , exactThreshold
  , recoveryThreshold
  , summarise
  , variantName
  , variants
  )
import TypedGP.Config
  ( Config (..)
  , defaultConfig
  , engineFlag
  , engineUsage
  , parseErrorMetric
  , parseSelectionStrategy
  )
import TypedGP.Data.Dataset (Dataset, parseDouble, renderDataset, splitDataset)
import TypedGP.DomainStats
  ( DomainBreakdown
  , breakdownCount
  , breakdownInvalid
  , breakdownOver
  , breakdownTotal
  , legacyPowExposure
  )
import TypedGP.Eval (DomainError (..), eval)
import TypedGP.Evolution (EvolutionResult (..), evolve)
import TypedGP.Gen.Grow (rampedHalfAndHalfWith)
import TypedGP.Spectral (frequencyTable)
import TypedGP.Expr (Expr, countNodes, flatten, freeVariables, opName)
import TypedGP.Constants (ConstantReport (..), analyseConstants)
import TypedGP.Equivalence (Comparison (..), Equivalence (..), compareLaws, equivalenceName)
import TypedGP.Feynman (feynmanRest, feynmanSuite)
import TypedGP.Fitness (Fitness (..), undefinedShare)
import TypedGP.Laws (lawOf)
import TypedGP.Population (Individual (..))
import TypedGP.Parse (parseFormula)
import TypedGP.Physics (physicsSecond, physicsSuite)
import TypedGP.Regimes (regimesDevelopment, regimesTest)
import TypedGP.Pretty (pretty)
import TypedGP.Random (Seed, mkSeed, nextInt, nextRange)
import TypedGP.Exact.Interval (contains, evalInterval)
import qualified TypedGP.Exact.Interval as I
import TypedGP.Exact.Normal (Outcome (..), compareTerms)
import qualified TypedGP.Exact.Term as X
import TypedGP.Exact.Check (check, renderVerdict)
import TypedGP.Exact.Json (parseJson, renderJson)
import TypedGP.Exact.Registry
import qualified TypedGP.Exact.Lean as L
import TypedGP.Exact.Textbook (textbookFalse, textbookTrue)
import TypedGP.Exact.Classics (Sequence (..), classics, development)
import qualified TypedGP.Exact.ProofSet as PS
import qualified TypedGP.Exact.Prove as P
import qualified TypedGP.Exact.Standing as S
import TypedGP.Exact.Recurrence (Guess (..), Recurrence (..), checkedAtLeast, defaultUnknowns, renderClosedForm, renderRecurrence)
import qualified TypedGP.Exact.Recurrence as Rec
import qualified TypedGP.Exact.Discover as D
import TypedGP.Exact.Search (SearchReport (..), search)
import TypedGP.Problems (extendedSuite, livermoreSuite)
import TypedGP.Report (JsonValue (..), encodeJson)
import TypedGP.Guide (discrimination, encode, guess, lesson, operators, train, trained)
import TypedGP.LocalSearch (constantsOf, withConstants)
import TypedGP.Optimise (Method, fitWith, methodName)
import TypedGP.Parallel (parMapChunked)
import TypedGP.Statistics (Paired (..), holm, paired)
import TypedGP.Study (stLaw, stability, study)
import TypedGP.UnitSearch (UnitResult (..), searchWithUnits)
import TypedGP.Units (Unit (..), parseUnit, parseUnits)
import qualified TypedGP.Exact.Zeta as Z
import qualified TypedGP.Exact.Riemann as R
import TypedGP.Exact.ZetaZeros (publishedAccuracy, publishedZeros)
import qualified TypedGP.Exact.Ball as B

data Options = Options
  { optSeeds :: !Int
  , optFirstSeed :: !Int
    -- ^ Tuning and reporting must not share seeds; this is what lets them
    -- differ.
  , optProblems :: ![String]
  , optVariants :: ![Variant]
  , optExport :: !(Maybe FilePath)
    -- ^ Write the training tables to this folder instead of searching.
  , optJudge :: !(Maybe FilePath)
    -- ^ Score formulas that another program found on those tables.
  , optCompare :: !(Maybe (FilePath, FilePath))
    -- ^ Two saved outputs of @--verbose@, compared problem by problem.
  , optOptimisers :: !Bool
  , optTrainGuide :: !Bool
  , optCalibrate :: !Bool
  , optExact :: !Bool
  , optConjectures :: !Bool
  , optLeanAcceptance :: !Bool
  , optSequences :: !(Maybe String)
  , optDiscover :: !Bool
  , optProofs :: !(Maybe String)
  , optProofsLean :: !Bool
  , optZerosCheck :: !Bool
  , optRiemann :: !Bool
  , optRiemannLean :: !Bool
  , optLeanBin :: !FilePath
  , optLeanProject :: !FilePath
  , optTrainingSize :: !Int
  , optTestSize :: !Int
  , optJson :: !Bool
  , optVerbose :: !Bool
  , optUnits :: !Bool
    -- ^ Tell the engine the units, on the problems that have them.
  , optConfig :: !Config
  , optShowHelp :: !Bool
  , optBreakdown :: !Bool
  }

defaultOptions :: Options
defaultOptions = Options
  { optSeeds = 3
  , optFirstSeed = 1
  , optProblems = []
  , optVariants = [Clean]
  , optExport = Nothing
  , optJudge = Nothing
  , optCompare = Nothing
  , optOptimisers = False
  , optTrainGuide = False
  , optCalibrate = False
  , optExact = False
  , optConjectures = False
  , optLeanAcceptance = False
  , optSequences = Nothing
  , optDiscover = False
  , optProofs = Nothing
  , optProofsLean = False
  , optZerosCheck = False
  , optRiemann = False
  , optRiemannLean = False
  , optLeanBin = "lean"
  , optLeanProject = "lean"
  , optTrainingSize = 100
  , optTestSize = 400
  , optJson = False
  , optVerbose = False
  , optUnits = False
  , optConfig = benchConfig
  , optShowHelp = False
  , optBreakdown = False
  }

-- | Search settings for benchmarking.
--
-- Deliberately more generous than 'defaultConfig': the point is to measure
-- what the engine can find, not how it behaves under a tight budget. A
-- holdout is always on, so every run reports generalisation alongside fit.
benchConfig :: Config
benchConfig = defaultConfig
  { cfgPopulationSize = 500
  , cfgGenerations = 80
  , cfgHoldout = Just 0.25
  , cfgTargetFitness = 0.0
    -- Never stop early: every run gets the same budget, otherwise the
    -- timing column would measure how quickly a problem got lucky rather
    -- than how expensive it is.
  }

main :: IO ()
main = do
  hSetEncoding stdout utf8
  hSetBuffering stdout LineBuffering
  args <- getArgs
  case parseArgs args of
    Left problem -> do
      putStrLn ("error: " ++ problem)
      putStrLn ""
      mapM_ putStrLn usage
      exitFailure
    Right opts
      | optShowHelp opts -> mapM_ putStrLn usage >> exitSuccess
      | optBreakdown opts -> runBreakdown opts
      | Just folder <- optExport opts -> exportData opts folder
      | Just path <- optJudge opts -> judge opts path
      | Just (a, b) <- optCompare opts -> compareRuns a b
      | optOptimisers opts -> optimiserTest opts
      | optTrainGuide opts -> trainGuide
      | optCalibrate opts -> calibrate opts
      | optExact opts -> exactAcceptance
      | optConjectures opts -> conjectureAcceptance
      | optLeanAcceptance opts -> leanAcceptance (L.LeanSetup (optLeanBin opts) (optLeanProject opts))
      | optProofsLean opts -> proofsLean (L.LeanSetup (optLeanBin opts) (optLeanProject opts))
      | optZerosCheck opts -> zerosCheck
      | optRiemann opts -> riemannRun
      | optRiemannLean opts -> riemannLean (L.LeanSetup (optLeanBin opts) (optLeanProject opts))
      | Just which <- optSequences opts -> sequenceRun which
      | optDiscover opts -> discoverRun
      | Just which <- optProofs opts -> proofRun which
      | otherwise -> run opts

run :: Options -> IO ()
run opts = do
  let problems = selectedProblems (optProblems opts)
      combinations = [(p, v) | p <- problems, v <- optVariants opts]
  when (null combinations) $ do
    putStrLn "error: no problems matched"
    exitFailure
  when (not (optJson opts)) $ do
    putStrLn "TypedGP benchmark suite"
    putStrLn ""
    putStrLn ("problems : " ++ show (length problems))
    putStrLn ("variants : " ++ intercalate ", " (map variantName (optVariants opts)))
    putStrLn ("seeds    : " ++ show (optSeeds opts))
    putStrLn ("training : " ++ show (optTrainingSize opts) ++ " examples")
    putStrLn ""
  -- The header goes out before any work starts, so rows stream into a
  -- formed table as each combination finishes. A long run is then readable
  -- while it is still going, without printing every row twice.
  when (not (optJson opts)) (mapM_ putStrLn tableHeader)
  summaries <- forM combinations (uncurry (runCombination opts))
  if optJson opts
    then putStrLn (encodeJson (JArr (map summaryJson summaries)))
    else mapM_ putStrLn tableFooter
  -- Exit status reflects whether anything was recovered at all, so a
  -- totally broken engine fails a CI check rather than reporting a tidy
  -- table of zeros.
  if any ((> 0) . psRecoveryRate) summaries then exitSuccess else exitFailure

-- | The core suite by default. "extended", "livermore" and "all" select the
-- others, and any problem name or family selects just that.
selectedProblems :: [String] -> [Problem]
selectedProblems names
  | null names = problemsNamed []
  | otherwise =
      [ p | p <- problemsNamed [], picked "core" p ]
        ++ [ p | p <- extendedSuite, picked "extended" p ]
        ++ [ p | p <- livermoreSuite, picked "livermore" p ]
        -- Never part of "all": it is the blind test, and is run by name.
        -- Written for one comparison: the same engine with and without units.
        ++ [ p | (p, _, _) <- physicsSuite, any (`elem` names) ["physics", probName p] ]
        ++ [ p | (p, _, _) <- physicsSecond, any (`elem` names) ["physics-second", probName p] ]
        ++ [ p | p <- regimesDevelopment, any (`elem` names) ["regimes-dev", probName p] ]
        ++ [ p | p <- regimesTest, any (`elem` names) ["regimes", probName p] ]
        ++ [ p | p <- feynmanSuite, any (`elem` names) ["feynman", probName p] ]
        ++ [ p | p <- feynmanRest, any (`elem` names) ["feynman-rest", probName p] ]
  where
    picked group p = any (`elem` names) [group, "all", probName p, probFamily p]

runCombination :: Options -> Problem -> Variant -> IO ProblemSummary
runCombination opts baseProblem variant = do
  let problem = applyVariant variant baseProblem
      firstSeed = max 1 (optFirstSeed opts)
      seeds = map fromIntegral [firstSeed .. firstSeed + max 1 (optSeeds opts) - 1] :: [Word64]
  results <- forM seeds (runOne opts problem variant)
  let summary = summarise (probName problem) (variantName variant) (concat results)
  when (not (optJson opts)) $ putStrLn (renderRow summary)
  return summary

-- | Tabulate which domain errors actually occur, per problem.
--
-- Answers the Phase 3 open question: is 'Saturated' swamping the five
-- genuine domain errors? Two samples are reported per problem, because
-- they can differ and the difference is the informative part:
--
--   [@gen0@] The initial random population — exactly what the search
--     evaluates before selection has done anything.
--   [@front@] The final Pareto front of a real run — individuals that
--     survived selection.
--
-- If saturation dominates @gen0@ but not @front@, selection is already
-- removing saturating individuals and a penalty has little left to do.
-- If it dominates both, a single penalty weight is measuring overflow
-- rather than meaninglessness.
runBreakdown :: Options -> IO ()
runBreakdown opts = do
  putStrLn "Domain error breakdown"
  putStrLn ""
  putStrLn ("population : " ++ show (cfgPopulationSize (optConfig opts)))
  putStrLn ("training   : " ++ show (optTrainingSize opts) ++ " examples")
  putStrLn ""
  putStrLn (replicate 96 '-')
  putStrLn (concat
    [ padRight 16 "problem", padRight 7 "sample", padRight 10 "invalid%"
    , padRight 10 "div0", padRight 10 "log<=0", padRight 10 "pow<0"
    , padRight 10 "gamma", padRight 9 "zeta", padRight 10 "saturated"
    ])
  putStrLn (replicate 96 '-')
  mapM_ (breakdownFor opts) (selectedProblems (optProblems opts))
  putStrLn (replicate 96 '-')
  putStrLn ""
  putStrLn "Percentages are shares of INVALID evaluations, not of all evaluations;"
  putStrLn "invalid% is the share of all evaluations that were invalid at all."
  putStrLn "One evaluation = one expression against one training point. Only the"
  putStrLn "first error per evaluation is counted, so these are shares of 'what was"
  putStrLn "it caught doing first', not of every way each expression was wrong."

breakdownFor :: Options -> Problem -> IO ()
breakdownFor opts problem = do
  let dataSeed = mkSeed 4242
      (trainingResult, _) = generateNoisy problem (optTrainingSize opts) dataSeed
  case trainingResult of
    Left _ -> putStrLn ("  " ++ probName problem ++ ": could not generate data")
    Right training -> do
      let cfg = (optConfig opts) { cfgVariables = probVariables problem }
          frequencies = frequencyTable cfg training
          (initial, _) =
            rampedHalfAndHalfWith cfg frequencies (cfgPopulationSize cfg) (mkSeed 1)
          front = case evolve cfg training (mkSeed 1) of
            Right result -> map indExpr (erParetoFront result)
            Left _       -> []
      emit "gen0" (breakdownOver training initial)
      emit "front" (breakdownOver training front)
      -- How exposed a pre-/post-semantics benchmark comparison is on this
      -- problem. See TypedGP.DomainStats.divergesFromLegacyPow.
      putStrLn (concat
        [ padRight 16 "", padRight 7 "pow+-"
        , padRight 10 (percent (legacyPowExposure training initial))
        , "of gen0 evaluations differ under the old Pow semantics"
        ])
  where
    emit :: String -> DomainBreakdown -> IO ()
    emit label b =
      let invalid = breakdownInvalid b
          total = breakdownTotal b
          -- Share of invalid evaluations, which is the question. A share
          -- of all evaluations would be dominated by the valid majority
          -- and would say nothing about the mix.
          share :: DomainError -> String
          share e
            | invalid == 0 = "-"
            | otherwise = percent (fromIntegral (breakdownCount b e)
                                     / fromIntegral invalid)
      in putStrLn (concat
           [ padRight 16 (probName problem)
           , padRight 7 label
           , padRight 10 (if total == 0 then "-"
                       else percent (fromIntegral invalid / fromIntegral total))
           , padRight 10 (share DividedByZero)
           , padRight 10 (share LogOfNonPositive)
           , padRight 10 (share PowOfNegativeBase)
           , padRight 10 (share GammaAtPole)
           , padRight 9 (share ZetaAtPole)
           , padRight 10 (share Saturated)
           ])

-- | One problem, one variant, one seed. Returns a singleton list, or an
-- empty one if the data could not be generated.
runOne :: Options -> Problem -> Variant -> Word64 -> IO [ProblemResult]
runOne opts problem variant seed =
  case tables opts problem variant seed of
    Right (training, test, extrap) -> do
      startedAt <- getMonotonicTime
      let cfg = (optConfig opts) { cfgVariables = probVariables problem }
          outcome = case [ (u, t) | optUnits opts, (p, u, t) <- physicsSuite ++ physicsSecond, probName p == probName problem ] of
            ((units, target) : _) -> informed cfg units target training seed
            []                    -> evolve cfg training (mkSeed seed)
      case outcome of
        Left problemText -> do
          putStrLn ("  " ++ probName problem ++ ": " ++ problemText)
          return []
        Right result -> do
          let discovered = erBestSimplified result
          -- Forced before the clock is read: `evolve` is lazy, so without
          -- this the timing would measure list construction rather than
          -- the search.
          finishedAt <- discovered `seq` getMonotonicTime
          let scored = scoreRun problem variant seed result discovered
                         training test extrap (finishedAt - startedAt)
          -- The per-seed error is printed alongside the formula because
          -- recovery rate is a threshold statistic: it says whether the
          -- error crossed a fixed bar, never how close it came. Two arms
          -- with identical recovery can have completely different error
          -- distributions, and without this the table cannot show that.
          when (optVerbose opts && not (optJson opts)) $
            putStrLn ("    seed " ++ show seed
                        ++ ": nrmse=" ++ fixed 4 (prTestNRmse scored)
                        ++ (if prRecovered scored then " [recovered] " else " ")
                        ++ maybe "" (\c -> "[" ++ equivalenceName (cmpLevel c) ++ "] ") (prComparison scored)
                        ++ (if prSimplestIsLaw scored then "[simplest is the law] " else "")
                        ++ (if prUndefined scored > 0 then "[undefined on data] " else "")
                        ++ prFormula scored)
          return [scored]
    Left _ -> do
      putStrLn ("  " ++ probName problem ++ ": could not generate data")
      return []

-- | The rows to fit, and noise-free rows inside and outside their range. The
-- same for every program that is compared.
tables :: Options -> Problem -> Variant -> Word64 -> Either String (Dataset, Dataset, Dataset)
tables opts problem variant seed = do
  let (training, s1) = generateUnder variant problem (optTrainingSize opts) (mkSeed (seed * 7919 + 13))
      (test, s2) = generateClean problem (probDomain problem) (optTestSize opts) s1
      (extrap, _) = generateClean problem (probExtrapolation problem) (optTestSize opts) s2
  (,,) <$> training <*> test <*> extrap

seedsOf :: Options -> [Word64]
seedsOf opts = take (optSeeds opts) [fromIntegral (optFirstSeed opts) ..]

-- | One file for each table, named after problem, variant and seed. The file does
-- not contain the answer; the list of problems next to them does.
exportData :: Options -> FilePath -> IO ()
exportData opts folder = do
  let jobs = [ (p, v, k) | p <- selectedProblems (optProblems opts), v <- optVariants opts, k <- seedsOf opts ]
  mapM_ write jobs
  putStrLn (show (length jobs) ++ " tables written to " ++ folder)
  where
    write (p, v, k) = case tables opts (applyVariant v p) v k of
      Left problem -> putStrLn ("  " ++ probName p ++ ": " ++ problem)
      Right (training, _, _) ->
        writeFile (folder ++ "/" ++ probName p ++ "." ++ variantName v ++ "." ++ show k ++ ".txt") (renderDataset training)

-- | Judge formulas from anywhere by the rules this engine is judged by. Every
-- line is a problem, a variant, a seed and a formula.
judge :: Options -> FilePath -> IO ()
judge opts path = do
  contents <- readFile path
  verdicts <- mapM verdict (filter (not . null) (map words (lines contents)))
  let n = length verdicts
      share pick = show (length (filter pick verdicts)) ++ " of " ++ show n
  putStrLn ("finds the law     " ++ share (\(a, _, _) -> a))
  putStrLn ("right structure   " ++ share (\(_, a, _) -> a))
  putStrLn ("close fit         " ++ share (\(_, _, a) -> a))
  where
    nothing = (False, False, False)
    refuse line why = putStrLn ("  " ++ unwords line ++ ": " ++ why) >> return nothing
    verdict line = case line of
      (name : variant : seed : rest) | Just v <- parseVariant variant, [(k, "")] <- reads seed ->
        case selectedProblems [name] of
          (p : _) | probName p == name ->
            let problem = applyVariant v p
            in case (,) <$> parseFormula (probVariables problem) (powers (unwords rest)) <*> tables opts problem v k of
              Left why -> refuse line why
              Right (found, (_, test, extrap)) -> do
                let level = fmap (\l -> cmpLevel (compareLaws [test, extrap] l found)) (lawOf problem)
                    close = normalisedRmse (`eval` found) test < recoveryThreshold
                putStrLn ("  " ++ unwords [name, variant, seed] ++ ": " ++ maybe "no written law to compare with" equivalenceName level ++ (if close then ", close fit" else ""))
                return (maybe False (<= SameValues) level, maybe False (< Different) level, close)
          _ -> refuse line "unknown problem"
      _ -> refuse line "expected: problem variant seed formula"
    -- Python writes powers as **.
    powers t = case t of { ('*' : '*' : r) -> '^' : powers r; (c : r) -> c : powers r; [] -> [] }

-- | Two saved outputs, problem by problem.
compareRuns :: FilePath -> FilePath -> IO ()
compareRuns pathA pathB = do
  a <- fmap (blocks [] . lines) (readFile pathA)
  b <- fmap (blocks [] . lines) (readFile pathB)
  let common = [ (x, y) | (k, x) <- a, Just y <- [lookup k b], length x == length y ]
      results = [ (name, share test (map fst common), share test (map snd common), paired [ share test [y] - share test [x] | (x, y) <- common ]) | (name, test) <- measures ]
  putStrLn (show (length common) ++ " problems in both, " ++ show (length a + length b - 2 * length common) ++ " left out")
  putStrLn (padRight 14 "" ++ concatMap (padLeft 9) ["first", "second", "change"] ++ padLeft 20 "95% interval" ++ padLeft 8 "better" ++ padLeft 7 "worse" ++ padLeft 8 "p" ++ padLeft 9 "Holm")
  forM_ (zip results (holm [ paP p | (_, _, _, p) <- results ])) $ \((name, x, y, p), corrected) ->
    putStrLn (padRight 14 name ++ concatMap (padLeft 9 . points) [x, y, paDifference p] ++ padLeft 20 (points (paLow p) ++ " to " ++ points (paHigh p))
                ++ padLeft 8 (show (paBetter p)) ++ padLeft 7 (show (paWorse p)) ++ padLeft 8 (fixed 3 (paP p)) ++ padLeft 9 (fixed 3 corrected))
  where
    points v = fixed 1 (100 * v)
    measures = [ ("law", \l -> any (`isInfixOf` l) ["[identical", "[same canonical", "[equal"])
               , ("right form", \l -> any (`isInfixOf` l) ["[identical", "[same ", "[equal"])
               , ("close fit", isInfixOf "[recovered]")
               , ("well defined", not . isInfixOf "[undefined on data]") ]
    share test groups = let ls = concat groups in fromIntegral (length (filter test ls)) / fromIntegral (max 1 (length ls)) :: Double
    -- The formulas of a problem come before the row that names it.
    blocks _ [] = []
    blocks held (l : rest) = case words l of
      ("seed" : _ : _) -> blocks (l : held) rest
      (name : variant : _) | not (null held) -> ((name, variant), held) : blocks [] rest
      _ -> blocks held rest

-- | Laws with every constant moved, clean and with noise: who finds the way back?
optimiserTest :: Options -> IO ()
optimiserTest opts = do
  let methods = [minBound .. maxBound] :: [Method]
      wanted = [ (p, v, k, factor) | factor <- [1.2, 2, 5], p <- selectedProblems (optProblems opts), v <- [Clean, Noisy], k <- seedsOf opts ]
      tasks = [ (factor, v, k, training, test, start)
              | (p, v, k, factor) <- wanted, Just law <- [lawOf p]
              , let cs = constantsOf law, any (\c -> c /= 0) cs
              , Right (training, test, _) <- [tables opts p v k]
              , let start = withConstants (disturbed factor (mkSeed (k + 17)) cs) law ]
  putStrLn (padRight 38 "" ++ concat [ padLeft 11 (name ++ " x" ++ fixed 1 f) | f <- [1.2, 2, 5], name <- ["clean", "noisy"] ] ++ padLeft 10 "sec")
  forM_ methods $ \m -> do
    begun <- getMonotonicTime
    let outcomes = parMapChunked 1 (\(f, v, k, training, test, start) ->
                     let e = normalisedRmse (`eval` fitWith m (mkSeed k) training start) test in e `seq` (f, v, e < (if v == Clean then 1.0e-6 else recoveryThreshold))) tasks
        rate f v = let xs = [ ok | (f', v', ok) <- outcomes, f' == f, v' == v ] in percent (fromIntegral (length (filter id xs)) / fromIntegral (max 1 (length xs)))
        cells = [ rate f v | f <- [1.2, 2, 5 :: Double], v <- [Clean, Noisy] ]
    ended <- length (concat cells) `seq` getMonotonicTime
    putStrLn (padRight 38 (methodName m) ++ concatMap (padLeft 11) cells ++ padLeft 10 (fixed 1 (ended - begun)))
  putStrLn (show (length tasks) ++ " tasks. Clean: the law to 1e-6. Noisy: within 5% of it.")
  where
    disturbed f s (c : cs) = let (u, s') = nextRange (negate (log f)) (log f) s in c * exp u : disturbed f s' cs
    disturbed _ _ [] = []

-- | Train on random laws, and measure on others.
trainGuide :: IO ()
trainGuide = do
  let lessonsFrom k n = parMapChunked 50 (\i -> let (xs, ys) = fst (lesson (mkSeed (k + fromIntegral i))) in sum xs `seq` (xs, ys)) [1 .. n :: Int]
      training = lessonsFrom 1000000 12000
      unseen = lessonsFrom 9000000 3000
      net = train 12 training (mkSeed 3)
  putStrLn (unwords (map show (encode net)))
  report "just trained" net unseen
  report "in the engine" trained unseen
  where
    report name net unseen = do
      putStrLn (name ++ ": chance that a law with the function gets the higher probability, on random laws it never saw")
      forM_ (discrimination net unseen) (\(op, a) -> putStrLn ("  " ++ padRight 6 op ++ fixed 3 a))
      putStrLn ("  " ++ show (length [ () | (xs, _) <- take 1 unseen, _ <- guess net xs ]) ++ " of " ++ show (length operators) ++ " functions")

-- | The study of a result reports how often its form came back. Is that worth
-- anything? Run it where the truth is known.
calibrate :: Options -> IO ()
calibrate opts = do
  results <- forM [ (p, v, k) | p <- selectedProblems (optProblems opts), v <- optVariants opts, k <- seedsOf opts ] $ \(p, v, k) ->
    case (lawOf p, tables opts (applyVariant v p) v k) of
      (Just law, Right (training, test, extrap)) -> do
        let cfg = (optConfig opts) { cfgVariables = probVariables (applyVariant v p) }
            (inside, outside, next) = splitDataset 0.25 (mkSeed k) training
        case study cfg inside outside next of
          Left why -> putStrLn ("  " ++ probName p ++ ": " ++ why) >> return []
          Right s -> do
            let right = cmpLevel (compareLaws [test, extrap] law (stLaw s)) < Different
            putStrLn ("  " ++ padRight 16 (probName p) ++ padRight 9 (variantName v) ++ padLeft 5 (show k) ++ padLeft 7 (percent (stability s)) ++ (if right then "  right  " else "  wrong  ") ++ pretty (stLaw s))
            return [(stability s, right)]
      _ -> return []
  putStrLn ""
  forM_ [(0.9, 1.01), (0.5, 0.9), (0, 0.5)] $ \(low, high) -> do
    let xs = [ r | (s, r) <- concat results, s >= low, s < high ]
    putStrLn ("came back in " ++ percent low ++ " to " ++ percent (min 1 high) ++ ": right form " ++ show (length (filter id xs)) ++ " of " ++ show (length xs))

-- | Phase 1 of version 4: 10,000 identities must be proved, the same with one
-- coefficient off by 10^-13 must not be, and a million intervals must hold
-- their exact values. Random terms in x, y, z with rational operations.
exactAcceptance :: IO ()
exactAcceptance = do
  begun <- getMonotonicTime
  let pairs (a : b : rest) = (a, b) : pairs rest
      pairs _ = []
      usable = [ (a, b) | (a, b) <- pairs (randomTerms 2 20000 2026), compareTerms a a == Same, compareTerms b b == Same ]
      expansion k a b = X.Add (X.Add (X.Pow a 2) (X.Mul (X.Num k) (X.Mul a b))) (X.Pow b 2)
      square a b = X.Pow (X.Add a b) 2
      judged = parMapChunked 50 (\(a, b) ->
        let ident = compareTerms (square a b) (expansion 2 a b)
            near = compareTerms (square a b) (expansion (2 + 1 / 10 ^ (13 :: Int)) a b)
            vanishes = compareTerms (X.Mul a b) (X.Num 0) == Same
            old = cmpLevel (compareLaws [] (X.toExpr (square a b)) (X.toExpr (expansion (2 + 1 / 10 ^ (13 :: Int)) a b))) <= SameFraction
        in ident `seq` near `seq` (ident, near, vanishes, old)) usable
      count f = length (filter f judged)
  putStrLn ("pairs of random terms                     " ++ show (length usable))
  putStrLn ("(a + b)^2 = a^2 + 2ab + b^2 proved          " ++ show (count (\(i, _, _, _) -> i == Same)))
  putStrLn ("with 2 + 10^-13 instead of 2, accepted      " ++ show (count (\(_, n, v, _) -> n == Same && not v)) ++ "   (should be 0)")
  putStrLn ("  ... and by the floating-point canonical form " ++ show (count (\(_, _, v, o) -> o && not v)))
  putStrLn ("  ab is identically 0, so it is an identity " ++ show (count (\(_, _, v, _) -> v)))
  let at i = [("x", fromIntegral (i `mod` 41 - 20) / fromIntegral (i `mod` 7 + 1)), ("y", fromIntegral (i `mod` 37 - 18) / 3), ("z", fromIntegral (i `mod` 11) / 5)]
      enclosed = parMapChunked 500 (\(i, t) -> let env = at i in case (X.exactValue env t, evalInterval [ (v, I.exact r) | (v, r) <- env ] t) of
        (Just v, Just iv) -> if contains iv v then 1 else 2 :: Int
        (Just _, Nothing) -> 3
        _ -> 0) (zip [0 :: Int ..] (randomTerms 4 1000000 7))
      tally k = show (length (filter (== k) enclosed))
  putStrLn ("intervals holding the exact value           " ++ tally 1)
  putStrLn ("intervals missing it                        " ++ tally 2 ++ "   (should be 0)")
  putStrLn ("defined, but not evaluated with intervals   " ++ tally 3)
  putStrLn ("undefined at the point                      " ++ tally 0)
  ended <- getMonotonicTime
  putStrLn ("seconds " ++ fixed 1 (ended - begun))
  where
    randomTerms depth n seed = go n (mkSeed seed)
      where go 0 _ = []
            go k s = let (t, s') = randomExactTerm False depth s in t : go (k - 1 :: Int) s'

-- | A random claim term in x, y, z: rational operations, and with @rich@ also
-- the functions, π and e.
randomExactTerm :: Bool -> Int -> Seed -> (X.Term, Seed)
randomExactTerm rich depth s0
  | depth <= 0 || k < 3 = let (j, s') = nextInt (if rich then 9 else 7) s1 in (leaves !! j, s')
  | otherwise = case k of
      3 -> let (a, s2) = randomExactTerm rich (depth - 1) s1 in (X.Neg a, s2)
      4 -> binary X.Add
      5 -> binary X.Sub
      6 -> binary X.Mul
      7 -> binary X.Div
      8 -> let (a, s2) = randomExactTerm rich (depth - 1) s1; (e, s3) = nextInt 6 s2 in (X.Pow a (fromIntegral e - 2), s3)
      _ -> let (f, s2) = nextInt 6 s1; (a, s3) = randomExactTerm rich (depth - 1) s2 in (X.Fn (toEnum f) a, s3)
  where
    (k, s1) = nextInt (if rich then 10 else 9) s0
    binary c = let (a, s2) = randomExactTerm rich (depth - 1) s1; (b, s3) = randomExactTerm rich (depth - 1) s2 in (c a b, s3)
    leaves = [X.Var "x", X.Var "y", X.Var "z", X.Num 2, X.Num (-3), X.Num (1 / 2), X.Num 5, X.Pi, X.Euler]

-- | Phase 2 of version 4: planted false claims, each with a known
-- counterexample, must be refuted, and true claims never. One search of 10,000
-- values per claim; the number of values it needed gives the rate at every
-- smaller budget, since the order of values is fixed by the seed. Then every
-- claim goes into a registry, which must pass the audit, and three forged
-- versions of each entry must fail it.
conjectureAcceptance :: IO ()
conjectureAcceptance = do
  begun <- getMonotonicTime
  let falseOnes = plantedFalse 2027
      trueOnes = plantedTrue 2028
      budgets = [10, 30, 100, 300, 1000, 3000, 10000]
      searchOne (family, c) = let r = search 10000 1 c in reportTried r `seq` (family, c, r)
      falseRuns = parMapChunked 4 searchOne falseOnes
      trueRuns = parMapChunked 4 searchOne trueOnes
      found r = maybe Nothing (const (Just (reportTried r))) (reportWitness r)
      families rs = nubOrdered [ fam | (fam, _, _) <- rs ]
      nubOrdered = foldr (\x acc -> x : filter (/= x) acc) []
      row label rs = label ++ concat [ pad 7 (show (length [ () | (_, _, r) <- rs, Just t <- [found r], t <= b ])) | b <- budgets ] ++ pad 7 (show (length rs))
      pad n t = replicate (n - length t) ' ' ++ t
  putStrLn ("False claims refuted within a budget of" ++ concat [ pad 7 (show b) | b <- budgets ] ++ pad 7 "of")
  forM_ (families falseRuns) (\fam -> putStrLn (row (padRight 40 ("  " ++ fam)) [ x | x@(f, _, _) <- falseRuns, f == fam ]))
  putStrLn (row (padRight 40 "  all") falseRuns)
  putStrLn ""
  putStrLn ("True claims refuted (must be 0)        " ++ concat [ pad 7 (show b) | b <- budgets ] ++ pad 7 "of")
  forM_ (families trueRuns) (\fam -> putStrLn (row (padRight 40 ("  " ++ fam)) [ x | x@(f, _, _) <- trueRuns, f == fam ]))
  putStrLn (row (padRight 40 "  all") trueRuns)
  let admissible = sum [ reportAdmissible r | (_, _, r) <- trueRuns ]
      held = sum [ reportHeld r | (_, _, r) <- trueRuns ]
  putStrLn ("  true claims: values admissible " ++ show admissible ++ ", shown to hold " ++ show held ++ ", undecided " ++ show (admissible - held))
  forM_ [ (fam, c, r) | (fam, c, r) <- trueRuns, Just _ <- [reportWitness r] ] (\(fam, c, r) ->
    putStrLn ("  FAULT " ++ fam ++ ": " ++ X.renderClaim c ++ " refuted at " ++ show (reportWitness r)))
  forM_ [ (fam, c) | (fam, c, r) <- falseRuns, Nothing <- [reportWitness r] ] (\(fam, c) ->
    putStrLn ("  not refuted, " ++ fam ++ ": " ++ X.renderClaim c))
  -- The registry.
  let claims = [ c | (_, c) <- falseOnes ++ trueOnes ]
      entries = parMapChunked 8 (\(i, c) -> let e = investigate 3000 1 c (newEntry ("C-" ++ show i) "planted" [] c) in length (show e) `seq` e) (zip [1 :: Int ..] claims)
      sound = length [ () | e <- entries, null (audit e) ]
      forgeries e =
        [ e { entryStatus = Derived }
        , e { entryStatus = if entryStatus e == Refuted then Conjectured else Refuted }
        , e { entryHistory = [ ev { eventEvidence = forge (eventEvidence ev) } | ev <- entryHistory e ] }
        ]
      -- Each kind of evidence replaced by a claim it does not support: a
      -- refutation by a search, a search by a counterexample at 0, a proof's
      -- conditions changed, a failed attempt by a proof.
      forge ev = case ev of
        Counterexample _ _ b sd _ -> Searched b sd b 1 1
        Searched b sd _ _ _ -> Counterexample [ (v, 0) | v <- ["x", "y", "z", "n"] ] "forged" b sd "forged"
        Proof m _ -> Proof m ["forged condition"]
        Attempt m -> Proof m []
        Formal v m st t _ -> Formal v m st t ["sorryAx"]
      forged = [ f | e <- entries, f <- forgeries e, f /= e ]
      caught = length (filter (not . null . audit) forged)
      json = renderJson (registryToJson entries)
      reread = parseJson json >>= registryFromJson
  putStrLn ""
  putStrLn ("registry entries passing the audit          " ++ show sound ++ " of " ++ show (length entries))
  putStrLn ("forged entries caught by the audit          " ++ show caught ++ " of " ++ show (length forged))
  putStrLn ("registry read back from its file unchanged  " ++ show (reread == Right entries))
  forM_ (take 5 [ (e, audit e) | e <- entries, not (null (audit e)) ]) (\(e, ps) ->
    putStrLn ("  FAULT audit of " ++ entryStatement e ++ ": " ++ intercalate "; " ps))
  forM_ (take 5 [ e | e <- forged, null (audit e) ]) (\e ->
    putStrLn ("  FAULT forgery passed: " ++ unlines (renderEntry e)))
  putStrLn ("statuses: " ++ intercalate ", " [ statusName st ++ " " ++ show n | st <- [minBound .. maxBound], let n = length (filter ((== st) . entryStatus) entries), n > 0 ])
  ended <- getMonotonicTime
  putStrLn ("seconds " ++ fixed 1 (ended - begun))

-- | Phase 3 of version 4: the 50 textbook claims of "TypedGP.Exact.Textbook"
-- must be proved in Lean and their 50 false variants never. Every claim with
-- every tactic goes into one file, so that Lean loads Mathlib once; Lean's own
-- clock, read before each theorem, gives the time of each attempt.
-- | Phase 4 of version 4: guess a recurrence for each sequence of a set from
-- its first 'sequenceTerms' terms. A holonomic sequence must get a recurrence
-- that holds on terms not used to find it; a sequence that is not holonomic
-- must get none.
sequenceRun :: String -> IO ()
sequenceRun which = do
  let set = if which == "acceptance" then classics else development
  putStrLn ("Sequences: " ++ which ++ ", " ++ show (length set) ++ " sequences, " ++ show sequenceTerms ++ " terms each, up to "
            ++ show defaultUnknowns ++ " unknowns, checked on at least " ++ show checkedAtLeast ++ " equations not used to find them")
  putStrLn ""
  rows <- forM set (\sq -> do
    t0 <- getMonotonicTime
    let g = Rec.guess defaultUnknowns (take sequenceTerms (seqTerms sq))
    _ <- evaluate (guessShapes g)
    t1 <- getMonotonicTime
    let found = guessFound g
        right = isJust found == seqHolonomic sq
        verdict = case found of
          Just r -> "order " ++ show (recOrder r) ++ ", degree " ++ show (recDegree r) ++ ": " ++ renderRecurrence r
          Nothing -> "none up to " ++ show (guessLimit g) ++ " unknowns (" ++ show (guessShapes g) ++ " shapes)"
    putStrLn ((if right then "  ok    " else "  WRONG ") ++ padRight 34 (seqName sq) ++ (if seqHolonomic sq then "holonomic  " else "not        ") ++ fixed 2 (t1 - t0) ++ " s")
    putStrLn ("        " ++ verdict)
    forM_ found (\_ -> putStrLn ("        found from " ++ show (guessFitted g) ++ " equations, checked on " ++ show (guessChecked g) ++ " more"))
    forM_ (guessClosed g) (\c -> putStrLn ("        closed form: a(n) = " ++ renderClosedForm c))
    hFlush stdout
    pure (seqHolonomic sq, isJust found, isJust (guessClosed g), t1 - t0))
  let holonomic = [ r | r@(True, _, _, _) <- rows ]
      others = [ r | r@(False, _, _, _) <- rows ]
  putStrLn ""
  putStrLn ("holonomic, recurrence found         " ++ show (length [ () | (_, True, _, _) <- holonomic ]) ++ " of " ++ show (length holonomic))
  putStrLn ("not holonomic, nothing found        " ++ show (length [ () | (_, False, _, _) <- others ]) ++ " of " ++ show (length others))
  putStrLn ("closed forms found                  " ++ show (length [ () | (_, _, True, _) <- rows ]))
  putStrLn ("seconds in all                      " ++ fixed 1 (sum [ t | (_, _, _, t) <- rows ]))

-- | Phase 5 of version 4: the proof search on a fixed set of claims. Every
-- true claim it proves counts; any false claim it proves is a failure of
-- soundness.
proofRun :: String -> IO ()
proofRun which = do
  let (trueSet, falseSet) = if which == "acceptance" then (PS.proofTrue, PS.proofFalse) else (PS.proofDevelopment, PS.proofDevelopmentFalse)
  putStrLn ("Proof search: " ++ which ++ ", " ++ show (length trueSet) ++ " true claims and " ++ show (length falseSet)
            ++ " false ones, search depth " ++ show P.defaultFuel)
  putStrLn ""
  let attempt expectTrue text = do
        t0 <- getMonotonicTime
        let outcome = case X.parseClaim text of
              Left problem -> Left problem
              Right c -> Right (S.prove c)
        _ <- evaluate (either length (sum . map length . S.renderAnswer) outcome)
        t1 <- getMonotonicTime
        let proved = either (const False) S.isProof outcome
            restsOn = case outcome of { Right (S.Shown _ cs) -> cs; _ -> [] }
            mark | proved && expectTrue = "  proved    "
                 | proved = "  UNSOUND   "
                 | expectTrue = "  open      "
                 | otherwise = "  ok        "
        putStrLn (mark ++ fixed 2 (t1 - t0) ++ " s  " ++ text)
        case outcome of
          Left problem -> putStrLn ("      does not read: " ++ problem)
          Right S.NotShown -> pure ()
          Right a -> putStr (unlines [ "      " ++ l | l <- drop (if null restsOn && proved then 1 else 0) (S.renderAnswer a) ])
        hFlush stdout
        pure (proved, t1 - t0, not (null restsOn))
  rowsTrue <- forM trueSet (attempt True)
  rowsFalse <- forM falseSet (attempt False)
  putStrLn ""
  putStrLn ("true claims proved                  " ++ show (count rowsTrue) ++ " of " ++ show (length rowsTrue))
  putStrLn ("  of these, with conditions or a warning " ++ show (length [ () | (True, _, True) <- rowsTrue ]))
  putStrLn ("false claims proved                 " ++ show (count rowsFalse) ++ " of " ++ show (length rowsFalse))
  putStrLn ("seconds in all                      " ++ fixed 1 (sum [ t | (_, t, _) <- rowsTrue ++ rowsFalse ]))
  where count rows = length [ () | (True, _, _) <- rows ]

-- | Phase 4 of version 4: the identity and inequality search, with the fate of
-- every candidate counted.
discoverRun :: IO ()
discoverRun = do
  let cfg = D.defaultDiscover
  putStrLn ("Identities: sides up to " ++ show (D.dcIdentitySize cfg) ++ " nodes. Inequalities: both sides up to "
            ++ show (D.dcInequalitySize cfg) ++ " nodes together, touching at a sample point. Search budget "
            ++ show (D.dcBudget cfg) ++ ", seed " ++ show (D.dcSeed cfg) ++ ".")
  let (generated, definedEnough, kept) = D.expressionCounts cfg
  putStrLn ("expressions " ++ show generated ++ "; defined at 6 of the 12 points or more " ++ show definedEnough
            ++ "; kept " ++ show kept ++ ", the other " ++ show (definedEnough - kept)
            ++ " have the exact normal form of a kept one (identities that follow by normalisation, never candidates)")
  t0 <- getMonotonicTime
  let cands = D.discover cfg
  _ <- evaluate (length [ () | c <- cands, D.candFate c == D.Survivor ])
  t1 <- getMonotonicTime
  forM_ [D.Identity, D.Inequality] (\k -> do
    let mine = [ c | c <- cands, D.candKind c == k ]
        n p = length (filter p mine)
        isFalse c = case D.candFate c of { D.FalseClaim _ -> True; _ -> False }
        isTrivial c = case D.candFate c of { D.Trivial _ -> True; _ -> False }
        isRedundant c = case D.candFate c of { D.Redundant _ -> True; _ -> False }
        survivors = filter ((== D.Survivor) . D.candFate) mine
    putStrLn ""
    putStrLn (show k ++ " candidates      " ++ show (length mine))
    putStrLn ("  sides defined in different places, not judged " ++ show (n ((== D.DomainArtefact) . D.candFate)))
    putStrLn ("  false (refuted)      " ++ show (n isFalse))
    putStrLn ("  follow by normalisation " ++ show (n isTrivial))
    putStrLn ("  redundant            " ++ show (n isRedundant))
    putStrLn ("  survivors            " ++ show (length survivors) ++ share (length survivors) (length mine - n ((== D.DomainArtefact) . D.candFate)) ++ " of those judged")
    forM_ survivors (\c -> putStrLn ("    " ++ X.renderClaim (D.candClaim c))))
  putStrLn ""
  putStrLn ("seconds " ++ fixed 1 (t1 - t0))
  where
    share a b = if b == 0 then "" else " (" ++ fixed 1 (100 * fromIntegral a / fromIntegral b :: Double) ++ "%)"

-- | Terms given to the guesser for each sequence.
sequenceTerms :: Int
sequenceTerms = 100

leanAcceptance :: L.LeanSetup -> IO ()
leanAcceptance setup = do
  let parsed = [ (kind ++ show i, kind, c) | (kind, ts) <- [("true", textbookTrue), ("false", textbookFalse)], (i, t) <- zip [1 :: Int ..] ts, Right c <- [X.parseClaim t] ]
      claims = [ (ident, c) | (ident, _, c) <- parsed ]
      file = L.buildTimedFile claims L.tactics
  version <- L.leanVersion setup
  mathlib <- L.mathlibRevision setup
  putStrLn (version ++ "; Mathlib " ++ mathlib)
  putStrLn (show (length claims) ++ " claims, " ++ show (length L.tactics) ++ " tactics, " ++ show (length (L.fileAttempts file)) ++ " theorems in one file")
  hFlush stdout
  t0 <- getMonotonicTime
  result <- L.runLean setup "acceptance" file
  t1 <- getMonotonicTime
  case result of
    Left why -> putStrLn ("Lean did not run: " ++ why) >> exitFailure
    Right msgs -> do
      let outcomes = L.judgeFile file msgs
          times = L.attemptTimes file msgs
          timeOf a = maybe Nothing id (lookup a times)
          isKind kind o = take (length kind) (L.attemptClaim (L.outcomeAttempt o)) == kind
      putStrLn ("Lean took " ++ fixed 0 (t1 - t0) ++ " s in all, loading Mathlib included")
      putStrLn ""
      putStrLn (padRight 28 "tactic" ++ "  true proved  false proved  seconds on 100")
      forM_ L.tactics (\t -> do
        let mine = [ o | o <- outcomes, L.attemptTactic (L.outcomeAttempt o) == L.tacticName t ]
            proved kind = length [ () | o <- mine, L.outcomeProved o, isKind kind o ]
            secs = sum [ ms | o <- mine, Just ms <- [timeOf (L.outcomeAttempt o)] ]
        putStrLn (padRight 28 (L.tacticName t) ++ "  " ++ padLeft 11 (show (proved "true")) ++ "  " ++ padLeft 12 (show (proved "false")) ++ "  " ++ padLeft 14 (fixed 1 (fromIntegral secs / 1000 :: Double))))
      let provedBy ident = [ L.attemptTactic (L.outcomeAttempt o) | o <- outcomes, L.outcomeProved o, L.attemptClaim (L.outcomeAttempt o) == ident ]
          trueProved = [ ident | (ident, "true", _) <- parsed, not (null (provedBy ident)) ]
          falseProved = [ ident | (ident, "false", _) <- parsed, not (null (provedBy ident)) ]
          axiomSets = nubList [ ax | o <- outcomes, L.outcomeProved o, Just ax <- [L.outcomeAxioms o] ]
          errorsOutside = [ m | m <- msgs, L.messageSeverity m == "error", not (any (\a -> let (lo, hi) = L.attemptLines a in L.messageLine m >= lo && L.messageLine m <= hi) (L.fileAttempts file)) ]
      putStrLn ""
      putStrLn ("true claims proved by some tactic   " ++ show (length trueProved) ++ " of 50")
      putStrLn ("false claims proved (must be 0)      " ++ show (length falseProved) ++ " of 50")
      putStrLn ("axioms used by the proofs: " ++ intercalate "; " [ if null ax then "none" else intercalate ", " ax | ax <- axiomSets ])
      forM_ errorsOutside (\m -> putStrLn ("  error outside the theorems, line " ++ show (L.messageLine m) ++ ": " ++ take 200 (L.messageText m)))
      forM_ [ (ident, c) | (ident, "true", c) <- parsed, null (provedBy ident) ] (\(ident, c) ->
        putStrLn ("  not proved, " ++ ident ++ ": " ++ X.renderClaim c))
      forM_ falseProved (\ident -> putStrLn ("  FAULT: false claim proved: " ++ ident))
  where
    nubList = foldr (\x acc -> x : filter (/= x) acc) []

-- | Phase 5 with Lean as the judge: the fixed set of the proof search, every
-- claim with the fixed tactics of phase 3 and, where it has a sum or a
-- product, the fixed induction scripts. Set beside what TypedGP's own search
-- proves.
-- | Phase 6 acceptance: enclose the first 100 zeros of ζ on the critical line,
-- count them, and compare with the published table, which the search never
-- reads.
zerosCheck :: IO ()
zerosCheck = do
  start <- getCPUTime
  let k = 100
      r = Z.findZeros Z.defaultPrec k (1 / 2 ^ (40 :: Int))
      rows = zip3 [1 :: Int ..] (Z.zrEnclosures r) publishedZeros
      agrees (lo, hi) g = lo - publishedAccuracy <= g && g <= hi + publishedAccuracy
      gap ((lo, hi), g) = abs ((lo + hi) / 2 - g)
  mapM_ (\(i, (lo, hi), g) -> putStrLn (show i ++ "  [" ++ B.decimalDown 12 lo ++ ", " ++ B.decimalUp 12 hi ++ "]  published " ++ B.decimalDown 9 g ++ (if agrees (lo, hi) g then "" else "  DISAGREES"))) rows
  end <- r `seq` length (Z.zrEnclosures r) `seq` getCPUTime
  let widest = maximum (0 : [hi - lo | (lo, hi) <- Z.zrEnclosures r])
  putStrLn ""
  putStrLn ("zeros enclosed: " ++ show (length (Z.zrEnclosures r)) ++ " of " ++ show k)
  putStrLn ("widest enclosure: " ++ show (fromRational widest :: Double))
  putStrLn ("N(T) at T = " ++ B.decimalDown 6 (Z.zrHeight r) ++ ": " ++ maybe "not determined" (B.showInterval 6) (Z.zrCount r))
  putStrLn ("complete (count equals enclosures): " ++ show (Z.zrComplete r))
  putStrLn ("agree with the published table within its stated 3e-9: " ++ show (length [() | (_, e, g) <- rows, agrees e g]) ++ " of " ++ show (length rows))
  putStrLn ("largest distance from a published value to the middle of our enclosure: "
            ++ show (fromRational (maximum (0 : map gap [(e, g) | (_, e, g) <- rows])) :: Double))
  putStrLn ("zeta evaluations: " ++ show (Z.zrEvaluations r) ++ ", grid rounds: " ++ show (Z.zrRounds r)
            ++ ", CPU seconds: " ++ show (fromIntegral (end - start) / 1.0e12 :: Double))

-- | Phase 7: every known result of docs/RIEMANN_RESEARCH_PLAN.md, checked by
-- TypedGP, and the claims with zeta through TypedGP's own checker.
riemannRun :: IO ()
riemannRun = do
  t0 <- getMonotonicTime
  let zeros = Z.findZeros Z.defaultPrec 100 (1 / 2 ^ (40 :: Int))
  forM_ R.knownResults (\k -> do
    s0 <- getMonotonicTime
    let r = R.checkKnown zeros k
    R.resultPassed r `seq` pure ()
    s1 <- getMonotonicTime
    putStrLn (R.knownId k ++ "  " ++ (if R.resultPassed r == R.resultCases r then "checked " else "FAILED  ")
              ++ show (R.resultPassed r) ++ "/" ++ show (R.resultCases r) ++ "  " ++ fixed 1 (s1 - s0) ++ " s  " ++ R.knownStatement k)
    unless (null (R.resultDetail r)) (putStrLn ("      " ++ R.resultDetail r))
    putStrLn ("      check: " ++ R.knownCheck k)
    putStrLn ("      rests on: " ++ intercalate "; " (R.knownRestsOn k))
    unless (null (R.knownLean k)) (putStrLn ("      Mathlib: " ++ intercalate ", " (R.knownLean k)))
    hFlush stdout)
  putStrLn ""
  putStrLn "Claims with zeta, through TypedGP's checker:"
  forM_ ([ ("true ", t) | t <- R.zetaClaimsTrue ] ++ [ ("false", t) | t <- R.zetaClaimsFalse ]) (\(kind, t) ->
    case X.parseClaim t of
      Left e -> putStrLn ("  " ++ kind ++ "  unreadable: " ++ e)
      Right c -> putStrLn ("  " ++ kind ++ "  " ++ padRight 24 t ++ unwords (renderVerdict (check c))))
  t1 <- getMonotonicTime
  let results = map (R.checkKnown zeros) R.knownResults
  putStrLn ""
  putStrLn ("results checked in full: " ++ show (length [ () | r <- results, R.resultPassed r == R.resultCases r ]) ++ " of " ++ show (length results))
  putStrLn ("time: " ++ fixed 0 (t1 - t0) ++ " s")

-- | Phase 7 in Lean: each Mathlib theorem named in the plan, restated as the
-- plan states it, and the claims with zeta, translated by TypedGP.
riemannLean :: L.LeanSetup -> IO ()
riemannLean setup = do
  let statements =
        [ ("R01", "riemannZeta 2 = (Real.pi : ℂ) ^ 2 / 6", "exact riemannZeta_two")
        , ("R02", "riemannZeta 4 = (Real.pi : ℂ) ^ 4 / 90", "exact riemannZeta_four")
        , ("R03", "∀ k : ℕ, k ≠ 0 → riemannZeta (2 * k) = (-1) ^ (k + 1) * (2 : ℂ) ^ (2 * k - 1) * (Real.pi : ℂ) ^ (2 * k) * bernoulli (2 * k) / (Nat.factorial (2 * k))", "intro k hk; exact riemannZeta_two_mul_nat hk")
        , ("R04a", "riemannZeta 0 = -1 / 2", "exact riemannZeta_zero")
        , ("R04b", "∀ k : ℕ, riemannZeta (-k) = -bernoulli' (k + 1) / (k + 1)", "intro k; exact riemannZeta_neg_nat_eq_bernoulli' k")
        , ("R05", "∀ n : ℕ, riemannZeta (-2 * (n + 1)) = 0", "intro n; exact riemannZeta_neg_two_mul_nat_add_one n")
        , ("R06", "∀ s : ℂ, (∀ n : ℕ, s ≠ -n) → s ≠ 1 → riemannZeta (1 - s) = 2 * (2 * (Real.pi : ℂ)) ^ (-s) * Complex.Gamma s * Complex.cos ((Real.pi : ℂ) * s / 2) * riemannZeta s", "intro s hs hs'; exact riemannZeta_one_sub hs hs'")
        , ("R07", "∀ s : ℂ, 1 < s.re → ∏' p : Nat.Primes, (1 - (p : ℂ) ^ (-s))⁻¹ = riemannZeta s", "intro s hs; exact riemannZeta_eulerProduct_tprod hs")
        , ("R08", "∀ s : ℂ, 1 < s.re → riemannZeta s = ∑' n : ℕ, 1 / (n : ℂ) ^ s", "intro s hs; exact zeta_eq_tsum_one_div_nat_cpow hs")
        , ("R09", "∀ s : ℂ, 1 < s.re → riemannZeta s ≠ 0", "intro s hs; exact riemannZeta_ne_zero_of_one_lt_re hs")
        , ("R10", "Filter.Tendsto (fun s : ℂ => (s - 1) * riemannZeta s) (nhdsWithin 1 {1}ᶜ) (nhds 1)", "exact riemannZeta_residue_one")
        , ("R11", "∀ s : ℂ, riemannZeta ((starRingEnd ℂ) s) = (starRingEnd ℂ) (riemannZeta s)", "intro s; exact riemannZeta_conj s")
        , ("R12", "∀ x : ℝ, 1 < x → 0 < riemannZeta x", "intro x hx; exact riemannZeta_pos_of_one_lt hx")
        , ("R16", "∀ n : ℕ, n ≠ 0 → ∃ p, Nat.Prime p ∧ n < p ∧ p ≤ 2 * n", "intro n hn; exact Nat.exists_prime_lt_and_le_two_mul n hn") ]
      claims = [ (kind ++ show i, kind, t, c) | (kind, ts) <- [("true", R.zetaClaimsTrue), ("false", R.zetaClaimsFalse)], (i, t) <- zip [1 :: Int ..] ts, Right c <- [X.parseClaim t] ]
      leanHeader = ["import Mathlib", "", "open scoped ComplexOrder", "", "set_option maxHeartbeats 400000", "set_option linter.unusedTactic false", "set_option linter.unusedSimpArgs false", ""]
      blocks = [ (ident, "Mathlib", stmt, ["theorem " ++ thm ++ " : " ++ stmt ++ " := by", "  " ++ prf])
               | (k, (ident, stmt, prf)) <- zip [1 :: Int ..] statements, let thm = "mathlib" ++ show k ]
               ++ [ (ident, L.tacticName tac, L.leanStatement c, L.theoremText thm c tac)
                  | (k, (ident, _, _, c)) <- zip [1 :: Int ..] claims, tac <- L.zetaTactics ++ L.tactics, let thm = "claim" ++ show k ++ "_" ++ filter (/= ' ') (take 4 (L.tacticName tac)) ]
      place _ [] = []
      place start ((ident, tname, stmt, ls) : rest) =
        let thm = takeWhile (/= ' ') (drop 8 (head' ls))
         in (ls ++ [""], L.Attempt ident thm tname stmt (start, start + length ls - 1)) : place (start + length ls + 1) rest
      head' xs = case xs of { (x : _) -> x; [] -> "" }
      (bodies, attempts) = unzip (place (length leanHeader + 1) blocks)
      file = L.LeanFile (unlines (leanHeader ++ concat bodies ++ [ "#print axioms " ++ L.attemptTheorem a | a <- attempts ])) attempts
  version <- L.leanVersion setup
  mathlib <- L.mathlibRevision setup
  putStrLn (version ++ "; Mathlib " ++ mathlib)
  putStrLn (show (length statements) ++ " Mathlib statements, " ++ show (length claims) ++ " claims, " ++ show (length attempts) ++ " theorems in one file")
  hFlush stdout
  t0 <- getMonotonicTime
  result <- L.runLean setup "riemann" file
  t1 <- getMonotonicTime
  case result of
    Left why -> putStrLn ("Lean did not run: " ++ why) >> exitFailure
    Right msgs -> do
      let outcomes = L.judgeFile file msgs
          provedBy ident = [ o | o <- outcomes, L.outcomeProved o, L.attemptClaim (L.outcomeAttempt o) == ident ]
          errorOf ident = take 1 [ e | o <- outcomes, L.attemptClaim (L.outcomeAttempt o) == ident, Just e <- [L.outcomeError o] ]
      putStrLn ("Lean took " ++ fixed 0 (t1 - t0) ++ " s in all, loading Mathlib included")
      putStrLn ""
      forM_ statements (\(ident, stmt, _) -> do
        let ok = not (null (provedBy ident))
        putStrLn (padRight 6 ident ++ (if ok then "confirmed  " else "NOT confirmed  ") ++ stmt)
        unless ok (mapM_ (putStrLn . ("      " ++)) (errorOf ident)))
      putStrLn ""
      forM_ claims (\(ident, kind, t, _) -> do
        let ps = provedBy ident
        putStrLn (padRight 8 ident ++ (if null ps then "lean no   " else "lean yes  ") ++ t
                  ++ concat (take 1 [ "   by " ++ L.attemptTactic (L.outcomeAttempt o) | o <- ps ]))
        when (kind == "false" && not (null ps)) (putStrLn "          FAULT: a false claim proved"))
      let axiomSets = nubList [ ax | o <- outcomes, L.outcomeProved o, Just ax <- [L.outcomeAxioms o] ]
          count kind = length [ () | (ident, k, _, _) <- claims, k == kind, not (null (provedBy ident)) ]
      putStrLn ""
      putStrLn ("Mathlib statements confirmed: " ++ show (length [ () | (i, _, _) <- statements, not (null (provedBy i)) ]) ++ " of " ++ show (length statements))
      putStrLn ("true claims proved: " ++ show (count "true") ++ " of " ++ show (length R.zetaClaimsTrue))
      putStrLn ("false claims proved (must be 0): " ++ show (count "false"))
      putStrLn ("axioms used: " ++ intercalate "; " [ if null ax then "none" else intercalate ", " ax | ax <- axiomSets ])
  where
    nubList = foldr (\x acc -> x : filter (/= x) acc) []

proofsLean :: L.LeanSetup -> IO ()
proofsLean setup = do
  let parsed = [ (kind ++ show i, kind, t, c) | (kind, ts) <- [("true", PS.proofTrue), ("false", PS.proofFalse)], (i, t) <- zip [1 :: Int ..] ts, Right c <- [X.parseClaim t] ]
      hasSum c = "sum(" `isInfixOf` X.renderClaim c || "prod(" `isInfixOf` X.renderClaim c
      jobs = [ (ident, c, tac) | (ident, _, _, c) <- parsed, tac <- L.tactics ++ (if hasSum c then L.inductionTactics else []) ]
      file = L.buildFileWith jobs
  version <- L.leanVersion setup
  mathlib <- L.mathlibRevision setup
  putStrLn (version ++ "; Mathlib " ++ mathlib)
  putStrLn (show (length parsed) ++ " claims, " ++ show (length (L.fileAttempts file)) ++ " theorems in one file")
  hFlush stdout
  t0 <- getMonotonicTime
  result <- L.runLean setup "proofs" file
  t1 <- getMonotonicTime
  case result of
    Left why -> putStrLn ("Lean did not run: " ++ why) >> exitFailure
    Right msgs -> do
      let outcomes = L.judgeFile file msgs
          provedBy ident = [ L.attemptTactic (L.outcomeAttempt o) | o <- outcomes, L.outcomeProved o, L.attemptClaim (L.outcomeAttempt o) == ident ]
          ours c = S.isProof (S.prove c)
          axiomSets = nubList [ ax | o <- outcomes, L.outcomeProved o, Just ax <- [L.outcomeAxioms o] ]
      putStrLn ("Lean took " ++ fixed 0 (t1 - t0) ++ " s in all, loading Mathlib included")
      putStrLn ""
      forM_ parsed (\(ident, kind, t, c) -> do
        let lean = provedBy ident
        putStrLn (padRight 8 ident ++ (if ours c then "typedgp yes  " else "typedgp no   ")
                  ++ (if null lean then "lean no   " else "lean yes  ") ++ t)
        forM_ (take 1 lean) (\tac -> putStrLn ("          by " ++ tac))
        when (kind == "false" && not (null lean)) (putStrLn "          FAULT: a false claim proved"))
      let count p = length [ () | (ident, kind, _, c) <- parsed, p ident kind c ]
      putStrLn ""
      putStrLn ("true claims, typedgp                " ++ show (count (\_ k c -> k == "true" && ours c)) ++ " of 100")
      putStrLn ("true claims, lean                   " ++ show (count (\i k _ -> k == "true" && not (null (provedBy i)))) ++ " of 100")
      putStrLn ("true claims, both                   " ++ show (count (\i k c -> k == "true" && ours c && not (null (provedBy i)))) ++ " of 100")
      putStrLn ("true claims, with sums, lean        " ++ show (count (\i k c -> k == "true" && hasSum c && not (null (provedBy i)))) ++ " of " ++ show (count (\_ k c -> k == "true" && hasSum c)))
      putStrLn ("false claims proved (must be 0)     typedgp " ++ show (count (\_ k c -> k == "false" && ours c)) ++ ", lean " ++ show (count (\i k _ -> k == "false" && not (null (provedBy i)))))
      putStrLn ("axioms used by the proofs: " ++ intercalate "; " [ if null ax then "none" else intercalate ", " ax | ax <- axiomSets ])
  where
    nubList = foldr (\x acc -> x : filter (/= x) acc) []

-- | 200 false claims in five families of 40, each false at a known point.
plantedFalse :: Word64 -> [(String, X.Claim)]
plantedFalse seed = concat (zipWith (\fam gen -> map ((,) fam) (gen (mkSeed (seed + fromIntegral (length fam))))) names gens)
  where
    names = ["perturbed identity", "hidden root of a linear factor", "quadratic negative between roots", "threshold over the naturals", "transcendental"]
    gens = [perturbed, hiddenRoot, quadratic, threshold, transcendental]
    real vs = [ (v, X.Reals) | v <- vs ]
    claim vs as r = X.Claim vs as r
    -- (a + b)^2 = a^2 + (2 + 10^-k) a b + b^2, where ab is not identically 0.
    perturbed s0 = take 40 (go s0)
      where
        go s = let (a, s1) = randomExactTerm False 2 s; (b, s2) = randomExactTerm False 2 s1; (k, s3) = nextInt 10 s2
                   ok = compareTerms a a == Same && compareTerms b b == Same && compareTerms (X.Mul a b) (X.Num 0) /= Same
                   lhs = X.Pow (X.Add a b) 2
                   rhs = X.Add (X.Add (X.Pow a 2) (X.Mul (X.Num (2 + 1 / 10 ^ (k + 3))) (X.Mul a b))) (X.Pow b 2)
               in if ok then claim (real ["x", "y", "z"]) [] (X.Relation X.Equal lhs rhs) : go s3 else go s3
    -- (q x - p)^2 (1 + y^2) >= 10^-k, false at x = p/q.
    hiddenRoot s0 = take 40 (go s0)
      where
        go s = let (p, s1) = nextInt 20001 s; (q, s2) = nextInt 9999 s1; (k, s3) = nextInt 10 s2
                   lhs = X.Mul (X.Pow (X.Sub (X.Mul (X.Num (fromIntegral (q + 2))) (X.Var "x")) (X.Num (fromIntegral (p - 10000)))) 2) (X.Add (X.Num 1) (X.Pow (X.Var "y") 2))
               in claim (real ["x", "y"]) [] (X.Relation X.AtLeast lhs (X.Num (1 / 10 ^ (k + 3)))) : go s3
    -- x^2 - (r + s) x + r s >= 0, false strictly between r and s, which are not written.
    quadratic s0 = take 40 (go s0)
      where
        go s = let (a, s1) = nextInt 2001 s; (d, s2) = nextInt 100 s1; (w, s3) = nextInt 7 s2; (g, s4) = nextInt 1000 s3
                   r = fromIntegral (a - 1000) / fromIntegral (d + 1)
                   t = r + fromIntegral (g + 1) / 10 ^ w
                   lhs = X.Add (X.Sub (X.Pow (X.Var "x") 2) (X.Mul (X.Num (r + t)) (X.Var "x"))) (X.Num (r * t))
               in claim (real ["x"]) [] (X.Relation X.AtLeast lhs (X.Num 0)) : go s4
    -- n > L => n^2 < K n + M, false once n is near K.
    threshold s0 = take 40 (go s0)
      where
        go s = let (kk, s1) = nextInt 10 s; (kv, s2) = nextInt 1000 s1; (m, s3) = nextInt 1000 s2; (l, s4) = nextInt 100 s3
                   bigK = fromIntegral (kv + 1) * 10 ^ kk
                   lhs = X.Pow (X.Var "n") 2
                   rhs = X.Add (X.Mul (X.Num bigK) (X.Var "n")) (X.Num (fromIntegral m))
               in claim [("n", X.Naturals)] [X.Relation X.Greater (X.Var "n") (X.Num (fromIntegral l))] (X.Relation X.Less lhs rhs) : go s4
    -- Taylor bounds pushed just past the truth, and random terms with a planted point.
    transcendental s0 = take 40 (go (0 :: Int) s0)
      where
        go i s
          | even i = let (k, s1) = nextInt 6 s; (which, s2) = nextInt 2 s1
                         eps = 1 / 10 ^ (k + 1)
                         x = X.Var "x"
                         c = if which == 0
                               then X.Relation X.AtLeast (X.Fn X.Exp x) (X.Add (X.Add (X.Num 1) x) (X.Mul (X.Num (1 / 2 + eps)) (X.Pow x 2)))
                               else X.Relation X.AtMost (X.Fn X.Sin x) (X.Sub x (X.Mul (X.Num (1 / 6 + eps)) (X.Pow x 3)))
                     in claim (real ["x"]) (if which == 0 then [] else [X.Relation X.Greater x (X.Num 0)]) c : go (i + 1) s2
          | otherwise = let (t, s1) = randomExactTerm True 2 s; (g, s2) = randomExactTerm True 2 s1; (p, s3) = nextInt 41 s2
                            point = [("x", fromIntegral (p - 20) / 4), ("y", 1 / 3), ("z", 2)]
                            at u = evalInterval [ (v, I.exact r) | (v, r) <- point ] (X.substitute point u)
                            planted = case (at t, at g) of
                              (Just _, Just (I.Interval _ hi)) -> hi < 0
                              _ -> False
                            c = X.Relation X.AtLeast (X.Add t g) t
                        in if planted then claim (real ["x", "y", "z"]) [] c : go (i + 1) s3 else go i s3

-- | 200 true claims in five families of 40.
plantedTrue :: Word64 -> [(String, X.Claim)]
plantedTrue seed = concat (zipWith (\fam gen -> map ((,) fam) (gen (mkSeed (seed + fromIntegral (length fam))))) names gens)
  where
    names = ["a^2 - 2ab + b^2 >= 0", "scaled AM-GM", "transcendental bounds", "square over the naturals", "equality at the edge"]
    gens = [squares, amgm, bounds, naturalSquare, edge]
    real vs = [ (v, X.Reals) | v <- vs ]
    xyz = real ["x", "y", "z"]
    squares s0 = take 40 (go s0)
      where
        go s = let (a, s1) = randomExactTerm False 2 s; (b, s2) = randomExactTerm False 2 s1
                   lhs = X.Add (X.Sub (X.Pow a 2) (X.Mul (X.Num 2) (X.Mul a b))) (X.Pow b 2)
               in X.Claim xyz [] (X.Relation X.AtLeast lhs (X.Num 0)) : go s2
    amgm s0 = take 40 (go s0)
      where
        go s = let (p, s1) = nextInt 1000 s; (q, s2) = nextInt 100 s1
                   k = X.Num (fromIntegral (p + 1) / fromIntegral (q + 1))
                   x = X.Var "x"; y = X.Var "y"
               in X.Claim (real ["x", "y"]) [X.Relation X.AtLeast x (X.Num 0), X.Relation X.AtLeast y (X.Num 0)]
                    (X.Relation X.AtLeast (X.Add (X.Mul k x) y) (X.Mul (X.Num 2) (X.Fn X.Sqrt (X.Mul k (X.Mul x y))))) : go s2
    bounds s0 = take 40 (go (0 :: Int) s0)
      where
        go i s = let (t, s1) = randomExactTerm False 2 s
                     c = case i `mod` 4 of
                       0 -> X.Claim xyz [] (X.Relation X.AtLeast (X.Fn X.Exp t) (X.Add (X.Num 1) t))
                       1 -> X.Claim xyz [] (X.Relation X.AtMost (X.Fn X.Abs (X.Fn X.Sin t)) (X.Fn X.Abs t))
                       2 -> X.Claim xyz [X.Relation X.Greater t (X.Num 0)] (X.Relation X.AtMost (X.Fn X.Log t) (X.Sub t (X.Num 1)))
                       _ -> X.Claim xyz [] (X.Relation X.AtLeast (X.Fn X.Cos t) (X.Sub (X.Num 1) (X.Div (X.Pow t 2) (X.Num 2))))
                 in c : go (i + 1) s1
    naturalSquare s0 = take 40 (go s0)
      where
        go s = let (kv, s1) = nextInt 2000001 s
                   k = fromIntegral kv / 2
                   n = X.Var "n"
                   lhs = X.Add (X.Sub (X.Pow n 2) (X.Mul (X.Num (2 * k)) n)) (X.Num (k * k))
               in X.Claim [("n", X.Naturals)] [] (X.Relation X.AtLeast lhs (X.Num 0)) : go s1
    edge s0 = take 40 (go (0 :: Int) s0)
      where
        go i s = let (t, s1) = randomExactTerm (odd i) 2 s
                     c = if odd i
                           then X.Relation X.AtMost (X.Add (X.Pow (X.Fn X.Sin t) 2) (X.Pow (X.Fn X.Cos t) 2)) (X.Num 1)
                           else X.Relation X.AtMost (X.Pow (X.Add t (X.Num 1)) 2) (X.Add (X.Add (X.Pow t 2) (X.Mul (X.Num 2) t)) (X.Num 1))
                 in X.Claim xyz [] c : go (i + 1) s1

-- | The run with units. What is not about the formula itself is filled in from
-- an ordinary run without generations.
informed :: Config -> String -> String -> Dataset -> Word64 -> Either String EvolutionResult
informed cfg units target training seed = do
  named <- parseUnits units
  goal <- parseUnit target
  let (fitted, _, next) = splitDataset (maybe 0 id (cfgHoldout cfg)) (mkSeed seed) training
  law <- fmap urLaw (searchWithUnits cfg [ (n, unitDimension u) | (n, u) <- named ] (unitDimension goal) fitted next)
  rest <- evolve cfg { cfgGenerations = 0 } training (mkSeed seed)
  Right rest { erBestSimplified = law, erConstants = analyseConstants fitted law }

scoreRun
  :: Problem
  -> Variant
  -> Word64
  -> EvolutionResult
  -> Expr
  -> Dataset
  -> Dataset
  -> Dataset
  -> Double
  -> ProblemResult
scoreRun problem variant seed result discovered training test extrap elapsed = ProblemResult
  { prProblem = probName problem
  , prVariant = variantName variant
  , prSeed = seed
  , prRecovered = testScore < recoveryThreshold
  , prExact = testScore < exactThreshold
  , prTestNRmse = testScore
  , prTrainError = fitError (indFitness (erBest result))
  , prHoldoutError = erHoldoutError result
  , prExtrapNRmse = normalisedRmse predict extrap
  , prComplexity = countNodes discovered
  , prGenerations = erGenerationsRun result
  , prSeconds = elapsed
  , prOperators = sort (nubStrings (map opName (flatten discovered)))
  , prFalseDiscovery = not (null referencedDistractors)
  , prFormula = pretty discovered
  , prExpr = discovered
  , prComparison = fmap (`against` discovered) (lawOf problem)
  , prSimplestIsLaw = case lawOf problem of
      Just law -> cmpLevel (law `against` maybe discovered crSimplest (erConstants result)) <= SameValues
      Nothing  -> False
  , prUndefined = undefinedShare training discovered
  }
  where
    against = compareLaws [test, extrap]

    predict :: [(String, Double)] -> Double
    predict env = eval env discovered

    testScore :: Double
    testScore = normalisedRmse predict test

    -- 'freeVariables', not 'variablesOf'. A false discovery means the
    -- formula depends on a dataset column it should not; a binder's own
    -- index is neither a dataset column nor a dependency, and counting it
    -- scored every binder-containing formula as a false discovery on
    -- problems that have no distractors at all — observed as 25% FDR on
    -- `polynomial`, whose only variable is relevant.
    --
    -- The bug predates binders in the sense that the two functions were
    -- interchangeable before one of them could bind anything. It is the
    -- same conflation the warning on 'TypedGP.Simplify.isFoldable' guards
    -- against, surfacing in a second place.
    referencedDistractors :: [String]
    referencedDistractors =
      [v | v <- freeVariables discovered, v `notElem` probRelevant problem]

nubStrings :: [String] -> [String]
nubStrings = foldr (\x acc -> if x `elem` acc then acc else x : acc) []

-- Reporting -------------------------------------------------------------------

tableHeader :: [String]
tableHeader =
  [ replicate 117 '-'
  , header
  , replicate 117 '-'
  ]

tableFooter :: [String]
tableFooter = [replicate 117 '-', "", legend]

header :: String
header =
  padRight 16 "problem"
    ++ padRight 11 "variant"
    ++ padLeft 7 "runs"
    ++ padLeft 9 "recov"
    ++ padLeft 8 "exact"
    ++ padLeft 7 "law"
    ++ padLeft 7 "form"
    ++ padLeft 8 "simple"
    ++ padLeft 7 "undef"
    ++ padLeft 11 "test"
    ++ padLeft 11 "extrap"
    ++ padLeft 8 "size"
    ++ padLeft 9 "sec"
    ++ padLeft 8 "FDR"

renderRow :: ProblemSummary -> String
renderRow s =
  padRight 16 (psProblem s)
    ++ padRight 11 (psVariant s)
    ++ padLeft 7 (show (psRuns s))
    ++ padLeft 9 (annotateRecovery s)
    ++ padLeft 8 (percent (psExactRate s))
    ++ padLeft 7 (percent (psLawRate s))
    ++ padLeft 7 (percent (psStructureRate s))
    ++ padLeft 8 (percent (psSimplestRate s))
    ++ padLeft 7 (percent (psUndefinedRate s))
    ++ padLeft 11 (fixed 4 (psMedianTestNRmse s))
    ++ padLeft 11 (fixed 4 (psMedianExtrapNRmse s))
    ++ padLeft 8 (fixed 0 (psMedianComplexity s))
    ++ padLeft 9 (fixed 2 (psMedianSeconds s))
    ++ padLeft 8 (percent (psFalseDiscoveryRate s))

-- | Recovery rate, marked when it is too sparse to compare statistically.
--
-- A standing rule rather than a judgement made afresh each time a
-- low-base-rate family shows up in a table: the normal approximation behind
-- a two-proportion z-test needs roughly five successes /and/ five failures
-- per arm, and below that a z-score computed from these cells is not
-- meaningful however confident it looks.
--
-- The engine cannot know what a row will be compared against, so this marks
-- the cell rather than refusing anything. A marked cell is still a fine
-- description of what happened; it is only unfit to be one arm of a
-- significance test.
annotateRecovery :: ProblemSummary -> String
annotateRecovery s
  | tooSparse = percent (psRecoveryRate s) ++ "*"
  | otherwise = percent (psRecoveryRate s) ++ " "
  where
    successes, failures :: Double
    successes = psRecoveryRate s * fromIntegral (psRuns s)
    failures = fromIntegral (psRuns s) - successes

    tooSparse :: Bool
    tooSparse = psRuns s > 0 && (successes < 5.0 || failures < 5.0)

legend :: String
legend =
  "exact = share of seeds finding the target itself rather than an "
    ++ "approximation of it (normalised RMSE < 1e-6). recov counts anything "
    ++ "under 0.05, which on `nested` admitted four sprawling curve fits as "
    ++ "recoveries; the recov-minus-exact gap is how much of a row is "
    ++ "fitting rather than discovery.  law = equal to the truth inside the "
    ++ "training range and outside it.  form = the same, or equal once its "
    ++ "constants are reset: the right law with imprecise numbers.  simple = the "
    ++ "simplest form the data allow is equal to the truth.  undef = "
    ++ "undefined in ordinary arithmetic on a row of its data, held-out rows included.  "
    ++ "* = fewer than 5 successes or 5 failures; describes this run fine, but is "
    ++ "below where a two-proportion z-test against it means anything.  "
    ++ "recov = share of seeds reaching normalised RMSE < "
    ++ fixed 2 recoveryThreshold
    ++ " against the noiseless truth.  test/extrap = median normalised RMSE "
    ++ "in and out of the training range (1.0 = no better than predicting the "
    ++ "mean).  FDR = share of seeds whose formula referenced an irrelevant "
    ++ "variable."

summaryJson :: ProblemSummary -> JsonValue
summaryJson s = JObj
  [ ("problem", JStr (psProblem s))
  , ("variant", JStr (psVariant s))
  , ("runs", JInt (psRuns s))
  , ("recovery_rate", JNum (psRecoveryRate s))
  , ("exact_rate", JNum (psExactRate s))
  , ("law_rate", JNum (psLawRate s))
  , ("structure_rate", JNum (psStructureRate s))
  , ("simplest_rate", JNum (psSimplestRate s))
  , ("undefined_rate", JNum (psUndefinedRate s))
  , ("median_test_nrmse", JNum (psMedianTestNRmse s))
  , ("median_extrapolation_nrmse", JNum (psMedianExtrapNRmse s))
  , ("median_complexity", JNum (psMedianComplexity s))
  , ("median_seconds", JNum (psMedianSeconds s))
  , ("false_discovery_rate", JNum (psFalseDiscoveryRate s))
  , ("operators_used", JArr (map JStr (psOperatorsUsed s)))
  ]

-- Argument parsing --------------------------------------------------------------

parseArgs :: [String] -> Either String Options
parseArgs = go defaultOptions
  where
    go :: Options -> [String] -> Either String Options
    go opts [] = Right opts
    go opts (arg : rest) = case arg of
      "--help"    -> go opts { optShowHelp = True } rest
      "-h"        -> go opts { optShowHelp = True } rest
      "--json"    -> go opts { optJson = True } rest
      "--verbose" -> go opts { optVerbose = True } rest
      "--optimisers" -> go opts { optOptimisers = True } rest
      "--train-guide" -> go opts { optTrainGuide = True } rest
      "--calibrate" -> go opts { optCalibrate = True } rest
      "--exact" -> go opts { optExact = True } rest
      "--conjectures" -> go opts { optConjectures = True } rest
      "--lean-acceptance" -> go opts { optLeanAcceptance = True } rest
      "--discover" -> go opts { optDiscover = True } rest
      "--proofs-lean" -> go opts { optProofsLean = True } rest
      "--zeros-check" -> go opts { optZerosCheck = True } rest
      "--riemann" -> go opts { optRiemann = True } rest
      "--riemann-lean" -> go opts { optRiemannLean = True } rest
      "--proofs" -> case rest of
        (w : more) | w `elem` ["development", "acceptance"] -> go opts { optProofs = Just w } more
        _ -> Left "--proofs needs development or acceptance"
      "--sequences" -> case rest of
        (w : more) | w `elem` ["development", "acceptance"] -> go opts { optSequences = Just w } more
        _ -> Left "--sequences needs development or acceptance"
      "--with-units" -> go opts { optUnits = True } rest
      "--all-variants" -> go opts { optVariants = variants } rest
      "--domain-breakdown" -> go opts { optBreakdown = True } rest
      "--no-refine" -> go opts
        { optConfig = (optConfig opts) { cfgRefineConstants = False } } rest
      "--quick" -> go opts
        { optSeeds = 1
        , optTrainingSize = 60
        , optTestSize = 200
        , optConfig = (optConfig opts)
            { cfgPopulationSize = 200, cfgGenerations = 25 }
        } rest
      _ -> case rest of
        [] -> Left (arg ++ ": unknown option, or its value is missing")
        (value : rest') -> do
          opts' <- applyFlag arg value opts
          go opts' rest'

applyFlag :: String -> String -> Options -> Either String Options
applyFlag flag value opts
  | Just changed <- engineFlag flag value (optConfig opts) =
      fmap (\c -> opts { optConfig = c }) changed
applyFlag flag value opts = case flag of
  "--seeds" -> withInt (\n o -> o { optSeeds = n })
  "--first-seed" -> withInt (\n o -> o { optFirstSeed = n })
  "--train" -> withInt (\n o -> o { optTrainingSize = n })
  "--test" -> withInt (\n o -> o { optTestSize = n })
  "--pop" -> withInt (\n o -> o { optConfig = (optConfig o) { cfgPopulationSize = n } })
  "--gens" -> withInt (\n o -> o { optConfig = (optConfig o) { cfgGenerations = n } })
  -- The knobs most likely to be under evaluation. Exposed here so an
  -- A/B comparison is a change of flag rather than a rebuild.
  "--hoist-share" ->
    withDouble (\p o -> o { optConfig = (optConfig o) { cfgHoistMutationShare = p } })
  "--point-share" ->
    withDouble (\p o -> o { optConfig = (optConfig o) { cfgPointMutationShare = p } })
  "--parsimony" ->
    withDouble (\p o -> o { optConfig = (optConfig o) { cfgParsimony = p } })
  "--domain-penalty" ->
    withDouble (\p o -> o { optConfig = (optConfig o) { cfgDomainPenalty = p } })
  "--age-injection" ->
    withInt (\n o -> o { optConfig = (optConfig o) { cfgAgeInjection = n } })
  -- Binder generation. On/off rather than valueless so a comparison loop
  -- can vary it by substituting one word.
  "--binders" ->
    Right opts { optConfig = (optConfig opts) { cfgEnableBinders = value == "on" } }
  "--binder-prob" ->
    withDouble (\p o -> o { optConfig = (optConfig o) { cfgBinderProb = p } })
  "--binder-terms" ->
    withInt (\n o -> o { optConfig = (optConfig o) { cfgBinderMaxTerms = n } })
  "--binder-depth" ->
    withInt (\n o -> o { optConfig = (optConfig o) { cfgBinderDepthLimit = n } })
  "--tournament" ->
    withInt (\n o -> o { optConfig = (optConfig o) { cfgTournamentSize = n } })
  -- Exposed for the elitism ablation: elites are ranked by scalar fitness
  -- regardless of selection strategy, so setting this to 0 is how you ask
  -- whether elitism is confounding a strategy comparison.
  "--lexicase-elites" -> Right opts { optConfig = (optConfig opts) { cfgLexicaseElites = value == "on" } }
  -- The Phase 2 A/B. Taken as on/off rather than as a valueless flag so a
  -- benchmark loop can vary it by substituting one word, which is what the
  -- validation harness does.
  "--frequency-seeding" ->
    Right opts { optConfig = (optConfig opts) { cfgFrequencySeedingEnabled = value == "on" } }
  "--freq-top-k" ->
    withInt (\n o -> o { optConfig = (optConfig o) { cfgFrequencySeedTopK = n } })
  "--freq-resolution" ->
    withInt (\n o -> o { optConfig = (optConfig o) { cfgFrequencyResolution = n } })
  "--freq-weight" ->
    withDouble (\p o -> o { optConfig = (optConfig o) { cfgFrequencySeedWeight = p } })
  "--freq-threshold" ->
    withDouble (\p o -> o { optConfig = (optConfig o) { cfgFrequencySignalThreshold = p } })
  "--elitism" ->
    withInt (\n o -> o { optConfig = (optConfig o) { cfgElitism = n } })
  "--refine-every" ->
    withInt (\n o -> o { optConfig = (optConfig o) { cfgRefineEvery = n } })
  -- The suite's recovery metric is normalised RMSE against the noiseless
  -- truth regardless of what drove the search, so swapping the fitness
  -- metric here produces a genuine like-for-like comparison.
  "--metric" -> case parseErrorMetric value of
    Just m  -> Right opts { optConfig = (optConfig opts) { cfgErrorMetric = m } }
    Nothing -> Left (flag ++ ": expected rmse, mse, mae or huber")
  "--selection" -> case parseSelectionStrategy value of
    Just s  -> Right opts { optConfig = (optConfig opts) { cfgSelection = s } }
    Nothing -> Left (flag ++ ": expected tournament, roulette, pareto or lexicase")
  "--export" -> Right opts { optExport = Just value }
  "--compare" -> case break (== ',') value of
    (a, _ : b) -> Right opts { optCompare = Just (a, b) }
    _          -> Left (flag ++ ": expected two files, separated by a comma")
  "--judge" -> Right opts { optJudge = Just value }
  "--lean-bin" -> Right opts { optLeanBin = value }
  "--lean-project" -> Right opts { optLeanProject = value }
  "--problems" -> Right opts { optProblems = splitCommas value }
  "--variants" -> case mapM parseVariant (splitCommas value) of
    Just vs -> Right opts { optVariants = vs }
    Nothing -> Left (flag ++ ": unknown variant in " ++ show value)
  "--format" -> case value of
    "json" -> Right opts { optJson = True }
    "text" -> Right opts { optJson = False }
    _      -> Left (flag ++ ": expected text or json")
  _ -> Left ("unknown option: " ++ flag)
  where
    withInt :: (Int -> Options -> Options) -> Either String Options
    withInt f = case reads value :: [(Int, String)] of
      [(n, "")] -> Right (f n opts)
      _         -> Left (flag ++ ": expected an integer, got " ++ show value)

    withDouble :: (Double -> Options -> Options) -> Either String Options
    withDouble f = case parseDouble value of
      Just d  -> Right (f d opts)
      Nothing -> Left (flag ++ ": expected a number, got " ++ show value)

parseVariant :: String -> Maybe Variant
parseVariant name = case [v | v <- variants ++ conditions, variantName v == name] of
  (v : _) -> Just v
  []      -> Nothing

splitCommas :: String -> [String]
splitCommas text = case break (== ',') text of
  (field, [])           -> [field | not (null field)]
  (field, _ : leftover) -> [field | not (null field)] ++ splitCommas leftover

-- Formatting ------------------------------------------------------------------

fixed :: Int -> Double -> String
fixed places value
  | isNaN value = "NaN"
  | isInfinite value = "inf"
  -- Anything this large is a failed run; printing 14 digits of it just
  -- breaks the column alignment.
  | abs value >= 1.0e5 = "1e5+"
  | otherwise = showFFloat (Just places) value ""

percent :: Double -> String
percent v = fixed 0 (100.0 * v) ++ "%"

padLeft :: Int -> String -> String
padLeft width text = replicate (max 0 (width - length text)) ' ' ++ text

padRight :: Int -> String -> String
padRight width text = text ++ replicate (max 0 (width - length text)) ' '

usage :: [String]
usage =
  [ "typedgp-bench - family-spanning benchmark suite"
  , ""
  , "USAGE"
  , "  typedgp-bench [OPTIONS]"
  , ""
  , "  Runs each problem across several seeds and reports recovery rate,"
  , "  in-domain and extrapolation error, complexity, time, and false"
  , "  discovery rate. Fully deterministic: the same command gives the same"
  , "  numbers, so two runs can be diffed to evaluate an engine change."
  , ""
  , "OPTIONS"
  , "  --seeds N          Seeds per problem (default: 3)."
  , "  --first-seed N     Number of the first seed (default: 1)."
  , "  --problems a,b     Restrict to named problems or families; also"
  , "                     core, extended, livermore, feynman,"
  , "                     feynman-rest or all (all leaves out both"
  , "                     feynman halves, the blind tests), or"
  , "                     physics, sixteen laws with units."
  , "  --with-units       Tell the engine the units, on physics."
  , "  --variants a,b     clean | noisy | irrelevant | hetero | outliers |"
  , "                     noise1 | noise10 | noise20 | small | narrow | log |"
  , "                     correlated | inputs | censored."
  , "  --export FOLDER    Write the training tables there, for another program."
  , "  --judge FILE       Judge its formulas: lines of problem, variant, seed, formula."
  , "  --compare A,B      Compare two saved outputs of --verbose, with intervals,"
  , "                     sign tests and Holm's correction."
  , "  --optimisers       Compare four ways to fit constants."
  , "  --exact            The acceptance test of the exact layer: identities,"
  , "                     near-identities and interval enclosures."
  , "  --conjectures      The acceptance test of the counterexample search and"
  , "                     the registry: planted false and true claims."
  , "  --lean-acceptance  The acceptance test of the Lean translation: 50 textbook"
  , "                     claims proved, 50 false variants rejected. Needs Lean"
  , "                     and Mathlib; --lean-bin PATH, --lean-project DIR (default: lean)."
  , "  --sequences SET    Guess recurrences for a set of sequences: development,"
  , "                     or acceptance (the 50 held-out classics)."
  , "  --discover         Search for identities and inequalities in x, and report"
  , "                     how many are false, trivial, redundant, or left."
  , "  --calibrate        Does a stable result mean a right one? Slow."
  , "  --train-guide      Train the neural guide again and print its weights."
  , "  --all-variants     Run every variant (5x the work)."
  , "  --train N          Training examples (default: 100)."
  , "  --test N           Test/extrapolation examples (default: 400)."
  , "  --pop N            Population size (default: 500)."
  , "  --gens N           Generations (default: 80)."
  , "  --hoist-share P    Share of mutations that are hoist mutations."
  , "  --point-share P    Share of mutations that are point mutations."
  , "  --parsimony P      Fitness penalty per node."
  , "  --tournament N     Tournament size."
  , "  --metric M         rmse | mse | mae | huber. Recovery is always scored"
  , "                     by normalised RMSE against the truth, so this is a"
  , "                     like-for-like comparison of fitness metrics."
  , "  --selection S      tournament | roulette | pareto | lexicase |"
  , "                     age-fitness."
  , "  --binders on|off   Let generation emit binders (default: off)."
  , "  --binder-prob P    Chance an internal node is a binder."
  , "  --binder-terms N   Largest generated term count."
  , "  --binder-depth N   Binders permitted in a nest (1 = no nesting)."
  , "  --age-injection N  Fresh individuals injected per generation under"
  , "                     age-fitness selection (default: 1)."
  , "  --frequency-seeding on|off"
  , "                     Bias generated sin/cos arguments towards frequencies"
  , "                     detected in the data (default: on)."
  , "  --freq-top-k N     Candidate frequencies kept per variable."
  , "  --freq-weight P    Chance a trig node uses a detected frequency."
  , "  --freq-threshold R Peak-to-median ratio counting as signal."
  , "  --freq-resolution N  Frequencies scanned per variable."
  , "  --domain-penalty P Fitness penalty for the share of points where a"
  , "                     formula leaves its domain (default: 0, disabled)."
  , "  --elitism N        Individuals carried over verbatim (0 disables)."
  , "  --refine-every N   Generations between constant-refinement passes."
  , "  --no-refine        Disable constant refinement (the pre-LocalSearch"
  , "                     behaviour, for A/B comparison)."
  , "  --quick            Small, fast configuration for a smoke test."
  , "  --domain-breakdown Tabulate which domain errors actually occur, by"
  , "                     problem, instead of running the benchmark."
  , "  --format F         text | json (default: text)."
  , "  --verbose          Print the discovered formula for every run."
  , "  -h, --help         Show this message."
  , ""
  ] ++ engineUsage ++
  [ ""
  , "PROBLEMS"
  , "  polynomial rational power-law exponential logarithmic"
  , "  trigonometric mixed nested interaction"
  , ""
  , "EXAMPLES"
  , "  typedgp-bench --quick"
  , "  typedgp-bench --seeds 5 --format json > before.json"
  , "  typedgp-bench --problems power-law,exponential --verbose"
  , "  typedgp-bench --all-variants --seeds 5"
  ]
