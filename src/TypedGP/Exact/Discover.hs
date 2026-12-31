-- | Search for identities and inequalities in one real variable.
--
-- Every expression up to a size is built from @x@, 1 and 2 with the unary
-- functions and the four operations, and evaluated at fixed points. Two
-- expressions that agree at every point where both are defined are a candidate
-- identity; two that are ordered at every such point, and touch at one of them,
-- are a candidate inequality. Touching is required because without it almost
-- every pair is ordered somewhere trivially, like x <= x + 1.
--
-- Each candidate then meets the earlier phases, in order:
--
-- 1. the exact layer and the counterexample search ('checkWith'): a
--    counterexample refutes it, and a proof by the exact layer marks it as
--    following by normalisation, so not a discovery;
-- 2. the earlier survivors: a candidate that is an earlier one with @x@
--    replaced by a subterm, or is connected to earlier ones by a chain, is
--    redundant;
-- 3. what is left is a survivor, ready for the registry and for Lean.
--
-- The numbers that matter are the shares: how many candidates were false, how
-- many were trivial, how many redundant, and how many are left.
module TypedGP.Exact.Discover
  ( DiscoverConfig (..)
  , defaultDiscover
  , Kind (..)
  , Fate (..)
  , Candidate (..)
  , discover
  , expressionCounts
  , expressions
  , termSize
  , evalDouble
  , renderFate
  ) where

import Data.Function (on)
import Data.List (groupBy, nub, sortOn)
import Data.Word (Word64)

import TypedGP.Exact.Check (Verdict (..), checkWith)
import TypedGP.Exact.Normal (Outcome (..), compareTerms)
import TypedGP.Exact.Term

data DiscoverConfig = DiscoverConfig
  { dcIdentitySize :: !Int
    -- ^ Largest expression, in nodes, on either side of an identity.
  , dcInequalitySize :: !Int
    -- ^ Largest sum of the two sides' sizes for an inequality.
  , dcBudget :: !Int
    -- ^ Values the counterexample search tries for each candidate.
  , dcSeed :: !Word64
  , dcLimit :: !Int
    -- ^ Most candidates of each kind examined, smallest first.
  }
  deriving (Show)

defaultDiscover :: DiscoverConfig
defaultDiscover = DiscoverConfig 4 6 3000 1 3000

data Kind = Identity | Inequality
  deriving (Eq, Show)

data Fate
  = FalseClaim String
    -- ^ Refuted: how, with the values.
  | Trivial String
    -- ^ Proved by the exact layer alone.
  | Redundant String
    -- ^ Follows from earlier survivors: how.
  | Survivor
  | DomainArtefact
    -- ^ The sides are defined in different places; not judged.
  deriving (Eq, Show)

data Candidate = Candidate
  { candKind :: !Kind
  , candClaim :: !Claim
  , candSize :: !Int
  , candFate :: !Fate
  }
  deriving (Show)

renderFate :: Fate -> String
renderFate f = case f of
  FalseClaim how -> "false: " ++ how
  Trivial how -> "follows by normalisation (" ++ how ++ ")"
  Redundant how -> "redundant: " ++ how
  Survivor -> "survivor"
  DomainArtefact -> "sides defined in different places"

termSize :: Term -> Int
termSize t = case t of
  Neg a -> 1 + termSize a
  Add a b -> 1 + termSize a + termSize b
  Sub a b -> 1 + termSize a + termSize b
  Mul a b -> 1 + termSize a + termSize b
  Div a b -> 1 + termSize a + termSize b
  Pow a _ -> 1 + termSize a
  Fn _ a -> 1 + termSize a
  _ -> 1

x :: Term
x = Var "x"

-- | Every expression of exactly each size from 1 up to the given one, one per
-- list. Repeats are left in; 'discover' removes them by their values.
expressions :: Int -> [[Term]]
expressions top = levels
  where
    levels = [ level s | s <- [1 .. top] ]
    level :: Int -> [Term]
    level 1 = [x, Num 0, Num 1, Num 2]
    level s = filter (not . compoundConstant)
                ([ u a | a <- below (s - 1), u <- unary ]
                 ++ [ op a b | k <- [1 .. s - 2], a <- below k, b <- below (s - 1 - k), op <- [Add, Sub, Mul, Div] ])
    -- A part without x that is not 0, 1 or 2, such as sin(1) or 2 + 2. Every
    -- statement would otherwise come back once for each such constant.
    compoundConstant t = not (hasX t)
    below k = case drop (k - 1) levels of
      (l : _) -> l
      [] -> []
    -- zeta is left out: the search was fixed in phase 4, before zeta joined
    -- the claim language.
    unary = [Neg, (`Pow` 2), (`Pow` (-1))] ++ [ Fn f | f <- [minBound .. maxBound], f /= Zeta ]

