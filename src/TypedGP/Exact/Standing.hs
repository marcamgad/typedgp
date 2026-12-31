-- | What a proof of a claim shows.
--
-- A claim speaks only of values that satisfy its assumptions and at which both
-- sides are defined ("TypedGP.Exact.Term"). The three ways to a proof, the
-- normal form, the proof search and Lean, all show that the relation holds
-- /at/ such values. None of them asks whether there are any, and Lean cannot
-- even see the difference: its functions have a value everywhere, so that in
-- Lean 1/0 = 0 and log(-1) = 0. Every proof therefore passes through
-- 'standing' before it is called one:
--
-- * no value is known that the claim speaks of: the proof shows nothing;
-- * some values are left out, because a side is not defined there, or a sum
--   without terms is counted as 0: the proof is given with that said;
-- * neither: the proof stands as it is.
module TypedGP.Exact.Standing
  ( Standing (..)
  , standing
  , isShown
    -- * Proofs with their standing
  , Answer (..)
  , prove
  , isProof
  , renderAnswer
  , renderLean
  , renderUnder
  ) where

import Data.List (nub)
import Data.Maybe (isJust)
import Data.Ratio (denominator)

import TypedGP.Exact.Decide (conditionHolds, decide)
import TypedGP.Exact.Normal hiding (NotShown)
import qualified TypedGP.Exact.Prove as P
import TypedGP.Exact.Range (End (..), Range (..), aboveZero, neverZeroModulo, notBelowZero, rangeOf)
import TypedGP.Exact.Search (affordable, candidates, defaultBudget)
import TypedGP.Exact.Term
import TypedGP.Exact.Univariate (Decision (..), decideUnivariate, rationalRoots, toRatFun)
import TypedGP.Exact.Witness (hasWitness)

data Standing
  = SaysNothing String
    -- ^ No value is known at which the assumptions hold and both sides are
    -- defined; why.
  | Under [Condition]
    -- ^ There are such values. The conditions are those that the assumptions
    -- do not give, and the conventions used.
  deriving (Eq, Show)

standing :: Claim -> Standing
standing c = case unmet of
  Just why -> SaysNothing why
  Nothing -> Under (open ++ conventions)
  where
    sides (Relation _ a b) = [a, b]
    open = filter (not . isShown c) (nub (map (outside c) (concatMap conditionsOf (sides (claimConclusion c)))))
    conventions = filter (not . isShown c) (nub (concatMap emptyRanges (concatMap sides (claimConclusion c : claimAssumptions c))))
    unmet = speaksOf c open

-- | A condition from inside a sum that does not use the index, without the
-- sum, if the sum is known to have a term.
outside :: Claim -> Condition -> Condition
outside c cond = case cond of
  Within k lo hi inner
    | k `notElem` conditionVariables inner', isShown c (MayBeEmpty SumOf lo hi) -> inner'
    | otherwise -> Within k lo hi inner'
    where inner' = outside c inner
  _ -> cond

-- | Does a condition follow from the assumptions and the declared types?
isShown :: Claim -> Condition -> Bool
isShown c cond = follows c cond || cannotFail c cond || (case cond of { Within k _ _ inner -> k `notElem` conditionVariables inner && isShown c inner; _ -> False }) || P.conditionShown 3 (claimVariables c) (claimAssumptions c) cond

