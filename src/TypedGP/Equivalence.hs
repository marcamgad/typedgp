-- | Is this formula that law? Several answers, from proof to resemblance.
--
-- Two formulas with equal values need not be the same mathematics, and two
-- spellings of one law rarely look alike, so \"the same\" is reported as a
-- level, each named for what was actually checked:
--
--   ['Identical'] the same tree.
--   ['SameForm'] the same canonical form, by the rewrites in
--     "TypedGP.Canonical". Those hold wherever both sides are defined.
--   ['SameFraction'] equal after multiplying out denominators. Holds where no
--     denominator is zero.
--   ['SameByIdentity'] equal by the identities for sums and multiples of angles
--     and @sin^2 + cos^2 = 1@. See "TypedGP.Identities".
--   ['SameValues'] __a numerical check, not a proof__: equal to six digits on
--     every probe, one of them outside the data.
--   ['SameStructure'] not equal, but its constants can be reset to make it
--     equal, without any part of it dropping out. The right law with
--     imprecise numbers, which is the best that noisy data allow.
--   ['Different'] none of these. How close the values are is a separate
--     question and does not change the answer.
--
-- The first four compare constants to about ten digits, so they are proofs
-- up to rounding of the constants.
module TypedGP.Equivalence
  ( Equivalence (..)
  , Comparison (..)
  , equivalenceName
  , compareLaws
  , asFraction
  ) where

import TypedGP.Canonical (Term (..), canonicalise, terms)
import TypedGP.Columns (predictions)
import TypedGP.Config (Config (..), ErrorMetric (..), defaultConfig)
import TypedGP.Data.Dataset (DataPoint (..), Dataset, datasetPoints, datasetVariables, mkDataset)
import TypedGP.Expr (Expr (..), flatten)
import TypedGP.Identities (expandedWaves)
import TypedGP.LocalSearch (constantsOf, withConstants)
import TypedGP.Simplify (simplify)
import TypedGP.Solve (present, solveConstants)
import TypedGP.Vector (foldVec, foldVec2, size, toList)

data Equivalence
  = Identical
  | SameForm
  | SameFraction
  | SameByIdentity
  | SameValues
  | SameStructure
  | Different
  deriving (Eq, Ord, Show)

equivalenceName :: Equivalence -> String
equivalenceName e = case e of
  Identical     -> "identical"
  SameForm      -> "same canonical form"
  SameFraction  -> "equal as fractions"
  SameByIdentity -> "equal by trigonometry"
  SameValues    -> "equal values (numerical check)"
  SameStructure -> "same structure, other constants"
  Different     -> "different"

data Comparison = Comparison
  { cmpLevel :: !Equivalence
  , cmpConstantError :: !(Maybe Double)
    -- ^ The largest relative error of a constant, measured against the
    -- values that make the formula equal to the law. 'Nothing' if it cannot
    -- be made equal, or the constants do not correspond one to one.
  } deriving (Eq, Show)

-- | @compareLaws probes law formula@. The first probe should cover the range
-- of the data; only its inputs are used.
compareLaws :: [Dataset] -> Expr -> Expr -> Comparison
compareLaws probes law formula
  | law == formula = equal Identical
  | sameForm law formula = equal SameForm
  | (p, q) <- asFraction law, (r, s) <- asFraction formula
  , sameForm (Mul p s) (Mul r q) = equal SameFraction
  | Just (p, q) <- expandedWaves law formula, sameForm p q = equal SameByIdentity
  | not (null probes), all (\ds -> distance ds law formula <= 1.0e-6) probes = equal SameValues
  | (probe : outside) <- probes, Just err <- refitted probe outside law formula = Comparison SameStructure err
  | otherwise = Comparison Different Nothing
  where equal level = Comparison level (Just 0)

-- | Equal canonical forms, constants compared to ten digits.
sameForm :: Expr -> Expr -> Bool
sameForm a b = shape u == shape v && and (zipWith near (constantsOf u) (constantsOf v))
  where
    u = canonicalise a
    v = canonicalise b
    shape e = withConstants (map (const 0) (constantsOf e)) e
    near p q = abs (p - q) <= 1.0e-10 * max (abs p) (abs q)

