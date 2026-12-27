-- | How far can a result be trusted? The whole search, repeated under changed
-- conditions.
--
-- The holdout error of one search says how well one formula predicts rows like
-- those it was fitted to. It does not say whether the /form/ of the law would
-- have come out the same from other data, or whether it holds outside the
-- measured range. Both are measured here by running the search again: on other
-- rows, on rows drawn with repetition, on noisier targets, and without the
-- rows at either end of every input.
--
-- What comes back most often is not thereby true. A method that always makes
-- the same mistake agrees with itself perfectly.
module TypedGP.Study
  ( Study (..)
  , Check (..)
  , Trial (..)
  , study
  , renderStudy
  , stability
    -- * Nested cross-validation
  , Nested (..)
  , nestedCrossValidation
  , renderNested
  ) where

import Data.List (intercalate, sort, sortOn)
import Numeric (showFFloat, showGFloat)

import TypedGP.Canonical (canonicalise)
import TypedGP.Columns (predictions)
import TypedGP.Compare (Versus (..), versus)
import TypedGP.Config (Config (..), ErrorMetric (..), describeConfig)
import TypedGP.Consensus (Consensus (..), Finding (..), consensus, sameLaw)
import TypedGP.Constants (ConstantReport (..), Estimate (..), analyseConstants)
import TypedGP.Data.Dataset
import TypedGP.Evolution (EvolutionResult (..), StartPoint (..), evolveOn)
import TypedGP.Expr (Expr (..), VarName, countNodes)
import TypedGP.Family (familyName, familyOf)
import TypedGP.Fitness (errorOf, undefinedShare)
import TypedGP.Identify (identify, renderIdentified)
import TypedGP.LeastSquares (LinearFit (..), fitLinear)
import TypedGP.Parallel (parMapChunked)
import TypedGP.Pretty (pretty, showConstant)
import TypedGP.Random (Seed, nextGaussian, splitSeed)
import TypedGP.Symmetry (renderSymmetry, symmetries)
import TypedGP.Vector (toList)

-- | One repetition of the search.
data Trial = Trial
  { trLaw :: !Expr
  , trSame :: !Bool
    -- ^ The same terms as the leading law, whatever the constants.
  , trError :: !(Maybe Double)
    -- ^ On rows this repetition did not see, as a share of the targets' spread.
  } deriving (Eq, Show)

data Check = Check
  { ckName :: !String
  , ckMeaning :: !String
  , ckTrials :: ![Trial]
  } deriving (Eq, Show)

data Study = Study
  { stLaw :: !Expr
  , stTraining :: !Dataset
  , stHoldout :: !Dataset
  , stConsensus :: !Consensus
  , stConstants :: !(Maybe ConstantReport)
  , stChecks :: ![Check]
  , stAmplification :: ![(VarName, Double)]
    -- ^ How far the prediction moves, as a share of the spread, when an input
    -- moves by 1% of its own.
  , stBaselines :: ![(String, Double, Double)]
    -- ^ Training and holdout error of ordinary regressions.
  , stRival :: !(Maybe Versus)
    -- ^ The best other law.
  } deriving (Eq, Show)

