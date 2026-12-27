-- | Asking the same question several times.
--
-- One run returns one formula and no way to tell a law from a lucky fit.
-- This module repeats the search with different seeds on __the same training
-- split__, groups results that are the same law, and reports how often each
-- one came back.
--
-- What the numbers do and do not mean:
--
--   * Support (7 of 10 runs) measures how reliably /this search/ arrives at
--     a formula. It is not the probability that the formula is true: a
--     search with a blind spot is consistently wrong.
--     Formulas built by regression take no part in the count, since they
--     are the same for every seed. The best of them is listed as a finding
--     of its own kind, or noted on the law it agrees with.
--   * Findings are ranked on the training split (by description length, or
--     by fitness if that is off), never by the holdout, so the holdout error
--     printed beside each remains an honest test.
--   * \"Beyond the data\" compares rivals on the inputs stretched to one and a
--     half times their range. Where two formulas fit equally well and part
--     company there, the data cannot say which is right, and that region is
--     where a new measurement would settle it. For each rival, the place
--     __inside__ the data's range where it differs most from the leader is
--     given too: the cheapest measurement that would tell them apart.
module TypedGP.Consensus
  ( Consensus (..)
  , Finding (..)
  , consensus
  , groupByLaw
  , sameLaw
  , renderConsensusText
  , consensusJson
  ) where

import Data.List (intercalate, sortOn)
import Numeric (showFFloat)

import TypedGP.Canonical (Term (..), agreesOn, terms)
import TypedGP.Columns (predictions)
import TypedGP.Compare (decisive)
import TypedGP.Config (Config (..))
import TypedGP.Data.Dataset
import TypedGP.Evolution (EvolutionResult (..), StartPoint (..), evolveOn)
import TypedGP.Expr (Expr, VarName, countNodes)
import TypedGP.Fitness (Fitness (..), descriptionLength, undefinedShare)
import TypedGP.LocalSearch (constantsOf, withConstants)
import TypedGP.Parallel (parMapChunked)
import TypedGP.Population (Individual (..))
import TypedGP.Pretty (pretty, showConstant)
import TypedGP.Random (Seed)
import TypedGP.Report (JsonValue (..))
import TypedGP.Vector (foldVec2)

-- | One law, and how it fared.
data Finding = Finding
  { fnFormula :: !Expr
    -- ^ The best-scoring member of the group.
  , fnSupport :: !Int
    -- ^ Runs that arrived at it. Zero if only regression did.
  , fnRegression :: !Bool
    -- ^ Regression without any search arrives at it too.
  , fnFitness :: !Double
  , fnTrainingError :: !Double
  , fnHoldoutError :: !(Maybe Double)
  , fnConstantSpread :: !(Maybe Double)
    -- ^ The largest relative range of any constant across the group's runs;
    -- 'Nothing' with a single run or when members are written differently.
  , fnInvalidShare :: !Double
  , fnInside :: !Double
    -- ^ RMS difference from the leading law on the data, in units of the
    -- targets' spread.
  , fnBeyond :: !(Maybe Double)
    -- ^ The same on the stretched inputs.
  , fnDecisive :: !(Maybe ([(VarName, Double)], Double, Double))
    -- ^ Where in the data's range it differs most from the leading law, with
    -- the leader's prediction and its own.
  } deriving (Eq, Show)

data Consensus = Consensus
  { csRuns :: !Int
  , csTrainingSize :: !Int
  , csHoldoutSize :: !Int
  , csFindings :: ![Finding]
    -- ^ Best first, judged on the training split. Never empty.
  , csTargetReached :: !Bool
  } deriving (Eq, Show)