-- | The points every expression is evaluated at.
points :: [Double]
points = [-2.7, -1.3, -0.6, -0.15, 0, 0.35, 0.8, 1, 1.45, 2.2, 3.1, 4.6]

-- | Value at a point, or Nothing outside the domain.
evalDouble :: Double -> Term -> Maybe Double
evalDouble v t = case t of
  Num q -> finite (fromRational q)
  Pi -> Just pi
  Euler -> Just (exp 1)
  Var _ -> Just v
  Neg a -> negate <$> go a
  Add a b -> (+) <$> go a <*> go b
  Sub a b -> (-) <$> go a <*> go b
  Mul a b -> (*) <$> go a <*> go b
  Div a b -> do
    p <- go a
    q <- go b
    if q == 0 then Nothing else finite (p / q)
  Pow a k -> do
    p <- go a
    if p == 0 && k < 0 then Nothing else finite (p ^^ k)
  Fn f a -> go a >>= \p -> case f of
    Sin -> Just (sin p)
    Cos -> Just (cos p)
    Exp -> finite (exp p)
    Log -> if p > 0 then Just (log p) else Nothing
    Sqrt -> if p >= 0 then Just (sqrt p) else Nothing
    Abs -> Just (abs p)
    Zeta -> Nothing
  Big {} -> Nothing
  where
    go = evalDouble v
    finite y = if isNaN y || isInfinite y || abs y > 1e12 then Nothing else Just y

type Profile = [Maybe Double]

profile :: Term -> Profile
profile t = [ evalDouble p t | p <- points ]

close :: Double -> Double -> Bool
close a b = abs (a - b) <= 1e-9 * (1 + abs a + abs b)

-- | Values at the points where both are defined, if there are at least six.
common :: Profile -> Profile -> Maybe [(Double, Double)]
common p q = let both = [ (a, b) | (Just a, Just b) <- zip p q ] in if length both >= 6 then Just both else Nothing

-- | Defined at the same points. A statement whose sides are defined in
-- different places is true under TypedGP's reading ("wherever both sides are
-- defined") for a cheap reason: one side confines the variable to where the
-- other simplifies, as in x = exp(log x). Such candidates are counted, not
-- judged.
sameDomain :: Profile -> Profile -> Bool
sameDomain p q = and (zipWith (\a b -> isJust' a == isJust' b) p q)
  where
    isJust' = maybe False (const True)

-- | One expression for each profile seen, the smallest, and only expressions
-- defined at six points at least.
distinct :: [Term] -> [(Term, Profile)]
distinct ts = concat [ representatives (map snd g) | g <- groupBy ((==) `on` fst) (sortOn fst keyed) ]
  where
    -- Within one profile, the expressions whose exact normal forms differ;
    -- sortOn is stable, so the first kept is the first given, and callers
    -- give smaller expressions first.
    representatives = foldl (\kept e@(t, _) -> if any (\(k, _) -> compareTerms k t == Same) kept then kept else kept ++ [e]) []
    keyed = [ (key p, (t, p)) | t <- ts, let p = profile t, length [ () | Just _ <- p ] >= 6 ]
    key = map (fmap (\v -> round (v * 1e7) :: Integer))

claimOf :: Op -> Term -> Term -> Claim
claimOf o a b = Claim [("x", Reals)] [] (Relation o a b)

-- | Expressions generated, those defined at six points or more, and those
-- kept: the rest were merged into a kept one with the same exact normal form,
-- so each of them is an identity that follows by normalisation and is never
-- a candidate.
expressionCounts :: DiscoverConfig -> (Int, Int, Int)
expressionCounts cfg = (length generated, length [ () | t <- generated, length [ () | Just _ <- profile t ] >= 6 ], length (distinct generated))
  where
    generated = concat (expressions (max (dcIdentitySize cfg) (dcInequalitySize cfg - 1)))