-- | Conditions that fail at no value of the declared types, though that takes more
-- than the proof search knows:
--
-- * a polynomial in one variable is 0 only at its roots, and none of them is a
--   value of the variable's type that the assumptions allow (@c^2 - 37@ for a
--   rational c);
-- * sine, cosine and exponential function of a rational number other than 0, and
--   the logarithm of a positive rational other than 1, are transcendental
--   (Hermite, Lindemann), so no polynomial in one of them with rational
--   coefficients is 0 (@cos(38 x + 4)@ for a rational x);
-- * a term lies between two numbers, whatever its variables are (@23 + sin(x)@,
--   "TypedGP.Exact.Range"), also through a polynomial in one function, or a sum
--   of multiples of @sin(u)@ and @cos(u)@;
-- * a polynomial in whole numbers is never 0 modulo a small number.
cannotFail :: Claim -> Condition -> Bool
cannotFail c cond = case cond of
  NonZero t -> nonZero t
  NonNegative t -> notNegative t
  Positive t -> positive t || nonZero t && (notNegative t || isShown' (NonNegative t))
  _ -> False
  where
    vars = claimVariables c
    range = rangeOf vars (claimAssumptions c)
    positive t = aboveZero (range t) || inFunction Greater t || turning (>) t
    notNegative t = notBelowZero (range t) || inFunction AtLeast t || turning (>=) t
    -- A polynomial in one function, whose value lies between two numbers.
    inFunction o t = case nub (functions t) of
      [w@(Fn _ _)] | name <- 'w' : concatMap fst vars, Range lo hi <- range w ->
        let v = Var name
            ends = [ Relation (if closed then AtLeast else Greater) v (Num q) | At q closed <- [lo] ] ++ [ Relation (if closed then AtMost else Less) v (Num q) | At q closed <- [hi] ]
        in decideUnivariate name Reals ends (Relation o (swapped w v t) (Num 0)) == Holds
      _ -> False
    -- a sin(u) + b cos(u) is between -r and r for r^2 = a^2 + b^2.
    turning better t = case waves t of
      Just (us, a, b, k) | [_] <- nub us -> k > 0 && (k * k) `better` (a * a + b * b)
      _ -> False
    waves t = case t of
      Num q -> Just ([], 0, 0, q)
      Fn Sin u -> Just ([u], 1, 0, 0)
      Fn Cos u -> Just ([u], 0, 1, 0)
      Neg a -> scaled (-1) <$> waves a
      Add a b -> added <$> waves a <*> waves b
      Sub a b -> (\x y -> added x (scaled (-1) y)) <$> waves a <*> waves b
      Mul (Num q) a -> scaled q <$> waves a
      Mul a (Num q) -> scaled q <$> waves a
      Div a (Num q) | q /= 0 -> scaled (1 / q) <$> waves a
      _ -> Nothing
    scaled q (us, a, b, k) = (us, q * a, q * b, q * k) :: ([Term], Rational, Rational, Rational)
    added (us, a, b, k) (us', a', b', k') = (us ++ us', a + a', b + b', k + k')
    isShown' k = follows c k || P.conditionShown 3 (claimVariables c) (claimAssumptions c) k
    nonZero t = case t of
      Neg a -> nonZero a
      Mul a b -> nonZero a && nonZero b
      Div a _ -> nonZero a
      Pow a n | n > 0 -> nonZero a
      _ -> noRoot t || transcendental t || neverZeroModulo vars t || positive t || positive (Neg t)
             || inFunction Unequal t
    noRoot t = case termVariables t of
      [v] | Just d <- lookup v (claimVariables c), Just (p, _) <- toRatFun v t, any (/= 0) p
          , Just rs <- if d == Reals then linear p else rationalRoots p -> all (excluded v d) rs
      _ -> False
    -- Over the reals only where the one root is a number.
    linear p = if length p == 2 then rationalRoots p else Nothing
    excluded v d r = not (fits d r) || any (\(Relation o a b) -> decide (Relation o (substitute [(v, r)] a) (substitute [(v, r)] b)) == Just False) (claimAssumptions c)
    fits d r = case d of
      Naturals -> denominator r == 1 && r >= 0
      Integers -> denominator r == 1
      _ -> True
    transcendental t = case nub (functions t) of
      [w@(Fn f u)] | f `elem` [Sin, Cos, Exp, Log], rational u, name <- 'w' : concatMap fst (claimVariables c)
                   , Just (p, _) <- toRatFun name (swapped w (Var name) t), any (/= 0) p ->
        let special = if f == Log then 1 else 0
            there = if f `elem` [Sin, Log] then 0 else 1
        -- At the one exception the value is a number, and need not be a root.
        in foldr (\k acc -> k + there * acc) 0 p /= (0 :: Rational) || isShownNonZero (Sub u (Num special))
      _ -> False
    isShownNonZero u = nonZeroPlain u || isShown' (NonZero u)
    nonZeroPlain u = noRoot u
    -- A rational number wherever it is defined.
    rational u = case u of
      Num _ -> True
      Var v -> maybe False (/= Reals) (lookup v (claimVariables c))
      Neg a -> rational a
      Add a b -> rational a && rational b
      Sub a b -> rational a && rational b
      Mul a b -> rational a && rational b
      Div a b -> rational a && rational b
      Pow a _ -> rational a
      Fn Abs a -> rational a
      _ -> False
    functions t = case t of
      Neg a -> functions a
      Add a b -> functions a ++ functions b
      Sub a b -> functions a ++ functions b
      Mul a b -> functions a ++ functions b
      Div a b -> functions a ++ functions b
      Pow a _ -> functions a
      Fn _ _ -> [t]
      _ -> []
    swapped w new t
      | t == w = new
      | otherwise = case t of
          Neg a -> Neg (swapped w new a)
          Add a b -> Add (swapped w new a) (swapped w new b)
          Sub a b -> Sub (swapped w new a) (swapped w new b)
          Mul a b -> Mul (swapped w new a) (swapped w new b)
          Div a b -> Div (swapped w new a) (swapped w new b)
          Pow a n -> Pow (swapped w new a) n
          _ -> t

-- | Why no value is known that satisfies the assumptions and these conditions,
-- or 'Nothing' if there is one. Exact in one variable for assumptions made of
-- the four operations; otherwise values are tried, as in the search for a
-- counterexample.
speaksOf :: Claim -> [Condition] -> Maybe String
speaksOf c open
  | Just d <- decided = if d then Nothing else Just never
  | found || hasWitness (claimVariables c) facts needs = Nothing
  | impossible = Just never
  | otherwise = Just "no value was found at which the assumptions hold and both sides are defined; perhaps the claim says nothing"
  where
    never = "there is no value at which the assumptions hold and both sides are defined, so the claim says nothing"
    absurd = Relation Less (Num 0) (Num 0)
    facts = claimAssumptions c
    -- Everything that must hold, also for the assumptions to be defined.
    needs = open ++ nub (map (outside c) (concat [ conditionsOf a ++ conditionsOf b | Relation _ a b <- facts ]))
    decided = case (claimVariables c, mapM asRelation needs) of
      ([(v, d)], Just rs) | not (null (facts ++ rs)) -> case decideUnivariate v d (facts ++ rs) absurd of
        Holds -> Just False
        -- A root among the reals need not be rational.
        Fails _ | d /= Rationals -> Just True
        _ -> Nothing
      _ -> Nothing
    impossible = isJust (P.proveWith 3 c { claimConclusion = absurd })
      || any (\r -> isJust (P.proveWith 3 c { claimAssumptions = facts ++ [r], claimConclusion = absurd })) (concat (mapM asRelation needs))
    asRelation k = case k of
      NonZero t -> Just (Relation Unequal t (Num 0))
      NonNegative t -> Just (Relation AtLeast t (Num 0))
      Positive t -> Just (Relation Greater t (Num 0))
      _ -> Nothing
    found = any admits (affordable defaultBudget (concatMap sides (claimConclusion c : relations) ++ map snd whole) id points)
    sides (Relation _ a b) = [a, b]
    (variables, relations, conditions, whole) = eliminate (claimVariables c, facts, needs, [])
    points
      | null variables = [[]]
      | otherwise = map snd (candidates 1 (Claim variables relations (claimConclusion c)))
    admits env = all (holdsAt env) relations && all (\(d, t) -> maybe False (fits d) (exactValue env t)) whole
      && all ((== Just True) . conditionHolds . substituteCondition env) conditions
    holdsAt env (Relation o a b) =
      let a' = substitute env a; b' = substitute env b
      in case decide (Relation o a' b') of
           Just h -> h
           -- Equal by their form, where the four conditions hold.
           Nothing -> o `elem` [Equal, AtMost, AtLeast] && compareTerms a' b' == Same
                        && all ((== Just True) . conditionHolds) (conditionsOf a' ++ conditionsOf b')
    fits d r = case d of
      Naturals -> denominator r == 1 && r >= 0
      Integers -> denominator r == 1
      _ -> True

type Unsolved = ([(String, Domain)], [Relation], [Condition], [(Domain, Term)])

-- | An assumption that gives a variable's value, such as @x = pi@ or
-- @y = 3 x@, is used to put that value in its place everywhere: trying values
-- would seldom meet it. What the value must satisfy is kept.
eliminate :: Unsolved -> Unsolved
eliminate s@(vars, facts, conds, whole) = case [ (v, d, t, before ++ after) | (before, Relation Equal a b : after) <- splits facts
                                                   , (Var v, t) <- [(a, b), (b, a)], v `notElem` termVariables t, Just d <- [lookup v vars] ] of
  ((v, d, t, rest) : _) ->
    let put = replaceVar v t
    in eliminate ( filter ((/= v) . fst) vars
                 , [ Relation o (put a) (put b) | Relation o a b <- rest ]
                 , map (replaceInCondition v t) conds ++ conditionsOf t
                 , [ (e, put u) | (e, u) <- whole ] ++ [ (d, t) | d /= Reals ] )
  [] -> s
  where splits xs = [ splitAt i xs | i <- [0 .. length xs - 1] ]

-- | Plain cases, recognised without the proof search: an assumption that says
-- it outright, also about a difference (`x /= 1` gives `x - 1 /= 0`), a bound
-- by a constant (`x > 1` gives `x > 0`), and terms that cannot be negative.
follows :: Claim -> Condition -> Bool
follows c cond = case cond of
  NonZero t -> obvious || positive t || negative t || said Unequal t
  NonNegative t -> obvious || positive t || square t || natural t || said AtLeast t
  Positive t -> obvious || positive t
  _ -> obvious
  where
    zero = Num 0
    -- The assumptions, each written as something compared with 0 where possible.
    facts = concatMap asFacts (claimAssumptions c)
    asFacts (Relation o a b) = [(o, a, b), (flipped o, b, a)]
    flipped o = case o of { Less -> Greater; Greater -> Less; AtMost -> AtLeast; AtLeast -> AtMost; _ -> o }
    -- t compared with 0, or, for t = a - b, a compared with b.
    said o t = or [ fact o' && same | (o', a, b) <- facts
                  , let same = (a == t && b == zero) || (case t of { Sub p q -> a == p && b == q; _ -> False })
                  , let fact x = x == o || implies x o ]
    implies x o = (x, o) `elem` [(Greater, Unequal), (Less, Unequal), (Greater, AtLeast)]
    positive t = said Greater t || bounded t || case t of
      Fn Exp _ -> True
      Pi -> True
      Euler -> True
      _ -> False
    negative t = said Less t
    -- t > k with k >= 0, or t >= k with k > 0.
    bounded t = or [ (o == Greater && k >= 0) || (o == AtLeast && k > 0) | (o, a, b) <- facts, a == t, Just k <- [exactValue [] b] ]
    square t = case t of
      Pow _ n -> even n
      Fn Abs _ -> True
      Fn Sqrt _ -> True
      _ -> False
    natural t = case t of
      Var v -> lookup v (claimVariables c) == Just Naturals
      _ -> False
    obvious = null (conditionVariables cond) && conditionHolds cond == Just True