-- | Run one search per seed and group the outcomes.
consensus :: Config -> Dataset -> Maybe Dataset -> [Seed] -> Either String Consensus
consensus cfg training holdout seeds = do
  -- Formulas built by regression alone do not depend on the seed, so every
  -- run would propose the same one and eight runs would agree eight times
  -- without having found anything independently. Support has to be earned.
  results <- sequence (parMapChunked 1
    (evolveOn cfg { cfgStepwise = False, cfgLinks = False } training holdout . StartFresh) seeds)
  regression <- if cfgStepwise cfg || cfgLinks cfg
    then sequence [ evolveOn cfg { cfgGenerations = 0, cfgPopulationSize = 11 } training holdout (StartFresh s) | s <- take 1 seeds ]
    else Right []
  let candidates = [(r, True) | r <- results] ++ [(r, False) | r <- regression]
      groups = groupByLaw (erBestSimplified . fst) probes (sortOn (score . fst) candidates)
  case groups of
    [] -> Left "consensus needs at least one run"
    ([] : _) -> Left "consensus needs at least one run"
    (((leader, _) : _) : _) -> Right Consensus
      { csRuns = length results
      , csTrainingSize = datasetSize training
      , csHoldoutSize = maybe 0 datasetSize holdout
      , csFindings = concatMap (finding (erBestSimplified leader)) groups
      , csTargetReached = erTargetReached leader
      }
  where
    score r
      | cfgDescriptionLength cfg =
          descriptionLength cfg { cfgLinearScaling = False } training (erBestSimplified r)
      | otherwise = fitTotal (indFitness (erBest r))
    outside = stretched 1.5 training
    probes = training : maybe [] pure outside

    finding _ [] = []
    finding leader members@((best, _) : _) =
      [ Finding
          { fnFormula = formula
          , fnSupport = length (filter snd members)
          , fnRegression = any (not . snd) members
          , fnFitness = score best
          , fnTrainingError = fitError (indFitness (erBest best))
          , fnHoldoutError = erHoldoutError best
          , fnConstantSpread = spreadOfConstants [erBestSimplified r | (r, True) <- members]
          , fnInvalidShare = undefinedShare training formula
          , fnInside = distance training leader formula
          , fnBeyond = fmap (\ds -> distance ds leader formula) outside
          , fnDecisive = decisive training leader formula
          } ]
      where formula = erBestSimplified best

    unit = let s = datasetTargetSpread training in if s > 0 then s else 1
    distance ds a b =
      sqrt (foldVec2 (\acc u v -> acc + (u - v) * (u - v)) 0 (predictions ds a) (predictions ds b)
              / fromIntegral (max 1 (datasetSize ds))) / unit

-- | Every input moved away from the middle of its range by a factor.
-- 'Nothing' if that leaves the range the engine can represent.
stretched :: Double -> Dataset -> Maybe Dataset
stretched factor ds = either (const Nothing) Just (mkDataset names (map move (datasetPoints ds)))
  where
    names = datasetVariables ds
    middles = [ (minimum vs + maximum vs) / 2
              | n <- names, let vs = 0 `orIfEmpty` [v | p <- datasetPoints ds, Just v <- [lookup n (dpInputs p)]] ]
    orIfEmpty d vs = if null vs then [d] else vs
    move p = ( [ m + factor * (maybe 0 id (lookup n (dpInputs p)) - m) | (n, m) <- zip names middles ], 0 )

-- | Collect items whose formulas are the same law, keeping order: groups by
-- first appearance, members by position.
groupByLaw :: (a -> Expr) -> [Dataset] -> [a] -> [[a]]
groupByLaw formulaOf probes = foldl place []
  where
    place groups item = case break (belongs item) groups of
      (before, home : after) -> before ++ (home ++ [item]) : after
      (_, [])                -> groups ++ [[item]]
    belongs item members = case members of
      (first : _) -> sameLaw probes (formulaOf first) (formulaOf item)
      []          -> False

-- | The same terms up to the values of their constants, or the same numbers
-- everywhere we look however they are written.
sameLaw :: [Dataset] -> Expr -> Expr -> Bool
sameLaw probes a b = skeleton a == skeleton b || all (\ds -> agreesOn 1.0e-6 ds a b) probes

-- | A formula's terms with every constant erased.
skeleton :: Expr -> [[(Expr, Double)]]
skeleton e = [ [(withConstants (map (const 0) (constantsOf f)) f, p) | (f, p) <- termFactors t] | t <- terms e ]

