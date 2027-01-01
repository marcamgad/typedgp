-- | Command-line driver.
--
-- This module contains __no search logic__. Its job is: turn arguments
-- into a 'Config', obtain a 'Dataset', call into "TypedGP.Evolution", and
-- format what comes back. If you find yourself wanting to change how the
-- search behaves by editing this file, the knob you want belongs in
-- "TypedGP.Config" instead.
--
-- Cross-validation lives here rather than in the library because it is a
-- driver concern: it runs the same unchanged 'evolveOn' once per fold and
-- summarises the spread. Nothing about the evolution loop needs to know
-- that it is being called repeatedly.
module Main (main) where

import Control.Monad (foldM, forM, forM_, unless, when)
import Data.IORef (IORef, modifyIORef', newIORef, readIORef)
import Data.Maybe (isJust)
import Control.Exception (IOException, evaluate, try)
import System.Timeout (timeout)
import Data.Ratio (denominator, numerator)
import Data.List (dropWhileEnd, intercalate, isInfixOf, isPrefixOf, nub, sortOn)
import Data.Word (Word64)
import GHC.Clock (getMonotonicTime)
import Numeric (showFFloat)
import System.Environment (getArgs)
import System.Exit (exitFailure, exitSuccess)
import System.IO
  ( BufferMode (LineBuffering)
  , IOMode (ReadMode)
  , hGetContents
  , openBinaryFile
  , hPutStrLn
  , localeEncoding
  , mkTextEncoding
  , openFile
  , hSetBuffering
  , hSetEncoding
  , stderr
  , stdout
  , utf8
  )

import TypedGP.Checkpoint
  ( Checkpoint (..)
  , parseCheckpoint
  , resumeArguments
  , renderCheckpoint
  )
import TypedGP.Config
  ( Config (..)
  , ErrorMetric (..)
  , defaultConfig
  , describeConfig
  , engineFlag
  , engineUsage
  , version2Engine
  , parseErrorMetric
  , parseSelectionStrategy
  )
import TypedGP.Data.Dataset
  ( DataPoint (..)
  , Dataset
  , datasetFingerprint
  , datasetPoints
  , datasetVariables
  , datasetSize
  , datasetTargetSpread
  , kFoldSplits
  , loadTable
  , parseDouble
  , renderDataset
  , sampleDataset
  , splitDataset
  , splitOn
  )
import TypedGP.Data.Table (Format (..), Table (..), Target (..), Wanted (..), asWritten, columnsNamed, decodeWide, separatorNamed)
import TypedGP.Evolution
  ( EvolutionResult (..)
  , GenStats (..)
  , StartPoint (..)
  , evolve
  , evolveIOOn
  , evolveOn
  , gsBestError
  , gsBestFitness
  , gsBestSize
  )
import TypedGP.Exact.Check (checkWith, renderVerdict)
import TypedGP.Exact.Registry
import TypedGP.Exact.RegistryFile
import TypedGP.Exact.Lean (LeanSetup (..), Outcome (..), Attempt (..), buildFile, judgeFile, leanStatement, leanVersion, mathlibRevision, runLean, tactics, zetaTactics)
import TypedGP.Exact.Limits (budgetLimit, claimAllocation, tooMuch, withinWork)
import TypedGP.Exact.Search (defaultBudget)
import qualified TypedGP.Exact.Recurrence as Rec
import TypedGP.Exact.Standing (prove, renderAnswer, renderLean)
import qualified TypedGP.Exact.Ball as B
import TypedGP.Exact.Complex (CBall (..), exactC)
import qualified TypedGP.Exact.Zeta as Z
import qualified TypedGP.Exact.Discover as D
import TypedGP.Files (Found (..), replaceFile)
import TypedGP.Exact.Term (Term (Num), exactValue, parseClaim, parseTerm, renderClaim, renderTerm)
import TypedGP.Dynamics
  (Dynamics (..), discoverDynamics, discoverInvariant, mkSeries, renderDynamics)
import TypedGP.Fields (discoverField, mkField, renderField)
import TypedGP.Fitness (Fitness (..), errorOf)
import TypedGP.Canonical (agreesOn)
import TypedGP.Pieces (piecewise, renderPieces)
import TypedGP.Study
  (Study (..), nestedCrossValidation, renderNested, renderStudy, study)
import TypedGP.UnitSearch
  (UnitResult (..), addConstants, renderUnitResult, searchWithUnits, toBaseUnits)
import TypedGP.Units (Unit (..), constantsOfNature, parseUnit, parseUnits)
import TypedGP.Parse (parseFormula)
import TypedGP.Population
  ( Individual (..)
  , Population
  , bestIndividual
  , populationFromAged
  , populationIndividuals
  )
import TypedGP.Pretty (pretty)
import TypedGP.Random (Seed, mkSeed)
import TypedGP.Report
  ( JsonValue (..)
  , Report (..)
  , OutputFormat (..)
  , buildReport
  , encodeJson
  , parseOutputFormat
  , reportJson
  , renderReportText
  )
import TypedGP.Chain
import TypedGP.Reliable (doubts)
import TypedGP.Timed (Timed (..), timedSearch)
import TypedGP.Compare (renderVersus, versus, versusJson)
import TypedGP.Consensus
  (Consensus (..), consensus, consensusJson, renderConsensusText)
import TypedGP.Uncertainty (BootstrapResult, bootstrapConstants)

-- | Everything the CLI can be told, with the hyperparameters delegated to
-- a 'Config' rather than duplicated here.
data Options = Options
  { optConfig :: !Config
  , optSeed :: !Word64
  , optTimeLimit :: !(Maybe Double)
    -- ^ Seconds for one search; none by default.
  , optDataFile :: !(Maybe FilePath)
  , optVarsNamed :: !Bool
    -- ^ Whether @--vars@ was given. If not, a header line names the inputs.
  , optTargetColumn :: !(Maybe String)
  , optDropMissing :: !Bool
  , optTable :: !Format
    -- ^ What the user says about the data file.
  , optSamples :: !Int
  , optSampleRange :: !(Double, Double)
  , optNoise :: !Double
  , optTrials :: !Int
  , optConsensus :: !Int
    -- ^ Independent searches to compare; 1 or less is a single run.
  , optCompare :: !(Maybe String)
    -- ^ The user's own formula, to be judged beside the one found.
  , optUnits :: !(Maybe String)
  , optTargetUnits :: !(Maybe String)
  , optConstants :: ![String]
    -- ^ Constants of nature to add as columns.
  , optStudy :: !(Maybe FilePath)
  , optCheck :: !(Maybe String)
  , optSequence :: !(Maybe String)
  , optProve :: !(Maybe String)
  , optZeta :: !(Maybe String)
  , optZeros :: !(Maybe Int)
  , optConjecture :: !(Maybe String)
  , optRegistry :: !FilePath
  , optOrigin :: !String
  , optRelated :: ![String]
  , optBudget :: !Int
  , optAudit :: !Bool
  , optInvestigate :: !Bool
  , optRefresh :: !Bool
  , optLean :: !(Maybe String)
  , optFormalise :: !Bool
  , optDiscover :: !Bool
  , optCertify :: !Bool
    -- ^ From the table to statements checked by Lean.
  , optRecheck :: !Bool
  , optLeanBin :: !FilePath
  , optLeanProject :: !FilePath
    -- ^ Write a full report on the law and how far to trust it.
  , optNested :: !Bool
  , optField :: !Bool
    -- ^ Rows are time, place, value: look for a partial differential equation.
  , optDynamics :: !Bool
    -- ^ The first column is time: look for equations of motion.
  , optCvFolds :: !Int
  , optFormat :: !OutputFormat
  , optCheckpointEvery :: !Int
  , optCheckpointFile :: !FilePath
  , optResume :: !(Maybe FilePath)
  , optQuiet :: !Bool
  , optShowHelp :: !Bool
  , optShowVersion :: !Bool
  , optDumpData :: !Bool
  , optAllowDataChange :: !Bool
  , optArguments :: ![String]
    -- ^ The effective command line, kept so a checkpoint can record it.
  }

defaultOptions :: Options
defaultOptions = Options
  { optConfig          = defaultConfig
  , optSeed            = 1
  , optTimeLimit       = Nothing
  , optDataFile        = Nothing
  , optVarsNamed       = False
  , optTargetColumn    = Nothing
  , optDropMissing     = False
  , optTable           = asWritten
  , optSamples         = 60
  , optSampleRange     = (-3.0, 3.0)
  , optNoise           = 0.0
  , optTrials          = 1
  , optConsensus       = 1
  , optCompare         = Nothing
  , optUnits           = Nothing
  , optTargetUnits     = Nothing
  , optConstants       = []
  , optStudy           = Nothing
  , optCheck           = Nothing
  , optSequence        = Nothing
  , optProve           = Nothing
  , optZeta            = Nothing
  , optZeros           = Nothing
  , optConjecture      = Nothing
  , optRegistry        = "conjectures.json"
  , optOrigin          = "stated by hand"
  , optRelated         = []
  , optBudget          = defaultBudget
  , optAudit           = False
  , optInvestigate     = False
  , optRefresh         = False
  , optLean            = Nothing
  , optFormalise       = False
  , optDiscover        = False
  , optCertify         = False
  , optRecheck         = False
  , optLeanBin            = "lean"
  , optLeanProject     = "lean"
  , optNested          = False
  , optField           = False
  , optDynamics        = False
  , optCvFolds         = 0
  , optFormat          = TextFormat
  , optCheckpointEvery = 0
  , optCheckpointFile  = "typedgp.checkpoint"
  , optResume          = Nothing
  , optQuiet           = False
  , optShowHelp        = False
  , optShowVersion     = False
  , optDumpData        = False
  , optAllowDataChange = False
  , optArguments       = []
  }

-- | Seed for the built-in synthetic problem.
--
-- Fixed, and deliberately independent of @--seed@: @--seed@ varies the
-- /search/, not the /problem/. If changing the search seed also reshuffled
-- the training data, a multi-seed trial run would be measuring two things
-- at once and could not tell a robust configuration from a lucky dataset.
syntheticDataSeed :: Word64
syntheticDataSeed = 20260808

-- | The benchmark formula the engine is expected to rediscover:
-- @2x + sin(y)@.
benchmarkTarget :: [(String, Double)] -> Double
benchmarkTarget env = 2.0 * variable "x" + sin (variable "y")
  where
    variable :: String -> Double
    variable name = maybe 0.0 id (lookup name env)

main :: IO ()
main = do
  -- Force UTF-8 on stdout before anything is printed.
  --
  -- This is a root-cause fix, not a workaround for one character. GHC's
  -- default handle encoding follows the host locale, so under LANG=C (the
  -- default in minimal containers and many CI images) *any* non-ASCII
  -- character in any output string makes commitBuffer throw
  -- "invalid character". Replacing today's em dashes would leave the next
  -- one to rediscover the bug; pinning the encoding removes the class.
  hSetEncoding stdout utf8
  hSetEncoding stderr utf8
  -- Line buffering so per-generation progress appears as it happens, even
  -- when stdout is a pipe.
  hSetBuffering stdout LineBuffering
  args <- getArgs
  case parseArgs args of
    Left problem -> do
      putStrLn ("error: " ++ problem)
      putStrLn ""
      mapM_ putStrLn usage
      exitFailure
    Right opts
      | optShowVersion opts -> putStrLn toolVersion >> exitSuccess
      | optShowHelp opts -> do
          mapM_ putStrLn usage
          exitSuccess
      | otherwise -> case optResume opts of
          Nothing   -> run Nothing opts { optArguments = args }
          Just path -> resume path args

-- | Restore the experiment a checkpoint describes, then run it.
--
-- The stored command line is parsed first and the current one after it, so
-- @--resume FILE@ alone repeats the original experiment. A setting typed now
-- still wins, but never silently: every difference is printed.
resume :: FilePath -> [String] -> IO ()
resume path args = do
  contents <- readFile path
  -- Forced so the file is closed before anything tries to write it: the
  -- usual case is resuming from the same file the run checkpoints to.
  case length contents `seq` parseCheckpoint contents of
    Left problem -> failWith ("cannot resume: " ++ problem)
    Right checkpoint -> do
      let effective = resumeArguments (ckArguments checkpoint) args
          stored = parseArgs (resumeArguments (ckArguments checkpoint) [])
      case parseArgs effective of
        Left problem -> failWith ("cannot resume: " ++ problem)
        Right merged -> do
          let opts = merged { optArguments = effective, optResume = Just path }
              announce = not (optQuiet opts) && optFormat opts == TextFormat
          when announce $
            if null (ckArguments checkpoint)
              then putStrLn
                ("NOTE: this checkpoint predates format version 3 and records "
                  ++ "no settings. Using the flags given now; if they differ "
                  ++ "from the original ones, this is a different experiment.")
              else mapM_ putStrLn (changesFrom stored opts)
          run (Just checkpoint) opts
  where
    changesFrom :: Either String Options -> Options -> [String]
    changesFrom (Left _) _ = []
    changesFrom (Right before) now =
      case [ "  " ++ new ++ "   (was " ++ drop 20 old ++ ")"
           | (old, new) <- zip (settings before) (settings now), old /= new ] of
        []      -> []
        changed -> "Settings changed on resume:" : changed ++ [""]

    settings :: Options -> [String]
    settings o = ("  seed            : " ++ show (optSeed o)) : describeConfig (optConfig o)

run :: Maybe Checkpoint -> Options -> IO ()
run checkpoint opts
  | Just text <- optCheck opts = runCheck opts text
  | Just text <- optSequence opts = runSequence text
  | Just text <- optProve opts = runProve text
  | Just text <- optZeta opts = runZeta text
  | Just k <- optZeros opts = runZeros k
  | Just text <- optConjecture opts = runConjecture opts text
  | Just text <- optLean opts = runLeanClaim opts text
  | optFormalise opts = runFormalise opts
  | optDiscover opts = runDiscover opts
  | optAudit opts && optRefresh opts = failWith "--audit never changes a registry; use --refresh alone, and then --audit"
  | optAudit opts = runAudit opts
  | optRefresh opts = runRefresh opts
  | optInvestigate opts = runInvestigate opts
  | optDynamics opts = runDynamics opts
  | optField opts = runField opts
  | Just seconds <- optTimeLimit opts, not (seconds > 0) || isInfinite seconds = failWith "--time-limit needs a number of seconds above 0"
  | otherwise = do
  begun <- getMonotonicTime
  -- Reading the table counts, too.
  loaded <- case optTimeLimit opts of
    Nothing -> loadDataset opts
    Just seconds -> maybe (Left "the table could not be read within the time limit") id
      <$> timeout (ceiling (min 1.0e12 (1000000 * seconds))) (loadDataset opts >>= \r -> evaluate (either length (length . show . datasetTargetSpread) r) >> pure r)
  case loaded of
    Left problem -> failWith problem
    -- A header line may have named the inputs.
    Right dataset -> runOn checkpoint begun opts { optConfig = (optConfig opts) { cfgVariables = datasetVariables dataset } } dataset

-- | What was asked for, on data that are read.
runOn :: Maybe Checkpoint -> Double -> Options -> Dataset -> IO ()
runOn checkpoint begun opts dataset
      | Just _ <- optTimeLimit opts
      , isJust checkpoint || isJust (optUnits opts) || isJust (optStudy opts) || isJust (optCompare opts) || optCertify opts || optNested opts || optCvFolds opts > 1 || optTrials opts > 1
          || optConsensus opts > 1 || optCheckpointEvery opts > 0 || cfgBootstrapSamples (optConfig opts) > 0 =
          failWith "--time-limit is for one plain search; it does not go with the options that search again or do more afterwards"
      | optDumpData opts   = putStr (renderDataset dataset)
      | optCertify opts = runCertify opts dataset
      | Just units <- optUnits opts = runWithUnits opts units dataset
      | Just path <- optStudy opts = runStudy opts path dataset
      | optNested opts = runNested opts dataset
      | optCvFolds opts > 1 = runCrossValidation opts dataset
      | optTrials opts > 1  = runTrials opts dataset
      | optConsensus opts > 1 = runConsensus opts dataset
      | Just seconds <- optTimeLimit opts = runTimed begun seconds opts dataset
      | otherwise           = runOnce checkpoint opts dataset

-- | A claim, decided exactly where possible.
runCheck :: Options -> String -> IO ()
runCheck opts text = case parseClaim text of
  Left problem -> failWith problem
  Right claim -> do
    putStrLn ("Claim: " ++ renderClaim claim)
    limited (renderVerdict (fst (checkWith (optBudget opts) (optSeed opts) claim)))

-- | Search for a proof of a claim typed by the user.
runProve :: String -> IO ()
runProve text = case parseClaim text of
  Left problem -> failWith problem
  Right claim -> do
    putStrLn ("Claim: " ++ renderClaim claim)
    limited (renderAnswer (prove claim))

-- | Print the answer about a claim, or that it was given up.
limited :: [String] -> IO ()
limited answer = settled answer >>= maybe (putStrLn ("Not decided: " ++ tooMuch ++ ".")) (mapM_ putStrLn)

-- | Lines worked out to the end, unless that takes too much work.
settled :: [String] -> IO (Maybe [String])
settled = settledIn 1

-- | The same with so many times the limits.
settledIn :: Int -> [String] -> IO (Maybe [String])
settledIn times ls = withinWork (fromIntegral times * claimAllocation) (length (concat ls) `seq` ls)

-- | An entry worked out to the end, the same way.
settledEntry :: Entry -> IO (Maybe Entry)
settledEntry e = fmap (const e) <$> settled [show e]

-- | ζ at a point typed by the user, with its proven enclosure.
runZeta :: String -> IO ()
runZeta text = case mapM value (splitComma text) of
  Just [s, t] -> settled (enclosure s t) >>= \answer -> case answer of
    Just ls@(_ : _) -> mapM_ putStrLn ls
    Nothing -> failWith ("no answer: " ++ tooMuch)
    Just [] -> failWith "zeta could not be enclosed there (too close to the pole at 1, or too far left)."
  _ -> failWith "--zeta needs two numbers separated by a comma, such as \"1/2, 14.134725\""
  where
    enclosure s t = case Z.zeta Z.defaultPrec (exactC (Z.defaultPrec + 64) s t) of
      Just (CBall re im) ->
        [ "zeta(" ++ showQ s ++ " + " ++ showQ t ++ "i)"
        , "  real part      " ++ B.showBall 25 re
        , "  imaginary part " ++ B.showBall 25 im
        , "Both parts are proven to lie in these ranges (Euler-Maclaurin with a remainder bound, exact arithmetic)." ]
      Nothing -> []
    splitComma str = case break (== ',') str of
      (a, []) -> [a]
      (a, _ : rest) -> a : splitComma rest
    value w = either (const Nothing) Just (parseTerm w) >>= exactValue []
    showQ q = if denominator q == 1 then show (numerator q) else show (numerator q) ++ "/" ++ show (denominator q)

-- | The first zeros of ζ on the critical line, enclosed and counted.
runZeros :: Int -> IO ()
runZeros k
  | k < 1 = failWith "--zeros needs a positive number"
  | otherwise = do
      let r = Z.findZeros Z.defaultPrec k (1 / 2 ^ (40 :: Int))
          showT q = B.decimalDown 12 q
      mapM_ (\(i, (lo, hi)) -> putStrLn (padLeft 5 (show i) ++ "  [" ++ B.decimalDown 12 lo ++ ", " ++ B.decimalUp 12 hi ++ "]"))
            (zip [1 :: Int ..] (Z.zrEnclosures r))
      putStrLn ("N(T) for T = " ++ showT (Z.zrHeight r) ++ ": " ++ maybe "not determined" (B.showInterval 6) (Z.zrCount r))
      putStrLn (show (Z.zrEvaluations r) ++ " evaluations, " ++ show (Z.zrRounds r) ++ " grid round(s).")
      putStrLn (if Z.zrComplete r
        then "Complete: Z(t) changes sign in each interval and the argument principle counts exactly "
               ++ show k ++ " zeros below T, so these are all of them, simple and on the critical line."
        else "Not complete: the count did not match the sign changes found.")
-- | Guess a recurrence from terms typed by the user.
runSequence :: String -> IO ()
runSequence text = case mapM readTerm (commas (filter (`notElem` " \t\n\r") text)) of
  Nothing -> failWith "--sequence needs numbers separated by commas, such as 1, 1, 2, 3/2"
  Just xs -> do
    let g = Rec.guess Rec.defaultUnknowns xs
    putStrLn (show (length xs) ++ " terms")
    case Rec.guessFound g of
      Just r -> do
        putStrLn ("Recurrence, order " ++ show (Rec.recOrder r) ++ ", degree " ++ show (Rec.recDegree r) ++ ":")
        putStrLn ("  " ++ Rec.renderRecurrence r)
        putStrLn ("Found from " ++ show (Rec.guessFitted g) ++ " equations and checked on " ++ show (Rec.guessChecked g)
                  ++ " more. It is a guess about the terms not given.")
        mapM_ (\c -> putStrLn ("Closed form, checked on every term: a(n) = " ++ Rec.renderClosedForm c)) (Rec.guessClosed g)
      Nothing -> putStrLn ("No recurrence of up to " ++ show (Rec.guessLimit g) ++ " unknowns that these terms allow ("
                           ++ show (Rec.guessShapes g) ++ " shapes tried). More terms allow larger shapes.")
  where
    commas str = case break (== ',') str of
      (a, []) -> [a | not (null a)]
      (a, _ : rest) -> a : commas rest
    readTerm w = case break (== '/') w of
      (a, []) -> fromInteger <$> int a
      (a, _ : b) -> do
        p <- int a
        q <- int b
        if q == 0 then Nothing else Just (fromInteger p / fromInteger q)
    int :: String -> Maybe Integer
    int w = case reads w of
      [(v, "")] -> Just v
      _ -> Nothing

-- | Read the registry, or end with an error. @open@ says what it is read for.
withRegistry :: Options -> (FilePath -> IO (Either String RegistryFile)) -> (RegistryFile -> IO ()) -> IO ()
withRegistry opts open use = open (optRegistry opts) >>= either (registryProblem opts) use

-- | As 'withRegistry', for commands that make no sense without a file.
withExisting :: Options -> (FilePath -> IO (Either String RegistryFile)) -> (RegistryFile -> IO ()) -> IO ()
withExisting opts open use = withRegistry opts open (\file ->
  if fileFound file == Missing then registryProblem opts "there is no such file" else use file)

registryProblem :: Options -> String -> IO ()
registryProblem opts problem = failWith (optRegistry opts ++ ": " ++ problem)

-- | Save the entries, or end with an error.
save :: Options -> RegistryFile -> [Entry] -> IO ()
save opts file es = saveRegistry (optRegistry opts) file es >>= either (registryProblem opts) pure

-- | Write a file in place of an old one, in the system's encoding.
writeOver :: FilePath -> String -> IO ()
writeOver path text =
  replaceFile localeEncoding path Nothing text >>= either (\why -> failWith (path ++ ": " ++ why)) pure

-- | Add a claim to the registry, or find it there, and investigate it.
runConjecture :: Options -> String -> IO ()
runConjecture opts text = case parseClaim text of
  Left problem -> failWith problem
  Right claim -> withRegistry opts openForUpdate (\file -> do
        let es = fileEntries file
            existing = findEntry (renderClaim claim) es
            entry = maybe (newEntry (nextId es) (optOrigin opts) (optRelated opts) claim) id existing
        -- What is in the file counts only if its checks can be made again. This is
        -- asked of the entry as it stands: one made again would hide what was wrong.
        wrong <- maybe (pure []) (\e -> doubted opts file [e]) existing
        unless (null wrong) (leftAlone wrong >> exitFailure)
        done <- settledEntry (investigate (optBudget opts) (optSeed opts) claim entry)
        case done of
         Nothing -> failWith ("nothing was recorded: " ++ tooMuch)
         Just entry' -> do
            let es' = case existing of
                  Just _ -> [ if entryId e == entryId entry then entry' else e | e <- es ]
                  Nothing -> es ++ [entry']
            save opts file es'
            mapM_ putStrLn (renderEntry entry')
            putStrLn ("Saved in " ++ optRegistry opts ++ "."))

-- | Those of these entries that the audit would not confirm, and why: with
-- @--recheck@ Lean is asked again, without it no Lean proof is confirmed. Every
-- command that shows a status from a file, or builds on one, asks this first.
doubted :: Options -> RegistryFile -> [Entry] -> IO [(Entry, [String])]
doubted opts file es = do
  ran <- if optRecheck opts then recheck (leanSetup opts) es else pure (Right NotRun)
  case ran of
    Left why -> failWith why >> exitFailure
    Right leanRun -> do
      found <- forM es (auditEntry leanRun)
      pure [ (e, ps) | (e, own) <- zip es found, let ps = own ++ inFile e, not (null ps) ]
  where
    old = fileEntries file
    filed = if null old then [] else auditFileGiven (map (const []) old) (fileJson file) old
    inFile e = [ why | (i, why) <- filed, i `elem` ["registry", entryId e] ]

-- | Say that these entries were not touched, without the status they claim. Those
-- that only wait for Lean are counted together.
leftAlone :: [(Entry, [String])] -> IO ()
leftAlone all' = do
  let waiting (_, ps) = all (leanNotAsked `isPrefixOf`) ps
      wrong = if length all' == 1 then all' else filter (not . waiting) all'
      others = length all' - length wrong
  when (others > 0) (putStrLn (show others ++ " entries with a Lean proof are NOT CONFIRMED: Lean was not asked again. That takes --recheck."))
  unless (null wrong) $ do
   forM_ wrong (\(e, ps) -> do
     putStrLn (printable (entryId e) ++ "  NOT CONFIRMED         " ++ printable (entryStatement e))
     mapM_ (putStrLn . ("  " ++) . printable) ps)
   putStrLn "Left as it was in the file. --audit says more, and --refresh makes its checks again."

printable :: String -> String
printable = map (\ch -> if ch < ' ' || ch == '\DEL' then '?' else ch)

-- | Make every entry's evidence again. Exit status 1 if anything is wrong, also
-- if a recorded Lean proof was not checked again.
runAudit :: Options -> IO ()
runAudit opts = withExisting opts openRegistry (\file -> do
      let es = fileEntries file
      checked <- if optRecheck opts then recheck (leanSetup opts) es else pure (Right NotRun)
      let leanRun = either (const NotRun) id checked
      -- Each entry has its own limit, by the number of checks to make again; one
      -- that is given up is not confirmed.
      found <- forM es (auditEntry leanRun)
      -- Not confirmed all the same: this only says that nothing worse was seen.
      dated <- forM (zip es found) (\(e, ps) -> if null ps then pure False else
        maybe False (== ["yes"]) <$> settledIn (4 * max 1 (length (entryHistory e))) [ if outOfDate leanRun e then "yes" else "no" ])
      let problems = [ ("Lean", why) | Left why <- [checked] ] ++ auditFileGiven found (fileJson file) es
          bad = map fst problems
          filed = [ i | (i, _) <- auditFileGiven (map (const []) es) (fileJson file) es ]
          old = [ entryId e | (e, True) <- zip es dated, entryId e `notElem` filed, "registry" `notElem` filed ]
          answer e
            | entryId e `notElem` bad = statusName (entryStatus e)
            | entryId e `elem` old = "NOT CONFIRMED (out of date)"
            | otherwise = "NOT CONFIRMED"
          earlier = length (concatMap entryEarlier es)
          notes = sum (map notesUnchecked es)
          proofs = sum (map proofsRecorded es)
      -- A status is printed as such only if nothing is wrong with its entry.
      mapM_ (\e -> putStrLn (printable (entryId e) ++ "  " ++ padTo 22 (answer e) ++ printable (entryStatement e))) es
      putStrLn ""
      case leanRun of
        Ran answers -> putStrLn ("Lean tried again what " ++ show proofs ++ " recorded proofs and " ++ show notes ++ " notes of failure speak of: "
                                 ++ show (length [ () | (_, _, Right _) <- answers ]) ++ " of " ++ show (length answers) ++ " attempts proved.")
        NotRun -> when (notes > 0) (putStrLn (show notes ++ " notes that Lean failed were NOT CHECKED: that takes --audit --recheck. They give no status."))
      when (null es) (putStrLn "Nothing to check: the registry has no entries.")
      when (earlier > 0) (putStrLn (show earlier ++ " earlier records are kept to be read. They were not confirmed, and count for nothing."))
      if null problems
        then putStrLn (show (length es) ++ " entries; every " ++ (if notes > 0 && leanRun == NotRun then "other " else "")
                       ++ "check was made again with the same result, and every status follows from it.")
        else do
          mapM_ (\(i, p) -> putStrLn (printable i ++ ": " ++ printable p)) problems
          unless (null old) (putStrLn (show (length old) ++ " of them are out of date: what they record differs from today's checks only as the rules have changed.\n"
            ++ "They may be old, or altered. --refresh makes the checks of every entry that is not confirmed again."))
          putStrLn (show (length (nub [ i | i <- bad, i `elem` map entryId es ])) ++ " of " ++ show (length es) ++ " entries are not confirmed.")
          exitFailure)
  where
    padTo n t = t ++ replicate (max 2 (n - length t)) ' '

-- | An entry's problems. Each has its own limit, by the number of checks to
-- make again; one that is given up is not confirmed.
auditEntry :: LeanRun -> Entry -> IO [String]
auditEntry leanRun e = maybe ["its checks were not made again: " ++ tooMuch] id
  <$> settledIn (2 * max 1 (length (entryHistory e))) (auditWith leanRun e)

-- | Make the checks of every entry that is not confirmed again, and let its
-- status follow from the new ones alone. Exit status 1 if any entry is still
-- not confirmed.
runRefresh :: Options -> IO ()
runRefresh opts = withExisting opts openForUpdate (\file -> do
  let es = fileEntries file
      setup = leanSetup opts
  ran <- if optRecheck opts then (\a b -> joined <$> a <*> b) <$> recheck setup es <*> recheckToday setup es else pure (Right NotRun)
  case ran of
    Left why -> failWith ("nothing was changed: " ++ why)
    Right leanRun -> do
      versions <- if optRecheck opts then (,) <$> leanVersion setup <*> mathlibRevision setup else pure ("", "")
      done <- forM es (\e -> do
        problems <- auditEntry leanRun e
        if null problems then pure (e, Nothing) else do
          answer <- timed e (refresh (optBudget opts) (optSeed opts) versions leanRun e)
          pure (case answer of
            Right e' -> (e', Just ("  NOT CONFIRMED -> " ++ statusName (entryStatus e')))
            Left why -> (e, Just ("  NOT CONFIRMED, left as it was: " ++ why))))
      let es' = map fst done
          left = [ () | (e, (e', Just _)) <- zip es done, e == e' ]
      when (es' /= es) (save opts file es')
      mapM_ (\(e, note) -> mapM_ (putStrLn . map shown . (entryId e ++)) note) done
      putStrLn (show (length [ () | (a, b) <- zip es es', a /= b ]) ++ " of " ++ show (length es) ++ " entries made again; "
                ++ show (length left) ++ " still not confirmed." ++ (if es' /= es then " Saved in " ++ optRegistry opts ++ "." else ""))
      unless (null left) exitFailure)
  where
    timed e answer = maybe (Left tooMuch) (const answer) <$> settledIn (4 * max 1 (length (entryHistory e))) [either id show answer]
    joined a b = case (a, b) of
      (Ran x, Ran y) -> Ran (x ++ y)
      _ -> NotRun
    shown ch = if ch < ' ' || ch == '\DEL' then '?' else ch

leanSetup :: Options -> LeanSetup
leanSetup opts = LeanSetup (optLeanBin opts) (optLeanProject opts)

-- | Show a claim's Lean statement and try every tactic on it.
runLeanClaim :: Options -> String -> IO ()
runLeanClaim opts text = case parseClaim text of
  Left problem -> failWith problem
  Right claim -> do
    putStrLn ("Claim: " ++ renderClaim claim)
    putStrLn ("Lean:  theorem claim : " ++ leanStatement claim)
    let file = buildFile [("claim", claim)] (tactics ++ [ t | "zeta(" `isInfixOf` renderClaim claim, t <- zetaTactics ])
    result <- runLean (leanSetup opts) "claim" file
    case result of
      Left why -> failWith why
      Right msgs -> do
        let outcomes = judgeFile file msgs
        mapM_ (\o -> putStrLn ("  " ++ attemptTactic (outcomeAttempt o) ++ ": "
                ++ (if outcomeProved o then "proved; axioms: " ++ maybe "?" (\ax -> if null ax then "none" else intercalate ", " ax) (outcomeAxioms o)
                    else "failed" ++ maybe "" (\err -> ": " ++ take 160 err) (outcomeError o)))) outcomes
        limited (renderLean (any outcomeProved outcomes) claim)

-- | Try to prove every open entry of the registry in Lean.
runFormalise :: Options -> IO ()
runFormalise opts = withExisting opts openForUpdate (\file -> do
      let es = fileEntries file
      wrong <- doubted opts file es
      let skipped = map (entryId . fst) wrong
      result <- formalise (leanSetup opts) [ e | e <- es, entryId e `notElem` skipped ]
      case result of
        Left why -> failWith why
        Right done -> do
          let es' = [ maybe e id (lookup (entryId e) [ (entryId d, d) | d <- done ]) | e <- es ]
          when (es' /= es) (save opts file es')
          mapM_ (\(a, b) -> putStrLn (entryId b ++ "  " ++ statusName (entryStatus a) ++ " -> " ++ statusName (entryStatus b) ++ "; " ++ entryFormal b))
            [ (a, b) | (a, b) <- zip es es', a /= b ]
          putStrLn (if es' == es then "Nothing changed." else "Saved in " ++ optRegistry opts ++ ".")
          unless (null wrong) (leftAlone wrong >> exitFailure))

-- | Phase 4: search for identities and inequalities, and record the survivors.
runDiscover :: Options -> IO ()
runDiscover opts = withRegistry opts openForUpdate (\file -> do
      let es = fileEntries file
          cfg = D.defaultDiscover { D.dcBudget = optBudget opts, D.dcSeed = optSeed opts }
          cands = D.discover cfg
          survivors = [ c | c <- cands, D.candFate c == D.Survivor ]
          origin = "identity and inequality search, version 4 phase 4 (sides up to " ++ show (D.dcIdentitySize cfg)
                   ++ " nodes, inequalities up to " ++ show (D.dcInequalitySize cfg) ++ " together, seed " ++ show (D.dcSeed cfg) ++ ")"
          add acc c = case findEntry (renderClaim (D.candClaim c)) acc of
            Just _ -> acc
            Nothing -> acc ++ [investigate (optBudget opts) (optSeed opts) (D.candClaim c) (newEntry (nextId acc) origin (optRelated opts) (D.candClaim c))]
          es' = foldl add es survivors
      forM_ [D.Identity, D.Inequality] (\k -> do
        let mine = [ c | c <- cands, D.candKind c == k ]
            count p = length (filter (p . D.candFate) mine)
        putStrLn (show k ++ ": " ++ show (length mine) ++ " candidates; "
                  ++ show (count (== D.DomainArtefact)) ++ " with sides defined in different places, "
                  ++ show (count (\f -> case f of { D.FalseClaim _ -> True; _ -> False })) ++ " false, "
                  ++ show (count (\f -> case f of { D.Trivial _ -> True; _ -> False })) ++ " following by normalisation, "
                  ++ show (count (\f -> case f of { D.Redundant _ -> True; _ -> False })) ++ " redundant, "
                  ++ show (count (== D.Survivor)) ++ " survivors"))
      save opts file es'
      putStrLn (show (length es' - length es) ++ " new entries saved in " ++ optRegistry opts ++ "."))

-- | Investigate again every entry that is confirmed and neither proved nor refuted.
runInvestigate :: Options -> IO ()
runInvestigate opts = withExisting opts openForUpdate (\file -> do
      let es = fileEntries file
          open e = entryStatus e `elem` [Observed, Conjectured, ConditionallyProved]
          again e = case parseClaim (entryStatement e) of
            Right c | open e -> investigate (optBudget opts) (optSeed opts) c e
            _ -> e
      -- Asked of the entries as they stand: one made again would hide what was wrong.
      wrong <- doubted opts file es
      let skipped = map (entryId . fst) wrong
      results <- forM es (\e -> if entryId e `elem` skipped then pure (e, False)
        else maybe (e, True) (\e' -> (e', False)) <$> settledEntry (again e))
      let es' = map fst results
      when (es' /= es) (save opts file es')
      mapM_ (\(a, b) -> putStrLn (entryId b ++ "  " ++ statusName (entryStatus a) ++ " -> " ++ statusName (entryStatus b))) [ (a, b) | (a, b) <- zip es es', open a, entryId a `notElem` skipped ]
      mapM_ (\e -> putStrLn (entryId e ++ "  left as it was: " ++ tooMuch)) [ e | (e, True) <- results ]
      putStrLn (if es' == es then "Nothing changed." else "Saved in " ++ optRegistry opts ++ ".")
      unless (null wrong) (leftAlone wrong >> exitFailure))

-- | Equations of motion. The file holds the time and then the states.
runDynamics :: Options -> IO ()
runDynamics opts = case optDataFile opts of
  Nothing -> failWith "--ode needs --data FILE with the time in the first column"
  Just path -> do
    table <- readData opts path (asked opts) { wantTarget = LastInput }
    case table >>= \(ds, t) -> mkSeries (tableInputs t ++ [tableTarget t]) (rowsOf ds) of
      Left problem -> failWith problem
      Right series -> case discoverDynamics series of
        Left problem -> failWith problem
        Right found -> mapM_ putStrLn (renderDynamics found (discoverInvariant (dyEquations found) series))

-- | A partial differential equation from rows of time, place and value.
runField :: Options -> IO ()
runField opts = case optDataFile opts of
  Nothing -> failWith "--pde needs --data FILE with columns for the time, the place and the value"
  Just path -> do
    table <- readData opts path (if optVarsNamed opts then asked opts else (asked opts) { wantInputs = ["t", "x"], wantNamed = True })
    case table >>= mkField . rowsOf . fst >>= discoverField of
      Left problem -> failWith problem
      Right law -> mapM_ putStrLn (renderField law)

rowsOf :: Dataset -> [[Double]]
rowsOf ds = [ map snd (dpInputs p) ++ [dpTarget p] | p <- datasetPoints ds ]

-- | The ordinary search and the one that knows the units, side by side.
runWithUnits :: Options -> String -> Dataset -> IO ()
runWithUnits opts text dataset = case prepared of
  Left problem -> failWith problem
  Right (units, target, ds) -> do
    let cfg = (optConfig opts) { cfgVariables = datasetVariables ds }
        (training, holdout, seed) = prepareSplit cfg (optSeed opts) ds
    putStrLn "All quantities in SI base units."
    case (,) <$> evolveOn cfg training holdout (StartFresh seed) <*> searchWithUnits cfg units target training seed of
      Left problem -> failWith problem
      Right (plain, known) -> do
        mapM_ putStrLn (renderUnitResult units target (erBestSimplified plain) known)
        putStrLn ""
        putStrLn "Side by side:"
        mapM_ (putStrLn . row cfg training holdout)
          [("with units", urLaw known), ("without", erBestSimplified plain)]
  where
    row cfg training holdout (name, law) = "  " ++ name ++ replicate (12 - length name) ' '
      ++ "training " ++ fixed 6 (errorOf (cfgErrorMetric cfg) training law)
      ++ maybe "" (\h -> "  holdout " ++ fixed 6 (errorOf (cfgErrorMetric cfg) h law)) holdout
      ++ "  " ++ pretty law
    prepared = do
      named <- parseUnits text
      goal <- maybe (Left "--units needs --target-units as well") parseUnit (optTargetUnits opts)
      extra <- mapM constant (optConstants opts)
      let missing = [ v | v <- datasetVariables dataset, lookup v named == Nothing ]
      if null missing then Right () else Left ("no units were given for " ++ unwords missing ++ "; write 1 for a plain number")
      converted <- toBaseUnits named goal dataset >>= addConstants [ (n, v * unitSize u) | (n, v, u) <- extra ]
      Right ([ (v, unitDimension u) | v <- datasetVariables dataset, Just u <- [lookup v named] ]
               ++ [ (n, unitDimension u) | (n, _, u) <- extra ], unitDimension goal, converted)
    constant name = case lookup name constantsOfNature of
      Just (v, u) | name `notElem` datasetVariables dataset -> fmap ((,,) name v) (parseUnit u)
                  | otherwise -> Left ("the data already have a column called " ++ name)
      Nothing -> Left ("unknown constant " ++ show name ++ "; known are " ++ unwords (map fst constantsOfNature))

-- | The whole search again and again under changed conditions, as a report.
runStudy :: Options -> FilePath -> Dataset -> IO ()
runStudy opts path dataset = do
  unless (optQuiet opts) (putStrLn "Repeating the search under changed conditions; this takes about 36 searches.")
  case study cfg training holdout seed of
    Left problem -> failWith problem
    Right done -> do
      writeOver path (unlines (renderStudy cfg done))
      putStrLn ("Law: " ++ pretty (stLaw done))
      putStrLn ("Report written to " ++ path)
  where
    cfg = optConfig opts
    (training, kept, seed) = prepareSplit cfg { cfgHoldout = Just (maybe 0.2 id (cfgHoldout cfg)) } (optSeed opts) dataset
    holdout = maybe training id kept

-- | Which engine to use, chosen inside each fold.
runNested :: Options -> Dataset -> IO ()
runNested opts dataset =
  either failWith (mapM_ putStrLn . renderNested)
    (nestedCrossValidation [("default", cfg), ("pieces", cfg { cfgPieces = True }), ("v2", version2Engine cfg)]
      4 3 dataset (mkSeed (optSeed opts)))
  where cfg = optConfig opts

failWith :: String -> IO ()
failWith problem = do
  putStrLn ("error: " ++ problem)
  exitFailure

-- | What the options say about the columns of the table.
asked :: Options -> Wanted
asked opts = (columnsNamed (cfgVariables (optConfig opts)))
  { wantNamed = optVarsNamed opts
  , wantTarget = maybe LastOne Column (optTargetColumn opts)
  , wantDropMissing = optDropMissing opts
  , wantFormat = optTable opts }

-- | Read a table, and say on the error stream how it was read, so that the
-- answer itself stays as it is.
--
-- The file is read as UTF-8 whatever the system's own encoding is: under
-- Windows that one turned a byte order mark into three letters. Bytes that
-- are not UTF-8 survive as placeholders; they can only stand in names.
readData :: Options -> FilePath -> Wanted -> IO (Either String (Dataset, Table))
readData opts path want
  | Just _ <- optTargetColumn opts, optOde = pure (Left "--target-column does not go with --ode: every column after the time is a state")
  | otherwise = do
  opened <- try (do { h <- openFile path ReadMode; mkTextEncoding "UTF-8//ROUNDTRIP" >>= hSetEncoding h; pure h })
  case opened of
    Left why -> pure (Left ("the table could not be opened: " ++ show (why :: IOException)))
    Right h -> do
      contents <- hGetContents h
      -- Excel's "Unicode text" is written in UTF-16.
      wide <- if take 2 contents `elem` ["\xDCFF\xDCFE", "\xDCFE\xDCFF"]
        then Just . decodeWide <$> (openBinaryFile path ReadMode >>= hGetContents) else pure Nothing
      let result = maybe (Right contents) id wide >>= loadTable want
      case result of
        Right (_, table) -> mapM_ (hPutStrLn stderr . readable) (tableNotes table)
        Left _ -> pure ()
      pure (either (Left . readable) Right result)
  where
    optOde = case wantTarget want of { LastInput -> True; _ -> False }
    readable = map (\c -> if c >= '\xD800' && c <= '\xDFFF' then '?' else c)

-- | Obtain training data: from a file if given, otherwise the synthetic
-- benchmark.
loadDataset :: Options -> IO (Either String Dataset)
loadDataset opts = case optDataFile opts of
  Just path -> fmap fst <$> readData opts path (asked opts)
  Nothing
    | variables /= ["x", "y"] -> return (Left syntheticMismatch)
    | otherwise -> return (Right (syntheticDataset opts))
 where
  variables :: [String]
  variables = cfgVariables (optConfig opts)

  syntheticMismatch :: String
  syntheticMismatch =
    "the built-in synthetic problem is defined over variables x and y, but "
      ++ "--vars was set to " ++ unwords variables
      ++ ". Supply your own data with --data FILE, or drop --vars."

-- | The synthetic benchmark, optionally with Gaussian-ish noise added to
-- the targets.
--
-- Noise exists so the overfitting machinery can be exercised honestly: on
-- noiseless data every formula that fits training data perfectly also fits
-- holdout data perfectly, so no holdout gap can ever appear and the guard
-- would be untestable.
syntheticDataset :: Options -> Dataset
syntheticDataset opts = fst (sampleDataset variables range count noisyTarget seed)
  where
    variables :: [String]
    variables = cfgVariables (optConfig opts)

    range :: (Double, Double)
    range = optSampleRange opts

    count :: Int
    count = optSamples opts

    seed :: Seed
    seed = mkSeed syntheticDataSeed

    noisyTarget :: [(String, Double)] -> Double
    noisyTarget env = benchmarkTarget env + noiseFor env

    -- Deterministic pseudo-noise derived from the inputs themselves.
    --
    -- Not drawn from the PRNG, because sampleDataset computes targets from
    -- a pure function and threading a generator through it would change
    -- that interface for one flag. A high-frequency incommensurable
    -- combination of the inputs is uncorrelated with the smooth target in
    -- every way that matters here, which is all the test needs.
    noiseFor :: [(String, Double)] -> Double
    noiseFor env
      | optNoise opts <= 0 = 0.0
      | otherwise =
          let mixed = sum [v * 12.9898 + 78.233 | (_, v) <- env]
              unit = sin mixed * 43758.5453
          in optNoise opts * (unit - fromIntegral (floor unit :: Int) - 0.5) * 2.0

-- Single run -----------------------------------------------------------------

-- | One command from a table to statements about its law that Lean has checked.
runCertify :: Options -> Dataset -> IO ()
runCertify opts dataset = do
  say "1. The search, on all rows and twice on seven tenths of them"
  case mapM searchOn [(training, 0), (part 1, 1), (part 2, 2)] of
    Left problem -> failWith problem
    Right results@(first : others) -> do
      let law = erBestSimplified first
      mapM_ (putStrLn . ("   " ++) . pretty . erBestSimplified) results
      case doubts dataset law of
        why@(_ : _) -> refuse (concatMap (++ " ") why)
        [] | not (all (sameNumbers training law . erBestSimplified) others) ->
               refuse "Repeated searches do not agree on one law."
           | otherwise -> either refuse (certified first) (exactLaw training law (erConstants first))
    Right [] -> failWith "no search was made"
  where
    cfg = optConfig opts
    (training, kept, seed0) = prepareSplit cfg (optSeed opts) dataset
    part k = let (_, rest, _) = splitDataset 0.7 (mkSeed (optSeed opts + k)) training in rest
    searchOn (rows, k) = evolveOn cfg rows kept (StartFresh (if k == 0 then seed0 else mkSeed (optSeed opts + k)))
    say = putStrLn
    refuse why = do
      putStrLn ("REFUSED: " ++ why)
      putStrLn "Nothing was recorded and nothing proved."
      exitFailure

    certified first law = withRegistry opts openForUpdate (\file -> do
      say "2. The law with exact fractions"
      putStrLn ("   " ++ renderTerm (elTerm law))
      forM_ (elFractions law) (\f -> putStrLn ("   " ++ show (frFound f) ++ " became " ++ renderTerm (Num (frTaken f))
        ++ ", the simplest between " ++ show (frLow f) ++ " and " ++ show (frHigh f)))
      putStrLn ("   error on the rows " ++ fixed 6 (elErrorAfter law) ++ ", before " ++ fixed 6 (elErrorBefore law)
        ++ maybe "" (\h -> "; on rows kept apart " ++ fixed 6 h) (erHoldoutError first))
      let es = fileEntries file
          origin = "certified from " ++ maybe "the built-in table" id (optDataFile opts) ++ ", " ++ show (datasetSize dataset) ++ " rows, fingerprint "
            ++ show (datasetFingerprint dataset) ++ ", seed " ++ show (optSeed opts) ++ ": " ++ renderTerm (elTerm law)
          add (acc, mine) (name, claim) = do
            let old = findEntry (renderClaim claim) acc
                entry = maybe (newEntry (nextId acc) origin (optRelated opts) claim) id old
            done <- settledEntry (investigate (optBudget opts) (optSeed opts) claim entry)
            pure (case done of
              Nothing -> (acc, mine ++ [(name, claim, Nothing)])
              Just e -> (maybe (acc ++ [e]) (const [ if entryId x == entryId e then e else x | x <- acc ]) old, mine ++ [(name, claim, Just (entryId e))]))
      -- Statements that are in the registry already, perhaps as proved.
      let known = [ e | (_, claim) <- statements training (elTerm law), Just e <- [findEntry (renderClaim claim) es] ]
      wrong <- doubted opts { optRecheck = True } file known
      unless (null wrong) (leftAlone wrong >> refuse "The registry already holds statements about this law that are not confirmed.")
      say "3. Statements about it, with a search for counterexamples"
      (es', mine) <- foldM add (es, []) (statements training (elTerm law))
      let ids = [ i | (_, _, Just i) <- mine ]
      say "4. Lean"
      ran <- formalise (leanSetup opts) [ e | e <- es', entryId e `elem` ids ]
      let after = either (const []) id ran
          es'' = [ maybe e id (lookup (entryId e) [ (entryId a, a) | a <- after ]) | e <- es' ]
      case ran of
        Left why -> putStrLn ("   Lean did not run: " ++ why)
        Right _ -> pure ()
      save opts file es''
      verdicts <- forM mine (\(name, claim, i) -> do
        let status = case [ entryStatus e | e <- es'', Just (entryId e) == i ] of
              (s : _) -> Just s
              [] -> Nothing
        putStrLn ("   " ++ maybe "-" id i ++ "  " ++ name ++ ": " ++ maybe "too much work, not recorded" statusName status)
        putStrLn ("      " ++ renderClaim claim)
        pure status)
      let proved = length (filter (== Just FormallyVerified) verdicts)
      putStrLn (show proved ++ " of " ++ show (length verdicts) ++ " statements were proved in Lean. Saved in " ++ optRegistry opts ++ ".")
      when (proved > 0) (putStrLn ("Lean checked " ++ (if proved == length verdicts then "these consequences" else "the statements marked as formally verified, consequences")
        ++ " of the fitted formula. The data do not prove that nature obeys the formula."))
      if proved == length verdicts && proved > 0 then exitSuccess else exitFailure)

-- | One search that ends within so many seconds.
runTimed :: Double -> Double -> Options -> Dataset -> IO ()
runTimed begun seconds opts dataset = do
      when (not (optQuiet opts) && optFormat opts == TextFormat) (mapM_ putStrLn (banner opts dataset))
      startedAt <- getMonotonicTime
      outcome <- timedSearch (max 0 (seconds - (startedAt - begun))) cfg training holdout searchSeed
      finishedAt <- getMonotonicTime
      case outcome of
        Left problem -> failWith problem
        Right Nothing -> failWith ("no formula was found within " ++ fixed 1 seconds ++ " seconds; allow more")
        Right (Just t) -> do
          let result = timedResult t
              note = "The search ended at the time limit. This formula was found on " ++ show (timedRows t) ++ " of the " ++ show (datasetSize training)
                ++ " training rows and judged on all. On a faster or slower computer the answer can be another one."
              report = (buildReport cfg (optSeed opts) (finishedAt - startedAt) Nothing
                result { erWarnings = erWarnings result ++ [ note | not (timedComplete t) ] }) { repDoubts = doubts dataset (erBestSimplified result) }
          case optFormat opts of
            TextFormat -> mapM_ putStrLn (renderReportText report)
            JsonFormat -> putStrLn (encodeJson (reportJson report))
          if erTargetReached result && null (repDoubts report) then exitSuccess else exitFailure
  where
    cfg = optConfig opts
    (training, holdout, searchSeed) = prepareSplit cfg (optSeed opts) dataset

runOnce :: Maybe Checkpoint -> Options -> Dataset -> IO ()
runOnce resumed opts dataset = do
  when wantBanner (mapM_ putStrLn (banner opts dataset))
  case (,) <$> startPoint <*> traverse (parseFormula (cfgVariables cfg)) (optCompare opts) of
    Left problem -> failWith problem
    Right (start, hypothesis) -> do
      startedAt <- getMonotonicTime
      champion <- newIORef (startChampion start)
      outcome <- evolveIOOn cfg training holdout start
                   (reportGeneration opts (datasetFingerprint dataset) champion)
      case outcome of
        Left problem -> failWith problem
        Right result -> do
          finishedAt <- getMonotonicTime
          let bootstrap = runBootstrap cfg training result
              report = (buildReport cfg (optSeed opts) (finishedAt - startedAt)
                         bootstrap result) { repDoubts = doubts dataset (erBestSimplified result) }
              compared = fmap (versus cfg training holdout (repExpr report)) hypothesis
          case optFormat opts of
            TextFormat -> mapM_ putStrLn (renderReportText report ++ inPieces (repExpr report) ++ maybe [] renderVersus compared)
            JsonFormat -> putStrLn (encodeJson (withField "comparison" (fmap versusJson compared) (reportJson report)))
          if erTargetReached result && null (repDoubts report) then exitSuccess else exitFailure
 where
  cfg :: Config
  cfg = optConfig opts

  -- A law with a jump is easier to read as two laws.
  inPieces law
    | cfgPieces cfg = take 4 (concat [ "" : renderPieces p | (p, e) <- piecewise cfg training, agreesOn 1.0e-3 training law e ])
    | otherwise = []

  withField name value json = case (value, json) of
    (Just v, JObj fields) -> JObj (fields ++ [(name, v)])
    _                     -> json

  wantBanner :: Bool
  wantBanner = not (optQuiet opts) && optFormat opts == TextFormat

  (training, holdout, searchSeed) = prepareSplit cfg (optSeed opts) dataset

  -- The population is rescored on the TRAINING split. Scoring it on the
  -- whole dataset, as this did before, showed the search the held-out rows
  -- and made the holdout error of every resumed run meaningless.
  --
  -- The split itself is re-derived from the restored --seed and --holdout,
  -- and the fingerprint check guarantees it is a split of the same rows.
  startPoint :: Either String StartPoint
  startPoint = case resumed of
    Nothing -> Right (StartFresh searchSeed)
    Just checkpoint
      | ckVariables checkpoint /= cfgVariables cfg ->
          Left (variableMismatch checkpoint)
      | Just recorded <- ckFingerprint checkpoint
      , recorded /= datasetFingerprint dataset
      , not (optAllowDataChange opts) ->
          Left ("the data has changed since this checkpoint was written, so "
            ++ "continuing would mix two experiments. Restore the original "
            ++ "data, or pass --allow-data-change if this is intended.")
      | otherwise ->
          Right (StartResumed (ckGeneration checkpoint)
                  (populationFromAged cfg training
                    (zip (ckExpressions checkpoint) (ckAges checkpoint)))
                  (ckSeed checkpoint)
                  (case ckBest checkpoint of
                     Nothing   -> Nothing
                     Just expr -> bestIndividual (populationFromAged cfg training [(expr, 0)])))

  startChampion :: StartPoint -> Maybe Individual
  startChampion start = case start of
    StartFresh _            -> Nothing
    StartResumed _ _ _ best -> best

  variableMismatch :: Checkpoint -> String
  variableMismatch checkpoint =
    "checkpoint was written for variables [" ++ unwords (ckVariables checkpoint)
      ++ "] but this run uses [" ++ unwords (cfgVariables cfg)
      ++ "]. Resuming would score expressions against the wrong columns."

-- | Split off a holdout set, reproducing exactly what 'evolve' would do
-- internally, and return the seed the search should start from.
prepareSplit :: Config -> Word64 -> Dataset -> (Dataset, Maybe Dataset, Seed)
prepareSplit cfg seed dataset = case cfgHoldout cfg of
  Nothing -> (dataset, Nothing, mkSeed seed)
  Just fraction ->
    let (training, holdout, next) = splitDataset fraction (mkSeed seed) dataset
    in (training, Just holdout, next)

-- | Bootstrap the discovered formula's constants, if asked.
--
-- Run against the training split only. The holdout has to stay untouched
-- by anything that shapes the reported formula, and refitting constants —
-- even only constants — would do exactly that.
runBootstrap :: Config -> Dataset -> EvolutionResult -> Maybe BootstrapResult
runBootstrap cfg training result
  | cfgBootstrapSamples cfg <= 0 = Nothing
  | otherwise = Just $
      bootstrapConstants cfg training (erBestSimplified result) (erFinalSeed result)

reportGeneration
  :: Options -> Word64 -> IORef (Maybe Individual) -> GenStats -> Population -> IO ()
reportGeneration opts fingerprint champion stats pop = do
  modifyIORef' champion (Just . better (gsBest stats))
  when showProgress $ putStrLn $
    "gen " ++ padLeft 4 (show (gsGeneration stats))
      ++ " | best " ++ padLeft 10 (fixed 6 (gsBestFitness stats))
      ++ " | err " ++ padLeft 10 (fixed 6 (gsBestError stats))
      ++ holdoutColumn
      ++ " | mean " ++ padLeft 10 (fixed 4 (gsMeanFitness stats))
      ++ " | size " ++ padLeft 4 (show (gsBestSize stats))
      ++ " (avg " ++ fixed 1 (gsMeanSize stats) ++ ")"
      ++ " | " ++ pretty (gsBestSimplified stats)
  when shouldCheckpoint $ do
    best <- readIORef champion
    writeOver (optCheckpointFile opts)
      (renderCheckpoint (checkpointOf best stats pop))
 where
  -- Ties keep the earlier one, matching how the run itself tracks its best.
  better :: Individual -> Maybe Individual -> Individual
  better new Nothing = new
  better new (Just old)
    | fitTotal (indFitness new) < fitTotal (indFitness old) = new
    | otherwise = old

  showProgress :: Bool
  showProgress = not (optQuiet opts) && optFormat opts == TextFormat

  holdoutColumn :: String
  holdoutColumn = case gsHoldoutError stats of
    Nothing -> ""
    Just holdout -> " | hold " ++ padLeft 10 (fixed 6 holdout)

  shouldCheckpoint :: Bool
  shouldCheckpoint =
    optCheckpointEvery opts > 0
      && gsGeneration stats `mod` optCheckpointEvery opts == 0

  checkpointOf :: Maybe Individual -> GenStats -> Population -> Checkpoint
  checkpointOf best st population = Checkpoint
    { ckGeneration = gsGeneration st
    , ckSeed = gsSeed st
    , ckVariables = cfgVariables (optConfig opts)
    , ckFingerprint = Just fingerprint
    , ckArguments = resumeArguments (optArguments opts) []
    , ckBest = fmap indExpr best
    , ckExpressions = map indExpr (populationIndividuals population)
    , ckAges = map indAge (populationIndividuals population)
    }

-- Cross-validation ------------------------------------------------------------

-- | Run the search once per fold and report the spread of holdout errors.
--
-- The spread is the point. A low mean with a tight spread is evidence of a
-- stable relationship; the same mean with a wide spread means the search
-- found something different each time, and the average of those is not a
-- result.
runCrossValidation :: Options -> Dataset -> IO ()
runCrossValidation opts dataset = do
  when wantText (mapM_ putStrLn (banner opts dataset))
  when wantText $ do
    putStrLn ("Cross-validating over " ++ show (length folds) ++ " folds.")
    putStrLn ""
  outcomes <- forM (zip [1 :: Int ..] folds) runFold
  let errors = [e | Just e <- outcomes]
  case optFormat opts of
    TextFormat -> mapM_ putStrLn (crossValidationText opts errors)
    JsonFormat -> putStrLn (encodeJson (crossValidationJson opts outcomes errors))
  if length errors == length folds then exitSuccess else exitFailure
 where
  cfg :: Config
  cfg = optConfig opts

  wantText :: Bool
  wantText = optFormat opts == TextFormat && not (optQuiet opts)

  folds :: [(Dataset, Dataset)]
  folds = fst (kFoldSplits (optCvFolds opts) (mkSeed (optSeed opts)) dataset)

  runFold :: (Int, (Dataset, Dataset)) -> IO (Maybe Double)
  runFold (index, (training, validation)) = do
    let foldSeed = mkSeed (optSeed opts + fromIntegral index)
        outcome = evolveOn cfg training (Just validation) (StartFresh foldSeed)
    case outcome of
      Left problem -> do
        when wantText $ putStrLn ("  fold " ++ show index ++ ": error: " ++ problem)
        return Nothing
      Right result -> do
        let holdoutError = erHoldoutError result
        when wantText $ putStrLn $
          "  fold " ++ padLeft 2 (show index)
            ++ "  train err " ++ padLeft 10 (fixed 6 (fitError (indFitness (erBest result))))
            ++ "  holdout err " ++ padLeft 10 (maybe "n/a" (fixed 6) holdoutError)
            ++ "  " ++ pretty (erBestSimplified result)
        return holdoutError

crossValidationText :: Options -> [Double] -> [String]
crossValidationText opts errors
  | null errors = ["", "No fold produced a holdout error."]
  | otherwise =
      [ ""
      , replicate 72 '-'
      , "Cross-validated holdout " ++ show (cfgErrorMetric (optConfig opts))
      , "  folds      : " ++ show (length errors)
      , "  mean       : " ++ fixed 6 (mean errors)
      , "  std dev    : " ++ fixed 6 (stdDev errors)
      , "  min / max  : " ++ fixed 6 (minimum errors) ++ " / " ++ fixed 6 (maximum errors)
      , "  spread     : " ++ spreadVerdict errors
      ]

-- | Interpret the fold-to-fold spread.
--
-- Expressed relative to the mean, because an absolute standard deviation
-- is meaningless without knowing the scale of the target.
spreadVerdict :: [Double] -> String
spreadVerdict errors
  | m <= 0 = "all folds scored essentially zero error"
  | ratio < 0.25 = "tight (" ++ fixed 2 ratio ++ " of mean) - the relationship looks stable"
  | ratio < 0.75 = "moderate (" ++ fixed 2 ratio ++ " of mean) - treat the formula as provisional"
  | otherwise =
      "wide (" ++ fixed 2 ratio ++ " of mean) - the search found something "
        ++ "different on each fold, which is not a stable relationship"
  where
    m = mean errors
    ratio = stdDev errors / m

crossValidationJson :: Options -> [Maybe Double] -> [Double] -> JsonValue
crossValidationJson opts outcomes errors = JObj
  [ ("mode", JStr "cross-validation")
  , ("folds_requested", JInt (optCvFolds opts))
  , ("folds_completed", JInt (length errors))
  , ("metric", JStr (show (cfgErrorMetric (optConfig opts))))
  , ("fold_holdout_errors", JArr (map (maybe JNull JNum) outcomes))
  , ("mean", numberOrNull (mean errors))
  , ("std_dev", numberOrNull (stdDev errors))
  , ("min", numberOrNull (minimumOr 0 errors))
  , ("max", numberOrNull (maximumOr 0 errors))
  ]
  where
    numberOrNull :: Double -> JsonValue
    numberOrNull v = if null errors then JNull else JNum v

-- Trials ----------------------------------------------------------------------

-- | Repeat the run across consecutive seeds and report how often it
-- converged.
runTrials :: Options -> Dataset -> IO ()
runTrials opts dataset = do
  when wantText $ do
    mapM_ putStrLn (banner opts dataset)
    putStrLn ("Running " ++ show trials ++ " trials from seed " ++ show (optSeed opts) ++ ".")
    putStrLn ""
  outcomes <- mapM trial (zip [1 :: Int ..] seeds)
  let successes = length (filter fst outcomes)
  case optFormat opts of
    TextFormat -> do
      putStrLn ""
      putStrLn (replicate 72 '-')
      putStrLn $
        "Converged " ++ show successes ++ "/" ++ show trials
          ++ " (threshold " ++ fixed 4 (cfgTargetFitness cfg) ++ ")"
    JsonFormat -> putStrLn (encodeJson (trialsJson opts successes outcomes))
  if successes * 5 >= trials * 4  -- 80%, without floating point
    then exitSuccess
    else exitFailure
 where
  cfg :: Config
  cfg = optConfig opts

  wantText :: Bool
  wantText = optFormat opts == TextFormat && not (optQuiet opts)

  trials :: Int
  trials = optTrials opts

  seeds :: [Word64]
  seeds = [optSeed opts + fromIntegral k | k <- [0 .. trials - 1]]

  trial :: (Int, Word64) -> IO (Bool, Double)
  trial (index, seed) = case evolve cfg dataset (mkSeed seed) of
    Left problem -> do
      when wantText $ putStrLn (label index seed ++ "error: " ++ problem)
      return (False, 0.0)
    Right result ->
      let best = erBest result
          total = fitTotal (indFitness best)
          converged = erTargetReached result
      in do
        when wantText $ putStrLn $
          label index seed
            ++ (if converged then "ok   " else "miss ")
            ++ "fitness " ++ padLeft 10 (fixed 6 total)
            ++ "  gen " ++ padLeft 4 (show (erGenerationsRun result))
            ++ "  " ++ pretty (erBestSimplified result)
        return (converged, total)

  label :: Int -> Word64 -> String
  label index seed =
    "  trial " ++ padLeft 3 (show index) ++ " (seed " ++ padLeft 6 (show seed) ++ ")  "

-- | Several searches over one split, compared. Seeds follow on from --seed,
-- but the split does not move: were it to, the runs would be answering
-- different questions and no common holdout would exist.
runConsensus :: Options -> Dataset -> IO ()
runConsensus opts dataset = do
  when (optFormat opts == TextFormat && not (optQuiet opts)) $
    mapM_ putStrLn (banner opts dataset)
  case consensus cfg training holdout seeds of
    Left problem -> failWith problem
    Right agreed -> do
      case optFormat opts of
        TextFormat -> mapM_ putStrLn (renderConsensusText agreed)
        JsonFormat -> putStrLn (encodeJson (consensusJson agreed))
      if csTargetReached agreed then exitSuccess else exitFailure
 where
  cfg = optConfig opts
  (training, holdout, first) = prepareSplit cfg (optSeed opts) dataset
  seeds = first : [mkSeed (optSeed opts + fromIntegral k) | k <- [1 .. optConsensus opts - 1]]

trialsJson :: Options -> Int -> [(Bool, Double)] -> JsonValue
trialsJson opts successes outcomes = JObj
  [ ("mode", JStr "trials")
  , ("trials", JInt (optTrials opts))
  , ("converged", JInt successes)
  , ("threshold", JNum (cfgTargetFitness (optConfig opts)))
  , ("fitnesses", JArr [JNum f | (_, f) <- outcomes])
  ]

-- Shared presentation ----------------------------------------------------------

banner :: Options -> Dataset -> [String]
banner opts dataset =
  [ "TypedGP - symbolic regression"
  , ""
  , "Dataset: " ++ show (datasetSize dataset) ++ " points over "
      ++ unwords (cfgVariables (optConfig opts))
      ++ maybe " (synthetic: 2x + sin(y))" (" from " ++) (optDataFile opts)
  , "Seed:    " ++ show (optSeed opts)
  , "Config:"
  ]
    ++ describeConfig (optConfig opts)
    ++ [""]

-- Argument parsing ---------------------------------------------------------

parseArgs :: [String] -> Either String Options
parseArgs = go defaultOptions
  where
    go :: Options -> [String] -> Either String Options
    go opts [] = Right opts
    go opts (arg : rest) = case arg of
      "--help"        -> go opts { optShowHelp = True } rest
      "-h"            -> go opts { optShowHelp = True } rest
      "--version"     -> go opts { optShowVersion = True } rest
      "--quiet"       -> go opts { optQuiet = True } rest
      "--nested-cv"   -> go opts { optNested = True } rest
      "--pde"         -> go opts { optField = True } rest
      "--ode"         -> go opts { optDynamics = True } rest
      "--dump-data"   -> go opts { optDumpData = True } rest
      "--drop-missing" -> go opts { optDropMissing = True } rest
      "--audit"       -> go opts { optAudit = True } rest
      "--investigate" -> go opts { optInvestigate = True } rest
      "--refresh"     -> go opts { optRefresh = True } rest
      "--formalise"   -> go opts { optFormalise = True } rest
      "--discover"    -> go opts { optDiscover = True } rest
      "--certify"     -> go opts { optCertify = True } rest
      "--recheck"     -> go opts { optRecheck = True } rest
      "--allow-data-change" -> go opts { optAllowDataChange = True } rest
      "--no-simplify" -> go (overConfigIn opts (\c -> c { cfgSimplifyBest = False })) rest
      "--no-refine" -> go (overConfigIn opts (\c -> c { cfgRefineConstants = False })) rest
      "--lexicase-elites" ->
        go (overConfigIn opts (\c -> c { cfgLexicaseElites = True })) rest
      "--no-frequency-seeding" ->
        go (overConfigIn opts (\c -> c { cfgFrequencySeedingEnabled = False })) rest
      "--binders" ->
        go (overConfigIn opts (\c -> c { cfgEnableBinders = True })) rest
      -- A bare trailing argument is either an unknown flag or a known one
      -- whose value was forgotten; without a value we cannot tell which,
      -- so the message covers both rather than guessing wrong.
      _ -> case rest of
        [] -> Left (arg ++ ": unknown option, or its value is missing")
        (value : rest') -> do
          opts' <- applyFlag arg value opts
          go opts' rest'

    overConfigIn :: Options -> (Config -> Config) -> Options
    overConfigIn opts f = opts { optConfig = f (optConfig opts) }

applyFlag :: String -> String -> Options -> Either String Options
applyFlag flag value opts
  | Just changed <- engineFlag flag value (optConfig opts) =
      fmap (\c -> opts { optConfig = c }) changed
applyFlag flag value opts = case flag of
  "--pop"             -> intFlag (\n -> overConfig (\c -> c { cfgPopulationSize = n }))
  "--gens"            -> intFlag (\n -> overConfig (\c -> c { cfgGenerations = n }))
  "--init-depth"      -> intFlag (\n -> overConfig (\c -> c { cfgMaxInitialDepth = n }))
  "--max-depth"       -> intFlag (\n -> overConfig (\c -> c { cfgMaxDepth = n }))
  "--tournament"      -> intFlag (\n -> overConfig (\c -> c { cfgTournamentSize = n }))
  "--elitism"         -> intFlag (\n -> overConfig (\c -> c { cfgElitism = n }))
  "--chunk"           -> intFlag (\n -> overConfig (\c -> c { cfgParallelChunk = n }))
  "--bootstrap"       -> intFlag (\n -> overConfig (\c -> c { cfgBootstrapSamples = n }))
  "--refine-every"    -> intFlag (\n -> overConfig (\c -> c { cfgRefineEvery = n }))
  "--refine-iters"    -> intFlag (\n -> overConfig (\c -> c { cfgRefineIterations = n }))
  -- Documented in the help text since age-fitness landed, but the parse
  -- case was missing, so the flag errored as unknown.
  "--age-injection"   -> intFlag (\n -> overConfig (\c -> c { cfgAgeInjection = n }))
  -- Binders. These affect generation only; evaluation, printing and
  -- checkpointing handle a binder however it got there.
  "--binder-prob"     -> dblFlag (\p -> overConfig (\c -> c { cfgBinderProb = p }))
  "--binder-terms"    -> intFlag (\n -> overConfig (\c -> c { cfgBinderMaxTerms = n }))
  "--binder-depth"    -> intFlag (\n -> overConfig (\c -> c { cfgBinderDepthLimit = n }))
  -- Frequency seeding. Every field of the mechanism is reachable from the
  -- command line, per the one-place-for-hyperparameters rule; the on/off
  -- switch is the separate valueless --no-frequency-seeding above.
  "--freq-top-k"      -> intFlag (\n -> overConfig (\c -> c { cfgFrequencySeedTopK = n }))
  "--freq-resolution" -> intFlag (\n -> overConfig (\c -> c { cfgFrequencyResolution = n }))
  "--freq-weight"     -> dblFlag (\p -> overConfig (\c -> c { cfgFrequencySeedWeight = p }))
  "--freq-threshold"  -> dblFlag (\p -> overConfig (\c -> c { cfgFrequencySignalThreshold = p }))
  "--crossover"       -> dblFlag (\p -> overConfig (\c -> c { cfgCrossoverRate = p }))
  "--mutation"        -> dblFlag (\p -> overConfig (\c -> c { cfgMutationRate = p }))
  "--point-share"     -> dblFlag (\p -> overConfig (\c -> c { cfgPointMutationShare = p }))
  "--hoist-share"     -> dblFlag (\p -> overConfig (\c -> c { cfgHoistMutationShare = p }))
  "--parsimony"       -> dblFlag (\p -> overConfig (\c -> c { cfgParsimony = p }))
  -- A weight of 0, the default, skips the extra evaluation pass entirely
  -- rather than running it and multiplying the answer by zero.
  "--domain-penalty"  -> dblFlag (\p -> overConfig (\c -> c { cfgDomainPenalty = p }))
  "--terminal-prob"   -> dblFlag (\p -> overConfig (\c -> c { cfgTerminalProb = p }))
  "--const-prob"      -> dblFlag (\p -> overConfig (\c -> c { cfgConstProb = p }))
  "--const-jitter"    -> dblFlag (\p -> overConfig (\c -> c { cfgConstJitter = p }))
  "--target"          -> dblFlag (\p -> overConfig (\c -> c { cfgTargetFitness = p }))
  "--holdout"         -> dblFlag (\p -> overConfig (\c -> c { cfgHoldout = Just p }))
  "--const-range"     -> rangeFlag (\r -> overConfig (\c -> c { cfgConstRange = r }))
  "--sample-range"    -> rangeFlag (\r o -> o { optSampleRange = r })
  "--samples"         -> intFlag (\n o -> o { optSamples = n })
  "--time-limit"      -> dblFlag (\d o -> o { optTimeLimit = Just d })
  "--noise"           -> dblFlag (\d o -> o { optNoise = d })
  "--consensus"       -> intFlag (\n o -> o { optConsensus = n })
  "--trials"          -> intFlag (\n o -> o { optTrials = n })
  "--cv-folds"        -> intFlag (\n o -> o { optCvFolds = n })
  "--checkpoint-every" -> intFlag (\n o -> o { optCheckpointEvery = n })
  "--study"           -> Right opts { optStudy = Just value }
  "--check"           -> Right opts { optCheck = Just value }
  "--sequence"        -> Right opts { optSequence = Just value }
  "--prove"           -> Right opts { optProve = Just value }
  "--zeta"            -> Right opts { optZeta = Just value }
  "--zeros"           -> intFlag (\n o -> o { optZeros = Just n })
  "--conjecture"      -> Right opts { optConjecture = Just value }
  "--registry"        -> Right opts { optRegistry = value }
  "--origin"          -> Right opts { optOrigin = value }
  "--related"         -> Right opts { optRelated = optRelated opts ++ [value] }
  "--budget"          -> case reads value :: [(Integer, String)] of
    [(n, "")] | n > toInteger budgetLimit -> Left ("--budget is at most " ++ show budgetLimit)
    _ -> intFlag (\n o -> o { optBudget = n })
  "--lean"            -> Right opts { optLean = Just value }
  "--lean-bin"            -> Right opts { optLeanBin = value }
  "--lean-project"    -> Right opts { optLeanProject = value }
  "--units"           -> Right opts { optUnits = Just value }
  "--target-units"    -> Right opts { optTargetUnits = Just value }
  "--constants"       -> Right opts { optConstants = filter (not . null) (splitOn ',' value) }
  "--compare"         -> Right opts { optCompare = Just value }
  "--checkpoint-file" -> Right opts { optCheckpointFile = value }
  "--resume"          -> Right opts { optResume = Just value }
  "--data"            -> Right opts { optDataFile = Just value }
  "--target-column"   -> Right opts { optTargetColumn = Just value }
  "--separator"       -> case separatorNamed value of
    Just s  -> Right opts { optTable = (optTable opts) { formatSeparator = Just s } }
    Nothing -> Left (flag ++ ": expected comma, semicolon, tab, blank, blanks or a single sign, got " ++ show value)
  "--decimal"         -> case value of
    "comma" -> Right opts { optTable = (optTable opts) { formatDecimalComma = Just True } }
    "point" -> Right opts { optTable = (optTable opts) { formatDecimalComma = Just False } }
    _       -> Left (flag ++ ": expected comma or point, got " ++ show value)
  "--skip"            -> case readWord value of
    Just n | n < 1000000 -> Right opts { optTable = (optTable opts) { formatSkip = fromIntegral n } }
    _       -> Left (flag ++ ": expected a number of lines, got " ++ show value)
  "--seed"            -> case readWord value of
    Just w  -> Right opts { optSeed = w }
    Nothing -> Left (flag ++ ": expected a non-negative integer, got " ++ show value)
  "--format"          -> case parseOutputFormat value of
    Just f  -> Right opts { optFormat = f }
    Nothing -> Left (flag ++ ": expected text or json, got " ++ show value)
  "--vars"            -> case filter (not . null) (splitOn ',' value) of
    []   -> Left (flag ++ ": at least one variable name is required")
    vars -> Right (overConfig (\c -> c { cfgVariables = vars }) opts { optVarsNamed = True })
  "--names"           -> case map (dropWhileEnd (== ' ') . dropWhile (== ' ')) (splitOn ',' value) of
    ns | any null ns     -> Left (flag ++ ": a name is empty; name every column of the file, also those you do not use")
       | nub ns /= ns    -> Left (flag ++ ": every column needs a name of its own")
       | length ns < 2   -> Left (flag ++ ": at least two columns are needed")
       | otherwise       -> Right opts { optTable = (optTable opts) { formatNames = ns } }
  "--metric"          -> case parseErrorMetric value of
    Just m  -> Right (overConfig (\c -> c { cfgErrorMetric = m }) opts)
    Nothing -> Left (flag ++ ": expected rmse, mse, mae or huber, got " ++ show value)
  -- Applies only when --metric huber is in force; silently ignored
  -- otherwise would be a trap, so it is rejected instead.
  "--huber-delta"     -> case parseDouble value of
    Just d | d > 0 -> case cfgErrorMetric (optConfig opts) of
      Huber _ -> Right (overConfig (\c -> c { cfgErrorMetric = Huber d }) opts)
      _ -> Left (flag ++ ": only applies with --metric huber (set that first)")
    _ -> Left (flag ++ ": expected a positive number, got " ++ show value)
  "--selection"       -> case parseSelectionStrategy value of
    Just s  -> Right (overConfig (\c -> c { cfgSelection = s }) opts)
    Nothing -> Left (flag ++ ": expected tournament, roulette, pareto or lexicase, got " ++ show value)
  _ -> Left ("unknown option: " ++ flag)
 where
  overConfig :: (Config -> Config) -> Options -> Options
  overConfig f o = o { optConfig = f (optConfig o) }

  intFlag :: (Int -> Options -> Options) -> Either String Options
  intFlag f = case readInt value of
    Just n  -> Right (f n opts)
    Nothing -> Left (flag ++ ": expected an integer, got " ++ show value)

  dblFlag :: (Double -> Options -> Options) -> Either String Options
  dblFlag f = case parseDouble value of
    Just d  -> Right (f d opts)
    Nothing -> Left (flag ++ ": expected a number, got " ++ show value)

  rangeFlag :: ((Double, Double) -> Options -> Options) -> Either String Options
  rangeFlag f = case splitOn ':' value of
    [lowText, highText] -> case (parseDouble lowText, parseDouble highText) of
      (Just low, Just high) -> Right (f (low, high) opts)
      _ -> Left (flag ++ ": expected LOW:HIGH, got " ++ show value)
    _ -> Left (flag ++ ": expected LOW:HIGH, got " ++ show value)

readInt :: String -> Maybe Int
readInt text = case reads text :: [(Int, String)] of
  [(n, "")] -> Just n
  _         -> Nothing

readWord :: String -> Maybe Word64
readWord text = case reads text :: [(Word64, String)] of
  [(w, "")] -> Just w
  _         -> Nothing

-- Formatting ---------------------------------------------------------------

fixed :: Int -> Double -> String
fixed places value
  | isNaN value = "NaN"
  | isInfinite value = if value > 0 then "Infinity" else "-Infinity"
  | otherwise = showFFloat (Just places) value ""

padLeft :: Int -> String -> String
padLeft width text = replicate (max 0 (width - length text)) ' ' ++ text

mean :: [Double] -> Double
mean [] = 0.0
mean xs = sum xs / fromIntegral (length xs)

stdDev :: [Double] -> Double
stdDev xs
  | length xs < 2 = 0.0
  | otherwise =
      let m = mean xs
      in sqrt (sum [(x - m) * (x - m) | x <- xs] / fromIntegral (length xs - 1))

minimumOr :: Double -> [Double] -> Double
minimumOr fallback xs = case sortOn id xs of
  (v : _) -> v
  []      -> fallback

maximumOr :: Double -> [Double] -> Double
maximumOr fallback xs = case reverse (sortOn id xs) of
  (v : _) -> v
  []      -> fallback

usage :: [String]
usage =
  [ "typedgp - symbolic regression by genetic programming"
  , ""
  , "USAGE"
  , "  typedgp [OPTIONS]"
  , ""
  , "  With no options, runs the built-in synthetic benchmark 2x + sin(y)."
  , "  Exit status is 0 when the run reached --target, 1 otherwise."
  , ""
  , "BEFORE YOU TRUST A RESULT"
  , "  Use --holdout 0.3 and check the holdout error, then --cv-folds 5 and"
  , "  check the spread, then --bootstrap 500 and check the intervals. A"
  , "  formula that survives all three is worth investigating; one that has"
  , "  only been fitted is not a finding. See the README checklist."
  , ""
  , "DATA"
  , "  --data FILE          Load training data instead of the synthetic problem."
  , "                       One example per line, target value last. Commas, tabs or"
  , "                       semicolons between, or one blank if there is no header"
  , "                       line. A header line is read, and names the columns."
  , "                       Lines above the table that begin with # are comments."
  , "                       Nothing is guessed: another file is refused, unless you"
  , "                       say what it means with the next four options."
  , "  --separator S        comma, semicolon, tab, blank, blanks (any run of them,"
  , "                       needs --names) or a single sign such as |."
  , "  --decimal S          point or comma."
  , "  --skip N             Leave out the first N lines of the file."
  , "  --names a,b,c        The names of all columns of the file, in order. Then every"
  , "                       line is a row; use --skip for a header line."
  , "  --vars a,b,c         Input variable names (default: those of the header line,"
  , "                       or x,y). With a header they choose the columns by name,"
  , "                       and all of them must stand there."
  , "  --target-column N    The header's name for the target, if it is not the last"
  , "                       column or if the table has more columns than you use."
  , "  --drop-missing       Leave out rows with a missing value (empty, NA, NaN) and"
  , "                       say how many. Without it such a table is refused."
  , "  --samples N          Synthetic examples to generate (default: 60)."
  , "  --sample-range LO:HI Range synthetic inputs are drawn from (default: -3:3)."
  , "  --noise A            Add deterministic pseudo-noise of amplitude A to the"
  , "                       synthetic targets (default: 0). Needed to make"
  , "                       overfitting observable at all."
  , "  --dump-data          Print the dataset in the input format and exit."
  , ""
  , "VALIDATION"
  , "  --holdout F          Hold out fraction F (0 < F <= 0.5) from fitting and"
  , "                       report its error separately. Strongly recommended."
  , "  --cv-folds N         K-fold cross-validation; reports the spread of"
  , "                       holdout error across folds."
  , "  --bootstrap N        Bootstrap resamples for confidence intervals on the"
  , "                       discovered constants (default: 0, off)."
  , ""
  , "SEARCH"
  , "  --pop N              Population size (default: 600)."
  , "  --gens N             Maximum generations (default: 60)."
  , "  --init-depth N       Max depth of the initial population (default: 4)."
  , "  --max-depth N        Hard depth ceiling for every operator (default: 8)."
  , "  --crossover P        Crossover probability (default: 0.70)."
  , "  --mutation P         Mutation probability (default: 0.25)."
  , "  --point-share P      Share of mutations that are point mutations (0.40)."
  , "  --hoist-share P      Share of mutations that are hoist mutations (0.10)."
  , "  --selection S        tournament | roulette | pareto | lexicase |"
  , "                       age-fitness."
  , "                       pareto reports the whole accuracy/simplicity front"
  , "                       instead of pre-committing to a --parsimony weight."
  , "  --binders            Let generation emit sum(i=lo..hi, body) binders."
  , "                       Off by default. Evaluation, printing and"
  , "                       checkpointing handle them regardless."
  , "  --binder-prob P      Chance an internal node is a binder (default: 0.1)."
  , "  --binder-terms N     Largest generated term count (default: 10)."
  , "  --binder-depth N     Binders permitted in a nest (default: 1, no nesting)."
  , "  --age-injection N    Fresh individuals injected per generation under"
  , "                       age-fitness selection (default: 1). Ignored by"
  , "                       every other strategy."
  , "  --tournament N       Tournament size (default: 5)."
  , "  --elitism N          Individuals carried over verbatim (default: 2)."
  , "  --parsimony P        Fitness penalty per node (default: 0.001)."
  , "  --domain-penalty P   Penalty for the share of points where the formula"
  , "                       leaves its domain: divides by zero, takes a log of a"
  , "                       negative, saturates. Default 0, which disables the"
  , "                       check and costs nothing."
  , "  --metric M           rmse | mse | mae | huber (default: rmse)."
  , "                       huber is quadratic near zero and linear beyond a"
  , "                       threshold: use it when the data has outliers."
  , "  --huber-delta D      Huber threshold, in units of the target's standard"
  , "                       deviation (default: 0.1). Needs --metric huber."
  , "  --terminal-prob P    Grow-method early-stop probability (default: 0.35)."
  , "  --const-prob P       Probability a terminal is a constant (default: 0.30)."
  , "  --const-range LO:HI  Range for generated constants (default: -5:5)."
  , "  --const-jitter P     Max constant perturbation per point mutation (0.50)."
  , "  --target P           Stop early at this fitness (default: 0.02)."
  , "  --no-simplify        Do not algebraically simplify elites."
  , "  --no-refine          Do not numerically optimise the elites' constants."
  , "  --lexicase-elites    Under --selection lexicase, choose elites with the"
  , "                       lexicase filter too, rather than by scalar fitness."
  , "  --refine-every N     Generations between refinement passes (default: 5)."
  , "  --refine-iters N     Simplex iterations per refinement (default: 120)."
  , ""
  ] ++ engineUsage ++
  [ ""
  , "FREQUENCY SEEDING"
  , "  Detects periodic structure in the data and biases the multiplier inside"
  , "  generated sin/cos arguments towards it. Inert when nothing is detected."
  , "  --no-frequency-seeding  Generate trig arguments without any bias."
  , "  --freq-top-k N       Candidate frequencies kept per variable (default: 3)."
  , "  --freq-weight P      Chance a trig node uses a detected frequency rather"
  , "                       than an arbitrary subtree (default: 0.5)."
  , "  --freq-threshold R   Peak-to-median ratio a spectral peak must clear to"
  , "                       count as signal (default: 3.0). Higher is stricter."
  , "  --freq-resolution N  Frequencies scanned per variable (default: 256)."
  , ""
  , "RUN"
  , "  --seed N             PRNG seed (default: 1). Determines the run entirely."
  , "  --time-limit S       Stop after S seconds, reading the table included, and"
  , "                       show the best formula so far."
  , "                       On a large table it searches a few rows first, then"
  , "                       more, then all, and judges on all of them. The answer"
  , "                       can then depend on the speed of the computer."
  , "  --consensus K        Search K times from different seeds, group the"
  , "                       results that are the same law, and show how often"
  , "                       each came back and where rivals disagree."
  , "  --check CLAIM        Decide a claim exactly, or say why not, e.g."
  , "                       \"forall x : real. x /= 1 => (x^2 - 1)/(x - 1) = x + 1\"."
  , "                       See docs/MATHEMATICAL_FOUNDATIONS.md."
  , "  --sequence TERMS     Guess a recurrence with polynomial coefficients from"
  , "                       exact terms, from index 0, e.g. \"1, 3, 10, 35, 126, 462, ...\";"
  , "                       fractions such as 1/2 are allowed. A recurrence is"
  , "                       shown only if it holds on 10 terms not used to find it."
  , "  --prove CLAIM        Search for a proof: normal forms, an exact decision in one"
  , "                       variable, cases on abs, certificates by exact linear"
  , "                       programming, induction over sums and products, and"
  , "                       closed forms fitted and then proved, e.g."
  , "                       \"forall n : nat. sum(k = 1 .. n, k^2 + k) = n * (n + 1) * (n + 2) / 3\"."
  , "  --zeta \"S, T\"       zeta(S + iT) with a proven error bound, e.g. \"1/2, 14.134725\"."
  , "                       Exact arithmetic on whole numbers; see docs/ZETA.md."
  , "  --zeros K            Enclose the first K zeros of zeta on the critical line and"
  , "                       prove by counting that there are no others below them."
  , "  --budget N           Values the counterexample search tries (default: 3000,"
  , "                       at most 100000)."
  , "                       --seed chooses them."
  , "  --conjecture CLAIM   Record a claim in the registry, or find it there, and"
  , "                       investigate it. With --origin TEXT and --related TEXT"
  , "                       (repeatable). See docs/CONJECTURE_PROTOCOL.md."
  , "  --registry FILE      The registry (default: conjectures.json)."
  , "  --investigate        Investigate again every open claim in the registry."
  , "  --audit              Make the registry's evidence again; exit status 1 if"
  , "                       any status does not follow from it. A recorded Lean"
  , "                       proof counts only with --recheck, which runs Lean,"
  , "                       also on notes that Lean failed."
  , "                       \"(out of date)\" says that the difference may come from"
  , "                       a change of the rules, or not. Changes nothing."
  , "  --refresh            For every entry the audit does not confirm, make the"
  , "                       checks again. The status follows from the new ones alone;"
  , "                       the old history is kept, marked as not confirmed. Add"
  , "                       --recheck for entries with a Lean proof. Exit status 1"
  , "                       if any entry is still not confirmed."
  , "  --lean CLAIM         Write a claim as a Lean 4 theorem and try to prove it."
  , "  --formalise          Try to prove every open claim in the registry in Lean."
  , "  --discover           Search for identities and inequalities in one variable,"
  , "                       and add those that survive refutation, the exact layer"
  , "                       and the redundancy checks to the registry as conjectures."
  , "                       Then --formalise tries Lean on them."
  , "  --certify            From a table to statements that Lean has checked: find a"
  , "                       law, twice more on parts of the rows, give it exact"
  , "                       fractions, and try to prove where it is defined, its"
  , "                       bounds, and in which inputs it rises or falls. Refuses"
  , "                       if the law is not reliable. Recorded in --registry."
  , "                       Exit status 0 only if Lean proved every statement."
  , "  --lean-bin PATH      The project's lean program (default: lean, from the path)."
  , "  --lean-project DIR   The Lean project with Mathlib (default: lean)."
  , "                       See docs/FORMAL_VERIFICATION_PROTOCOL.md."
  , "  --study FILE         Repeat the search on other rows, with more noise and"
  , "                       outside the range, and write a report: the law, its"
  , "                       constants, rivals, and how far to trust it."
  , "  --nested-cv          Cross-validation that also chooses between engine"
  , "                       settings, inside each fold."
  , "  --units LIST         Units of the inputs, e.g. \"m=kg, v=km/h, a=1\". Only laws"
  , "                       with the right units are considered, and the problem"
  , "                       is reduced to quantities without units first."
  , "  --target-units U     Units of the target, e.g. J or \"kg m / s^2\"."
  , "  --constants LIST     Constants the law may need: c, G, h, hbar, kB, R, qe,"
  , "                       eps0, mu0, g0, sigma. Used with --units."
  , "  --ode                The data are a time series: --vars t,x,y names the time"
  , "                       and the states. Finds differential equations, tests"
  , "                       them by forecasting, and looks for a conserved quantity."
  , "  --pde                The rows are time, place and value on a complete grid."
  , "                       Finds an equation for du/dt."
  , "  --compare FORMULA    Judge your own formula beside the one found, e.g."
  , "                       --compare \"3 x^2 + sin(y)\": same law or not,"
  , "                       which the data favour, and where to measure next."
  , "  --trials N           Run N consecutive seeds and report the convergence"
  , "                       rate. Exit status is 0 when at least 80% converged."
  , "  --format F           text | json (default: text)."
  , "  --checkpoint-every N Write a checkpoint every N generations (0 = never)."
  , "  --checkpoint-file P  Where to write it (default: typedgp.checkpoint)."
  , "  --resume FILE        Resume a run from a checkpoint."
  , "                       The checkpoint records the original command line,"
  , "                       so --resume FILE alone continues the same"
  , "                       experiment. Flags given now override it, and every"
  , "                       difference is listed."
  , "  --allow-data-change  Resume even though the data has been edited since"
  , "                       the checkpoint was written. Refused otherwise."
  , "  --chunk N            Individuals per parallel spark (default: 32)."
  , "  --quiet              Suppress the banner and per-generation lines."
  , "  -h, --help           Show this message."
  , "  --version            Show the version, as evidence in a registry names it."
  , ""
  , "EXAMPLES"
  , "  typedgp --holdout 0.3 --bootstrap 500"
  , "  typedgp --cv-folds 5 --quiet --format json"
  , "  typedgp --selection pareto --parsimony 0"
  , "  typedgp --noise 0.5 --holdout 0.3 --parsimony 0 --max-depth 12"
  ]