study :: Config -> Dataset -> Dataset -> Seed -> Either String Study
study cfg training holdout seed0 = do
  agreed <- consensus cfg training (Just holdout) (take 6 seeds)
  leader <- case csFindings agreed of
    (f : _) -> Right (fnFormula f)
    [] -> Left "no law was found"
  let trial (part, unseen, s) = do
        r <- evolveOn cfg part Nothing (StartFresh s)
        let law = erBestSimplified r
        let t = Trial law (sameLaw [training] leader law) (fmap (relative law) unseen)
        t `seq` Right t
      check name meaning cases = Check name meaning <$> sequence (parMapChunked 1 trial cases)
      residual = errorOf RMSE training leader
      noise = max residual (0.01 * datasetTargetSpread training)
  checks <- sequence
    [ check "other rows" "repeated cross-validation: 3 times 4 folds"
        (zipWith (\s (a, b) -> (a, Just b, s)) (drop 10 seeds)
          (concat [ fst (kFoldSplits 4 s training) | s <- take 3 (drop 40 seeds) ]))
    , check "resampled rows" "rows drawn with repetition"
        [ (fst (resampleDataset s training), Nothing, s) | s <- take 6 (drop 50 seeds) ]
    , check "more noise" ("targets with added noise of " ++ number noise)
        [ (noisier noise s training, Nothing, s) | s <- take 6 (drop 60 seeds) ]
    , check "outside the range" "fitted without the highest or lowest fifth of an input, tested there"
        [ (inside, Just outer, s) | (s, (inside, outer)) <- zip (drop 70 seeds) (concatMap (ends training) (take 3 (datasetVariables training))) ]
    ]
  Right Study
    { stLaw = leader
    , stTraining = training
    , stHoldout = holdout
    , stConsensus = agreed
    , stConstants = analyseConstants training leader
    , stChecks = checks
    , stAmplification = [ (v, moved v leader) | v <- datasetVariables training ]
    , stBaselines = baselines training holdout
    , stRival = case drop 1 (csFindings agreed) of
        (f : _) -> Just (versus cfg training (Just holdout) leader (fnFormula f))
        [] -> Nothing
    }
  where
    seeds = endless seed0
    endless s = let (a, b) = splitSeed s in a : endless b
    unit = max 1.0e-300 (datasetTargetSpread training)
    relative law ds = errorOf RMSE ds law / unit
    moved v law =
      let column = [ x | p <- datasetPoints training, Just x <- [lookup v (dpInputs p)] ]
          h = 0.01 * deviation column
          shifted = withPoints training [ p { dpInputs = [ (n, if n == v then x + h else x) | (n, x) <- dpInputs p ] } | p <- datasetPoints training ]
          ds = zipWith (-) (toList (predictions shifted law)) (toList (predictions training law))
      in sqrt (sum (map (\d -> d * d) ds) / fromIntegral (max 1 (length ds))) / unit

