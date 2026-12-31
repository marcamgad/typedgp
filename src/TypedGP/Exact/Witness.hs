-- | Is there a value that a claim speaks of? Trying numbers finds none for
-- @exp(x) = 2@, so here equations are solved.
--
-- An equation, or a bound that may be met, is turned round step by step for one
-- variable: @exp(u) = c@ holds if @c > 0@ and @u = log(c)@, and so on. Every step
-- is an implication from right to left, with what it needs kept as a condition;
-- so a value found this way satisfies the relation it came from, and only the
-- rest has to be decided. Roots without such a form are enclosed: a function
-- that is defined on an interval, with different signs at its ends, is
-- continuous there and has a root in it, and everything else must then hold on
-- the whole interval. Between the values where something changes, one of each
-- piece is tried.
--
-- 'Just' of nothing found means nothing: the answer is only ever "there is one".
module TypedGP.Exact.Witness
  ( hasWitness
  , simplestIn
  ) where

import Data.List (nub, sort, transpose)
import Data.Maybe (fromMaybe, isJust, mapMaybe)
import Data.Ratio (denominator, numerator)

import TypedGP.Exact.Ball (lowerQ, upperQ)
import TypedGP.Exact.BallEval
import TypedGP.Exact.Decide
import TypedGP.Exact.Interval
import TypedGP.Exact.Limits
import TypedGP.Exact.Normal hiding (NotShown)
import TypedGP.Exact.Term
import TypedGP.Exact.Univariate (Root (..), realRoots, toRatFun)

-- | What must hold: for these variables, these relations and conditions, and
-- terms put for variables that must have a value of the variable's type.
data Need = Need
  { needVars :: [(String, Domain)]
  , needRelations :: [Relation]
  , needConditions :: [Condition]
  , needTypes :: [(Domain, Term)]
  }

-- | Is a value known at which all the relations and conditions hold?
hasWitness :: [(String, Domain)] -> [Relation] -> [Condition] -> Bool
hasWitness vars rels conds = any holdsClosed (affordableNeeds (solutions (2 :: Int) start)) || any onInterval (take 200 (oneLeft start))
  where start = used (Need vars rels (nub conds) [])

-- | Closed cases, until they take more than one search may.
affordableNeeds :: [Need] -> [Need]
affordableNeeds = go searchWork . take 6000
  where
    go left ns = case ns of
      (n : rest) | cost <- 20 + sum (map (costOf []) (termsOf n)), cost <= left -> n : go (left - cost) rest
      _ -> []

termsOf :: Need -> [Term]
termsOf n = concat [ [a, b] | Relation _ a b <- needRelations n ] ++ concatMap conditionTerms (needConditions n) ++ map snd (needTypes n)

conditionTerms :: Condition -> [Term]
conditionTerms c = case c of
  NonZero t -> [t]
  NonNegative t -> [t]
  Positive t -> [t]
  Whole t -> [t]
  Within _ lo hi c' -> lo : hi : conditionTerms c'
  MayBeEmpty _ lo hi -> [lo, hi]

-- | A variable that nothing speaks of has a value whatever the others are.
used :: Need -> Need
used n = n { needVars = [ p | p@(v, _) <- needVars n, v `elem` free ] }
  where free = nub (concat [ termVariables a ++ termVariables b | Relation _ a b <- needRelations n ] ++ concatMap conditionVariables (needConditions n) ++ concatMap (termVariables . snd) (needTypes n))

