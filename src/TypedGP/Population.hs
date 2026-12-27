{-# LANGUAGE BangPatterns #-}
{-# LANGUAGE CPP #-}

-- | The population type and one generational replacement step.
--
-- This is where fitness evaluation, selection and the genetic operators
-- meet. "TypedGP.Evolution" is then just a loop over 'nextGeneration' plus
-- bookkeeping — keeping the two apart means the breeding policy can change
-- without touching the loop, and the loop's termination logic can change
-- without touching breeding.
module TypedGP.Population
  ( -- * Types
    Individual (..)
  , Population
  , populationIndividuals
  , populationSize

    -- * Construction
  , initPopulation
  , populationFromExprs
  , populationFromAged
  , evaluateExprs
  , evaluateAged

    -- * Queries
  , scoredPopulation
  , bestIndividual
  , meanFitness
  , meanSize

    -- * Multi-objective views
  , objectivesOf
  , populationObjectives
  , rankingKeys
  , paretoFront

    -- * Generational step
  , nextGeneration
  , distinctByScore
  , polishElite
  , simplifyIndividual
  , refineIndividual
  ) where

-- See the note in TypedGP.Fitness for why foldl' is conditional.
#if !MIN_VERSION_base(4,20,0)
import Data.List (foldl', nub, sort, sortOn)
#else
import Data.List (nub, sort, sortOn)
#endif

import TypedGP.Config (Config (..), SelectionStrategy (..), Solver (..))
import TypedGP.Data.Dataset (Dataset, datasetTargets)
import TypedGP.Columns (predictions)
import TypedGP.Expr (Expr (..), countNodes, depth, flatten, isTerminal, opName)
import TypedGP.Fitness (Fitness (..), badFitness, evaluateFitness, scaledCaseErrors)
import TypedGP.Gen.Grow (Method (..), genExprWith, rampedHalfAndHalfWith)
import TypedGP.Spectral (FrequencyTable)
import TypedGP.Ops.Crossover (crossover)
import TypedGP.Grammar (repair)
import TypedGP.LeastSquares (LinearFit (..), fitLinear)
import TypedGP.Ops.Hoist (hoistMutation)
import TypedGP.Ops.Mutation (mutate, pointMutation, subtreeMutation)
import TypedGP.Ops.Selection
  ( Objectives (..)
  , errorSizeObjectives
  , errorAgeObjectives
  , SelectionContext
  , Scored (..)
  , nsga2Keys
  , paretoRanks
  , selectionContext
  , lexicaseElites
  , select
  )
import TypedGP.LocalSearch (optimiseConstants)
import TypedGP.Parallel (parMapChunked)
import TypedGP.Random (Seed, nextDouble)
import TypedGP.Simplify (simplify)
import TypedGP.Solve (solveConstants)

-- | A program together with its score.
--
-- Both fields are strict, and that is load-bearing for the parallel
-- fitness evaluation below: forcing an 'Individual' to weak head normal
-- form forces 'indFitness' to WHNF, which — because 'Fitness' also has
-- strict fields — forces all three of its 'Double's. So a spark that
-- evaluates the list spine to WHNF per element has genuinely done the
-- arithmetic, rather than sparking a thunk that gets handed back to the
-- main thread untouched.
data Individual = Individual
  { indExpr :: !Expr
  , indFitness :: !Fitness
  , indAge :: !Int
    -- ^ Generations since the __oldest__ genetic material in this
    -- individual entered the population. Read only by 'AgeFitness'
    -- selection; every other strategy ignores it, and it costs one Int
    -- per individual.
    --
    -- Saved by "TypedGP.Checkpoint" since format version 3. Before that a
    -- resumed run restarted every lineage at age 0, which silently changed
    -- an age-fitness search.
  } deriving (Eq, Show)

-- | A scored generation. Never empty for a validated 'Config'.
newtype Population = Population
  { populationIndividuals :: [Individual]
  } deriving (Eq, Show)

populationSize :: Population -> Int
populationSize = length . populationIndividuals

-- | Build and score the generation-zero population using ramped
-- half-and-half.
initPopulation :: Config -> FrequencyTable -> Dataset -> Seed -> (Population, Seed)
initPopulation cfg table ds s0 =
  let (exprs, s1) = rampedHalfAndHalfWith cfg table (cfgPopulationSize cfg) s0
  in (Population (evaluateExprs cfg ds exprs), s1)

-- | Build a population from bare expressions, scoring them against a
-- dataset.
--
-- The route back in from "TypedGP.Checkpoint": a checkpoint stores
-- structures only, so resuming means rescoring. That is deliberate — it
-- keeps a restored population honest if the dataset or error metric
-- changed since the file was written.
populationFromExprs :: Config -> Dataset -> [Expr] -> Population
populationFromExprs cfg ds = Population . evaluateExprs cfg ds

-- | Build a population from expressions that already carry a lineage age.
--
-- The companion to 'populationFromExprs' for callers that have computed
-- ages from parentage. Exists so that 'Population' can stay an abstract
-- type: a test needing a specific age distribution would otherwise have to
-- reach for the constructor, and exporting that to make one test easier
-- would hand every caller the ability to build an unscored population.
populationFromAged :: Config -> Dataset -> [(Expr, Int)] -> Population
populationFromAged cfg ds = Population . evaluateAged cfg ds

-- | Score a batch of expressions, in parallel.
--
-- This is the single hottest path in the engine — every individual is
-- evaluated against every data point, every generation — and it is
-- embarrassingly parallel, since scores are independent.
--
-- To take this back to a sequential run (when bisecting a correctness
-- question, or profiling), replace 'parMapChunked' with @map@; nothing
-- else in the package depends on the parallelism.
evaluateExprs :: Config -> Dataset -> [Expr] -> [Individual]
evaluateExprs cfg ds exprs = evaluateAged cfg ds [(e, 0) | e <- exprs]

-- | Score expressions that already carry a lineage age.
--
-- Age is data the caller computed from parentage, not something this
-- function can derive, so it is threaded in rather than defaulted. Only
-- 'AgeFitness' reads it; every other strategy ignores the field.
evaluateAged :: Config -> Dataset -> [(Expr, Int)] -> [Individual]
evaluateAged cfg ds = parMapChunked (cfgParallelChunk cfg) score . map (\(e, age) -> (repair (cfgForbidden cfg) e, age))
  where
    score :: (Expr, Int) -> Individual
    score (expr, age) = Individual
      { indExpr = expr
      , indFitness = evaluateFitness cfg ds expr
      , indAge = age
      }

-- | The two objectives for one individual: raw error, and node count.
--
-- Note that this uses 'fitError', not 'fitTotal'. Feeding the
-- parsimony-penalised total into a multi-objective search would count size
-- twice — once inside the error objective and once as the size objective —
-- which is precisely the pre-committed trade-off Pareto mode exists to
-- avoid.
objectivesOf :: Individual -> Objectives
objectivesOf ind =
  errorSizeObjectives
    (fitError (indFitness ind))
    (fromIntegral (countNodes (indExpr ind)))

populationObjectives :: Population -> [Objectives]
populationObjectives = map objectivesOf . populationIndividuals

-- | (error, lineage age) for every individual, the 'AgeFitness' scheme.
--
-- Uses 'fitError' rather than 'fitTotal' for the same reason
-- 'objectivesOf' does: the parsimony penalty is a scalarised trade-off,
-- and feeding it into a multi-objective search mixes a pre-committed
-- exchange rate into an axis that exists to avoid one.
ageObjectivesOf :: Individual -> Objectives
ageObjectivesOf ind =
  errorAgeObjectives
    (fitError (indFitness ind))
    (fromIntegral (indAge ind))

populationAgeObjectives :: Population -> [Objectives]
populationAgeObjectives = map ageObjectivesOf . populationIndividuals

-- | One number per individual, lower being better, according to the
-- configured strategy.
--
-- Under 'Pareto' this is the NSGA-II crowded-comparison key; otherwise it
-- is scalarised total fitness. Everything downstream — selection, elitism,
-- survivor ranking — goes through this single function, so the two modes
-- cannot drift apart into using different orderings in different places.
rankingKeys :: Config -> Population -> [Double]
rankingKeys cfg pop = case cfgSelection cfg of
  Pareto     -> nsga2Keys (populationObjectives pop)
  AgeFitness -> nsga2Keys (populationAgeObjectives pop)
  -- Written out rather than left to a catch-all. A wildcard here is
  -- exactly the blind spot that lets a new strategy compile and silently
  -- select on scalar fitness — which for 'AgeFitness' would mean the
  -- mechanism does nothing at all while every test passes.
  Tournament          -> scalar
  FitnessProportional -> scalar
  Lexicase            -> scalar
  where
    scalar :: [Double]
    scalar = map (fitTotal . indFitness) (populationIndividuals pop)

-- | The non-dominated individuals: every formula not beaten on both
-- accuracy and size simultaneously.
--
-- Available regardless of the configured strategy, because the frontier is
-- an informative summary of any finished population, not only of one that
-- was selected for with it.
paretoFront :: Population -> [Individual]
paretoFront pop =
  [ind | (ind, 0) <- zip (populationIndividuals pop) (paretoRanks (populationObjectives pop))]

-- | Project a population into the generic form 'TypedGP.Ops.Selection'
-- consumes. Only the ranking key crosses the boundary — selection has no
-- business knowing about the error/penalty split or about Pareto ranks.
scoredPopulation :: Config -> Dataset -> Population -> [Scored Individual]
scoredPopulation cfg ds pop =
  zipWith toScored (populationIndividuals pop) (rankingKeys cfg pop)
  where
    toScored :: Individual -> Double -> Scored Individual
    toScored ind key = Scored
      { scoredValue = ind
      , scoredFitness = key
      -- Lazy field, built here once per generation and shared across every
      -- selection event in it. Strategies other than Lexicase never force
      -- it, so they pay nothing; see the note on 'Scored'.
      , scoredCaseErrors = scaledCaseErrors cfg ds (indExpr ind)
      }

-- | The fittest individual, or 'Nothing' for an empty population.
bestIndividual :: Population -> Maybe Individual
bestIndividual pop = case populationIndividuals pop of
  []             -> Nothing
  (first : rest) -> Just (foldl' keepBetter first rest)
 where
  keepBetter :: Individual -> Individual -> Individual
  keepBetter champion challenger
    | fitTotal (indFitness challenger) < fitTotal (indFitness champion) = challenger
    | otherwise                                                        = champion

-- | Mean total fitness. An empty population scores 'badFitness', which
-- keeps the statistic finite and comparable instead of @NaN@.
meanFitness :: Population -> Double
meanFitness = meanOf badFitness (fitTotal . indFitness)

-- | Mean node count — the number to watch for bloat.
meanSize :: Population -> Double
meanSize = meanOf 0.0 (fromIntegral . countNodes . indExpr)

meanOf :: Double -> (Individual -> Double) -> Population -> Double
meanOf emptyValue f pop = case populationIndividuals pop of
  []   -> emptyValue
  inds -> foldl' (\ !acc ind -> acc + f ind) 0.0 inds / fromIntegral (length inds)

-- | Produce the next generation: elites carried over verbatim, the rest
-- bred from the current one.
--
-- Elites are copied /before/ breeding and are not re-evaluated, so their
-- scores are reused rather than recomputed. With @cfgElitism >= 1@ this
-- makes best-so-far fitness monotonically non-increasing, which is what
-- lets the convergence test assert improvement rather than merely hope
-- for it.
nextGeneration :: Config -> FrequencyTable -> Dataset -> Int -> Population -> Seed -> (Population, Seed)
nextGeneration cfg table ds generation pop s0 =
  let keys = rankingKeys cfg pop
      -- sortOn fst compares keys only, so no Ord instance is needed for
      -- Individual (and none should exist — there is no single natural
      -- ordering for one).
      ranked = map snd (sortOn fst (zip keys (populationIndividuals pop)))
      pool = scoredPopulation cfg ds pop
      -- More are kept on a refinement generation: solving a formula is only
      -- worth it if the result survives to be bred from.
      keep | cfgRefineConstants cfg && refinementDue cfg generation =
               max (max 0 (cfgElitism cfg)) (min (cfgPopulationSize cfg - 1) (cfgRefineCount cfg))
           | otherwise = max 0 (cfgElitism cfg)
      -- Computed once per generation and shared by every selection event
      -- in it; see the note on SelectionContext.
      context = selectionContext pool
      (eliteBase, sAfterElites) =
        chooseElites cfg context pool ranked keep s0
      elites = parMapChunked 1 (polishElite cfg ds generation) eliteBase
      wanted = max 0 (cfgPopulationSize cfg - length elites)
      (children, s1)
        | cfgAdaptive cfg = breedAdaptively cfg table ds context pool wanted sAfterElites
        | otherwise =
            let (childExprs, s) = breed cfg table ds context pool wanted sAfterElites
            in (evaluateAged cfg ds childExprs, s)
      (injected, s2) = injectFresh cfg table ds s1
      -- Injection replaces the worst-ranked survivors rather than
      -- enlarging the population, so 'cfgPopulationSize' stays true and a
      -- run's cost profile does not change with the injection rate.
      survivors = take (max 0 (cfgPopulationSize cfg - length injected))
                       (elites ++ children)
  in (Population (map agedByOne survivors ++ injected), s2)

-- | Keep the first of any run of individuals with the same error and size,
-- wherever they are in the list. Expects a list ranked best first, and stops
-- as soon as the caller has enough.
distinctByScore :: [Individual] -> [Individual]
distinctByScore = go []
  where
    go _ [] = []
    go seen (ind : rest)
      | key `elem` seen = go seen rest
      | otherwise       = ind : go (key : seen) rest
      where key = (fitError (indFitness ind), fitPenalty (indFitness ind))

-- | The best of every kind, then the best of the rest. A kind is a size band
-- and the set of functions used: the cells of MAP-Elites (Mouret and Clune
-- 2015), with the elites themselves as the archive.
bestOfEachKind :: [Individual] -> [Individual]
bestOfEachKind ranked = go [] [] (distinctByScore ranked)
  where
    go _ rest [] = reverse rest
    go seen rest (ind : more)
      | kind `elem` seen = go seen (ind : rest) more
      | otherwise = ind : go (kind : seen) rest more
      where kind = (countNodes (indExpr ind) `div` 6, sort (nub [ opName e | e <- flatten (indExpr ind), not (isTerminal e) ]))

-- | One generation older.
--
-- Applied to survivors only. Injected individuals are created at age 0
-- /after/ this, so they enter the next generation genuinely new rather
-- than a generation old on arrival.
agedByOne :: Individual -> Individual
agedByOne ind = ind { indAge = indAge ind + 1 }

-- | The fresh random individuals 'AgeFitness' injects each generation.
--
-- Empty under every other strategy, and that matters for interpreting the
-- benchmark: injection without age protection is a /different/ mechanism —
-- it would simply replace the worst individuals with random ones — so
-- shipping both under one flag would make the result uninterpretable.
-- Whether injection alone explains any effect is a separate ablation, and
-- it is listed as an open question in the design note.
injectFresh :: Config -> FrequencyTable -> Dataset -> Seed -> ([Individual], Seed)
injectFresh cfg table ds s0
  | cfgSelection cfg /= AgeFitness = ([], s0)
  | count <= 0 = ([], s0)
  | otherwise =
      let (exprs, s1) = rampedHalfAndHalfWith cfg table count s0
      in (evaluateAged cfg ds [(e, 0) | e <- exprs], s1)
  where
    -- Never displace the entire population, however the knob is set.
    count :: Int
    count = min (cfgAgeInjection cfg) (max 0 (cfgPopulationSize cfg - 1))

-- | Pick the individuals carried over verbatim.
--
-- Ordinarily the top of the scalar ranking, which is deterministic and
-- consumes no randomness. Under 'Lexicase' with 'cfgLexicaseElites' set,
-- elites are instead drawn by the lexicase filter itself, so that elitism
-- and selection agree on what "best" means.
--
-- That distinction is not cosmetic. Under tournament, elitism preserves
-- the best by the same scalar the selector already orders by, so it
-- amplifies selection. Under lexicase the scalar is /not/ what selection
-- optimises, so scalar elitism pulls the population back towards the
-- generalists lexicase exists to stop privileging — measured on the
-- @nested@ benchmark as 30 points of recovery attributable to elitism
-- rather than to the selector.
chooseElites
  :: Config
  -> SelectionContext Individual
  -> [Scored Individual]
  -> [Individual]
  -- ^ Individuals in scalar-ranked order, best first.
  -> Int
  -> Seed
  -> ([Individual], Seed)
chooseElites cfg context pool ranked wanted s0
  | wanted <= 0 = ([], s0)
  | cfgDiverseElites cfg = (take wanted (bestOfEachKind ranked), s0)
  | not (useLexicaseElites) =
      (take wanted (if cfgDistinctElites cfg then distinctByScore ranked else ranked), s0)
  | otherwise =
      -- lexicaseElites now yields whole individuals, so the carried-over
      -- fitness and age are the ones already computed rather than being
      -- recovered by matching on the expression.
      lexicaseElites cfg context pool wanted s0
  where
    useLexicaseElites :: Bool
    useLexicaseElites = cfgLexicaseElites cfg && cfgSelection cfg == Lexicase


-- | Everything applied to an elite before it is carried forward:
-- simplify, then optimise its constants.
--
-- Order matters. Simplification first means the optimiser sees the fewest,
-- most meaningful constants — refitting a coefficient inside a subtree
-- that is about to be deleted as @x - x@ is wasted work, and worse, it can
-- fit noise into a term that contributes nothing.
polishElite :: Config -> Dataset -> Int -> Individual -> Individual
polishElite cfg ds generation =
  refineIndividual cfg ds generation . simplifyIndividual cfg ds

-- | Hand an individual's constants to the simplex optimiser.
--
-- This is the bridge between the two halves of the problem: evolution
-- picks the structure, "TypedGP.LocalSearch" solves the continuous
-- parameters inside it. Without it, constants improve only by random
-- jitter in point mutation, which the benchmark suite shows failing on
-- exactly the problems whose difficulty is numerical rather than
-- structural.
--
-- Skipped entirely on generations that are not due, and skipped when the
-- optimiser changed nothing, so the common case costs one comparison
-- rather than a rescore.
refineIndividual :: Config -> Dataset -> Int -> Individual -> Individual
refineIndividual cfg ds generation ind
  | not (cfgRefineConstants cfg) = ind
  | not (refinementDue cfg generation) = ind
  | refined == indExpr ind = ind
  -- Age is carried over: refining constants edits an individual in
  -- place, it does not create a new lineage.
  | otherwise = ind
      { indExpr = refined
      , indFitness = evaluateFitness cfg ds refined
      }
  where
    refined :: Expr
    refined = case cfgSolver cfg of
      Simplex    -> optimiseConstants cfg ds (indExpr ind)
      Regression -> solveConstants cfg { cfgGrowTerms = cfgGrowTerms cfg && cfgGrowDuring cfg } (cfgSolverSteps cfg) ds (indExpr ind)

refinementDue :: Config -> Int -> Bool
refinementDue cfg generation = generation `mod` max 1 (cfgRefineEvery cfg) == 0

-- | Replace an individual with its algebraically simplified equivalent,
-- rescoring it.
--
-- Sound and free: "TypedGP.Simplify" is eval-preserving, so the error term
-- is unchanged by construction, and the simplified tree is never larger,
-- so the parsimony penalty can only fall. The individual therefore cannot
-- get worse — which is why this can be applied to elites without any risk
-- of undoing elitism's monotonicity guarantee.
--
-- Rescoring only happens when simplification actually changed something,
-- so the common no-op case costs one comparison rather than a full pass
-- over the dataset.
simplifyIndividual :: Config -> Dataset -> Individual -> Individual
simplifyIndividual cfg ds ind
  | not (cfgSimplifyBest cfg) = ind
  | simplified == indExpr ind = ind
  -- Likewise: simplifying is a rewrite of the same individual.
  | otherwise = ind
      { indExpr = simplified
      , indFitness = evaluateFitness cfg ds simplified
      }
  where
    simplified :: Expr
    simplified = simplify (indExpr ind)

-- | Breed exactly @wanted@ offspring expressions.
--
-- Crossover yields two children at a time, so the last batch may be
-- trimmed. Termination relies on 'makeOffspring' always returning at least
-- one expression.
breed :: Config -> FrequencyTable -> Dataset -> SelectionContext Individual -> [Scored Individual] -> Int -> Seed -> ([(Expr, Int)], Seed)
breed cfg table ds context pool wanted s0 = go wanted s0 []
  where
    go :: Int -> Seed -> [(Expr, Int)] -> ([(Expr, Int)], Seed)
    go !remaining st acc
      | remaining <= 0 = (reverse acc, st)
      | otherwise =
          let (offspring, st') = makeOffspring cfg table ds context pool st
              taken = take remaining offspring
          in go (remaining - length taken) st' (reverse taken ++ acc)

-- | One breeding event: crossover, mutation, or plain reproduction.
--
-- A single uniform draw partitions @[0, 1)@ into the three cases, so the
-- rates cannot silently disagree with each other — whatever probability is
-- left after crossover and mutation is reproduction, by construction.
--
-- Always returns a non-empty list. When selection fails (only possible
-- with an empty pool) it falls back to a freshly generated individual,
-- which keeps 'breed' making progress instead of spinning.
makeOffspring :: Config -> FrequencyTable -> Dataset -> SelectionContext Individual -> [Scored Individual] -> Seed -> ([(Expr, Int)], Seed)
makeOffspring cfg table ds context pool s0 =
  let (roll, s1) = nextDouble s0
      crossoverCut = cfgCrossoverRate cfg
      mutationCut = crossoverCut + cfgMutationRate cfg
  in if roll < crossoverCut
       then combine s1
       else if roll < mutationCut
         then doMutation s1
         else doReproduction s1
  where
    -- The extra draw is made only when there is a choice, so that runs without
    -- semantic crossover are what they always were.
    combine st
      | cfgSemanticShare cfg <= 0 = doCrossover st
      | otherwise = let (r, st') = nextDouble st in
          if r < cfgSemanticShare cfg then doSemantic st' else doCrossover st'
    doSemantic st = case select cfg context pool st of
      Nothing -> fresh st
      Just (a, st1) -> case select cfg context pool st1 of
        Nothing -> ([(indExpr a, indAge a)], st1)
        Just (b, st2) -> ([ (e, max (indAge a) (indAge b)) | e <- wholeParents cfg ds (indExpr a) (indExpr b) ], st2)

    -- A fresh individual starts a new lineage, so age 0.
    fresh :: Seed -> ([(Expr, Int)], Seed)
    fresh st =
      let (expr, st') = genExprWith cfg table Grow (cfgMaxInitialDepth cfg) st
      in ([(expr, 0)], st')

    doCrossover :: Seed -> ([(Expr, Int)], Seed)
    doCrossover st = case select cfg context pool st of
      Nothing -> fresh st
      Just (parentA, st1) -> case select cfg context pool st1 of
        Nothing -> ([(indExpr parentA, indAge parentA)], st1)
        Just (parentB, st2) ->
          let ((childA, childB), st3) =
                crossover cfg (indExpr parentA) (indExpr parentB) st2
              -- max, not min and not the mean. Age tracks the OLDEST
              -- genetic material present, so a child of an old lineage and
              -- a new one is only as protected as its oldest part.
              -- Taking the minimum would let crossing with a fresh
              -- individual launder an old lineage's age away, which
              -- defeats the entire mechanism. This is the easiest rule
              -- here to get wrong, because "how new is this" suggests min;
              -- age is really "how long has this been failing to be
              -- replaced".
              childAge = max (indAge parentA) (indAge parentB)
          in ([(childA, childAge), (childB, childAge)], st3)

    doMutation :: Seed -> ([(Expr, Int)], Seed)
    doMutation st = case select cfg context pool st of
      Nothing -> fresh st
      Just (parent, st1) ->
        let (child, st2) = mutate cfg (indExpr parent) st1
        -- Mutation edits a lineage rather than starting one.
        in ([(child, indAge parent)], st2)

    doReproduction :: Seed -> ([(Expr, Int)], Seed)
    doReproduction st = case select cfg context pool st of
      Nothing            -> fresh st
      Just (parent, st1) -> ([(indExpr parent, indAge parent)], st1)

-- | Two children of whole parents: their sum with the weights that fit best,
-- and their product. A child that would be too deep is replaced by its parent.
--
-- The sum is the best point on the plane through both parents and the
-- constants, so before the size penalty it fits at least as well as either:
-- the idea of geometric semantic crossover (Moraglio et al. 2012) with the
-- weights solved instead of drawn.
wholeParents :: Config -> Dataset -> Expr -> Expr -> [Expr]
wholeParents cfg ds a b = [within a weighted, within b (Mul a b)]
  where
    within parent child | depth child > cfgMaxDepth cfg = parent
                        | otherwise = child
    fit = fitLinear [predictions ds a, predictions ds b] (datasetTargets ds)
    weighted = case lfCoefficients fit of
      [p, q] | all finite [p, q, lfIntercept fit], p /= 0, q /= 0 ->
        let k = q / p in if finite k then Add a (Mul (Const k) b) else a
      _ -> a
    finite x = not (isNaN x || isInfinite x)

-- | Breeding in four batches. Each operator starts with its configured rate;
-- after a batch the rates are multiplied by how often the operator's children
-- beat the parent they came from (probability matching with a floor).
--
-- Nothing is remembered between generations. That costs some learning, and
-- keeps a generation a function of the population and the seed, so a resumed
-- run is still the same run.
breedAdaptively :: Config -> FrequencyTable -> Dataset -> SelectionContext Individual -> [Scored Individual] -> Int -> Seed -> ([Individual], Seed)
breedAdaptively cfg table ds context pool wanted = go (4 :: Int) wanted [ (0, 0) | _ <- operators ]
  where
    m = cfgMutationRate cfg
    x = cfgCrossoverRate cfg
    point = cfgPointMutationShare cfg
    hoist = cfgHoistMutationShare cfg
    operators =
      [ (x * (1 - cfgSemanticShare cfg), crossing)
      , (x * cfgSemanticShare cfg, \a b st -> (wholeParents cfg ds a b, st))
      , (m * point, single (pointMutation cfg))
      , (m * hoist, single hoistMutation)
      , (m * max 0 (1 - point - hoist), single (subtreeMutation cfg)) ]
    crossing a b st = let ((c, d), st') = crossover cfg a b st in ([c, d], st')
    single f a _ st = let (c, st') = f a st in ([c], st')

    go batches remaining tallies st
      | remaining <= 0 = ([], st)
      | batches <= 1 = let (kids, st1) = batch remaining tallies st in (map fst3 kids, st1)
      | otherwise =
          let size = max 1 (remaining `div` batches)
              (kids, st1) = batch size tallies st
              tallies' = [ foldl' (count i) t kids | (i, t) <- zip [0 ..] tallies ]
              (more, st2) = go (batches - 1) (remaining - size) tallies' st1
          in (map fst3 kids ++ more, st2)
    fst3 (k, _, _) = k
    count :: Int -> (Double, Double) -> (Individual, Int, Double) -> (Double, Double)
    count i (wins, tries) (kid, operator, before)
      | i /= operator = (wins, tries)
      | fitTotal (indFitness kid) < before - 1.0e-12 = (wins + 1, tries + 1)
      | otherwise = (wins, tries + 1)

    -- What is left after crossover and mutation is reproduction, as usual.
    rates tallies =
      let raw = [ rate * (wins + 1) / (tries + 10) | ((rate, _), (wins, tries)) <- zip operators tallies ]
          budget = min 1 (x + m)
          share r = budget * (if sum raw > 0 then r / sum raw else 0)
          floored = [ if rate > 0 then max (0.2 * rate) (share r) else 0 | ((rate, _), r) <- zip operators raw ]
      in [ r * budget / max 1.0e-12 (sum floored) | r <- floored ]

    batch :: Int -> [(Double, Double)] -> Seed -> ([(Individual, Int, Double)], Seed)
    batch size tallies st0 =
      let (made, st') = produce size (rates tallies) st0
          kids = evaluateAged cfg ds [ (e, age) | (e, age, _, _) <- made ]
      in ([ (k, operator, before) | (k, (_, _, operator, before)) <- zip kids made ], st')
    produce n ps st
      | n <= 0 = ([], st)
      | otherwise = case select cfg context pool st of
          Nothing -> let (e, st1) = genExprWith cfg table Grow (cfgMaxInitialDepth cfg) st
                         (more, st2) = produce (n - 1) ps st1 in ((e, 0, -1, 0) : more, st2)
          Just (a, st1) ->
            let (roll, st2) = nextDouble st1
                before = fitTotal (indFitness a)
                (kids, st4) = case chosen roll (zip [0 ..] (zip ps (map snd operators))) of
                  Nothing -> ([(indExpr a, indAge a, -1, before)], st2)
                  Just (i, f) -> case select cfg context pool st2 of
                    Nothing -> ([(indExpr a, indAge a, -1, before)], st2)
                    Just (b, st3) ->
                      let (es, st') = f (indExpr a) (indExpr b) st3
                      in ([ (e, max (indAge a) (if i < 2 then indAge b else 0), i, before) | e <- es ], st')
                taken = take n kids
                (more, st5) = produce (n - length taken) ps st4
            in (taken ++ more, st5)
    chosen _ [] = Nothing
    chosen roll ((i, (p, f)) : rest) | roll < p = Just (i, f)
                                     | otherwise = chosen (roll - p) rest
