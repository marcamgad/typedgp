-- | Tests for checkpoint serialisation.
--
-- The reason this file exists is one specific hole in the safety net.
-- Every other place that handles an 'Expr' constructor is a @case@, so
-- @-Wall@ flags it when the AST grows. 'TypedGP.Checkpoint.parseExprS'
-- dispatches on an operator /name/ — a string — so a new operator compiles
-- perfectly and then fails at run time, when a checkpoint containing it
-- turns out to be unloadable.
--
-- The round-trip test below closes that hole by walking
-- 'TypedGP.Expr.unaryOps' and 'TypedGP.Expr.binaryOps' themselves, so it
-- covers whatever is registered rather than whatever someone remembered to
-- list here.
module CheckpointSpec (tests) where

import Data.List (isInfixOf)

import TypedGP.Checkpoint
  ( Checkpoint (..)
  , parseCheckpoint
  , parseExprS
  , renderCheckpoint
  , renderExprS
  , resumeArguments
  )
import TypedGP.Config (Config (..), SelectionStrategy (..), classicConfig, defaultConfig, version2Engine)
import TypedGP.Data.Dataset (Dataset, datasetFingerprint, sampleDataset, splitDataset)
import TypedGP.Evolution
  ( EvolutionResult (..)
  , GenStats (..)
  , StartPoint (..)
  , evolveOn
  )
import TypedGP.Expr
  ( BinaryOp (..)
  , Expr (..)
  , UnaryOp (..)
  , binaryOps
  , unaryOps
  )
import TypedGP.Fitness (Fitness (..))
import TypedGP.Population
  ( Individual (..)
  , initPopulation
  , nextGeneration
  , populationFromAged
  , populationIndividuals
  )
import TypedGP.Spectral (frequencyTable)
import TypedGP.Random (mkSeed, rawSeed, seedWord)

-- | One expression per registered operator, built through the registry so
-- that a newly added operator is covered automatically.
everyOperatorExpr :: [Expr]
everyOperatorExpr =
  [unaryOpBuild op (Var "x") | op <- unaryOps]
    ++ [binaryOpBuild op (Var "x") (Const 2.5) | op <- binaryOps]

roundTrips :: Expr -> Bool
roundTrips expr = parseExprS (renderExprS expr) == Right expr

-- | The leading word of each header line, before the expression block.
--
-- The header ends at the "individuals" count; everything after it is
-- expressions.
headerFieldsOf :: String -> [String]
headerFieldsOf rendered =
  [ key
  | row <- takeWhile (not . isExpressionLine) (lines rendered)
  , key <- take 1 (words row)
  , key /= "individuals"
  ]
  where
    isExpressionLine :: String -> Bool
    isExpressionLine row = case take 1 (dropWhile (== ' ') row) of
      "(" -> True
      "$" -> True
      "#" -> True
      -- From version 3 a population row starts with its lineage age.
      [c] -> c >= '0' && c <= '9'
      _   -> False

sampleCheckpoint :: Checkpoint
sampleCheckpoint = Checkpoint
  { ckGeneration = 17
  , ckSeed = mkSeed 123456789
  , ckVariables = ["x", "y"]
  , ckExpressions =
      [ Add (Mul (Const 2.0) (Var "x")) (Sin (Var "y"))
      , Gamma (Var "x")
      , Zeta (Sqrt (Abs (Var "y")))
      , Var "y"
      ]
  , ckAges = [4, 0, 17, 2]
  , ckFingerprint = Just 18446744073709551615
  , ckArguments = ["--data", "my file.csv", "--vars", "x,\"y\"", "a\nb"]
  , ckBest = Just (Add (Var "x") (Var "x"))
  }

baseRun :: Config
baseRun = classicConfig
  { cfgPopulationSize = 40, cfgGenerations = 9, cfgTargetFitness = 0
  , cfgRefineEvery = 3 }

-- | The same run with everything version 2 adds.
v2Run :: Config
v2Run = (version2Engine defaultConfig)
  { cfgPopulationSize = 40, cfgGenerations = 9, cfgTargetFitness = 0
  , cfgRefineEvery = 3 }

resumeData :: Dataset
resumeData = fst (sampleDataset ["x", "y"] (-3, 3) 40 target (mkSeed 5))
  where
    target env = let v n = maybe 0 id (lookup n env) in 2 * v "x" + sin (v "y")