-- | Put a term for a variable, with what makes that right.
put :: (String, Domain) -> Term -> [Condition] -> Need -> Need
put (v, d) t extra n = used Need
  { needVars = filter ((/= v) . fst) (needVars n)
  , needRelations = [ Relation o (into a) (into b) | Relation o a b <- needRelations n ]
  , needConditions = nub (map (replaceInCondition v t') (needConditions n) ++ extra ++ conditionsOf t')
  , needTypes = [ (e, into u) | (e, u) <- needTypes n ] ++ [ (d, t') | d /= Reals ]
  }
  where
    t' = fold t
    into = fold . replaceVar v t'

-- Closed cases ---------------------------------------------------------------------

holdsClosed :: Need -> Bool
holdsClosed n = null (needVars n)
  && all (\(d, t) -> maybe False (fits d) (exactValue [] t)) (needTypes n)
  && all conditionClosed (needConditions n)
  && all relationClosed (needRelations n)

-- | The conditions of a relation are among the conditions of the need.
relationClosed :: Relation -> Bool
relationClosed r@(Relation o a b) = case decide r of
  Just h -> h
  Nothing -> (o `elem` [Equal, AtMost, AtLeast] && same) || ballDecision r == Just True
  where same = compareTerms (undone a) (undone b) == Same

conditionClosed :: Condition -> Bool
conditionClosed c = case conditionHolds c of
  Just h -> h
  Nothing -> case c of
    NonZero t -> ball Unequal t
    NonNegative t -> ball AtLeast t || compareTerms (undone t) (Num 0) == Same
    Positive t -> ball Greater t
    _ -> False
  where ball o t = ballDecision (Relation o t (Num 0)) == Just True

-- | @exp(log(u)) = u@ and @log(exp(u)) = u@, where they are defined.
undone :: Term -> Term
undone t = case t of
  Fn Exp a | Fn Log u <- undone a -> u
           | otherwise -> Fn Exp (undone a)
  Fn Log a | Fn Exp u <- undone a -> u
           | otherwise -> Fn Log (undone a)
  Fn f a -> Fn f (undone a)
  Neg a -> Neg (undone a)
  Add a b -> Add (undone a) (undone b)
  Sub a b -> Sub (undone a) (undone b)
  Mul a b -> Mul (undone a) (undone b)
  Div a b -> Div (undone a) (undone b)
  -- (exp(u / 3))^3 = exp(u)
  Pow a n -> case undone a of
    Fn Exp u | abs n < 1000 -> undone (Fn Exp (fold (Mul (Num (fromInteger n)) u)))
    a' -> Pow a' n
  _ -> t

fits :: Domain -> Rational -> Bool
fits d r = case d of
  Naturals -> denominator r == 1 && r >= 0
  Integers -> denominator r == 1
  _ -> True

-- | Numbers worked out where they can be.
fold :: Term -> Term
fold t = case t of
  Neg a -> number (Neg (fold a))
  Add a b -> case (fold a, fold b) of
    (Num 0, b') -> b'
    (a', Num 0) -> a'
    (a', b') -> number (Add a' b')
  Sub a b -> case (fold a, fold b) of
    (a', Num 0) -> a'
    (a', b') -> number (Sub a' b')
  Mul a b -> case (fold a, fold b) of
    (Num 1, b') -> b'
    (a', Num 1) -> a'
    (a', b') -> number (Mul a' b')
  Div a b -> case (fold a, fold b) of
    (a', Num 1) -> a'
    (a', b') -> number (Div a' b')
  Pow a n -> number (Pow (fold a) n)
  Fn f a -> number (Fn f (fold a))
  _ -> t
  where
    number u = if closedParts u then maybe u Num (exactValue [] u) else u
    closedParts u = case u of
      Neg a -> num a
      Add a b -> num a && num b
      Sub a b -> num a && num b
      Mul a b -> num a && num b
      Div a b -> num a && num b
      Pow a _ -> num a
      Fn _ a -> num a
      _ -> False
    num u = case u of { Num _ -> True; _ -> False }

-- Finding values -------------------------------------------------------------------

-- | Cases without variables. First the equations are used, then the bounds that
-- may be met, then values between the places where something changes.
solutions :: Int -> Need -> [Need]
solutions depth n = case needVars n of
  [] -> [n]
  [v] -> fromRelations ++ [ put v t [] n | t <- valuesFor n v ]
  vs -> fair (fromRelations' ++ [ fair [ solutions depth (put v t [] n) | t <- take (breadth vs) (valuesFor n v) ] | v <- vs ])
  where
    fromRelations = fair fromRelations'
    fromRelations' =
      [ solutions (if isEquation r then depth else depth - 1) (put v t c n { needRelations = others })
      | (r@(Relation _ a b), others) <- splits (needRelations n), usable r
      , v <- needVars n, (t, c) <- take 12 (solve (anchorsOf n) (fst v) (fold (Sub a b)) (Num 0)) ]
      ++
      -- The edge of a condition satisfies it, like that of a bound.
      [ solutions (depth - 1) (put v t c n { needConditions = others })
      | depth > 0, (NonNegative u, others) <- splits (needConditions n)
      , v <- needVars n, (t, c) <- take 12 (solve (anchorsOf n) (fst v) (fold u) (Num 0)) ]
    usable r@(Relation o _ _) = isEquation r || (depth > 0 && o `elem` [AtMost, AtLeast])
    isEquation (Relation o _ _) = o == Equal
    breadth vs = if length vs == 2 then 60 else if length vs == 3 then 14 else 5

splits :: [a] -> [(a, [a])]
splits xs = [ (x, before ++ after) | (i, x) <- zip [0 ..] xs, let (before, rest) = splitAt i xs, let after = drop 1 rest ]

-- | One of each list in turn.
fair :: [[a]] -> [a]
fair = concat . transpose

-- | Values for a variable from everything that speaks of it alone: where
-- something changes, and between.
valuesFor :: Need -> (String, Domain) -> [Term]
valuesFor n (v, d) = nub ([ t | d == Reals, t <- exacts ] ++ map Num (filter (fits d) (nub (middle ++ simple))))
  where
    exacts = nub (concatMap (map fst . places n v) (alone n v))
    near = sort (nub (mapMaybe roughly exacts ++ concatMap (map fst . signChanges v) (alone n v)))
    whole = d `elem` [Naturals, Integers]
    middle
      | null near = []
      | whole = concat [ map fromInteger [floor q + i | i <- [0, 1, -1, 2]] | q <- near ]
      | otherwise = near ++ zipWith simplestIn near (drop 1 near) ++ [minimum near - 1, maximum near + 1, minimum near * 2 - 1, maximum near * 2 + 1]
          ++ concat [ [q + e, q - e] | q <- near, e <- [1 / 1000, 1 / 10 ^ (9 :: Int)] ]
    simple = [0, 1, -1, 2, 1 / 2, -1 / 2, 3, -2, 1 / 3, 10, 100, -100, 1000000, -1000000, 1 / 1000, -(1 / 1000), 10 ^ (12 :: Int), -(10 ^ (12 :: Int))]

-- | The simplest fraction between two numbers: short, and inside.
simplestIn :: Rational -> Rational -> Rational
simplestIn a b
  | a >= b = a
  | a < 0 && b > 0 = 0
  | b <= 0 = negate (simplestIn (negate b) (negate a))
  | otherwise = go (0 :: Int) a b
  where
    go k x y
      | k > 400 = (x + y) / 2
      | next < y = next
      | x == whole = whole + 1 / fromInteger (floor (1 / (y - whole)) + 1)
      | otherwise = whole + 1 / go (k + 1) (1 / (y - whole)) (1 / (x - whole))
      where
        whole = fromInteger (floor x)
        next = whole + 1

-- | The functions whose sign matters and that have no other variable.
alone :: Need -> String -> [Term]
alone n v = nub [ t | t <- signs n, termVariables t == [v] ]

signs :: Need -> [Term]
signs n = [ fold (Sub a b) | Relation _ a b <- needRelations n ] ++ map fold (concatMap plain (needConditions n))
  where
    plain c = case c of
      NonZero t -> [t]
      NonNegative t -> [t]
      Positive t -> [t]
      _ -> []

-- | Where such a function is 0, solved, and rational roots enclosed.
places :: Need -> String -> Term -> [(Term, [Condition])]
places n v t = take 12 (solve (anchorsOf n) v t (Num 0))

-- | Numbers that bounds are about, to choose among the many zeros of a sine.
anchorsOf :: Need -> [Rational]
anchorsOf n = take 8 (nub (0 : [ q | Relation _ a b <- needRelations n, (Var _, t) <- [(a, b), (b, a)], null (termVariables t), Just q <- [roughly t], abs q < 10 ^ (300 :: Int) ]))

-- | A number close to a term without variables; the number itself if rational.
roughly :: Term -> Maybe Rational
roughly t
  | not (null (termVariables t)) = Nothing
  | Just q <- exactValue [] t = Just q
  | otherwise = (\b -> (lowerQ b + upperQ b) / 2) <$> evalBall 320 t

-- Solving ----------------------------------------------------------------------------

-- | Terms for the variable that make the first term equal to the second, which
-- does not have it, wherever the conditions hold and the first is defined.
solve :: [Rational] -> String -> Term -> Term -> [(Term, [Condition])]
solve anchors v = go (40 :: Int)
  where
    has t = v `elem` termVariables t
    go fuel t c0
      | fuel <= 0 || not (has t) = []
      | otherwise = case t of
          Var _ -> [(c, [])]
          Neg a -> next a (Neg c) []
          Add a b | not (has b) -> next a (Sub c b) []
                  | not (has a) -> next b (Sub c a) []
          Sub a b | not (has b) -> next a (Add c b) []
                  | not (has a) -> next b (Sub a c) []
          Mul a b | not (has b) -> next a (Div c b) [NonZero b]
                  | not (has a) -> next b (Div c a) [NonZero a]
                  | c == Num 0 -> next a (Num 0) [] ++ next b (Num 0) []
          Div a b | not (has b) -> next a (Mul c b) []
                  | not (has a) -> next b (Div a c) [NonZero c]
                  | c == Num 0 -> next a (Num 0) []
                  | otherwise -> next (Sub a (Mul c b)) (Num 0) []
          Pow a k | k < 0 -> next (Pow a (negate k)) (Div (Num 1) c) [NonZero c]
                  | k > 0 -> concat [ next a r cs | (r, cs) <- roots k c ]
          Fn f a -> concat [ next a r cs | (r, cs) <- inverse f c ]
          _ -> several fuel t c
      where
        c = fold c0
        next a r cs = [ (s, cs ++ more) | (s, more) <- go (fuel - 1) a r ]
    -- The variable in several places: a polynomial in it, or in one function
    -- of it.
    several fuel t c
      | (inner : _) <- repeated t, name <- freshFor [t, c], t' <- swap inner (Var name) t, not (has t') =
          [ (s, cs ++ more) | (r, cs) <- solve anchors name (Sub t' c) (Num 0), (s, more) <- go (fuel - 1) inner r ]
      | otherwise = polynomial v (fold (Sub t c))
    roots k c
      | c == Num 0 = [(Num 0, [])]
      | k == 1 = [(c, [])]
      | Just q <- number c, Just r <- rationalRootOf k q = (Num r, []) : [ (Num (negate r), []) | even k ]
      | k == 2 = [(Fn Sqrt c, [NonNegative c]), (Neg (Fn Sqrt c), [NonNegative c])]
      | even k = concat [ [(r, cs), (Neg r, cs)] | (r, cs) <- positive k c ]
      | otherwise = positive k c ++ [ (Neg r, cs) | (r, cs) <- positive k (fold (Neg c)) ]
    positive k c = [(Fn Exp (Div (Fn Log c) (Num (fromInteger k))), [Positive c])]
    inverse f c = case f of
      Exp -> [(Fn Log c, [Positive c])]
      Log -> [(Fn Exp c, [])]
      Sqrt -> [(Pow c 2, [NonNegative c])]
      Abs -> [(c, [NonNegative c]), (Neg c, [NonNegative c])]
      Sin -> turning [(0, [0, 1]), (1, [1 / 2]), (-1, [-1 / 2]), (1 / 2, [1 / 6, 5 / 6]), (-1 / 2, [-1 / 6, -5 / 6])] c
      Cos -> turning [(0, [1 / 2, -1 / 2]), (1, [0]), (-1, [1]), (1 / 2, [1 / 3, -1 / 3]), (-1 / 2, [2 / 3, -2 / 3])] c
      Zeta -> []
    -- Multiples of pi, in whole turns near the numbers of interest.
    turning table c = case number c >>= (`lookup` table) of
      Nothing -> []
      Just angles -> [ (fold (Mul (Num q) Pi), []) | k <- turns, a <- angles, let q = a + 2 * fromInteger k ]
    turns = nub (concat [ [k, k + 1, k - 1] | q <- anchors, let k = round (q / 6.283185307179586) :: Integer ])
    number c = case c of { Num q -> Just q; _ -> Nothing }

-- | The outermost functions that hold the variable, if it is always the same.
repeated :: Term -> [Term]
repeated t = case nub (outer t) of
  [f] -> [f]
  _ -> []
  where
    outer u = case u of
      Fn _ a | null (termVariables a) -> []
      Fn _ _ -> [u]
      Neg a -> outer a
      Add a b -> outer a ++ outer b
      Sub a b -> outer a ++ outer b
      Mul a b -> outer a ++ outer b
      Div a b -> outer a ++ outer b
      Pow a _ -> outer a
      _ -> []

swap :: Term -> Term -> Term -> Term
swap old new = go
  where
    go t | t == old = new
    go t = case t of
      Neg a -> Neg (go a)
      Add a b -> Add (go a) (go b)
      Sub a b -> Sub (go a) (go b)
      Mul a b -> Mul (go a) (go b)
      Div a b -> Div (go a) (go b)
      Pow a n -> Pow (go a) n
      _ -> t

freshFor :: [Term] -> String
freshFor ts = 'u' : replicate (1 + maximum (0 : map length (concatMap termVariables ts))) '\''

-- | Roots of a polynomial in the variable of degree one or two, with
-- coefficients that may have other variables; of a higher one with numbers for
-- coefficients, the rational roots that are met.
polynomial :: String -> Term -> [(Term, [Condition])]
polynomial v t = case fmap (map fold) (coefficients v t) of
  Just [b, a] | a /= Num 0 -> [(Div (Neg b) a, [NonZero a])]
  Just [c, b, a]
    | a == Num 0 -> [ (Div (Neg c) b, [NonZero b]) | b /= Num 0 ]
    | otherwise -> let d = fold (Sub (Pow b 2) (Mul (Num 4) (Mul a c)))
                       at s = (Div (s (Neg b) (Fn Sqrt d)) (Mul (Num 2) a), [NonZero a, NonNegative d])
                   in [at Add, at Sub]
  _ -> case toRatFun v t of
    Just (p, _) | Just rs <- realRoots p -> [ (Num q, []) | ExactRoot q <- rs ]
    _ -> []

-- | Coefficients from the constant up, for a degree up to two.
coefficients :: String -> Term -> Maybe [Term]
coefficients v = go
  where
    go t | v `notElem` termVariables t = Just [t]
    go t = case t of
      Var _ -> Just [Num 0, Num 1]
      Neg a -> map Neg <$> go a
      Add a b -> together Add a b
      Sub a b -> together Sub a b
      Mul a b -> do { p <- go a; q <- go b; times p q }
      Div a b | v `notElem` termVariables b -> map (`Div` b) <$> go a
      Pow a 1 -> go a
      Pow a 2 -> go a >>= \p -> times p p
      _ -> Nothing
    together f a b = do
      p <- go a
      q <- go b
      let k = max (length p) (length q)
          full x = take k (x ++ repeat (Num 0))
      Just (zipWith f (full p) (full q))
    times p q
      | length p + length q > 4 = Nothing
      | otherwise = Just [ foldr1 Add [ Mul a b | (i, a) <- zip [0 :: Int ..] p, (j, b) <- zip [0 ..] q, i + j == k ] | k <- [0 .. length p + length q - 2] ]

rationalRootOf :: Integer -> Rational -> Maybe Rational
rationalRootOf k q
  | k > 64 = Nothing
  | q < 0 = if even k then Nothing else negate <$> rationalRootOf k (negate q)
  | otherwise = (\a b -> fromInteger a / fromInteger b) <$> whole (numerator q) <*> whole (denominator q)
  where
    whole n = let r = search0 0 (2 ^ (bitsOf (fromInteger n) `div` fromInteger k + 1)) n in if r ^ k == n then Just r else Nothing
    search0 lo hi n
      | hi - lo <= 1 = if hi ^ k <= n then hi else lo
      | mid ^ k <= n = search0 mid hi n
      | otherwise = search0 lo mid n
      where mid = (lo + hi) `div` 2 :: Integer

-- Roots without a form --------------------------------------------------------------

-- | Cases with one variable left, over the reals: the others get small values.
oneLeft :: Need -> [Need]
oneLeft n = case needVars n of
  [] -> []
  [(_, Reals)] -> [n | any (\(Relation o _ _) -> o == Equal) (needRelations n)]
  [_] -> []
  vs -> fair [ oneLeft (put v t [] n) | v <- vs, t <- take 8 (valuesFor n v) ]

-- | Is one of the equations solved in an interval on which all else holds?
onInterval :: Need -> Bool
onInterval n = case needVars n of
  [(v, Reals)] -> or [ all (relationOn box) others && all (conditionOn box) (needConditions n) && all typeHolds (needTypes n)
                     | (Relation Equal a b, others) <- splits (needRelations n), let t = Sub a b
                     , (_, (lo, hi)) <- signChanges v t, let box = [(v, Interval lo hi)], isJust (evalInterval box t) ]
  _ -> False
  where
    typeHolds (d, t) = maybe False (fits d) (exactValue [] t)

relationOn :: [(String, Interval)] -> Relation -> Bool
relationOn box r@(Relation o a b)
  | null (termVariables a ++ termVariables b) = relationClosed r
  | otherwise = fromMaybe False (compared o <$> evalInterval box a <*> evalInterval box b)
      || (o `elem` [Equal, AtMost, AtLeast] && compareTerms a b == Same)
  where
    compared p x y = case p of
      Less -> certainlyLess x y
      AtMost -> certainlyAtMost x y
      Greater -> certainlyLess y x
      AtLeast -> certainlyAtMost y x
      Unequal -> certainlyLess x y || certainlyLess y x
      Equal -> False

conditionOn :: [(String, Interval)] -> Condition -> Bool
conditionOn box c
  | null (conditionVariables c) = conditionClosed c
  | otherwise = case c of
      NonZero t -> relationOn box (Relation Unequal t (Num 0))
      NonNegative t -> relationOn box (Relation AtLeast t (Num 0))
      Positive t -> relationOn box (Relation Greater t (Num 0))
      _ -> False

-- | Where a function of one variable changes its sign, looking at a grid: a
-- number close to the place, and an interval with different signs at its ends,
-- both certain.
signChanges :: String -> Term -> [(Rational, (Double, Double))]
signChanges v t = take 12 [ (toRational ((lo + hi) / 2), (lo, hi)) | ((a, s), (b, s')) <- zip known (drop 1 known), s /= s', let (lo, hi) = narrow (60 :: Int) s a b ]
  where
    known = [ (x, s) | x <- grid, Just s <- [signAt x] ]
    signAt x = evalInterval [(v, point x)] t >>= \(Interval p q) -> if p > 0 then Just True else if q < 0 then Just False else Nothing
    narrow k s a b
      | k == 0 || m <= a || m >= b = (a, b)
      | otherwise = case signAt m of
          Just s' | s' == s -> narrow (k - 1) s m b
                  | otherwise -> narrow (k - 1) s a m
          Nothing -> (a, b)
      where m = (a + b) / 2
    grid = map negate (reverse positives) ++ [0] ++ positives
    positives = [1.0e-9, 1.0e-6, 1.0e-3, 1.0e-2, 0.1] ++ [ fromIntegral k / 4 | k <- [1 .. 40 :: Int] ] ++ [12, 15, 20, 30, 50, 100, 300, 1000, 1.0e4, 1.0e6, 1.0e9, 1.0e12]
