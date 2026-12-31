-- | Looking for values that make a claim false.
--
-- The values come in three stages, cheapest and likeliest first:
--
-- 1. /simple/: small integers and fractions, every combination, smallest first;
-- 2. /boundary/: values read off the claim itself, each constant in it with its
--    neighbours (one, a half, a thousandth, a millionth away), the midpoints
--    between constants, their ratios (where a linear factor vanishes), all
--    variables equal, multiples of pi/2 if there are sines or cosines, and large
--    and small powers of ten;
-- 3. /random/: integers and fractions of every size, from a seed.
--
-- Each point is judged by "TypedGP.Exact.Decide": it counts only if the
-- assumptions hold and both sides are defined, decided rigorously, and a
-- counterexample is one where the conclusion is decided false, rigorously. A
-- counterexample is then made as simple as possible while it stays one.
--
-- Values are only ever those of the declared type: whole numbers for @int@, whole
-- numbers from 0 for @nat@, and rational numbers for @rat@ and @real@. A claim
-- about reals that fails only at irrational points is not refuted here.
module TypedGP.Exact.Search
  ( SearchReport (..)
  , search
  , defaultBudget
  , describeSearch
  , affordable
  , candidates
  , trialPoints
  , simplify
  ) where

import Data.List (nub, sortOn)
import Data.Ratio (denominator, numerator, (%))
import Data.Word (Word64)

import TypedGP.Exact.Decide
import TypedGP.Exact.Limits
import TypedGP.Exact.Term
import TypedGP.Random (Seed, mkSeed, nextInt)

data SearchReport = SearchReport
  { reportBudget :: !Int
  , reportSeed :: !Word64
  , reportTried :: !Int
    -- ^ Points judged, until a counterexample or the end of the budget.
  , reportAdmissible :: !Int
    -- ^ Of those, points where the assumptions hold and the sides are defined.
  , reportHeld :: !Int
    -- ^ Of those, points where the conclusion was shown to hold.
  , reportWitness :: !(Maybe ([(String, Rational)], String))
    -- ^ The counterexample, simplified, and how it was decided.
  , reportFoundBy :: !(Maybe String)
    -- ^ The stage that found it.
  , reportStopped :: !Bool
    -- ^ It ended before the budget did, at the limit on work.
  } deriving (Eq, Show)

defaultBudget :: Int
defaultBudget = 3000

-- | The first @budget@ of these points, or fewer: no more than take
-- 'searchWork' operations to evaluate these terms at, one on long numbers
-- counted as several ('costOf'), or in proportion more for a budget larger than
-- the default. Counted, not timed, so that the same search ends at the same
-- point everywhere.
affordable :: Int -> [Term] -> (a -> [(String, Rational)]) -> [a] -> [a]
affordable budget terms values = go (max 1 (budget `div` defaultBudget) * searchWork) . take budget
  where
    go left points = case points of
      (p : rest) | cost <- sum (map (costOf (values p)) terms), cost <= left -> p : go (left - cost) rest
      _ -> []

-- | Judge at most @budget@ points, and no more than are 'affordable'.
search :: Int -> Word64 -> Claim -> SearchReport
search budget seed c = go 0 0 0 (affordable budget sides snd (candidates seed c))
  where
    sides = concat [ [a, b] | Relation _ a b <- claimConclusion c : claimAssumptions c ]
    stopped tried = tried < budget && not (null (drop tried (candidates seed c)))
    go tried admissible held points = case points of
      [] -> SearchReport budget seed tried admissible held Nothing Nothing (stopped tried)
      ((stage, env) : rest) -> case judge c env of
        Inadmissible -> go (tried + 1) admissible held rest
        Unclear -> go (tried + 1) (admissible + 1) held rest
        Holds -> go (tried + 1) (admissible + 1) (held + 1) rest
        Fails how ->
          let (env', how') = simplify c (env, how)
          in SearchReport budget seed (tried + 1) (admissible + 1) held (Just (env', how')) (Just stage) False

describeSearch :: SearchReport -> String
describeSearch r
  | reportAdmissible r == 0 = "none of the " ++ show (reportTried r) ++ " values tried satisfied the assumptions with both sides defined" ++ stopped
  | otherwise = "it held at " ++ show (reportHeld r) ++ " of the " ++ show (reportAdmissible r) ++ " values tried where the assumptions hold"
      ++ (if reportHeld r < reportAdmissible r then " (the rest could not be decided)" else "")
      ++ ", out of " ++ show (reportTried r) ++ " tried" ++ stopped
  where stopped = if reportStopped r then "; the search ended early, at the limit on work" else ""