-- | Run to the end; separately run to generation 4, serialise, parse, and
-- continue. Compare everything the user would see.
resumesExactly :: Config -> Bool
resumesExactly cfg = case (outcome (StartFresh searchSeed), restored) of
  (Right whole, Right start) -> case outcome start of
    Right continued ->
      erBestSimplified continued == erBestSimplified whole
        && erHoldoutError continued == erHoldoutError whole
        && map summary (erHistory continued) == map summary (drop 4 (erHistory whole))
        && erFinalSeed continued == erFinalSeed whole
    Left _ -> False
  _ -> False
  where
    (training, holdout, searchSeed) = case cfgHoldout cfg of
      Nothing -> (resumeData, Nothing, mkSeed 11)
      Just f  -> let (t, h, s) = splitDataset f (mkSeed 11) resumeData in (t, Just h, s)

    outcome = evolveOn cfg training holdout
    summary st = (gsGeneration st, gsMeanFitness st, gsBestSimplified st, gsSeed st)

    -- Generations 0..4, stepped by hand so the population is available.
    table = frequencyTable cfg training
    steps = iterate advance (0 :: Int, initPopulation cfg table training searchSeed)
    advance (g, (pop, s)) = (g + 1, nextGeneration cfg table training g pop s)
    champion = foldr1 (\a b -> if total a <= total b then a else b)
      [ i | (_, (pop, _)) <- take 5 steps, i <- populationIndividuals pop ]
    total = fitTotal . indFitness

    restored = do
      let (g, (pop, s)) = steps !! 4
          members = populationIndividuals pop
      ck <- parseCheckpoint (renderCheckpoint Checkpoint
        { ckGeneration = g, ckSeed = s, ckVariables = ["x", "y"]
        , ckFingerprint = Just (datasetFingerprint resumeData)
        , ckArguments = [], ckBest = Just (indExpr champion)
        , ckExpressions = map indExpr members, ckAges = map indAge members })
      best <- maybe (Left "no best") Right (ckBest ck)
      Right (StartResumed (ckGeneration ck)
        (populationFromAged cfg training (zip (ckExpressions ck) (ckAges ck)))
        (ckSeed ck)
        (case populationIndividuals (populationFromAged cfg training [(best, 0)]) of
           (i : _) -> Just i
           []      -> Nothing))

