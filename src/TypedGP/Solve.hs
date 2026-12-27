-- | Where the search meets the numerical solver.
--
--   * 'solveConstants' takes a formula evolution found and works out its
--     numbers: the additive terms get least-squares coefficients, the
--     constants inside them Levenberg-Marquardt, and terms that do not earn
--     their size are dropped. With 'cfgGrowTerms' it also tries adding one.
--   * 'stepwise' builds formulas with no evolution at all, by adding the most
--     useful simple term again and again. They are a rival for the evolved
--     formulas: evolution stops at the first good fit, and a good fit to a
--     cubic can be two sine waves.
--   * 'roundConstants' replaces @1.7000000002@ by @1.7@ where that is free.
--   * 'present' turns a member of the population into the formula it stands
--     for. Under linear scaling an individual @g@ is scored as
--     @a + b * g@ with @a@ and @b@ solved; the population stores @g@, and
--     this writes @a@ and @b@ back in.
--
-- Every rewrite here can change values slightly (see
-- "TypedGP.Canonical"), so nothing is adopted without being scored first.
module TypedGP.Solve
  ( solveConstants
  , stepwise
  , roundConstants
  , present
  , display
  ) where

import Data.List (sortOn)

import TypedGP.Canonical (Term (..), agreesOn, canonicalise, fromTerms, maxTerms, terms)
import TypedGP.Columns (predictions)
import TypedGP.Config (Config (..), ErrorMetric (..))
import TypedGP.Data.Dataset
  (Dataset, datasetSize, datasetTargetSpread, datasetTargets, datasetVariables)
import TypedGP.Expr (Expr (..), countNodes, depth, hasBinder, mapChildren)
import TypedGP.Fitness
  (Fitness (..), evaluateFitness, huberThresholdFor, scaledPredictions, scalingLine)
import TypedGP.LeastSquares
  ( Line (..)
  , LinearFit (..)
  , SeparableFit (..)
  , fitLinearWeighted
  , fitSeparable
  , withinCancellation
  )
import TypedGP.LocalSearch (constantsOf, withConstants)
import TypedGP.Simplify (simplify)
import TypedGP.Vector (Vec, dot, foldVec, foldVec2, mapVec, size, zipVec)

-- | The formula an individual stands for, ready to show to a person.
present :: Config -> Dataset -> Expr -> Expr
present cfg ds expr
  | cfgCleanResult cfg = explicit ds (wholeNumbers ds shown)
  | otherwise = shown
  where shown = presented cfg ds expr

-- | Write down what the protected operators actually compute.
--
-- 'Log' and 'Sqrt' take the magnitude of their argument, and print as @log@
-- and @sqrt@. On rows where the argument is negative the printed formula is
-- therefore undefined, although the fit was computed without trouble. Adding
-- the @abs@ where these data need it changes no value and makes the formula
-- true as written.
explicit :: Dataset -> Expr -> Expr
explicit ds expr
  | hasBinder expr = expr
  | otherwise = go expr
  where
    go e = case mapChildren go e of
      Log a  -> Log (magnitude a)
      Sqrt a -> Sqrt (magnitude a)
      other  -> other
    magnitude a
      | foldVec min 0 (predictions ds a) < 0 = Abs a
      | otherwise = a

-- | Constants that are whole numbers up to rounding error, as whole numbers.
wholeNumbers :: Dataset -> Expr -> Expr
wholeNumbers ds shown
  | agreesOn 1.0e-9 ds shown whole = whole
  | otherwise = shown
  where
    whole = simplify (withConstants (map snap (constantsOf shown)) shown)
    snap c
      | abs c < 1.0e9, abs (c - nearest) <= 1.0e-10 * abs nearest = nearest
      | otherwise = c
      where nearest = fromIntegral (round (max (-1.0e9) (min 1.0e9 c)) :: Int)

