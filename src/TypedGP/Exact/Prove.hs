{-# LANGUAGE CPP #-}
-- | Proof search for claims with finite sums and products, polynomial and
-- rational inequalities, and absolute values.
--
-- Only decidable or certificate-producing steps are used, each sound on its
-- own; a proof is the tree of the steps that closed every goal.
--
-- * __Normal form.__ Both sides as quotients of polynomials ("Normal").
-- * __One variable.__ An exact decision by Sturm sequences ("Univariate").
-- * __Cases.__ @abs(u)@ is @u@ where @u >= 0@ and @-u@ where @u <= 0@; both
--   cases are proved.
-- * __Certificate.__ The goal, times a positive multiplier, written as a
--   nonnegative combination of the facts, their pairwise products, squares of
--   variables and a nonnegative constant, the combination found by an exact
--   simplex method over the rationals. With a strict goal, the combination
--   must carry a strict part.
-- * __Induction__ on a natural variable in the bounds of a sum or product,
--   from the least value the assumptions allow. The step writes the sums and
--   products at @n + 1@ through those at @n@ by taking off their last terms,
--   then closes with the hypothesis: an equation when the goal is the
--   hypothesis times a factor that is not zero, otherwise a certificate.
-- * __Lemmas.__ A sum or product in one natural variable is given a rational
--   closed form fitted to its exact values; the closed form is then proved by
--   induction, and only then used.
--
-- Claims hold where their sides are defined, as elsewhere in the exact
-- layer. Induction proves first that the parts of the claim outside the sums
-- are defined for every value, so that the hypothesis is never empty.
module TypedGP.Exact.Prove
  ( Proof (..)
  , derive
  , proveWith
  , renderProof
  , feasible
  , fitRational
  , defaultFuel
  , conditionShown
  ) where

#if !MIN_VERSION_base(4,20,0)
import Data.List (foldl')
#endif
import Data.List (nub)
import Data.Maybe (isJust, mapMaybe)
import Data.Ratio (denominator, numerator)

import TypedGP.Exact.Limits (bitsOf, certificateWork)
import TypedGP.Exact.Normal (Condition (..), Outcome (..), compareTerms, conditionVariables, conditionsOf, normalForms, replaceInCondition)
import TypedGP.Exact.Poly
import TypedGP.Exact.Term
import TypedGP.Exact.Univariate (Decision (..), decideUnivariate, toRatFun)

-- | A proof: its steps, indented by depth.
newtype Proof = Proof { proofSteps :: [(Int, String)] }
  deriving (Eq, Show)

renderProof :: Proof -> String
renderProof (Proof steps) = unlines [ replicate (2 * d) ' ' ++ s | (d, s) <- steps ]

-- | How deep the search may nest: cases, induction, lemmas and side goals each
-- take one.
defaultFuel :: Int
defaultFuel = 7

-- | A derivation of the relation from the assumptions, wherever both sides are
-- defined. It does not ask whether there are such values: that, and the name
-- of proof, is for "TypedGP.Exact.Standing".
derive :: Claim -> Maybe Proof
derive = proveWith defaultFuel

proveWith :: Int -> Claim -> Maybe Proof
proveWith fuel c = Proof <$> closeGoal fuel (Goal (claimVariables c) (claimAssumptions c) (claimConclusion c))

data Goal = Goal
  { goalVars :: [(String, Domain)]
  , goalFacts :: [Relation]
  , goalConclusion :: Relation
  }

type Steps = [(Int, String)]

step :: String -> Steps
step s = [(0, s)]

nested :: Steps -> Steps
nested = map (\(d, s) -> (d + 1, s))

firstJust :: [Maybe a] -> Maybe a
firstJust ms = case [ x | Just x <- ms ] of
  (x : _) -> Just x
  [] -> Nothing

relationTerms :: Relation -> [Term]
relationTerms (Relation _ a b) = [a, b]

goalTerms :: Goal -> [Term]
goalTerms g = concatMap relationTerms (goalConclusion g : goalFacts g)

-- The search --------------------------------------------------------------------------

closeGoal :: Int -> Goal -> Maybe Steps
closeGoal fuel g
  | fuel <= 0 = Nothing
  | any hasBig (goalTerms g) = closeBig fuel g
  | otherwise = firstJust
      [ byNormal g
      , byUnivariate g
      , byCases fuel g
      , byCertificate g
      ]

-- | With sums or products present.
closeBig :: Int -> Goal -> Maybe Steps
closeBig fuel g0 =
  let (g, lowered) = lowerGoal fuel g0
      atomized = atomize g
  in fmap (lowered ++) (firstJust
       [ byNormal g
       , byHypothesis fuel atomized
       , byLemmas fuel g
       , (legend atomized ++) <$> byCertificate (atomGoal atomized)
       , if fuel >= 3 then byInduction fuel g else Nothing
       ])

-- | Does a condition hold for all values of these types that satisfy these
-- facts? A bound index becomes a whole-number variable between its limits.
conditionShown :: Int -> [(String, Domain)] -> [Relation] -> Condition -> Bool
conditionShown fuel vars facts cond = case cond of
  NonZero t -> shown (Relation Unequal t (Num 0))
  NonNegative t -> shown (Relation AtLeast t (Num 0))
  Positive t -> shown (Relation Greater t (Num 0))
  MayBeEmpty _ lo hi -> shown (Relation AtLeast hi lo)
  Whole t -> whole t
  Within k lo hi c ->
    let used = map fst vars ++ termVariables lo ++ termVariables hi ++ concatMap termVariables (concatMap relationTerms facts) ++ conditionVariables c
        k' = if k `elem` map fst vars then k ++ replicate (1 + maximum (map length used)) '\'' else k
    in conditionShown fuel ((k', Integers) : vars) (Relation AtLeast (Var k') lo : Relation AtMost (Var k') hi : facts) (replaceInCondition k (Var k') c)
  where
    -- First with the facts about the variables concerned alone.
    shown r =
      let vs = nub (concatMap termVariables (relationTerms r))
          near = [ f | f <- facts, all (`elem` vs) (concatMap termVariables (relationTerms f)) ]
      in isJust (closeGoal fuel (Goal vars near r)) || (length near < length facts && isJust (closeGoal fuel (Goal vars facts r)))
    whole t = case t of
      Num r -> denominator r == 1
      Var v -> lookup v vars `elem` [Just Naturals, Just Integers]
      Neg a -> whole a
      Add a b -> whole a && whole b
      Sub a b -> whole a && whole b
      Mul a b -> whole a && whole b
      Pow a n -> n >= 0 && whole a
      Fn Abs a -> whole a
      _ -> False

-- Normal form ---------------------------------------------------------------------------

byNormal :: Goal -> Maybe Steps
byNormal g = case compareTerms a b of
  Same | o `elem` [Equal, AtMost, AtLeast] -> Just (step "Both sides have the same normal form.")
  Differ d | holdsOrd (compare d 0) -> Just (step ("The difference of the sides is the constant " ++ renderTerm (Num d) ++ "."))
  _ -> Nothing
  where
    Relation o a b = goalConclusion g
    holdsOrd ord = case o of
      Equal -> ord == EQ
      Unequal -> ord /= EQ
      Less -> ord == LT
      AtMost -> ord /= GT
      Greater -> ord == GT
      AtLeast -> ord /= LT

-- One variable ---------------------------------------------------------------------------

byUnivariate :: Goal -> Maybe Steps
byUnivariate g = case nub (concatMap termVariables (goalTerms g)) of
  [v] | all (isJust . toRatFun v . (\(Relation _ a b) -> Sub a b)) (goalConclusion g : goalFacts g)
      , decideUnivariate v (maybe Reals id (lookup v (goalVars g))) (goalFacts g) (goalConclusion g) == Holds
      -> Just (step ("Decided exactly in " ++ v ++ ": the real roots of every polynomial isolated by Sturm sequences, the signs checked on every piece."))
  _ -> Nothing

-- Cases on absolute values -------------------------------------------------------------------

byCases :: Int -> Goal -> Maybe Steps
byCases fuel g = case mapMaybe innermostAbs (goalTerms g) of
  [] -> Nothing
  (u : _) -> do
    let branch sign o = Goal (goalVars g)
          (Relation o u (Num 0) : map (onRelation (replaceAbs u sign)) (goalFacts g))
          (onRelation (replaceAbs u sign) (goalConclusion g))
    p <- closeGoal (fuel - 1) (branch id AtLeast)
    q <- closeGoal (fuel - 1) (branch Neg AtMost)
    Just (step ("Cases on the sign of " ++ renderTerm u ++ ".")
          ++ nested (step ("Where " ++ renderTerm u ++ " >= 0:") ++ nested p)
          ++ nested (step ("Where " ++ renderTerm u ++ " <= 0:") ++ nested q))

onRelation :: (Term -> Term) -> Relation -> Relation
onRelation f (Relation o a b) = Relation o (f a) (f b)

-- | The argument of an @abs@ that has no @abs@ inside.
innermostAbs :: Term -> Maybe Term
innermostAbs t = firstJust (map innermostAbs (children t) ++ [here])
  where
    here = case t of
      Fn Abs u -> Just u
      _ -> Nothing

children :: Term -> [Term]
children t = case t of
  Neg a -> [a]
  Add a b -> [a, b]
  Sub a b -> [a, b]
  Mul a b -> [a, b]
  Div a b -> [a, b]
  Pow a _ -> [a]
  Fn _ a -> [a]
  Big _ _ lo hi _ -> [lo, hi]
  _ -> []

replaceAbs :: Term -> (Term -> Term) -> Term -> Term
replaceAbs u sign = go
  where
    go t = case t of
      Fn Abs a | a == u -> sign u
      Neg a -> Neg (go a)
      Add a b -> Add (go a) (go b)
      Sub a b -> Sub (go a) (go b)
      Mul a b -> Mul (go a) (go b)
      Div a b -> Div (go a) (go b)
      Pow a n -> Pow (go a) n
      Fn f a -> Fn f (go a)
      _ -> t

-- Certificates ----------------------------------------------------------------------------------

-- | A fact or goal as a polynomial: nonnegative, or positive when strict;
-- with how to write it.
data Sign = Sign { signPoly :: Poly, signStrict :: Bool, signLabel :: String }

byCertificate :: Goal -> Maybe Steps
byCertificate g = do
  let rels = goalFacts g ++ [goalConclusion g]
  (fracs, names) <- normalForms [ Sub a b | Relation _ a b <- rels ]
  let tagged = zip [ o | Relation o _ _ <- rels ] fracs
      factFracs = take (length (goalFacts g)) tagged
      Relation goalOp _ _ = goalConclusion g
      (_, (gn, gd)) = last' (goalOp, (zeroP, constP 1)) tagged
      render = renderP nameOf
      nameOf i = case drop i names of
        (v : _) -> v
        [] -> "?"
      sign p strict = Sign p strict (render p)
      -- Facts whose denominator is a constant.
      plain = concat [ signsOf o (scaleP (1 / c) n) | (o, (n, d)) <- factFracs, Just c <- [constantOf d], c /= 0 ]
      natural = [ sign (varP i) False | (i, v) <- zip [0 ..] names, lookup v (goalVars g) == Just Naturals ]
      squares = [ Sign (mulP (varP i) (varP i)) False (nameOf i ++ "^2") | i <- indices ]
             -- Even powers too large for a square of something in the list.
             ++ [ Sign (fromTermsP [(m, 1)]) False (render (fromTermsP [(m, 1)]))
                | m <- take 8 (nub [ m | (_, (n, _)) <- tagged, (m, _) <- termsP n ]), all (even . snd) m, any ((> 64) . snd) m ]
             ++ (if length names <= 3
                   then [ Sign (powP (op (varP i) (varP j)) 2) False ("(" ++ nameOf i ++ sym ++ nameOf j ++ ")^2")
                        | i <- indices, j <- indices, i < j, (op, sym) <- [(addP, " + "), (subP, " - ")] ]
                   else [])
      indices = [0 .. length names - 1]
      simple = take 20 (nub' (plain ++ natural))
      -- The sign of a denominator, from the simple facts.
      signOf d = case constantOf d of
        Just c | c > 0 -> Just (1, [])
               | c < 0 -> Just (-1, [])
               | otherwise -> Nothing
        Nothing -> case (certify render (simple ++ squares) [constP 1] (sign d True), certify render (simple ++ squares) [constP 1] (sign (negP d) True)) of
          (Just w, _) -> Just (1, step (render d ++ " > 0:") ++ nested (map ((,) 0) w))
          (_, Just w) -> Just (-1, step (render d ++ " < 0:") ++ nested (map ((,) 0) w))
          _ -> Nothing :: Maybe (Rational, Steps)
      clearedWith = [ (signsOf o (scaleP s n), (scaleP s d, why)) | (o, (n, d)) <- factFracs, Nothing <- [constantOf d], Just (s, why) <- [signOf d] ]
      cleared = concatMap fst clearedWith
      positiveDens = nubOn fst (map snd clearedWith)
      base = take 22 (nub' (plain ++ natural ++ cleared)) ++ squares
      multipliers = constP 1 : map fst positiveDens
      signsOf o p = case o of
        AtLeast -> [sign p False]
        Greater -> [sign p True]
        AtMost -> [sign (negP p) False]
        Less -> [sign (negP p) True]
        Equal -> [sign p False, sign (negP p) False]
        Unequal -> []
  (gs, goalWhy) <- signOf gd
  let target = scaleP gs gn
      attempt p strict = certify render base multipliers (sign p strict)
      witness = case goalOp of
        AtLeast -> attempt target False
        Greater -> attempt target True
        AtMost -> attempt (negP target) False
        Less -> attempt (negP target) True
        Equal -> (++) <$> attempt target False <*> attempt (negP target) False
        Unequal -> firstJust [attempt target True, attempt (negP target) True]
  w <- witness
  let denominators = goalWhy ++ concatMap snd positiveDens
  Just (step "A certificate, checked exactly:" ++ nested (denominators ++ map ((,) 0) w))
  where
    last' d xs = case reverse xs of
      (x : _) -> x
      [] -> d
    nubOn f = foldr (\x acc -> if any ((== f x) . f) acc then acc else x : acc) []

nub' :: [Sign] -> [Sign]
nub' = go []
  where
    go _ [] = []
    go seen (s : rest)
      | (signPoly s, signStrict s) `elem` seen || isZeroP (signPoly s) = go seen rest
      | otherwise = s : go ((signPoly s, signStrict s) : seen) rest

-- | Is some multiplier times the goal a nonnegative combination of the facts,
-- their pairwise products and a constant, with a strict part if the goal is
-- strict? A positive multiplier keeps the sign of the goal. The combination
-- found is checked again in exact arithmetic before it is believed, and
-- returned written out.
certify :: (Poly -> String) -> [Sign] -> [Poly] -> Sign -> Maybe [String]
certify render base multipliers (Sign goal strict _)
  | cells > toInteger certificateWork = Nothing
  | otherwise = firstJust (map attempt multipliers)
  where
    -- The monomials in all products of pairs, before they are worked out.
    cells = toInteger (sum (map (termCount . signPoly) base)) ^ (2 :: Int) :: Integer
    products = base ++ [ Sign (mulP p q) (s && t) ("[" ++ a ++ "] * [" ++ b ++ "]")
                       | (i, Sign p s a) <- zip [0 :: Int ..] base, (j, Sign q t b) <- zip [0 ..] base, i <= j ]
    attempt m = do
      let target = mulP m goal
          columns = map signPoly products ++ [constP 1]
          monomials = nub (concatMap (map fst . termsP) (target : columns))
          coefficient p mono = maybe 0 id (lookup mono (termsP p))
          rows cols = [ [ coefficient col mono | col <- cols ] | mono <- monomials ]
          combination xs = foldl' addP zeroP [ scaleP x (signPoly p) | (x, p) <- zip xs products ]
          terms xs = [ "+ " ++ renderTerm (Num x) ++ " * [" ++ signLabel p ++ "]" | (x, p) <- zip xs products, x /= 0 ]
          times = if m == constP 1 then "" else "(" ++ render m ++ ") * "
      if not strict
        then do
          xs <- solve (rows columns) [ coefficient target mono | mono <- monomials ]
          let (lambdas, c) = splitLast xs
          if all (>= 0) xs && isZeroP (subP (addP (combination lambdas) (constP c)) target) then Just () else Nothing
          Just ((times ++ "[" ++ render goal ++ "] =") : terms lambdas ++ [ "+ " ++ renderTerm (Num c) | c /= 0 ])
        else do
          let cols = columns ++ [negP target]
              strictPart xs = sum [ x | (x, p) <- zip xs products, signStrict p ]
              normalisation = [ if signStrict p then 1 else 0 | p <- products ] ++ [1, 0]
          xs <- solve (rows cols ++ [normalisation]) (map (const 0) monomials ++ [1])
          let (rest, t) = splitLast xs
              (lambdas, c) = splitLast rest
          if all (>= 0) xs && strictPart lambdas + c == 1
               && isZeroP (subP (addP (combination lambdas) (constP c)) (scaleP t target))
            then Just ()
            else Nothing
          Just (if t > 0
                  then (renderTerm (Num t) ++ " * " ++ times ++ "[" ++ render goal ++ "] =") : terms lambdas
                         ++ [ "+ " ++ renderTerm (Num c) | c /= 0 ] ++ ["with a strict part, so the left side is positive"]
                  else "The facts contradict each other: 0 =" : terms lambdas ++ [ "+ " ++ renderTerm (Num c) | c /= 0 ] ++ ["with a strict part"])
    splitLast xs = case reverse xs of
      (x : before) -> (reverse before, x)
      [] -> ([], 0)

-- | Has @A x = b@ a solution with @x >= 0@? The first phase of the simplex
-- method, exactly, with Bland's rule so that it ends, and at the latest after
-- 'certificateWork' cells.
feasible :: [[Rational]] -> [Rational] -> Bool
feasible a b = isJust (solve a b)

-- | A solution of @A x = b@ with @x >= 0@, if there is one.
solve :: [[Rational]] -> [Rational] -> Maybe [Rational]
solve a b = go (0 :: Int) basis0 rows0 cost0
  where
    m = length a
    n = case a of
      (r : _) -> length r
      [] -> 0
    rows0 = [ map (* s) ai ++ [ if i == j then 1 else 0 | j <- [0 .. m - 1] ] ++ [s * bi]
            | (i, ai, bi) <- zip3 [0 :: Int ..] a b, let s = if bi < 0 then -1 else 1 ]
    basis0 = [ n + i | i <- [0 .. m - 1] ]
    cost0 = [ negate (sum [ atIx j r | r <- rows0 ]) | j <- [0 .. n - 1] ] ++ replicate m 0 ++ [negate (sum (map lastOr rows0))]
    go iter basis rows cost
      | iter > certificateWork = Nothing
      | otherwise = case [ j | (j, d) <- zip [0 .. n + m - 1] cost, d < 0 ] of
          [] | lastOr cost == 0 -> Just [ maybe 0 lastOr (lookup j (zip basis rows)) | j <- [0 .. n - 1] ]
             | otherwise -> Nothing
          (j : _) -> case [ (lastOr row / atIx j row, bi, i) | (i, row, bi) <- zip3 [0 :: Int ..] rows basis, atIx j row > 0 ] of
            [] -> Nothing
            candidates ->
              let (_, _, r) = minimum candidates
                  prow = case drop r rows of
                    (x : _) -> x
                    [] -> []
                  pivot = atIx j prow
                  prow' = map (/ pivot) prow
                  eliminate row = let f = atIx j row in if f == 0 then row else zipWith (\x y -> x - f * y) row prow'
                  rows' = [ if i == r then prow' else eliminate row | (i, row) <- zip [0 ..] rows ]
                  basis' = [ if i == r then j else bi | (i, bi) <- zip [0 ..] basis ]
                  -- A cell of long numbers counts as several.
                  long = maximum (0 : map bitsOf prow') `div` 256
              in go (iter + m * (n + m + 1) * (1 + long * (4 + long))) basis' rows' (eliminate cost)
    atIx j r = case drop j r of
      (x : _) -> x
      [] -> 0
    lastOr r = case reverse r of
      (x : _) -> x
      [] -> 0

-- Sums and products as atoms ----------------------------------------------------------------

hasBig :: Term -> Bool
hasBig t = case t of
  Big {} -> True
  _ -> any hasBig (children t)

-- | The goal with its sums and products as variables, and which variable is
-- which.
data Atomized = Atomized Goal [(String, Term)]

atomGoal :: Atomized -> Goal
atomGoal (Atomized g _) = g

-- | Which variable stands for which sum or product.
legend :: Atomized -> Steps
legend (Atomized _ table) = [ (0, "Write " ++ v ++ " for " ++ renderTerm t ++ ".") | (v, t) <- table ]

-- | Every sum and product not inside another becomes a variable, equal ones
-- the same; facts about their signs are added.
atomize :: Goal -> Atomized
atomize g =
  let (rels, table) = foldl' visit ([], []) (goalConclusion g : goalFacts g)
      visit (acc, tab) (Relation o a b) =
        let (a', tab1) = replace tab a
            (b', tab2) = replace tab1 b
        in (acc ++ [Relation o a' b'], tab2)
      replace tab t = case t of
        Big {} -> case [ v | (v, u) <- tab, sameBig u t ] of
          (v : _) -> (Var v, tab)
          [] -> let v = "@" ++ show (length tab + 1) in (Var v, tab ++ [(v, t)])
        Neg a -> un Neg a tab
        Pow a k -> un (`Pow` k) a tab
        Fn f a -> un (Fn f) a tab
        Add a b -> bin Add a b tab
        Sub a b -> bin Sub a b tab
        Mul a b -> bin Mul a b tab
        Div a b -> bin Div a b tab
        _ -> (t, tab)
      un f a tab = let (a', tab') = replace tab a in (f a', tab')
      bin f a b tab = let (a', tab1) = replace tab a; (b', tab2) = replace tab1 b in (f a' b', tab2)
      (conclusion, facts) = case rels of
        (c : fs) -> (c, fs)
        [] -> (goalConclusion g, [])
      signFacts = concat [ atomFacts v t | (v, t) <- table ]
  in Atomized (Goal (goalVars g ++ [ (v, Reals) | (v, _) <- table ]) (facts ++ signFacts) conclusion) table

sameBig :: Term -> Term -> Bool
sameBig (Big o k lo hi body) (Big o' k' lo' hi' body') =
  o == o' && compareTerms lo lo' == Same && compareTerms hi hi' == Same
    && replaceVar k (Var "#") body == replaceVar k' (Var "#") body'
sameBig _ _ = False

-- | Signs of a sum or product whose body depends on its index only, from the
-- signs of the body for every index from the lower bound on.
atomFacts :: String -> Term -> [Relation]
atomFacts v (Big o k lo _ body)
  | all (== k) (termVariables body), Just l <- exactValue [] lo, denominator l == 1, isJust (toRatFun k body) =
      let holdsFrom r = decideUnivariate k Integers [Relation AtLeast (Var k) (Num l)] r == Holds
      in case o of
           SumOf -> [ Relation AtLeast (Var v) (Num 0) | holdsFrom (Relation AtLeast body (Num 0)) ]
           ProductOf -> [ Relation Greater (Var v) (Num 0) | holdsFrom (Relation Greater body (Num 0)) ]
                     ++ [ Relation AtLeast (Var v) (Num 1) | holdsFrom (Relation AtLeast body (Num 1)) ]
atomFacts _ _ = []

-- Lowering bounds -----------------------------------------------------------------------------

-- | Write each sum or product whose upper bound is @h + c@, for a whole
-- number @c > 0@ and @h@ not constant, as the one up to @h@ and its last @c@
-- terms; for a sum, also a lower bound @l + c@ through one from @l@. Each
-- only where the range is shown not to be negative.
lowerGoal :: Int -> Goal -> (Goal, Steps)
lowerGoal fuel g =
  let simpleFacts = [ r | r <- goalFacts g, not (any hasBig (relationTerms r)) ]
      valid lo hi = isJust (closeGoal (min 2 (fuel - 1)) (Goal (goalVars g) simpleFacts (Relation AtLeast (Sub hi lo) (Num (-1)))))
      once t = case t of
        Big o k lo hi body
          -- Up to h + c is up to h and c terms more only when h >= lo - 1.
          | Just (h, c) <- split hi, valid lo h ->
              let extra = [ replaceVar k (Add h (Num (fromInteger i))) body | i <- [1 .. c] ]
              in Just (foldl' (combine o) (Big o k lo h body) extra)
          -- From l + c is from l less c terms only when hi >= l + c - 1.
          -- These terms were not in the sum, so they must be shown to be defined.
          | o == SumOf, Just (l, c) <- split lo, valid lo hi
          , let first = [ replaceVar k (Add l (Num (fromInteger i))) body | i <- [0 .. c - 1] ]
          , all (conditionShown (fuel - 1) (goalVars g) simpleFacts) (concatMap conditionsOf first) ->
              Just (foldl' Sub (Big o k l hi body) first)
          | otherwise -> Nothing
        Neg a -> Neg <$> once a
        Pow a n -> (`Pow` n) <$> once a
        Fn f a -> Fn f <$> once a
        Add a b -> two Add a b
        Sub a b -> two Sub a b
        Mul a b -> two Mul a b
        Div a b -> two Div a b
        _ -> Nothing
      two f a b = case (once a, once b) of
        (Nothing, Nothing) -> Nothing
        (a', b') -> Just (f (maybe a id a') (maybe b id b'))
      combine o acc e = case o of
        SumOf -> Add acc e
        ProductOf -> Mul acc e
      lowerTerm t = go (8 :: Int) t
        where go k u = if k <= 0 then u else maybe u (go (k - 1)) (once u)
      lowerRel = onRelation lowerTerm
      g' = g { goalFacts = map lowerRel (goalFacts g), goalConclusion = lowerRel (goalConclusion g) }
      changed = goalTerms g' /= goalTerms g
  in (g', [ (0, "The last terms of sums and products taken off, to write them through those at smaller bounds.") | changed ])
  where
    -- @t@ as @h + c@: @c@ its value where every variable is 0, a whole number
    -- above 0, and @h@ not constant.
    split t
      | null (termVariables t) = Nothing
      | otherwise = case exactValue [ (v, 0) | v <- termVariables t ] t of
          Just c | c > 0, denominator c == 1, c <= 4 -> Just (tidyBound (Sub t (Num c)), numerator c)
          _ -> Nothing

-- | A bound in its plainest form, through its normal form, when it has one.
tidyBound :: Term -> Term
tidyBound t = case normalForms [t] of
  Just ([(p, d)], names) | Just 1 <- constantOf d -> polyTerm names p
  _ -> t

-- Induction ------------------------------------------------------------------------------------

byInduction :: Int -> Goal -> Maybe Steps
byInduction fuel g = firstJust [ on v | (v, Naturals) <- goalVars g, inBounds v ]
  where
    inBounds v = any (boundsMention v) (goalTerms g)
    boundsMention v t = case t of
      Big _ _ lo hi body -> v `elem` termVariables lo || v `elem` termVariables hi || boundsMention v body
      _ -> any (boundsMention v) (children t)
    on v = do
      let (bounds, others) = partitionBounds v (goalFacts g)
      if any (\r -> v `elem` concatMap termVariables (relationTerms r)) others then Nothing else Just ()
      let b = maximum (0 : bounds)
          from = Relation AtLeast (Var v) (Num (fromInteger b))
          Relation o lhs rhs = goalConclusion g
      -- Defined for every value, inside the sums, too: the step uses the
      -- claim at v, which says nothing where it is not defined.
      if all (conditionShown (fuel - 1) (goalVars g) (from : others)) (conditionsOf lhs ++ conditionsOf rhs) then Just () else Nothing
      -- The base.
      let atBase = onRelation (expandBig . substitute [(v, fromInteger b)])
          baseGoal = Goal [ p | p@(w, _) <- goalVars g, w /= v ] (map atBase others) (atBase (goalConclusion g))
      baseProof <- closeGoal (fuel - 1) baseGoal
      -- The step.
      let next = Add (Var v) (Num 1)
          stepGoal = Goal (goalVars g) (from : others ++ [goalConclusion g])
                          (Relation o (replaceVar v next lhs) (replaceVar v next rhs))
      stepProof <- closeGoal (fuel - 1) stepGoal
      Just (step ("Induction on " ++ v ++ " from " ++ show b ++ ".")
            ++ nested (step ("At " ++ v ++ " = " ++ show b ++ ":") ++ nested baseProof)
            ++ nested (step ("From " ++ v ++ " to " ++ v ++ " + 1, assuming the claim at " ++ v ++ ":") ++ nested stepProof))

-- | Whole-number lower bounds on a variable among the facts, and the rest.
partitionBounds :: String -> [Relation] -> ([Integer], [Relation])
partitionBounds v = foldr pick ([], [])
  where
    pick r (bs, rest) = case r of
      Relation AtLeast (Var w) t | w == v, Just c <- exactValue [] t -> (ceiling c : bs, rest)
      Relation Greater (Var w) t | w == v, Just c <- exactValue [] t -> (floor c + 1 : bs, rest)
      Relation AtMost t (Var w) | w == v, Just c <- exactValue [] t -> (ceiling c : bs, rest)
      Relation Less t (Var w) | w == v, Just c <- exactValue [] t -> (floor c + 1 : bs, rest)
      _ -> (bs, r : rest)

-- | Sums and products with numbers for bounds, written out, if short.
expandBig :: Term -> Term
expandBig t = case t of
  Big o k lo hi body
    | Just a <- exactValue [] lo, Just b <- exactValue [] hi, denominator a == 1, denominator b == 1, numerator b - numerator a < 64 ->
        let parts = [ expandBig (replaceVar k (Num (fromInteger i)) body) | i <- [numerator a .. numerator b] ]
        in case o of
             SumOf -> foldl' Add (Num 0) parts
             ProductOf -> foldl' Mul (Num 1) parts
    | otherwise -> t
  Neg a -> Neg (expandBig a)
  Add a b -> Add (expandBig a) (expandBig b)
  Sub a b -> Sub (expandBig a) (expandBig b)
  Mul a b -> Mul (expandBig a) (expandBig b)
  Div a b -> Div (expandBig a) (expandBig b)
  Pow a n -> Pow (expandBig a) n
  Fn f a -> Fn f (expandBig a)
  _ -> t

-- | The goal from the hypothesis, an equation: the goal's difference of sides
-- is the hypothesis's times a factor, and that factor is not zero.
byHypothesis :: Int -> Atomized -> Maybe Steps
byHypothesis fuel (Atomized g table) = case goalConclusion g of
  Relation Equal ga gb -> firstJust [ with ga gb ea eb | Relation Equal ea eb <- goalFacts g ]
  _ -> Nothing
  where
    with ga gb ea eb = do
      ([(gn, _), (en, _)], names) <- normalForms [Sub ga gb, Sub ea eb]
      firstJust
        [ through i names gn en
        | (i, v) <- zip [0 ..] names, isAtom v, degreeIn i en == 1, degreeIn i gn <= 1 ]
    isAtom v = isJust (lookup v table)
    through i names gn en = do
      let e1 = coefficientIn i 1 en
          g1 = coefficientIn i 1 gn
      if isZeroP (subP (mulP gn e1) (mulP g1 en)) then Just () else Nothing
      nonzero <- case constantOf e1 of
        Just c | c /= 0 -> Just []
        Just _ -> Nothing
        Nothing -> closeGoal (fuel - 1) (Goal (goalVars g) (goalFacts g) (Relation Unequal (polyTerm names e1) (Num 0)))
      Just (step "The goal is the hypothesis times a factor; where the hypothesis holds, so does the goal." ++ nested nonzero)

degreeIn :: Int -> Poly -> Integer
degreeIn i p = maximum (0 : [ e | (mono, _) <- termsP p, (j, e) <- mono, j == i ])

coefficientIn :: Int -> Integer -> Poly -> Poly
coefficientIn i k p = fromTermsP [ ([ q | q@(j, _) <- mono, j /= i ], c) | (mono, c) <- termsP p, maybe 0 id (lookup i mono) == k ]

polyTerm :: [String] -> Poly -> Term
polyTerm names p = cleanSum
  [ (c, [ (Var (nameOf i), e) | (i, e) <- mono ]) | (mono, c) <- reverse (termsP p) ]
  where
    nameOf i = case drop i names of
      (v : _) -> v
      [] -> "?"

-- | A sum of coefficients times products of powers, written as a person
-- would: no zero terms, no factor 1, no power 1, minus signs between terms.
cleanSum :: [(Rational, [(Term, Integer)])] -> Term
cleanSum monos = case [ m | m@(c, _) <- monos, c /= 0 ] of
  [] -> Num 0
  ((c, fs) : rest) -> foldl' next (if c < 0 then negateTerm (monomial (negate c) fs) else monomial c fs) rest
  where
    next acc (c, fs)
      | c < 0 = Sub acc (monomial (negate c) fs)
      | otherwise = Add acc (monomial c fs)
    negateTerm t = case t of
      Num r -> Num (negate r)
      _ -> Neg t
    monomial c fs = case [ if e == 1 then b else Pow b e | (b, e) <- fs, e /= 0 ] of
      [] -> Num c
      (f : more) -> let prod' = foldl' Mul f more in if c == 1 then prod' else Mul (Num c) prod'

-- Lemmas -------------------------------------------------------------------------------------------

-- | Replace each sum or product that has a proved rational closed form.
byLemmas :: Int -> Goal -> Maybe Steps
byLemmas fuel g
  | fuel < 3 = Nothing
  | otherwise = do
      let atoms = nubBig (concatMap topBigs (goalTerms g))
          lemmas = mapMaybe (\t -> (,) t <$> lemmaFor fuel g t) atoms
      if null lemmas then Nothing else Just ()
      let swap t = foldl' (\u (a, (closed, _)) -> replaceBig a closed u) t lemmas
          g' = g { goalFacts = map (onRelation swap) (goalFacts g), goalConclusion = onRelation swap (goalConclusion g) }
      rest <- closeGoal (fuel - 1) g'
      Just (concat [ step ("Lemma: " ++ renderTerm a ++ " = " ++ renderTerm closed ++ ".") ++ nested p | (a, (closed, p)) <- lemmas ] ++ rest)

topBigs :: Term -> [Term]
topBigs t = case t of
  Big {} -> [t]
  _ -> concatMap topBigs (children t)

nubBig :: [Term] -> [Term]
nubBig = foldr (\t acc -> if any (sameBig t) acc then acc else t : acc) []

replaceBig :: Term -> Term -> Term -> Term
replaceBig a closed = go
  where
    go t = case t of
      Big {} | sameBig a t -> closed
      Neg x -> Neg (go x)
      Add x y -> Add (go x) (go y)
      Sub x y -> Sub (go x) (go y)
      Mul x y -> Mul (go x) (go y)
      Div x y -> Div (go x) (go y)
      Pow x n -> Pow (go x) n
      Fn f x -> Fn f (go x)
      _ -> t

-- | A rational closed form for a sum or product in one natural variable,
-- fitted to its values and then proved by induction, for every value the
-- goal allows.
lemmaFor :: Int -> Goal -> Term -> Maybe (Term, Steps)
lemmaFor fuel g t = case termVariables t of
  [n] | lookup n (goalVars g) == Just Naturals -> do
    Big _ _ lo hi _ <- Just t
    let rangeFrom n0 = decideUnivariate n Naturals [Relation AtLeast (Var n) (Num (fromInteger n0))]
                         (Relation AtLeast (Sub hi lo) (Num (-1))) == Holds
    n0 <- case [ k | k <- [0 .. 6], rangeFrom k ] of
      (k : _) -> Just k
      [] -> Nothing
    let values = takeWhileJust [ (m, exactValue [(n, fromInteger m)] t) | m <- [n0 .. n0 + 29] ]
    (p, q) <- fitRational values
    let closed = quotient n p q
        from = Relation AtLeast (Var n) (Num (fromInteger n0))
    if decideUnivariate n Naturals [from] (Relation Unequal (univariate n q) (Num 0)) == Holds then Just () else Nothing
    -- The goal must allow only values from n0 on.
    let simpleFacts = [ r | r <- goalFacts g, not (any hasBig (relationTerms r)) ]
    _ <- if n0 == 0 then Just [] else closeGoal 2 (Goal (goalVars g) simpleFacts from)
    -- Straight to induction: the lemma must not be proved by fitting itself.
    proof <- byInduction (fuel - 1) (Goal [(n, Naturals)] [from] (Relation Equal t closed))
    Just (closed, step ("Fitted to the values from " ++ n ++ " = " ++ show n0 ++ ", then proved:") ++ nested proof)
  _ -> Nothing
  where
    takeWhileJust xs = [ (m, v) | (m, Just v) <- takeWhile (isJust . snd) xs ]

univariate :: String -> [Rational] -> Term
univariate n cs = cleanSum (reverse [ (c, [(Var n, e)]) | (e, c) <- zip [0 ..] cs ])

-- | p / q, written as a polynomial when q is a constant.
quotient :: String -> [Rational] -> [Rational] -> Term
quotient n p q = case [ c | c <- q, c /= 0 ] of
  [c] | all (== 0) (drop 1 q) -> univariate n (map (/ c) p)
  _ -> let lead = case reverse (dropWhile (== 0) (reverse q)) of
             [] -> 1
             cs -> case reverse cs of
               (l : _) -> l
               [] -> 1
       in Div (univariate n (map (/ lead) p)) (univariate n (map (/ lead) q))

-- | Polynomials @p@ and @q@ of least total degree, at most 10, with
-- @p(m) = v q(m)@ at every point and @q@ nowhere zero there; at least four
-- points more than the unknowns.
fitRational :: [(Integer, Rational)] -> Maybe ([Rational], [Rational])
fitRational points = firstJust
  [ attempt dp dq | s <- [0 .. 10 :: Int], dp <- [s, s - 1 .. 0], let dq = s - dp, s + 2 + 4 <= length points ]
  where
    attempt dp dq = do
      let rows = [ [ fromInteger m ^ e | e <- [0 .. dp] ] ++ [ negate v * fromInteger m ^ e | e <- [0 .. dq] ] | (m, v) <- points ]
      x <- nullVector (dp + dq + 2) rows
      let (p, q) = splitAt (dp + 1) x
      if all (\(m, _) -> evalCoefficients q (fromInteger m) /= 0) points then Just (p, q) else Nothing
    evalCoefficients cs x = foldr (\c acc -> c + x * acc) 0 cs

-- | The null space of a matrix, if it has dimension one: its vector.
nullVector :: Int -> [[Rational]] -> Maybe [Rational]
nullVector u rows0 = case free of
  [f] -> Just [ if j == f then 1 else maybe 0 (\row -> negate (at f row)) (lookup j reduced) | j <- [0 .. u - 1] ]
  _ -> Nothing
  where
    reduced = eliminate 0 rows0 []
    pivots = map fst reduced
    free = [ j | j <- [0 .. u - 1], j `notElem` pivots ]
    at j r = case drop j r of
      (x : _) -> x
      [] -> 0
    -- (pivot column, row with 1 there and 0 in every other pivot column)
    eliminate c rows done
      | c >= u = done
      | otherwise = case break ((/= 0) . at c) rows of
          (_, []) -> eliminate (c + 1) rows done
          (before, r : after) ->
            let r' = map (/ at c r) r
                clear row = let f = at c row in if f == 0 then row else zipWith (\x y -> x - f * y) row r'
            in eliminate (c + 1) (map clear (before ++ after)) ((c, r') : [ (k, clear row) | (k, row) <- done ])