tests :: [(String, Bool)]
tests =
  -- Expression round-trip ---------------------------------------------------
  [ ("every registered operator round-trips through the wire format",
      all roundTrips everyOperatorExpr)
  , ("the operator coverage list is not accidentally empty",
      length everyOperatorExpr == length unaryOps + length binaryOps)
  , ("a bare variable round-trips", roundTrips (Var "x"))
  , ("a bare constant round-trips", roundTrips (Const 2.5))
  , ("a negative constant round-trips", roundTrips (Const (-1.25)))
  , ("a very small constant round-trips", roundTrips (Const 1.0e-12))
  , ("a very large constant round-trips", roundTrips (Const 1.0e12))
  , ("a deeply nested expression round-trips",
      roundTrips (Gamma (Zeta (Tanh (Exp (Log (Sqrt (Abs (Var "q")))))))))
  , ("a variable named like a number round-trips",
      roundTrips (Add (Var "2") (Const 2.0)))
  , ("a variable named like an operator round-trips",
      roundTrips (Add (Var "sin") (Var "x")))

  -- Rendering shape ---------------------------------------------------------
  , ("constants carry the # sigil", renderExprS (Const 1.0) == "#1.0")
  , ("variables carry the $ sigil", renderExprS (Var "x") == "$x")
  , ("operators render in prefix form",
      renderExprS (Add (Var "x") (Var "y")) == "(+ $x $y)")
  , ("unary operators render in prefix form",
      renderExprS (Gamma (Var "x")) == "(gamma $x)")

  -- Parser rejection --------------------------------------------------------
  , ("an unknown operator is rejected",
      case parseExprS "(frobnicate $x)" of
        Left message -> "unknown operator" `isInfixOf` message
        Right _      -> False)
  , ("a leaf without a sigil is rejected",
      case parseExprS "x" of
        Left _  -> True
        Right _ -> False)
  , ("an unbalanced expression is rejected",
      case parseExprS "(+ $x $y" of
        Left _  -> True
        Right _ -> False)
  , ("trailing input is rejected",
      case parseExprS "$x $y" of
        Left _  -> True
        Right _ -> False)
  , ("wrong arity is rejected",
      case parseExprS "(sin $x $y)" of
        Left _  -> True
        Right _ -> False)
  , ("an empty string is rejected",
      case parseExprS "" of
        Left _  -> True
        Right _ -> False)

  -- Checkpoint round-trip ---------------------------------------------------
  , ("a checkpoint round-trips",
      parseCheckpoint (renderCheckpoint sampleCheckpoint) == Right sampleCheckpoint)
    -- The PRNG state must survive exactly. mkSeed scrambles its input, so
    -- a checkpoint reloaded through mkSeed rather than rawSeed would resume
    -- from a different position in the stream and silently break
    -- reproducibility -- which is the whole promise of the seed.
  , ("the seed survives serialisation exactly",
      case parseCheckpoint (renderCheckpoint sampleCheckpoint) of
        Right restored -> ckSeed restored == ckSeed sampleCheckpoint
        Left _         -> False)
  , ("rawSeed inverts seedWord", rawSeed (seedWord (mkSeed 42)) == mkSeed 42)
  , ("mkSeed is deliberately not the inverse of seedWord",
      mkSeed (seedWord (mkSeed 42)) /= mkSeed 42)
  , ("the generation number survives",
      case parseCheckpoint (renderCheckpoint sampleCheckpoint) of
        Right restored -> ckGeneration restored == 17
        Left _         -> False)
  , ("blank lines are tolerated",
      parseCheckpoint (renderCheckpoint sampleCheckpoint ++ "\n\n\n")
        == Right sampleCheckpoint)

  -- The format's scope ------------------------------------------------------
    -- Until format version 3 these assertions pinned the opposite: that no
    -- setting was stored. That was the documented blind spot behind three
    -- silent resume defects, so version 3 closes it, and what is pinned now
    -- is that everything defining the experiment survives.
  , ("the header fields are the documented ones",
      headerFieldsOf (renderCheckpoint sampleCheckpoint { ckArguments = [] })
        == [ "typedgp-checkpoint", "generation", "seed", "variables", "data"
           , "arguments", "best" ])
  , ("stored arguments survive spaces, quotes and newlines",
      fmap ckArguments (parseCheckpoint (renderCheckpoint sampleCheckpoint))
        == Right (ckArguments sampleCheckpoint))
  , ("lineage ages survive",
      fmap ckAges (parseCheckpoint (renderCheckpoint sampleCheckpoint))
        == Right [4, 0, 17, 2])
  , ("a version 2 file still loads, with nothing invented",
      case parseCheckpoint (unlines
             [ "typedgp-checkpoint 2", "generation 3", "seed 12345"
             , "variables x", "individuals 2", "$x", "(+ $x #1.0)" ]) of
        Right ck -> null (ckArguments ck) && ckFingerprint ck == Nothing
                      && ckBest ck == Nothing && ckAges ck == [0, 0]
        Left _   -> False)
  , ("resuming alone repeats the stored command line",
      resumeArguments ["--pop", "50", "--seed", "3"] ["--resume", "f"]
        == ["--pop", "50", "--seed", "3"])
  , ("display flags are not part of the experiment",
      resumeArguments ["--quiet", "--pop", "50", "--format", "json"] ["--resume", "f"]
        == ["--pop", "50"])
  , ("a flag typed on resume comes after the stored ones, so it wins",
      resumeArguments ["--gens", "5"] ["--resume", "f", "--gens", "9"]
        == ["--gens", "5", "--gens", "9"])

  -- Interrupted versus uninterrupted ----------------------------------------
    -- The property that matters: stopping at generation 4 and resuming must
    -- end exactly where an unbroken run ends, through a real render/parse.
    -- Each configuration covers a defect that used to break it.
  , ("resume equals an unbroken run: default settings",
      resumesExactly baseRun)
  , ("resume equals an unbroken run: with a holdout split",
      resumesExactly baseRun { cfgHoldout = Just 0.25 })
  , ("resume equals an unbroken run: age-fitness selection",
      resumesExactly baseRun { cfgSelection = AgeFitness, cfgAgeInjection = 3 })
  , ("resume equals an unbroken run: elitism 0",
      resumesExactly baseRun { cfgElitism = 0 })
  , ("resume equals an unbroken run: lexicase with a holdout",
      resumesExactly baseRun { cfgSelection = Lexicase, cfgHoldout = Just 0.25 })

  , ("resume equals an unbroken run: the version 2 engine",
      resumesExactly v2Run)
  -- Solving first would end this exact problem before there is anything to
  -- resume.
  , ("resume equals an unbroken run: the version 3 engine",
      resumesExactly v2Run { cfgLinks = True, cfgCleanResult = True })
  , ("resume equals an unbroken run: the version 2 engine, Pareto and holdout",
      resumesExactly v2Run { cfgSelection = Pareto, cfgHoldout = Just 0.25 })

  -- Checkpoint rejection ----------------------------------------------------
  , ("a foreign file is rejected",
      case parseCheckpoint "hello world\n" of
        Left message -> "not a typedgp checkpoint" `isInfixOf` message
        Right _      -> False)
  , ("an empty file is rejected",
      case parseCheckpoint "" of
        Left _  -> True
        Right _ -> False)
  , ("a future format version is rejected",
      case parseCheckpoint "typedgp-checkpoint 99\n" of
        Left message -> "not supported" `isInfixOf` message
        Right _      -> False)
  , ("a miscounted individual list is rejected",
      case parseCheckpoint (unlines
             [ "typedgp-checkpoint 1"
             , "generation 0"
             , "seed 12345"
             , "variables x"
             , "individuals 5"
             , "$x"
             ]) of
        Left message -> "individual" `isInfixOf` message
        Right _      -> False)
  , ("a missing header field is rejected",
      case parseCheckpoint "typedgp-checkpoint 1\nseed 1\n" of
        Left message -> "generation" `isInfixOf` message
        Right _      -> False)
  ]