presented :: Config -> Dataset -> Expr -> Expr
presented cfg ds expr
  | cfgCanonicalResult cfg
  -- Two nodes of slack: 3*x*x - 2*x + 7 is one operation longer than
  -- 3 * ((x - 0.6667) * x) + 7 and worth it.
  , countNodes tidy <= countNodes written + 2
  , agreesOn 1.0e-9 ds written tidy = tidy
  | otherwise = written
  where
    tidy = simplify (canonicalise written)

    written
      | not (cfgLinearScaling cfg) = simplify expr
      | otherwise = case scalingLine cfg ds expr of
          Line a b
            | b == 0    -> Const a
            -- An intercept that is rounding error is not part of the law.
            | agreesOn 1.0e-7 ds (offset a scaled) scaled -> simplify scaled
            | otherwise -> simplify (offset a scaled)
            where scaled = times b expr

-- | 'present', with constants that are whole numbers up to rounding error
-- written as whole numbers. For progress lines, where solving has produced a
-- coefficient of 0.9999999999999998 and the full 'roundConstants' would cost
-- more than the line is worth.
display :: Config -> Dataset -> Expr -> Expr
display cfg ds expr
  | cfgLinearScaling cfg = wholeNumbers ds shown
  | otherwise = shown
  where shown = present cfg ds expr

offset :: Double -> Expr -> Expr
offset a e
  | a == 0    = e
  | otherwise = Add e (Const a)

times :: Double -> Expr -> Expr
times c expr = case expr of
  _ | c == 1        -> expr
  Div (Const k) d   -> Div (Const (c * k)) d
  _                 -> Mul (Const c) expr

-- | The best-scoring version of a formula the solver can find, or the
-- formula itself if nothing scores better. Never worse, by construction.
--
-- The integer is the budget of nonlinear steps.
solveConstants :: Config -> Int -> Dataset -> Expr -> Expr
solveConstants cfg steps ds expr = pickBest cfg ds expr (concatMap versions models)
  where
    models = case fitTerms cfg steps ds expr (basisOf expr) of
      Nothing -> []
      Just fitted
        | cfgGrowTerms cfg ->
            fitted : [ m | extra <- missingTerms ds fitted
                         , Just m <- [fitTerms cfg steps ds expr (map snd (modelTerms fitted) ++ [extra])] ]
        | otherwise -> [fitted]
    versions m = [ assemble cfg v | v <- [m, prune cfg ds m], sound cfg ds v ]

-- | The best by total fitness among some candidates that respect the depth
-- limit, the original winning ties.
pickBest :: Config -> Dataset -> Expr -> [Expr] -> Expr
pickBest cfg ds original candidates =
  fst (foldl better (scored original)
        (map scored (filter ((<= cfgMaxDepth cfg) . depth) candidates)))
  where
    scored e = (e, fitTotal (evaluateFitness cfg ds e))
    better a b = if snd b < snd a then b else a

-- | A formula as a regression: @intercept + sum (coefficient * term)@.
data Model = Model
  { modelIntercept :: !Double
  , modelTerms :: [(Double, Expr)]
  , modelWeights :: !(Maybe Vec)
    -- ^ Row weights the coefficients were fitted under. 'Nothing' for
    -- ordinary least squares.
  }

-- | The additive terms of a formula, stripped of their coefficients.
basisOf :: Expr -> [Expr]
basisOf expr = [fromTerms [Term 1 fs] | Term _ fs <- terms expr, not (null fs)]

-- | Fit coefficients and inner constants. 'Nothing' if there is nothing to
-- fit or too little data to fit it with: three rows per coefficient at the
-- least, below which a regression describes the sample and nothing else.
--
-- For the robust metrics this is iteratively reweighted: a row far from the
-- current formula counts for less in the next fit. The first weights come
-- from the formula as evolution left it.
fitTerms :: Config -> Int -> Dataset -> Expr -> [Expr] -> Maybe Model
fitTerms cfg steps ds current basis
  | null basis || length basis > maxTerms = Nothing
  | 3 * (length basis + 1) > datasetSize ds = Nothing
  | otherwise = Just $ case robustWeights cfg ds of
      Nothing -> fst (fitWith Nothing basis)
      Just weigh ->
        let begin = weigh (zipVec (-) target (scaledPredictions cfg ds current))
            go :: Int -> Vec -> [Expr] -> Model
            go k w es =
              let (model, residual) = fitWith (Just w) es
              in if k <= 1 then model else go (k - 1) (weigh residual) (map snd (modelTerms model))
        in go 6 begin basis
  where
    target = datasetTargets ds

    fitWith weights es =
      let fit = fitSeparable honest weights steps (map (predictions ds) . rebuild es)
                  target (concatMap constantsOf es)
          linear = sfLinear fit
          solved = rebuild es (sfParameters fit)
          model = Model (lfIntercept linear) (zip (lfCoefficients linear) solved) weights
      in (model, residualOf ds model)

    honest columns fit =
      withinCancellation (cfgMaxCancellation cfg) target columns (lfCoefficients fit)

    rebuild [] _ = []
    rebuild (b : bs) qs =
      let (mine, rest) = splitAt (length (constantsOf b)) qs
      in withConstants mine b : rebuild bs rest