discover :: DiscoverConfig -> [Candidate]
discover cfg = judgeAll cfg (take (dcLimit cfg) identities ++ take (dcLimit cfg) inequalities)
  where
    exprs = sortOn (\(t, _) -> (termSize t, t)) (distinct (concat (expressions (max (dcIdentitySize cfg) (dcInequalitySize cfg - 1)))))
    forIdentity = [ e | e@(t, _) <- exprs, termSize t <= dcIdentitySize cfg ]
    identities =
      sortOn candSize
        [ Candidate Identity (claimOf Equal a b) (termSize a + termSize b) (if sameDomain pa pb then Survivor else DomainArtefact)
        | (i, (a, pa)) <- zip [0 :: Int ..] forIdentity, (j, (b, pb)) <- zip [0 ..] forIdentity, i < j
        , hasX a || hasX b
        , Just vs <- [common pa pb], all (uncurry close) vs ]
    forInequality = [ e | e@(t, _) <- exprs, termSize t < dcInequalitySize cfg ]
    inequalities =
      sortOn candSize
        [ Candidate Inequality (claimOf AtMost a b) (termSize a + termSize b) (if sameDomain pa pb then Survivor else DomainArtefact)
        | (a, pa) <- forInequality, (b, pb) <- forInequality, a /= b
        , termSize a + termSize b <= dcInequalitySize cfg
        , hasX a || hasX b
        , Just vs <- [common pa pb]
        , length vs >= 8
        , all (\(u, v) -> u <= v || close u v) vs
        , any (uncurry close) vs
        , any (\(u, v) -> not (close u v)) vs ]

hasX :: Term -> Bool
hasX t = "x" `elem` termVariables t

-- | Judge candidates in order, smallest first, so that redundancy is measured
-- against the survivors before each one.
judgeAll :: DiscoverConfig -> [Candidate] -> [Candidate]
judgeAll cfg = go []
  where
    go _ [] = []
    go survivors (c : rest)
      | candFate c == DomainArtefact = c : go survivors rest
      | otherwise =
      let fate = judge cfg survivors c
          c' = c { candFate = fate }
      in c' : go (if fate == Survivor then survivors ++ [c'] else survivors) rest