noisier :: Double -> Seed -> Dataset -> Dataset
noisier sigma s0 ds = withPoints ds (go s0 (datasetPoints ds))
  where
    go _ [] = []
    go s (p : ps) = let (e, s') = nextGaussian s in p { dpTarget = dpTarget p + sigma * e } : go s' ps

-- | Without the top fifth, and without the bottom fifth. The first of each pair
-- is what remains.
ends :: Dataset -> VarName -> [(Dataset, Dataset)]
ends ds v = [ (withPoints ds inside, withPoints ds outside)
            | keep <- [(<= high), (>= low)]
            , let inside = filter (keep . value) points
            , let outside = filter (not . keep . value) points
            , length outside >= 3, length inside >= 10 ]
  where
    points = datasetPoints ds
    value p = maybe 0 id (lookup v (dpInputs p))
    ordered = sort (map value points)
    at q = case drop (floor (q * fromIntegral (length ordered) :: Double)) ordered of { (x : _) -> x; [] -> 0 }
    high = at 0.8
    low = at 0.2

deviation :: [Double] -> Double
deviation xs = let n = fromIntegral (max 1 (length xs)); m = sum xs / n in sqrt (sum [ (x - m) * (x - m) | x <- xs ] / n)

-- | The share of all repetitions that came back with the same form.
stability :: Study -> Double
stability s = fromIntegral (length (filter trSame trials)) / fromIntegral (max 1 (length trials))
  where trials = concatMap ckTrials (stChecks s)

-- | What can be had without any search.
baselines :: Dataset -> Dataset -> [(String, Double, Double)]
baselines training holdout =
  [ (name, errorOf RMSE training e, errorOf RMSE holdout e)
  | (name, cols) <- [("mean", []), ("linear regression", linear), ("quadratic regression", linear ++ squares)]
  , 2 * length cols < datasetSize training
  , let fit = fitLinear [ predictions training c | c <- cols ] (datasetTargets training)
  , let e = foldl (\acc (k, c) -> Add acc (Mul (Const k) c)) (Const (lfIntercept fit)) (zip (lfCoefficients fit) cols) ]
  where
    names = datasetVariables training
    linear = map Var names
    squares = [ Mul (Var a) (Var b) | (i, a) <- zip [0 :: Int ..] names, b <- drop i names ]

-- | The report, in Markdown.
renderStudy :: Config -> Study -> [String]
renderStudy cfg s =
  [ "# What the data say", ""
  , "## The law", ""
  , "    " ++ pretty law, ""
  , "- In canonical form: `" ++ pretty (canonicalise law) ++ "`"
  , "- Kind: " ++ familyName (familyOf law)
  , "- Size: " ++ show (countNodes law) ++ " symbols"
  , "- Fitted to " ++ show (datasetSize training) ++ " rows; " ++ show (datasetSize (stHoldout s)) ++ " more were kept back."
  , "", "## Its constants", "" ]
  ++ constantLines
  ++ (case identify training law of
        Nothing -> []
        Just r -> [ "", "Can these rows determine them? Each constant was moved while the others were fitted again:", "", "```" ] ++ renderIdentified r ++ [ "```" ])
  ++ (case symmetries training plain of
        [] -> []
        found -> [ "", "## What leaves it unchanged", "" ] ++ [ "- " ++ renderSymmetry x | x <- found ]
                 ++ [ "", "Checked at the measured points for `" ++ pretty plain ++ "`, not proved." ])
  ++ [ "", "## How well it predicts", ""
     , "| | training error | error on rows kept back |", "|---|---:|---:|"
     , "| this law | " ++ number (rmse training law) ++ " | " ++ number (rmse (stHoldout s) law) ++ " |" ]
  ++ [ "| " ++ n ++ " | " ++ number a ++ " | " ++ number b ++ " |" | (n, a, b) <- stBaselines s ]
  ++ [ "", "Errors are root mean squares, in the units of the target, whose spread is " ++ number (datasetTargetSpread training) ++ "." ]
  ++ [ "", "## Does it come back?", ""
     , "The whole search was repeated under changed conditions.", ""
     , "| changed | how | same form | median error on unseen rows |", "|---|---|---:|---:|"
     , "| the random seed | without the regression shortcuts | " ++ show support ++ " of " ++ show (csRuns agreed) ++ " | |" ]
  ++ [ "| " ++ ckName c ++ " | " ++ ckMeaning c ++ " | " ++ show (length (filter trSame (ckTrials c))) ++ " of " ++ show (length (ckTrials c))
         ++ " | " ++ medianError c ++ " |" | c <- stChecks s ]
  ++ [ "", "Errors here are shares of the target's spread.", "", verdict, ""
     , "This is agreement of the method with itself, not the probability that the law is true."
     , "For comparison, on 66 noisy tables with a known law, results in this range had the right form " ++ record ++ "." ]
  ++ [ "", "## Other laws that fit", "" ] ++ alternatives
  ++ [ "", "## Where it holds", "" ]
  ++ [ "- Measured for " ++ v ++ " from " ++ showConstant (minimum xs) ++ " to " ++ showConstant (maximum xs) ++ ". Beyond that it is a guess."
     | v <- datasetVariables training, let xs = [ x | p <- datasetPoints training, Just x <- [lookup v (dpInputs p)] ], not (null xs) ]
  ++ [ if undefinedOn > 0 then "- **Undefined in ordinary arithmetic on " ++ percent undefinedOn ++ " of the rows.**"
       else "- Defined in ordinary arithmetic on every row." ]
  ++ [ "- An error of 1% of its spread in " ++ v ++ " moves the prediction by " ++ percent a ++ " of the target's spread."
     | (v, a) <- stAmplification s ]
  ++ [ "", "## Settings", "", "```" ] ++ describeConfig cfg ++ [ "```" ]
  where
    law = stLaw s
    plain = maybe law crSimplest (stConstants s)
    training = stTraining s
    agreed = stConsensus s
    rmse ds = errorOf RMSE ds
    undefinedOn = undefinedShare training law
    support = case csFindings agreed of { (f : _) -> fnSupport f; [] -> 0 }
    constantLines = case stConstants s of
      Nothing -> ["The fit leaves nothing to estimate them from: it is exact, or there are no free constants, or too few rows."]
      Just r ->
        [ "| value | 95% interval |", "|---:|---|" ]
        ++ [ "| " ++ number (esValue e) ++ " | " ++ maybe "not determined by these data" (const (number (esLow e) ++ " to " ++ number (esHigh e))) (esError e) ++ " |"
           | e <- crEstimates r ]
        ++ [ "", "In the order they appear in `" ++ pretty (crFormula r) ++ "`. The intervals assume that the form is right." ]
        ++ [ "Simpler values fit as well: `" ++ pretty (crSimplest r) ++ "`. That is a suggestion; the law above was not changed."
           | crSimplest r /= crFormula r ]
    medianError c = case sort [ e | Just e <- map trError (ckTrials c) ] of
      [] -> ""
      es -> maybe "" percent (lookup (length es `div` 2) (zip [0 ..] es))
    share = stability s
    -- Measured with typedgp-bench --calibrate; see docs/STRUCTURAL_DISCOVERY_REPORT.md.
    record | share >= 0.9 = "21 times out of 23"
           | share >= 0.5 = "8 times out of 9"
           | otherwise    = "12 times out of 34"
    verdict
      | share >= 0.9 = "**The form is stable**: it came back in " ++ percent share ++ " of the repetitions."
      | share >= 0.5 = "**The form is fairly stable**: it came back in " ++ percent share ++ " of the repetitions. Look at the alternatives."
      | otherwise = "**The form is not settled by these data**: it came back in only " ++ percent share ++ " of the repetitions. Use it to predict, not to explain."
    alternatives = case drop 1 (csFindings agreed) of
      [] -> ["No search returned another one."]
      fs -> [ "| law | training error | error on rows kept back | found by |", "|---|---:|---:|---|" ]
        ++ [ "| `" ++ pretty (fnFormula f) ++ "` | " ++ number (rmse training (fnFormula f)) ++ " | " ++ number (rmse (stHoldout s) (fnFormula f))
               ++ " | " ++ intercalate " and " ([ show (fnSupport f) ++ " of " ++ show (csRuns agreed) ++ " searches" | fnSupport f > 0 ] ++ [ "regression" | fnRegression f ]) ++ " |"
           | f <- take 5 fs ]
        ++ maybe [] reasons (stRival s)
    reasons v =
      [ ""
      , "Why the first is preferred to the next: weighing misfit against size, the data favour it by "
          ++ odds (vsEvidence v) ++ "." ]
      ++ [ "That is too little to choose. Treat both as open." | abs (vsEvidence v) < 3 ]
      ++ [ "To tell them apart, measure at " ++ intercalate ", " [ n ++ " = " ++ showConstant x | (n, x) <- place ]
             ++ ": the first predicts " ++ showConstant a ++ ", the next " ++ showConstant b ++ "."
         | Just (place, a, b) <- [vsDecisive v] ]
    odds x | x > 20 = "more than a hundred million to one"
           | otherwise = "about " ++ showFFloat (Just (if x < 2 then 1 else 0)) (exp x) "" ++ " to one"

-- | Which settings to use is a choice as well, and the error of the best of
-- several is too low for the same reason that a training error is. So the choice
-- is made inside every fold, on that fold's training rows only.
data Nested = Nested
  { neFolds :: ![(String, Expr, Double)]
    -- ^ The settings chosen, the law, and its error on the outer fold as a
    -- share of the targets' spread.
  , neInner :: ![Double]
    -- ^ What the inner folds promised.
  } deriving (Eq, Show)

nestedCrossValidation :: [(String, Config)] -> Int -> Int -> Dataset -> Seed -> Either String Nested
nestedCrossValidation choices outer inner ds s0
  | null choices = Left "nested cross-validation needs settings to choose between"
  | datasetSize ds < 4 * outer = Left "too few rows for nested cross-validation"
  | otherwise = do
      results <- mapM fold (fst (kFoldSplits outer s0 ds))
      Right (Nested (map fst results) (map snd results))
  where
    unit = max 1.0e-300 (datasetTargetSpread ds)
    fold (training, unseen) = do
      scores <- mapM (promise training) choices
      case sortOn fst (zip scores choices) of
        ((p, (name, cfg)) : _) -> do
          law <- found cfg training
          Right ((name, law, errorOf RMSE unseen law / unit), p)
        [] -> Left "nothing to choose from"
    promise training (_, cfg) = do
      errors <- mapM (\(a, b) -> fmap (\law -> errorOf RMSE b law / unit) (found cfg a)) (fst (kFoldSplits inner s0 training))
      Right (sum errors / fromIntegral (max 1 (length errors)))
    found cfg part = erBestSimplified <$> evolveOn cfg part Nothing (StartFresh s0)

renderNested :: Nested -> [String]
renderNested n =
  [ "Nested cross-validation: settings chosen inside every fold.", "" ]
  ++ [ "  fold " ++ show i ++ "  " ++ name ++ replicate (10 - length name) ' ' ++ " error " ++ percent e ++ "  " ++ pretty law
     | (i, (name, law, e)) <- zip [1 :: Int ..] (neFolds n) ]
  ++ [ "", "  error on unseen rows    " ++ percent (mean [ e | (_, _, e) <- neFolds n ]) ++ " of the target's spread"
     , "  promised by the choice  " ++ percent (mean (neInner n)) ]
  where mean xs = sum xs / fromIntegral (max 1 (length xs))

number, percent :: Double -> String
number x = showGFloat (Just 5) x ""
percent x = showFFloat (Just (if x < 0.001 && x > 0 then 4 else if x < 0.1 then 2 else 0)) (100 * x) "%"