residualOf :: Dataset -> Model -> Vec
residualOf ds (Model a weighted _) =
  foldl (\r (c, e) -> if c == 0 then r else zipVec (\u v -> u - c * v) r (predictions ds e))
    (mapVec (subtract a) (datasetTargets ds)) weighted

-- | How a residual turns into a weight, for the metrics where it does.
robustWeights :: Config -> Dataset -> Maybe (Vec -> Vec)
robustWeights cfg ds = case cfgErrorMetric cfg of
  RMSE    -> Nothing
  MSE     -> Nothing
  MAE     -> Just (mapVec (\r -> 1 / max tiny (abs r)))
  Huber _ -> Just (mapVec (\r -> if abs r <= bend then 1 else bend / abs r))
  where
    tiny = max 1.0e-300 (1.0e-6 * datasetTargetSpread ds)
    bend = huberThresholdFor (cfgErrorMetric cfg) ds

sound :: Config -> Dataset -> Model -> Bool
sound cfg ds model =
  withinCancellation (cfgMaxCancellation cfg) (datasetTargets ds)
    (map (predictions ds . snd) (modelTerms model)) (map fst (modelTerms model))

-- | Under linear scaling the outer intercept and slope are free, so the
-- formula is stored without them.
assemble :: Config -> Model -> Expr
assemble cfg (Model a weighted _) = case [(c, e) | (c, e) <- weighted, c /= 0] of
  [] -> Const a
  used@((lead, _) : _)
    | cfgLinearScaling cfg -> balanced [times (c / lead) e | (c, e) <- used]
    | otherwise            -> offset a (balanced [times c e | (c, e) <- used])

-- | Backward elimination: drop the term whose removal scores best, for as
-- long as that is no worse than keeping it.
prune :: Config -> Dataset -> Model -> Model
prune cfg ds = go
  where
    score = fitTotal . evaluateFitness cfg ds . assemble cfg

    go model
      | length (modelTerms model) < 2 = model
      | otherwise = case sortOn fst [(score m, m) | m <- map (without model) indices, sound cfg ds m] of
          ((best, smaller) : _) | best <= score model -> go smaller
          _ -> model
      where indices = [0 .. length (modelTerms model) - 1]

    without model i =
      let es = [e | (j, (_, e)) <- zip [0 ..] (modelTerms model), j /= i]
          fit = fitLinearWeighted (modelWeights model) (map (predictions ds) es) (datasetTargets ds)
      in model { modelIntercept = lfIntercept fit, modelTerms = zip (lfCoefficients fit) es }

