-- | Hand-rolled test runner.
--
-- No HUnit, no QuickCheck — the whole package depends on @base@ alone, and
-- the test suite is not an exception to that rule.
--
-- The contract is deliberately tiny: a suite is a name plus a list of
-- named @Bool@ assertions, and the runner prints each one and exits
-- non-zero if any failed. Assertions are evaluated inside 'try' so that a
-- bottom (an unexpected exception, a pattern-match failure in library
-- code) is reported as a failed assertion with its message, rather than
-- killing the run and hiding every test after it.
module Main (main) where

import Control.Exception (SomeException, evaluate, try)
import System.Environment (getArgs)
import System.Exit (exitFailure, exitSuccess)

import qualified AgeFitnessSpec
import qualified AnalysisSpec
import qualified BenchmarkSpec
import qualified BinderSpec
import qualified CanonicalSpec
import qualified CheckpointSpec
import qualified ColumnsSpec
import qualified CompareSpec
import qualified ConsensusSpec
import qualified ConstantsSpec
import qualified DatasetSpec
import qualified DifferentiateSpec
import qualified DomainSpec
import qualified EngineSpec
import qualified EvolutionSpec
import qualified UnitsSpec
import qualified DiscoverySpec
import qualified ExactSpec
import qualified GuardSpec
import qualified HugeSpec
import qualified LeanSpec
import qualified LimitSpec
import qualified MeaningSpec
import qualified AuditSpec
import qualified FilesSpec
import qualified DynamicsSpec
import qualified ExprSpec
import qualified FitnessSpec
import qualified LawSpec
import qualified LeastSquaresSpec
import qualified LexicaseSpec
import qualified LinksSpec
import qualified LocalSearchSpec
import qualified OpsSpec
import qualified ParetoSpec
import qualified RandomSpec
import qualified RefreshSpec
import qualified ReportSpec
import qualified RulesSpec
import qualified ResultsSpec
import qualified SimplifySpec
import qualified SpectralSpec
import qualified UncertaintySpec
import qualified TimedSpec
import qualified ChainSpec
import qualified RangeSpec
import qualified WitnessSpec
import qualified ZetaSpec

-- | A named group of named assertions.
type Suite = (String, [(String, Bool)])

-- | The suites; the one that uses files is run by the caller.
suites :: [(String, Bool)] -> [Suite]
suites files =
  [ ("Expr / Eval / Pretty", ExprSpec.tests)
  , ("Columns / Vector",     ColumnsSpec.tests)
  , ("Random",               RandomSpec.tests)
  , ("Fitness / metrics",    FitnessSpec.tests)
  , ("Simplify",             SimplifySpec.tests)
  , ("Canonical",            CanonicalSpec.tests)
  , ("Law",                  LawSpec.tests)
  , ("LeastSquares",         LeastSquaresSpec.tests)
  , ("Engine v2",            EngineSpec.tests)
  , ("Consensus",            ConsensusSpec.tests)
  , ("Compare",              CompareSpec.tests)
  , ("Constants",            ConstantsSpec.tests)
  , ("Analysis",             AnalysisSpec.tests)
  , ("Exact",                ExactSpec.tests)
  , ("Exact, huge numbers",  HugeSpec.tests)
  , ("Lean, meaning",        LeanSpec.tests)
  , ("Proofs that show nothing", MeaningSpec.tests)
  , ("Claims too large to work out", LimitSpec.tests)
  , ("Planted mistakes",     GuardSpec.tests)
  , ("Registries made under older rules", RefreshSpec.tests)
  , ("The rules and their number", RulesSpec.tests)
  , ("What is told of a result", ResultsSpec.tests)
  , ("Registry, forgeries",  AuditSpec.tests)
  , ("Files",                files)
  , ("Links",                LinksSpec.tests)
  , ("LocalSearch",          LocalSearchSpec.tests)
  , ("Domain validity",      DomainSpec.tests)
  , ("Differentiate",        DifferentiateSpec.tests)
  , ("Spectral",             SpectralSpec.tests)
  , ("Lexicase",             LexicaseSpec.tests)
  , ("Pareto / NSGA-II",     ParetoSpec.tests)
  , ("Age-fitness",         AgeFitnessSpec.tests)
  , ("Binders",             BinderSpec.tests)
  , ("Gen / Ops",            OpsSpec.tests)
  , ("Dataset",              DatasetSpec.tests)
  , ("Checkpoint",           CheckpointSpec.tests)
  , ("Benchmark",            BenchmarkSpec.tests)
  , ("Report / JSON",        ReportSpec.tests)
  , ("Uncertainty",          UncertaintySpec.tests)
  , ("Evolution",            EvolutionSpec.tests)
  , ("Units",                UnitsSpec.tests)
  , ("Dynamics",             DynamicsSpec.tests)
  , ("Discovery",            DiscoverySpec.tests)
  , ("Zeta",                 ZetaSpec.tests)
  , ("Range",                RangeSpec.tests)
  , ("Witness",              WitnessSpec.tests)
  , ("Chain / Reliable",     ChainSpec.tests)
  ]