-- | Fit the formula's constants to the law itself, starting from where they
-- are. If that makes the two equal the formula had the right structure.
--
-- Unless some part vanished on the way: a curve with a spare term can always
-- be reset to the law by switching the term off, and that is not the same
-- structure. So every variable must still be there afterwards. An added
-- constant may vanish; noise puts one on nearly everything.
--
-- And the refitted formula must also equal the law on the other probes, which
-- it was not refitted to. With enough constants a ratio of polynomials can be
-- bent onto any smooth curve to seven digits, but only where it is bent.
refitted :: Dataset -> [Dataset] -> Expr -> Expr -> Maybe (Maybe Double)
refitted probe outside law formula = do
  truth <- withTargets probe law
  let start = simplify formula
      best = present solver truth (solveConstants solver 60 truth start)
      largest = foldVec (\m u -> max m (abs u)) 0 (predictions truth law)
      -- A constant the law does not need comes back as rounding noise.
      settle c = if abs c <= 1.0e-6 * min 1 largest then 0 else c
      settled = simplify (withConstants (map settle (constantsOf best)) best)
      needed = min (variablesIn start) (variablesIn (simplify (canonicalise start)))
  if distance truth law best <= 1.0e-6 && all (\ds -> distance ds law best <= 1.0e-5) outside
       && variablesIn settled >= needed
    then Just (constantError start best)
    else Nothing
  where
    variablesIn e = length [() | Var _ <- flatten e]
    solver = defaultConfig
      { cfgVariables = datasetVariables probe, cfgErrorMetric = RMSE
      , cfgGrowTerms = False, cfgParsimony = 0, cfgMaxDepth = 1000 }

-- | The largest relative difference between two formulas' constants, apart
-- from the added one. 'Nothing' if they do not correspond.
constantError :: Expr -> Expr -> Maybe Double
constantError a b
  | length ca == length cb = Just (maximum (0 : zipWith relative ca cb))
  | otherwise = Nothing
  where
    ca = numbers a
    cb = numbers b
    numbers e = concat [ termCoefficient t : concat [p : constantsOf f | (f, p) <- termFactors t]
                       | t <- terms e, not (null (termFactors t)) ]
    relative u v = let big = max (abs u) (abs v) in if big == 0 then 0 else abs (u - v) / big

withTargets :: Dataset -> Expr -> Maybe Dataset
withTargets ds law = either (const Nothing) Just (mkDataset names (zip rows (toList (predictions ds law))))
  where
    names = datasetVariables ds
    rows = [[maybe 0 id (lookup n (dpInputs p)) | n <- names] | p <- datasetPoints ds]

-- | RMS difference in units of the first formula's spread.
distance :: Dataset -> Expr -> Expr -> Double
distance ds a b
  | n == 0 || isNaN d = 1 / 0
  | spread > 0 = d / spread
  | otherwise = d
  where
    pa = predictions ds a
    n = fromIntegral (size pa) :: Double
    d = sqrt (foldVec2 (\acc u v -> acc + (u - v) * (u - v)) 0 pa (predictions ds b) / n)
    mean = foldVec (+) 0 pa / n
    spread = sqrt (foldVec (\acc u -> acc + (u - mean) * (u - mean)) 0 pa / n)

-- | A formula as numerator and denominator, with no division left at the
-- outside of either. Divisions inside a function are not reached.
asFraction :: Expr -> (Expr, Expr)
asFraction expr = case expr of
  Add a b -> joined Add a b
  Sub a b -> joined Sub a b
  Mul a b -> let { (p, q) = asFraction a; (r, s) = asFraction b } in (Mul p r, times q s)
  Div a b -> let { (p, q) = asFraction a; (r, s) = asFraction b } in (Mul p s, times q r)
  _       -> (expr, one)
  where
    one = Const 1
    joined op a b =
      let { (p, q) = asFraction a; (r, s) = asFraction b }
      in if q == s then (op p r, q) else (op (Mul p s) (Mul r q), times q s)
    times q s
      | q == one  = s
      | s == one  = q
      | otherwise = Mul q s