-- | The two simple terms that best explain what a model leaves over.
--
-- A search that only ever scores whole formulas can sit for a long time on
-- @2x^2 + exp(-x)@ without trying the missing @sin(y)@. But the error left
-- behind /is/ @sin(y)@, and it can simply be compared against a list. The
-- constants in the list are starting points for the solver, not final.
missingTerms :: Dataset -> Model -> [Expr]
missingTerms ds model = map snd (take 2 (sortOn (negate . fst) ranked))
  where
    present' = map snd (modelTerms model)
    -- Under a robust metric an outlier's residual is the one thing not worth
    -- explaining, so the weights apply here as well.
    residual = maybe id (zipVec (*)) (modelWeights model) (residualOf ds model)
    ranked = [ (s, e) | (s, e) <- tried, s * s > chance, e `notElem` present' ]
    tried = plain ++ concatMap (wavesIn ds residual) (datasetVariables ds)
    chance = luck ds model (length tried)
    plain = [ (abs (correlation residual (predictions ds e)), e) | e <- vocabulary ds ]

-- | How good a match to a model's residual can be by accident.
--
-- Compare enough candidates with pure noise and one will match. The best
-- squared correlation among this many tries exceeds the level returned by
-- luck one time in a hundred (Bonferroni, two degrees of freedom, and as many
-- rows as the model has not already used up).
luck :: Dataset -> Model -> Int -> Double
luck ds model tries = 2 * log (100 * fromIntegral (max 1 tries))
  / fromIntegral (max 1 (datasetSize ds - 2 * length (modelTerms model) - 1))

-- | Every formula met while building one up by regression, twice: once from
-- the whole list of simple terms, once from powers, products and quotients
-- only. The second is there because a wave or an exponential, having constants
-- of its own to adjust, usually wins the first step even on a polynomial.
--
-- At each step every candidate is fitted together with the terms already
-- chosen, and the best joint fit wins if it beats luck. Comparing a candidate
-- with the residual alone would not do: once x is in the model, what x^3 still
-- has to offer is only its part that x does not cover, and next to that the
-- raw x^3 looks unrelated.
stepwise :: Config -> Int -> Dataset -> [Expr]
stepwise cfg steps ds = filter ((<= cfgMaxDepth cfg) . depth)
  (climb limit (vocabulary ds) True blank ++ climb limit algebraic False blank)
  where
    limit = 10 :: Int
    names = map Var (datasetVariables ds)
    target = datasetTargets ds
    blank = Model (foldVec (+) 0 target / fromIntegral (max 1 (size target))) [] Nothing
    algebraic = names ++ [Mul v v | v <- names] ++ [Mul v (Mul v v) | v <- names]
                  ++ [Div (Const 1) v | v <- names]
                  ++ [e | (i, v) <- numbered, (j, w) <- numbered, i /= j
                        , e <- Div v w : [Mul v w | i < j]]
    numbered = zip [0 :: Int ..] names

    climb k list waves model
      | k <= 0 = []
      | sqrt (dot left left) <= 1.0e-9 * sqrt (dot target target) = []
      | otherwise = case sortOn fst (map joint candidates) of
          (squares, extra) : _
            | squares < (1 - luck ds model (length candidates)) * squaresOf chosen
            , Just fitted <- fitTerms cfg steps ds (assemble cfg model) (chosen ++ [extra])
            , next <- prune cfg ds fitted
            , sound cfg ds next
            , map snd (modelTerms next) /= chosen ->
                assemble cfg next : climb (k - 1) list waves next
          _ -> []
      where
        left = residualOf ds model
        chosen = map snd (modelTerms model)
        -- Any chosen term may be multiplied by an input, which is how
        -- higher powers come within reach.
        candidates = filter (`notElem` chosen) (list ++ [plainTerm (Mul e v) | e <- chosen, v <- names])
          ++ [ e | waves, name <- datasetVariables ds, (_, e) <- wavesIn ds (weigh left) name ]
        weigh = maybe id (zipVec (*)) (modelWeights model)
        joint e = (squaresOf (chosen ++ [e]), e)
        squaresOf es = lfSumSquares
          (fitLinearWeighted (modelWeights model) (map (predictions ds) es) target)

    plainTerm e = case basisOf e of
      [single] -> single
      _        -> e

-- | The non-periodic part of the list. Rates are set from each input's own
-- spread, so that an input measured in thousands does not overflow @exp@.
vocabulary :: Dataset -> [Expr]
vocabulary ds = concatMap single names ++ pairs (map Var names)
  where
    names = datasetVariables ds
    single name =
      let v = Var name
          rate = 1 / positive (spreadOf (predictions ds v))
      in [ v, Mul v v, Mul v (Mul v v), Div (Const 1) v
         , Exp (Mul (Const rate) v), Exp (Mul (Const (negate rate)) v)
         , Log v, Sqrt v, Abs v, Tanh (Mul (Const rate) v) ]
    pairs (v : rest) = [Mul v w | w <- rest] ++ [Div v w | w <- rest]
                         ++ [Div w v | w <- rest] ++ pairs rest
    pairs [] = []

-- | One candidate wave per frequency, with the phase worked out.
--
-- A sine and a cosine of one frequency are nearly uncorrelated, so how well
-- each matches gives both the strength of the best wave and its phase. The
-- grid is spaced at half a cycle over the input's range, close enough for
-- the solver to reach any frequency in between.
wavesIn :: Dataset -> Vec -> String -> [(Double, Expr)]
wavesIn ds residual name =
  [ (sqrt (s * s + c * c), form w (atan2 c s))
  | w <- 1 : [pi * fromIntegral k / positive range | k <- [1 .. 16 :: Int]]
  , let s = matching (sin . (* w))
        c = matching (cos . (* w)) ]
  where
    column = predictions ds (Var name)
    range = foldVec max (-1 / 0) column - foldVec min (1 / 0) column
    matching f = correlation residual (mapVec f column)
    form w phase
      | abs phase < 0.05 = Sin inner
      | otherwise        = Sin (Add inner (Const phase))
      where inner = if w == 1 then Var name else Mul (Const w) (Var name)

positive :: Double -> Double
positive v = if v > 0 && not (isInfinite v) then v else 1

spreadOf :: Vec -> Double
spreadOf v = sqrt (foldVec (\acc u -> acc + (u - m) * (u - m)) 0 v / n)
  where
    n = fromIntegral (max 1 (size v))
    m = foldVec (+) 0 v / n

-- | Correlation; 0 where either side does not vary.
correlation :: Vec -> Vec -> Double
correlation u v
  | scale > 0, usable r = r
  | otherwise = 0
  where
    n = fromIntegral (max 1 (size u))
    mu = foldVec (+) 0 u / n
    mv = foldVec (+) 0 v / n
    scale = sqrt (centredDot u mu u mu * centredDot v mv v mv)
    r = centredDot u mu v mv / scale
    centredDot a ma b mb = foldVec2 (\acc x y -> acc + (x - ma) * (y - mb)) 0 a b
    usable x = not (isNaN x || isInfinite x)

-- | Replace each constant by the roundest number that does not hurt.
--
-- \"Does not hurt\" is strict: the error may rise by a ten-millionth of the
-- targets' spread. On exact data that turns @1.7000000002@ into @1.7@ and
-- @x ^ 1@ into @x@; on noisy data nothing qualifies, which is right, because
-- there the digits are estimates and not typing errors.
roundConstants :: Config -> Dataset -> Expr -> Expr
roundConstants cfg ds expr = pickBest cfg ds rounded [simplify (canonicalise rounded)]
  where
    rounded = withConstants (go [] (constantsOf expr)) expr

    go done [] = done
    go done (c : rest) = case filter (harmless . attempt) (rounder c) of
      (nicer : _) -> go (done ++ [nicer]) rest
      []          -> go (done ++ [c]) rest
      where attempt v = withConstants (done ++ v : rest) expr

    rounder c = [r | r <- 0 : [significant digits c | digits <- [1 .. 5 :: Int]], r /= c]

    harmless e = errorOn e <= limit
    errorOn = fitError . evaluateFitness cfg ds
    limit = errorOn expr + case cfgErrorMetric cfg of
      RMSE -> slack
      MAE  -> slack
      _    -> slack * slack
    slack = 1.0e-7 * datasetTargetSpread ds

significant :: Int -> Double -> Double
significant digits c
  | c == 0 = 0
  | places >= 0 = fromIntegral (round (c * 10 ^ places) :: Integer) / 10 ^ places
  | otherwise = fromIntegral (round (c / 10 ^ negate places) :: Integer) * 10 ^ negate places
  where
    places = digits - 1 - floor (logBase 10 (abs c)) :: Int

-- | A sum as a balanced tree, so that eight terms cost three levels of
-- depth rather than seven.
balanced :: [Expr] -> Expr
balanced es = case es of
  []  -> Const 0
  [e] -> e
  _   -> let (a, b) = splitAt (length es `div` 2) es in Add (balanced a) (balanced b)