-- | With no arguments, every suite runs. @K N@ runs only every N-th suite
-- starting from the K-th (1-based), so the whole set can be split across
-- processes: shards 1..N together cover each suite exactly once.
main :: IO ()
main = do
  args <- getArgs
  -- The suite that watches the clock belongs to the last shard alone.
  let timed = fmap (\ts -> [("Timed", ts)]) TimedSpec.tests
  case map reads args of
    [] -> do { files <- FilesSpec.tests; more <- timed; runSuites (suites files ++ more) }
    [[(k, "")], [(n, "")]] | n >= 1, k >= 1, k <= n -> do
      more <- if k == n then timed else return []
      -- The tests that make files are run by one process only: Windows gives
      -- the name of a temporary file again as soon as it is free.
      files <- if any ((== "Files") . fst) (share k n (suites [])) then FilesSpec.tests else return []
      runSuites (share k n (suites files) ++ more)
    _ -> putStrLn "usage: typedgp-test [SHARD SHARDS]" >> exitFailure

share :: Int -> Int -> [Suite] -> [Suite]
share k n ss = [ s | (i, s) <- zip [0 :: Int ..] ss, i `mod` n == k - 1 ]

runSuites :: [Suite] -> IO ()
runSuites chosen = do
  failureCounts <- mapM runSuite chosen
  let failed = sum failureCounts
      total = sum (map (length . snd) chosen)
      passed = total - failed
  putStrLn ""
  putStrLn (replicate 64 '=')
  putStrLn (show passed ++ " / " ++ show total ++ " assertions passed")
  if failed == 0
    then do
      putStrLn "OK"
      exitSuccess
    else do
      putStrLn (show failed ++ " FAILED")
      exitFailure

-- | Run one suite, returning its failure count.
runSuite :: Suite -> IO Int
runSuite (name, assertions) = do
  putStrLn ""
  putStrLn (name ++ " (" ++ show (length assertions) ++ ")")
  putStrLn (replicate 64 '-')
  outcomes <- mapM runAssertion assertions
  return (length (filter not outcomes))

runAssertion :: (String, Bool) -> IO Bool
runAssertion (name, condition) = do
  outcome <- guarded condition
  case outcome of
    Right True -> do
      putStrLn ("  [pass ] " ++ name)
      return True
    Right False -> do
      putStrLn ("  [FAIL ] " ++ name)
      return False
    Left err -> do
      putStrLn ("  [ERROR] " ++ name ++ ": " ++ show err)
      return False

-- | Force an assertion, catching anything it throws.
--
-- Split out purely so the 'SomeException' annotation has somewhere to live
-- without cluttering the caller.
guarded :: Bool -> IO (Either SomeException Bool)
guarded = try . evaluate