spreadOfConstants :: [Expr] -> Maybe Double
spreadOfConstants formulas = case map values formulas of
  lists@(first : _ : _)
    | all ((== length first) . length) lists ->
        Just (maximum (0 : [ range column | i <- [0 .. length first - 1]
                                          , let column = concatMap (take 1 . drop i) lists ]))
  _ -> Nothing
  where
    values e = concat [termCoefficient t : concatMap (constantsOf . fst) (termFactors t) | t <- terms e]
    range column =
      let size = maximum (map abs column)
      in if size == 0 then 0 else (maximum column - minimum column) / size

renderConsensusText :: Consensus -> [String]
renderConsensusText c =
  [ replicate 72 '-'
  , "Consensus of " ++ show (csRuns c) ++ " independent searches: "
      ++ show (length (csFindings c)) ++ " distinct law(s)"
  , ""
  ] ++ concatMap entry (zip [1 :: Int ..] (take shownLimit (csFindings c)))
    ++ [ "  ... and " ++ show hidden ++ " more, each ranked lower" | hidden > 0 ]
    ++ [ "", "Support is how often the search returned a law, not how likely the"
       , "law is to be true." ]
  where
    shownLimit = 6
    hidden = length (csFindings c) - shownLimit
    entry (i, f) =
      [ "  " ++ show i ++ ". " ++ pretty (fnFormula f)
      , "     support " ++ show (fnSupport f) ++ "/" ++ show (csRuns c)
          ++ (if fnRegression f then " and regression" else "")
          ++ "   training error " ++ fixed 6 (fnTrainingError f)
          ++ maybe "" (("   holdout error " ++) . fixed 6) (fnHoldoutError f)
          ++ "   size " ++ show (countNodes (fnFormula f)) ]
      ++ [ "     constants agree to within " ++ percent s ++ " across runs" | Just s <- [fnConstantSpread f] ]
      ++ [ "     differs from 1 by " ++ percent (fnInside f) ++ " on the data"
             ++ maybe "" (\b -> ", " ++ percent b ++ " beyond it") (fnBeyond f) | i > 1 ]
      ++ [ "     to tell them apart, measure at " ++ intercalate ", " [ n ++ " = " ++ showConstant v | (n, v) <- env ]
             ++ ": 1 predicts " ++ showConstant a ++ ", " ++ show i ++ " predicts " ++ showConstant b
         | i > 1, Just (env, a, b) <- [fnDecisive f] ]
      ++ [ "     undefined in ordinary arithmetic on " ++ percent (fnInvalidShare f) ++ " of rows"
         | fnInvalidShare f > 0 ]

    percent v
      | v >= 100 = "over 10000%"
      | otherwise = fixed (if v < 0.01 then 4 else 1) (100 * v) ++ "%"
    fixed places v = showFFloat (Just places) v ""

consensusJson :: Consensus -> JsonValue
consensusJson c = JObj
  [ ("mode", JStr "consensus")
  , ("runs", JInt (csRuns c))
  , ("training_size", JInt (csTrainingSize c))
  , ("holdout_size", JInt (csHoldoutSize c))
  , ("target_reached", JBool (csTargetReached c))
  , ("findings", JArr (map one (csFindings c)))
  ]
  where
    one f = JObj
      [ ("formula", JStr (pretty (fnFormula f)))
      , ("support", JInt (fnSupport f))
      , ("regression", JBool (fnRegression f))
      , ("size", JInt (countNodes (fnFormula f)))
      , ("fitness", JNum (fnFitness f))
      , ("training_error", JNum (fnTrainingError f))
      , ("holdout_error", maybe JNull JNum (fnHoldoutError f))
      , ("constant_spread", maybe JNull JNum (fnConstantSpread f))
      , ("invalid_share", JNum (fnInvalidShare f))
      , ("distance_on_data", JNum (fnInside f))
      , ("distance_beyond_data", maybe JNull JNum (fnBeyond f))
      ]