-- | Every point the search would try, labelled with its stage, in order.
candidates :: Word64 -> Claim -> [(String, [(String, Rational)])]
candidates seed c
  | null vars = []
  | otherwise = interleaveStages
  where
    vars = claimVariables c
    -- Points outside the bounds the assumptions state are certain to be
    -- inadmissible, and are skipped without being counted.
    simple = [ ("simple", p) | p <- take pointLimit (trialPoints vars), within (bounds c) p ]
    boundary = [ ("boundary", p) | p <- take pointLimit (boundaryPoints c), within (bounds c) p ]
    -- Random values are moved inside the bounds the assumptions state, so that
    -- fewer are wasted; the other stages are kept as they are.
    random = [ ("random", inside (bounds c) p) | p <- randomPoints vars (mkSeed seed) ]
    -- The simple and boundary stages are finite; each gets at most a quarter of
    -- a budget of the default size before the random stage starts, and the
    -- remainder of both comes after.
    share = defaultBudget `div` 4
    interleaveStages = take share simple ++ take share boundary ++ mix (drop share simple ++ drop share boundary) random
    mix (a : as) (b : bs) = a : b : mix as bs
    mix [] bs = bs
    mix as [] = as

-- | Bounds on single variables that the assumptions state outright, such as
-- @x >= 0@ or @3 < n@: for each variable, a lower and an upper bound, each
-- with whether it is strict.
bounds :: Claim -> [(String, (Maybe (Rational, Bool), Maybe (Rational, Bool)))]
bounds c = [ (v, (tightest maximum lows, tightest minimum highs)) | (v, _) <- claimVariables c
           , let lows = [ b | (w, Left b) <- facts, w == v ]
           , let highs = [ b | (w, Right b) <- facts, w == v ] ]
  where
    facts = concatMap fact (claimAssumptions c)
    fact (Relation o a b) = case (a, b, exactValue [] a, exactValue [] b) of
      (Var v, _, _, Just k) -> side v o k
      (_, Var v, Just k, _) -> side v (flipped o) k
      _ -> []
    side v o k = case o of
      Greater -> [(v, Left (k, True))]
      AtLeast -> [(v, Left (k, False))]
      Less -> [(v, Right (k, True))]
      AtMost -> [(v, Right (k, False))]
      _ -> []
    flipped o = case o of { Less -> Greater; Greater -> Less; AtMost -> AtLeast; AtLeast -> AtMost; _ -> o }
    tightest pick bs
      | null bs = Nothing
      | otherwise = let k = pick (map fst bs) in Just (k, or [ strict | (k', strict) <- bs, k' == k ])

within :: [(String, (Maybe (Rational, Bool), Maybe (Rational, Bool)))] -> [(String, Rational)] -> Bool
within bs = all ok
  where
    ok (v, x) = case lookup v bs of
      Just (lo, hi) -> above lo && below hi
        where
          above = maybe True (\(l, strict) -> if strict then x > l else x >= l)
          below = maybe True (\(h, strict) -> if strict then x < h else x <= h)
      Nothing -> True

-- | Reflect a value into its bounds; if it cannot be, or that would change
-- its type, leave it.
inside :: [(String, (Maybe (Rational, Bool), Maybe (Rational, Bool)))] -> [(String, Rational)] -> [(String, Rational)]
inside bs = map move
  where
    move (v, x) = case lookup v bs of
      -- A whole number stays whole and a nonnegative one nonnegative, so the
      -- value keeps its type.
      Just (lo, hi) | let y = fitIn lo hi x, denominator x /= 1 || denominator y == 1, x < 0 || y >= 0 -> (v, y)
      _ -> (v, x)
    fitIn lo hi x =
      let up = case lo of
            Just (l, strict) | x < l || (strict && x == l) -> l + (l - x) + (if x == l then 1 else 0)
            _ -> x
          down = case hi of
            Just (h, strict) | up > h || (strict && up == h) -> h - (up - h) - (if up == h then 1 else 0)
            _ -> up
      in case (lo, hi) of
           (Just (l, _), Just (h, _)) | down < l || down > h -> (l + h) / 2
           _ -> down

-- | Small values, every combination, smallest first.
trialPoints :: [(String, Domain)] -> [[(String, Rational)]]
trialPoints vars = [ zip (map fst vars) values | values <- tuples (map (simpleValues . snd) vars) ]

simpleValues :: Domain -> [Rational]
simpleValues d = case d of
  Naturals -> [0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 20, 100]
  Integers -> [0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -7, 10, -100]
  _ -> [0, 1, -1, 2, 1 % 2, -1 % 2, 3, -2, 1 % 3, 5 % 2, -3 % 4, 7, 1 % 10, -10, 100, -1 % 3, 3 % 2, -3]

-- | Every combination of one value from each list, ordered by the largest
-- position used, so that small values come first. Finite lists only.
tuples :: [[a]] -> [[a]]
tuples [] = [[]]
tuples lists = concat [ picks lists m | m <- [0 .. maximum (map length lists) - 1] ]
  where
    -- Combinations whose largest position is exactly m.
    picks ls m = [ map fst t | t <- sequence [ zip (take (m + 1) l) [0 :: Int ..] | l <- ls ], any ((== m) . snd) t ]

fits :: Domain -> Rational -> Bool
fits d r = case d of
  Naturals -> denominator r == 1 && r >= 0
  Integers -> denominator r == 1
  _ -> True

boundaryPoints :: Claim -> [[(String, Rational)]]
boundaryPoints c = equal ++ map (zip (map fst vars)) combined
  where
    vars = claimVariables c
    constants = nub (0 : concatMap (\k -> [k, negate k]) (literals c))
    near = concat [ [k, k + 1, k - 1, k + 1 % 2, k - 1 % 2, k + 1 % 1000, k - 1 % 1000, k + 1 % 1000000, k - 1 % 1000000] | k <- constants ]
    middles = [ (a + b) / 2 | a <- constants, b <- constants, a < b ]
    -- Where a linear factor such as 3x - 7 vanishes.
    ratios = take 400 [ a / b | a <- constants, b <- constants, b /= 0, a /= 0, abs b /= 1 ]
    -- Near the peaks and zeros of sine and cosine, if the claim has them.
    waves
      | usesWaves c = [ toRational (fromIntegral k * pi / 2 :: Double) + e | k <- [-8 .. 8 :: Integer], e <- [0, 1 % 1000000, -1 % 1000000] ]
      | otherwise = []
    powers = concat [ [10 ^ j, negate (10 ^ j), 1 % (10 ^ j), negate (1 % (10 ^ j))] | j <- [3, 6, 9, 12 :: Integer] ]
    pool = nub (near ++ middles ++ ratios ++ waves ++ powers)
    valuesFor d = filter (fits d) (pool ++ map (fromIntegral . (round :: Rational -> Integer)) pool)
    lists = [ nub (valuesFor d) | (_, d) <- vars ]
    equal
      | length vars < 2 = []
      | otherwise = [ [ (v, x) | (v, _) <- vars ] | x <- pool, all (\(_, d) -> fits d x) vars ]
    -- With one variable every value; with more, the first 40 of each, combined.
    combined = case lists of
      [l] -> map (: []) l
      _ -> tuples (map (take 40) lists)

usesWaves :: Claim -> Bool
usesWaves c = any relationWaves (claimConclusion c : claimAssumptions c)
  where
    relationWaves (Relation _ a b) = waves a || waves b
    waves t = case t of
      Fn f a -> f `elem` [Sin, Cos] || waves a
      Neg a -> waves a
      Add a b -> waves a || waves b
      Sub a b -> waves a || waves b
      Mul a b -> waves a || waves b
      Div a b -> waves a || waves b
      Pow a _ -> waves a
      _ -> False

-- | The numbers written in a claim.
literals :: Claim -> [Rational]
literals c = nub (concatMap relationLits (claimConclusion c : claimAssumptions c))
  where
    relationLits (Relation _ a b) = lits a ++ lits b
    lits t = case t of
      Num r -> [r]
      Neg a -> lits a
      Add a b -> lits a ++ lits b
      Sub a b -> lits a ++ lits b
      Mul a b -> lits a ++ lits b
      Div a b -> lits a ++ lits b
      Pow a _ -> lits a
      Fn _ a -> lits a
      _ -> []

-- | An endless stream of points of every size.
randomPoints :: [(String, Domain)] -> Seed -> [[(String, Rational)]]
randomPoints vars s0 = let (p, s1) = onePoint s0 in p : randomPoints vars s1
  where
    onePoint s = foldr step ([], s) vars
      where step (v, d) (acc, t) = let (x, t') = value d t in ((v, x) : acc, t')
    value d t0 =
      let (kind, t1) = nextInt 3 t0
          (k, t2) = nextInt 13 t1
          (n, t3) = between (10 ^ k) t2
          (j, t4) = nextInt 7 t3
          (q, t5) = nextInt (10 ^ j) t4
          whole = fromIntegral n
          fraction = fromIntegral n % fromIntegral (q + 1)
          raw = case d of
            Naturals -> abs whole
            Integers -> whole
            _ -> if kind == 0 then whole else fraction
      in (raw, t5)
    -- Uniform on [-m, m].
    between :: Int -> Seed -> (Int, Seed)
    between m t = let (u, t') = nextInt (2 * m + 1) t in (u - m, t')

-- | Make a counterexample as simple as possible while it stays one: smaller
-- numerators and denominators, tried one variable at a time.
simplify :: Claim -> ([(String, Rational)], String) -> ([(String, Rational)], String)
simplify c = go (200 :: Int)
  where
    go 0 found = found
    go fuel found@(env, _) = case [ (env', how) | env' <- simpler env, Fails how <- [judge c env'] ] of
      (better : _) -> go (fuel - 1) better
      [] -> found
    simpler env = [ replace v x env | (v, r) <- env, Just d <- [lookup v (claimVariables c)]
                                    , x <- sortOn size (nub (alternatives r)), fits d x, size x < size r ]
    replace v x env = [ (w, if w == v then x else y) | (w, y) <- env ]
    size r = abs (numerator r) + denominator r
    alternatives r =
      [0, 1, -1, 2, -2, fromIntegral (truncate r :: Integer), fromIntegral (round r :: Integer), r / 2, r / 10]
        ++ [ fromIntegral (numerator r `quot` 2) % denominator r ]
        ++ convergents r

-- | The best rational approximations of a rational, from continued fractions.
convergents :: Rational -> [Rational]
convergents r = take 12 (go r)
  where
    go x = let a = fromIntegral (floor x :: Integer) in a : [ a + 1 / y | y <- go' (x - a) ]
    go' f | f == 0 = []
          | otherwise = go (1 / f)