judge :: DiscoverConfig -> [Candidate] -> Candidate -> Fate
judge cfg survivors c = case fst (checkWith (dcBudget cfg) (dcSeed cfg) (candClaim c)) of
  Refuted how env -> FalseClaim (how ++ (if null env then "" else " at " ++ unwords [ v ++ " = " ++ show' q | (v, q) <- env ]))
  Proved how _ -> Trivial how
  Undecided _ -> maybe Survivor Redundant (redundancy survivors c)
  where
    show' q = renderTerm (Num q)

-- | Why a candidate follows from earlier survivors, if it does.
--
-- Earlier identities are used as rewrite rules, from the larger side to the
-- smaller, with x standing for any term, anywhere inside a term. A candidate
-- whose two sides rewrite to the same thing, or to an earlier survivor with x
-- replaced by a subterm (an inequality also times a positive number), or that
-- is joined to earlier ones by a chain, adds nothing.
redundancy :: [Candidate] -> Candidate -> Maybe String
redundancy survivors c
  | candKind c == Identity && (lhs' == rhs' || same lhs' rhs') = Just "both sides rewrite to the same term with earlier identities"
  | otherwise = case [ why | Just why <- map instanceOf survivors ] of
      (why : _) -> Just why
      [] -> chain
  where
    Relation _ lhs rhs = claimConclusion (candClaim c)
    rules = [ orient l r | s <- survivors, candKind s == Identity, let Relation _ l r = claimConclusion (candClaim s) ]
    lhs' = rewrite rules lhs
    rhs' = rewrite rules rhs
    difference = Sub rhs' lhs'
    substitutions = nub [ u | u <- subterms difference, hasX u ]
    instanceOf s =
      let Relation _ l r = claimConclusion (candClaim s)
          d = Sub (rewrite rules r) (rewrite rules l)
          matches u = case candKind c of
            Identity -> candKind s == Identity && any (same difference) [ Mul (Num k) (replaceX u d) | k <- multiples ++ map negate multiples ]
            Inequality -> case candKind s of
              Inequality -> any (same difference) [ Mul (Num k) (replaceX u d) | k <- multiples ]
              Identity -> False
      in case filter matches substitutions of
           (u : _) -> Just ("the earlier " ++ renderRelation (claimConclusion (candClaim s))
                            ++ (if u == x then "" else ", with x replaced by " ++ renderTerm u))
           [] -> Nothing
    same p q = compareTerms p q == Same
    multiples = [1, 2, 1 / 2, 3, 1 / 3, 4, 1 / 4]
    -- Ordered through a chain of earlier inequalities, after rewriting.
    chain
      | candKind c /= Inequality = Nothing
      | otherwise =
          let edges = [ (rewrite rules l, rewrite rules r) | s <- survivors, candKind s == Inequality, let Relation _ l r = claimConclusion (candClaim s) ]
              reach = closure edges [lhs']
          in if rhs' `elem` reach && rhs' /= lhs' then Just "a chain of earlier inequalities" else Nothing
    closure edges = grow
      where
        grow seen = let next = nub (seen ++ [ q | (p, q) <- edges, p `elem` seen ]) in if length next == length seen then seen else grow next

-- | A rule from the larger side to the smaller; equal sizes by the order of
-- terms, so that no rule undoes another.
orient :: Term -> Term -> (Term, Term)
orient a b = if (termSize a, a) > (termSize b, b) then (a, b) else (b, a)

-- | Rewrite innermost first until nothing changes, at most 'rewriteSteps'
-- passes; each rule's x matches any term.
rewrite :: [(Term, Term)] -> Term -> Term
rewrite rules = go rewriteSteps
  where
    go :: Int -> Term -> Term
    go 0 t = t
    go n t = let t' = pass t in if t' == t then t else go (n - 1) t'
    pass t = atRoot (children pass t)
    atRoot t = case [ replaceX u r | (l, r) <- rules, Just u <- [match l t] ] of
      (t' : _) -> t'
      [] -> t

rewriteSteps :: Int
rewriteSteps = 30

-- | Apply a function to the immediate parts of a term.
children :: (Term -> Term) -> Term -> Term
children f t = case t of
  Neg a -> Neg (f a)
  Add a b -> Add (f a) (f b)
  Sub a b -> Sub (f a) (f b)
  Mul a b -> Mul (f a) (f b)
  Div a b -> Div (f a) (f b)
  Pow a k -> Pow (f a) k
  Fn g a -> Fn g (f a)
  _ -> t

-- | The term x stands for, if the pattern matches; every x the same term.
match :: Term -> Term -> Maybe Term
match pattern t = go pattern t Nothing >>= id
  where
    go :: Term -> Term -> Maybe Term -> Maybe (Maybe Term)
    go p u bound = case (p, u) of
      (Var "x", _) -> case bound of
        Nothing -> Just (Just u)
        Just b -> if b == u then Just (Just b) else Nothing
      (Neg a, Neg a') -> go a a' bound
      (Add a b, Add a' b') -> go a a' bound >>= go b b'
      (Sub a b, Sub a' b') -> go a a' bound >>= go b b'
      (Mul a b, Mul a' b') -> go a a' bound >>= go b b'
      (Div a b, Div a' b') -> go a a' bound >>= go b b'
      (Pow a k, Pow a' k') | k == k' -> go a a' bound
      (Fn g a, Fn g' a') | g == g' -> go a a' bound
      _ -> if p == u then Just bound else Nothing

replaceX :: Term -> Term -> Term
replaceX u t = case t of
  Var "x" -> u
  Neg a -> Neg (replaceX u a)
  Add a b -> Add (replaceX u a) (replaceX u b)
  Sub a b -> Sub (replaceX u a) (replaceX u b)
  Mul a b -> Mul (replaceX u a) (replaceX u b)
  Div a b -> Div (replaceX u a) (replaceX u b)
  Pow a k -> Pow (replaceX u a) k
  Fn f a -> Fn f (replaceX u a)
  _ -> t

subterms :: Term -> [Term]
subterms t = t : case t of
  Neg a -> subterms a
  Add a b -> subterms a ++ subterms b
  Sub a b -> subterms a ++ subterms b
  Mul a b -> subterms a ++ subterms b
  Div a b -> subterms a ++ subterms b
  Pow a _ -> subterms a
  Fn _ a -> subterms a
  _ -> []