-- Answers -------------------------------------------------------------------------

-- | What the proof search ("TypedGP.Exact.Prove") comes to.
data Answer
  = Shown P.Proof [Condition]
  | Idle String
    -- ^ There is a derivation, but it shows nothing; why.
  | NotShown
  deriving (Eq, Show)

prove :: Claim -> Answer
prove c = case P.derive c of
  Nothing -> NotShown
  Just p -> case standing c of
    SaysNothing why -> Idle why
    Under conds -> Shown p conds

isProof :: Answer -> Bool
isProof a = case a of
  Shown _ _ -> True
  _ -> False

renderAnswer :: Answer -> [String]
renderAnswer a = case a of
  Shown p conds -> renderUnder "Proved" "." conds ++ lines (P.renderProof p)
  Idle why -> ["Not decided: " ++ why ++ "."]
  NotShown -> ["No proof found within depth " ++ show P.defaultFuel ++ ". This says nothing about whether the claim is true; --check looks for a counterexample."]

-- | What is said when Lean has, or has not, proved the claim's statement.
renderLean :: Bool -> Claim -> [String]
renderLean False _ = ["Not proved in Lean."]
renderLean True c = case standing c of
  SaysNothing why -> ["Lean proves the statement, but that shows nothing: " ++ why ++ "."]
  Under conds -> renderUnder "Proved in Lean" ". Check that the Lean statement above says what you meant." conds

-- | A heading for a proof with these conditions, and the conditions. The
-- ending is used when there are none.
renderUnder :: String -> String -> [Condition] -> [String]
renderUnder heading ending conds
  | null conds = [heading ++ ending]
  | null needed = (heading ++ ", with a warning:") : map line conds
  | otherwise = (heading ++ ", wherever these hold:") : map line needed ++ [ "  warning: " ++ renderCondition x | x@MayBeEmpty {} <- conds ]
  where
    needed = [ x | x <- conds, not (isConvention x) ]
    isConvention x = case x of { MayBeEmpty {} -> True; _ -> False }
    line x = "  " ++ renderCondition x
