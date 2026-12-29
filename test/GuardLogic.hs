-- | Are the steps that call a claim proved or refuted, and the records of them,
-- right? Against trying every value in a range, or against tables written here.
module GuardLogic (tests) where

import Data.List (isInfixOf, isPrefixOf, nub, nubBy, sort, zip4, zip5)
import Data.Maybe (isJust, isNothing, mapMaybe)
import Data.Ratio (denominator)

import GuardNumbers (picks, rationalsFrom)
import LeanSpec (randomClaims)
import TypedGP.Exact.Check (Verdict (..), check, checkText, renderVerdict)
import TypedGP.Exact.Decide (Point (..), conditionHolds, decide, holds, judge)
import TypedGP.Exact.Json
import qualified TypedGP.Exact.Lean as L
import TypedGP.Exact.Normal hiding (NotShown)
import qualified TypedGP.Exact.Poly as Q
import qualified TypedGP.Exact.ProofSet as PS
import qualified TypedGP.Exact.Prove as P
import qualified TypedGP.Exact.Registry as G
import TypedGP.Exact.Search
import TypedGP.Exact.Standing
import TypedGP.Exact.Term
import qualified TypedGP.Exact.Univariate as U
import TypedGP.Random (mkSeed)

claimOf :: String -> Claim
claimOf t = either (error . ((t ++ ": ") ++)) id (parseClaim t)

term :: String -> Term
term = either error id . parseTerm

relationOf :: String -> Relation
relationOf = claimConclusion . claimOf . ("forall x y n k : real. " ++)

ops :: [Op]
ops = [minBound .. maxBound]

-- | The meaning of a relation, written out here.
true :: Op -> Rational -> Rational -> Bool
true o a b = case o of { Equal -> a == b; Unequal -> a /= b; Less -> a < b; AtMost -> a <= b; Greater -> a > b; AtLeast -> a >= b }

-- | A value by the meaning of terms, written out here, without functions.
value :: [(String, Rational)] -> Term -> Maybe Rational
value env t = case t of
  Num r -> Just r
  Var v -> lookup v env
  Neg a -> negate <$> value env a
  Add a b -> (+) <$> value env a <*> value env b
  Sub a b -> (-) <$> value env a <*> value env b
  Mul a b -> (*) <$> value env a <*> value env b
  Div a b -> do { p <- value env a; q <- value env b; if q == 0 then Nothing else Just (p / q) }
  Pow a n -> do { p <- value env a; if p == 0 && n < 0 then Nothing else Just (p ^^ n) }
  Fn Abs a -> abs <$> value env a
  Big o k lo hi body -> do
    a <- value env lo
    b <- value env hi
    if denominator a /= 1 || denominator b /= 1 then Nothing else
      (case o of { SumOf -> sum; ProductOf -> product }) <$> mapM (\i -> value ((k, i) : env) body) [a .. b]
  _ -> Nothing

sidesOf :: Relation -> [Term]
sidesOf (Relation _ a b) = [a, b]

says :: [(String, Rational)] -> Relation -> Maybe Bool
says env (Relation o a b) = true o <$> value env a <*> value env b

-- | A claim at a point: does it speak of it, and is it right there?
at :: Claim -> [(String, Rational)] -> Maybe Bool
at c env
  | all ((== Just True) . says env) (claimAssumptions c) = says env (claimConclusion c)
  | otherwise = Nothing

-- | Every point of a small range, for the types of the variables.
everywhere :: Claim -> [[(String, Rational)]]
everywhere c = mapM (\(v, d) -> [ (v, r) | r <- range d ]) (claimVariables c)
  where
    few = length (claimVariables c) > 2
    range d = case d of
      Naturals -> if few then [0, 1, 2, 3, 7] else [0 .. 12]
      Integers -> if few then [-3, -1, 0, 1, 4] else [-7 .. 7]
      _ -> if few then [-2, -1 / 2, 0, 1, 3] else [-9, -3, -2, -3 / 2, -1, -1 / 2, -1 / 7, 0, 1 / 9, 1 / 3, 1 / 2, 9 / 10, 1, 11 / 10, 3 / 2, 2, 5 / 2, 3, 5, 10]

-- | A point where the claim is wrong, among those.
wrongAt :: Claim -> Bool
wrongAt c = any ((== Just False) . at c) (everywhere c)

-- One change at a time --------------------------------------------------------------------------

-- | The claim with one number moved by one, one relation turned, or one
-- assumption left out: near enough to a true one that much of a proof still goes.
nearby :: Claim -> [Claim]
nearby c = [ c { claimConclusion = r } | r <- changed (claimConclusion c) ]
  ++ [ c { claimAssumptions = take i as ++ drop (i + 1) as } | i <- [0 .. length as - 1] ]
  ++ [ c { claimAssumptions = take i as ++ [r] ++ drop (i + 1) as } | (i, a) <- zip [0 ..] as, r <- changed a ]
  where
    as = claimAssumptions c
    changed (Relation o a b) = [ Relation o' a b | o' <- ops, o' /= o ] ++ [ Relation o a' b | a' <- moved a ] ++ [ Relation o a b' | b' <- moved b ]

moved :: Term -> [Term]
moved t = case t of
  Num r -> [Num (r + 1), Num (r - 1)]
  Neg a -> a : map Neg (moved a)
  Add a b -> Sub a b : two Add a b
  Sub a b -> Add a b : two Sub a b
  Mul a b -> two Mul a b
  Div a b -> two Div a b
  Pow a n -> Pow a (n + 1) : map (`Pow` n) (moved a)
  Fn f a -> a : map (Fn f) (moved a)
  Big o k lo hi b -> [ Big o k l hi b | l <- moved lo ++ [Add lo (Num 1)] ] ++ [ Big o k lo h b | h <- moved hi ++ [Sub hi (Num 1)] ] ++ [ Big o k lo hi b' | b' <- moved b ]
  _ -> []
  where two f a b = [ f a' b | a' <- moved a ] ++ [ f a b' | b' <- moved b ]

-- | Claims whose proofs use every kind of step.
trueOnes :: [String]
trueOnes =
  [ "forall n : nat. sum(k = 1 .. n, k) = n (n + 1) / 2", "forall n : nat. n >= 1 => sum(k = 1 .. n, 1/(k (k + 1))) = n/(n + 1)"
  , "forall x : real. abs(x + 1) <= abs(x) + 1", "forall x y : real. abs(x + y) <= abs(x) + abs(y)"
  , "forall x y : real. x > 0, y > 0 => x/y + y/x >= 2", "forall x y : real. x^2 + y^2 >= 2 x y"
  , "forall x : real. x > 1 => 1/(x - 1) > 0", "forall x y : real. x > 0, y > x => 1/y < 1/x"
  , "forall n : nat. n >= 1 => prod(k = 1 .. n, 2) >= n + 1", "forall n : nat. sum(k = 0 .. n, k^2) >= n"
  , "forall n : nat. n >= 3 => sum(k = 3 .. n, 1) = n - 2", "forall x : real. x >= 0, x <= 1 => x^2 <= x"
  , "forall n : int. n^2 >= n", "forall x : real. x /= 0 => x^-2 > 0" ]

-- Tests --------------------------------------------------------------------------------------------

deciding :: [(String, Bool)]
deciding =
  [ ("each relation means what it says", and [ holds o (compare a b) == true o a b && decide (Relation o (Num a) (Num b)) == Just (true o a b) | o <- ops, a <- [1, 2, 3], b <- [2] ])
  , ("each condition is decided", and
      [ conditionHolds c == want | (c, want) <- [ (NonZero (Num 0), Just False), (NonZero (Num (-1)), Just True), (NonNegative (Num 0), Just True), (NonNegative (Num (-1)), Just False), (Positive (Num 0), Just False), (Positive (Num 1), Just True)
          , (Whole (Num (1 / 2)), Just False), (Whole (Num 3), Just True), (MayBeEmpty SumOf (Num 1) (Num 0), Just False), (MayBeEmpty SumOf (Num 1) (Num 1), Just True)
          , (Positive (Fn Sin (Num 4)), Just False), (NonZero (Sub (Fn Sin Pi) (Num 0)), Nothing)
          , (Within "k" (Num 0) (Num 3) (NonZero k), Just False), (Within "k" (Num 1) (Num 3) (NonZero k), Just True), (Within "k" (Num 1) (Num 3) (NonZero (Sub k (Num 3))), Just False), (Within "k" (Num 1) (Num 2) (NonZero (Sub k (Num 3))), Just True)
          , (Within "k" (Num 1) (Num 0) (NonZero (Num 0)), Just True), (Within "k" (Num 1) (Num 1) (NonZero (Num 0)), Just False), (Within "k" (Num 0) (Num (1 / 2)) (NonZero (Num 1)), Nothing), (Within "k" (Num 1) (Num 5000) (NonZero k), Nothing)
          , (Within "k" (Num 1) (Num 3) (NonZero (Fn Sin (Mul k Pi))), Nothing), (Within "k" (Num 0) (Num 3) (Within "j" (Num 1) k (NonZero (Sub (Var "j") (Num 3)))), Just False), (Within "k" (Num 0) (Num 2) (Within "j" (Num 1) k (NonZero (Sub (Var "j") (Num 3)))), Just True)] ])
  , ("a claim at a point", and
      [ judge (claimOf t) env == want | (t, env, want) <- [ ("forall x : real. x > 1 => x > 2", [("x", 3)], Holds), ("forall x : real. x > 1 => x > 2", [("x", 1)], Inadmissible), ("forall x : real. x > 1 => x > 2", [("x", 2)], Fails "exact arithmetic")
          , ("forall x : real. 1/x > 0", [("x", 0)], Inadmissible), ("forall x : real. log(x) < 0", [("x", 0)], Inadmissible), ("forall x : real. log(x) < 0", [("x", 2)], Fails "interval arithmetic"), ("forall x : real. log(x) > 0", [("x", 2)], Holds)
          , ("forall x : real. sin(x)^2 = 1 - cos(x)^2", [("x", 2)], Unclear), ("forall x : real. sin(x) < 2 => x = 1", [("x", 1)], Holds), ("forall x : real. 1/x > 0 => x = 5", [("x", 0)], Inadmissible) ] ])
  , ("random claims at every point, by the meaning of claims", and
      [ case (judge c env, at c env) of { (Holds, w) -> w == Just True; (Fails _, w) -> w == Just False; (Inadmissible, w) -> w == Nothing; (Unclear, _) -> False } | c <- random 600 5, env <- take 40 (thinned (everywhere c)) ])
  , ("and their conditions say where a side is defined", and
      [ (all (((== Just True) . conditionHolds) . substituteCondition env) (conditionsOf t)) == isJust (value env t) | c <- random 900 6, t <- sidesOf (claimConclusion c), env <- take 40 (thinned (everywhere c)) ])
  , ("exact values, by the meaning of terms", let pairs = [ (exactValue env t, value env t) | c <- random 900 7, t <- sidesOf (claimConclusion c), env <- take 30 (thinned (everywhere c)) ] in
      -- A sum may be too long to add up.
      and [ v == Nothing || v == w | (v, w) <- pairs ] && 100 * length (filter (uncurry (/=)) pairs) < length pairs)
  ]
  where k = Var "k"

random :: Int -> Int -> [Claim]
random n seed = randomClaims n (mkSeed (fromIntegral seed))

-- | Every seventh, so that a short list still varies every variable.
thinned :: [a] -> [a]
thinned xs = case xs of
  (x : rest) -> x : thinned (drop 6 rest)
  [] -> []

normals :: [(String, Bool)]
normals =
  [ ("rules for functions that hold", and [ compareTerms (term a) (term b) == Same | (a, b) <- same ])
  , ("rules that do not", and [ compareTerms (term a) (term b) /= Same | (a, b) <- different ])
  , ("a constant difference", and [ compareTerms (term a) (term b) == Differ d | (a, b, d) <- [("x + 3", "x", 3), ("(x + 1)^2 - x^2 - 2 x", "0", 1), ("1", "3", -2)] ])
  , ("what is proved equal is equal wherever both sides are defined", and
      [ and [ u == v | env <- everywhere c, Just u <- [value env a], Just v <- [value env b] ] | (c, a, b) <- pairsOfTerms, compareTerms a b == Same ] && length [ () | (_, a, b) <- pairsOfTerms, a /= b, compareTerms a b == Same ] > 100)
  , ("a constant difference is that everywhere", and [ and [ u - v == d | env <- everywhere c, Just u <- [value env a], Just v <- [value env b] ] | (c, a, b) <- pairsOfTerms, Differ d <- [compareTerms a b] ])
  , ("conditions of each operation", and [ map renderCondition (conditionsOf (term a)) == want | (a, want) <-
      [ ("1/x", ["x /= 0"]), ("x^-3", ["x /= 0"]), ("x^3", []), ("x/2", ["2 /= 0"]), ("sqrt(x)", ["x >= 0"]), ("log(x)", ["x > 0"]), ("zeta(x)", ["x - 1 /= 0"]), ("sin(x) + cos(x) + exp(x) + abs(x)", [])
      , ("sum(k = 1 .. n, 1/k)", ["n is a whole number", "k /= 0 for every k from 1 to n"]), ("sum(k = 1 .. 3, 1/x)", ["x /= 0"]), ("sum(k = 1 .. 0, 1/x)", []), ("sum(k = 1 .. n, 1/x)", ["n is a whole number", "x /= 0 for every k from 1 to n"]), ("sum(k = 1/y .. n, 1)", ["y /= 0", "1 / y is a whole number", "n is a whole number"])
      , ("log(1/sqrt(x))", ["x >= 0", "sqrt(x) /= 0", "1 / sqrt(x) > 0"]), ("1/(1/x)^2", ["x /= 0", "1 / x /= 0"]), ("prod(k = 1 .. 2, log(k - x))", ["k - x > 0 for every k from 1 to 2"]) ] ])
  , ("sums that may have no term", and [ map renderCondition (emptyRanges (term a)) == want | (a, want) <-
      [ ("1 + x", []), ("sum(k = 1 .. n, k)", ["a sum from 1 to n can have no term, and then counts as 0"]), ("prod(k = 1 .. n, k)", ["a product from 1 to n can have no term, and then counts as 1"])
      , ("2 / sqrt(sum(k = 0 .. n, prod(j = 1 .. k, j)))", ["a sum from 0 to n can have no term, and then counts as 0", "a product from 1 to k can have no term, and then counts as 1 for every k from 0 to n"]) ] ])
  , ("a term put into a condition is not caught by its index", replaceInCondition "x" (Var "k") (Within "k" (Num 1) (Var "x") (NonZero (Sub (Var "k") (Var "x")))) `elem`
      [ Within j (Num 1) (Var "k") (NonZero (Sub (Var j) (Var "k"))) | j <- ["k'", "k''", "k'''"] ]
      && substituteCondition [("k", 5), ("x", 2)] (Within "k" (Num 1) (Var "x") (Positive (Var "k"))) == Within "k" (Num 1) (Num 2) (Positive (Var "k"))
      && replaceInCondition "x" (Num 3) (MayBeEmpty SumOf (Var "x") (Var "y")) == MayBeEmpty SumOf (Num 3) (Var "y") && replaceInCondition "x" (Num 3) (Whole (Var "x")) == Whole (Num 3) && replaceInCondition "x" (Num 3) (NonNegative (Var "x")) == NonNegative (Num 3) && replaceInCondition "x" (Num 3) (Positive (Var "x")) == Positive (Num 3))
  , ("nor a term put into a sum", replaceVar "x" (Var "k") (term "sum(k = 1 .. x, k x)") `elem` [ Big SumOf j (Num 1) (Var "k") (Mul (Var j) (Var "k")) | j <- ["k'", "k''"] ] && replaceVar "k" (Num 3) (term "sum(k = 1 .. k, k)") == term "sum(k = 1 .. 3, k)")
  , ("the variables of a condition", conditionVariables (Within "k" (Var "a") (Var "b") (NonZero (Mul (Var "k") (Var "c")))) == ["a", "b", "c"] && conditionVariables (MayBeEmpty SumOf (Var "a") (Var "b")) == ["a", "b"] && map conditionVariables [NonNegative x, Positive x, Whole x] == [["x"], ["x"], ["x"]])
  , ("polynomials, by their values", and
      [ all (\(got, want) -> got == want) [ (val (Q.addP p q), val p + val q), (val (Q.subP p q), val p - val q), (val (Q.mulP p q), val p * val q), (val (Q.negP p), negate (val p)), (val (Q.scaleP 3 p), 3 * val p), (val (Q.powP p 3), val p ^ (3 :: Int)), (maybe 0 val (Q.powWith (\a b -> Just (Q.mulP a b)) q 5), val q ^ (5 :: Int)), (val (Q.fromTermsP (reverse (Q.termsP p) ++ Q.termsP q)), val p + val q) ]
        && Q.isZeroP (Q.subP p p) && Q.termCount p == length (Q.termsP p) && all ((/= 0) . snd) (Q.termsP (Q.addP p q))
      | (p, q) <- zip polynomials (drop 1 polynomials) ])
  , ("the square of an atom replaced", and [ maybe False (\r -> val' r (2, 3, 7) * d ^ top == q2 * d ^ top || val' r (2, 3, 7) == q2 * d ^ top) (Q.substituteSquare (\a b -> Just (Q.mulP a b)) 2 (Q.varP 0, Q.varP 1) p)
      | p0 <- polynomials, let p = evenIn2 p0, let d = 3 :: Rational, let top = maximum (0 : [ maybe 0 (`div` 2) (lookup 2 m) | (m, _) <- Q.termsP p ]), let q2 = sum [ c * product [ if i == 2 then (2 / 3) ^ (e `div` 2) else base i ^ e | (i, e) <- m ] | (m, c) <- Q.termsP p ] ])
  , ("polynomials written", Q.renderP (\i -> ["x", "y"] !! i) (Q.addP (Q.scaleP (-1 / 2) (Q.powP (Q.varP 0) 2)) (Q.addP (Q.varP 1) (Q.constP 3))) `elem` ["3 + (-1/2) x^2 + y", "(3) + (-1/2) x^2 + y"] && Q.renderP show Q.zeroP == "0" && Q.constantOf (Q.constP 4) == Just 4 && Q.constantOf Q.zeroP == Just 0 && Q.constantOf (Q.varP 1) == Nothing)
  , ("terms as fractions of polynomials", case normalForms [term "(x + y)/(x - 1)", term "2 x/x"] of
      Just ([(n, d), _], names) -> let v env p = sum [ c * product [ maybe 0 id (lookup (names !! i) env) ^ e | (i, e) <- m ] | (m, c) <- Q.termsP p ]; e1 = [("x", 5), ("y", 7)] in v e1 n / v e1 d == 3 && sort names == ["x", "y"]
      _ -> False)
  , ("but not where a function is", isNothing (normalForms [term "sin(x)"]) && isNothing (normalForms [term "x + pi"]))
  ]
  where
    x = Var "x"
    same = [ ("sin(-x)", "-sin(x)"), ("cos(-x)", "cos(x)"), ("abs(-x)", "abs(x)"), ("abs(x)^2", "x^2"), ("sqrt(x)^2", "x"), ("sqrt(x)^4", "x^2"), ("cos(x)^2 + sin(x)^2", "1"), ("cos(x)^4", "(1 - sin(x)^2)^2"), ("exp(0)", "1"), ("log(1)", "0"), ("sin(0)", "0"), ("cos(0)", "1"), ("sqrt(9/4)", "3/2"), ("abs(-3)", "3")
           , ("e", "exp(1)"), ("zeta(-1)", "-1/12"), ("zeta(0)", "-1/2"), ("zeta(-2)", "0"), ("sin(x - y)", "-sin(y - x)"), ("sum(k = 1 .. 3, k x)", "6 x"), ("prod(k = 1 .. 3, k x)", "6 x^3"), ("sum(k = 1 .. 0, x)", "0"), ("prod(k = 1 .. 0, x)", "1"), ("sum(k = 1 .. n, k)", "sum(j = 1 .. n, j)"), ("sum(k = 1 .. n + 1 - 1, k)", "sum(j = 1 .. n, j)"), ("x^-1", "1/x"), ("(x^2)^3", "x^6"), ("abs(x) abs(x)", "x x") ]
    different = [ ("sin(-x)", "sin(x)"), ("cos(-x)", "-cos(x)"), ("abs(x)", "x"), ("abs(-x)", "-x"), ("sqrt(x)^2", "-x"), ("sqrt(x^2)", "x"), ("sqrt(x)", "x"), ("sin(x)^2", "sin(x)"), ("sin(x)^2", "1 + cos(x)^2"), ("exp(-x)", "exp(x)"), ("exp(-x)", "-exp(x)"), ("log(-x)", "log(x)"), ("log(-x)", "-log(x)"), ("sqrt(-x)", "-sqrt(x)"), ("zeta(-x)", "zeta(x)"), ("zeta(1/2)", "1/2"), ("zeta(-1)", "1/12"), ("log(0)", "0"), ("exp(1)", "1"), ("log(e)", "0"), ("sqrt(2)", "1"), ("sqrt(-1)", "1"), ("sqrt(8)", "3")
                , ("sum(k = 1 .. n, k)", "sum(k = 0 .. n, k)"), ("sum(k = 1 .. n, k)", "sum(k = 1 .. n + 1, k)"), ("sum(k = 1 .. n, k)", "prod(k = 1 .. n, k)"), ("sum(k = 1 .. n, k)", "sum(k = 1 .. n, n)"), ("sum(k = 1 .. n, k)", "sum(k = 1 .. n, 2 k)"), ("sum(k = 1 .. n, sum(k = 1 .. k, k))", "sum(k = 1 .. n, sum(j = 1 .. k, k))"), ("sum(k = 1 .. 3, k x)", "5 x"), ("x^3", "x^2"), ("pi", "e"), ("pi", "3"), ("x/y", "y/x"), ("sin(x)", "cos(x)"), ("exp(x)", "log(x)"), ("abs(x)", "sqrt(x)"), ("sin(x) + 1", "sin(x)"), ("sqrt(x) + sqrt(y)", "sqrt(x + y)")
                , ("2^100000", "2^100001"), ("6^100000", "2^100000"), ("(-2)^100001", "2^100001"), ("x^100000", "x^100001"), ("(x + 1)^1000", "(x + 1)^999"), ("2^100000 + 1", "2^100000") ]
    pairsOfTerms = [ (c, a, b) | c <- random 1200 9, let Relation _ a b0 = claimConclusion c, b <- [b0, Sub (Add a (Num 2)) (Num 2), Sub a (Num 1), Mul a a, Neg (Neg a), Div (Mul a (Num 3)) (Num 3), Pow a (-1), Add a a] ++ take 2 (moved a) ]
    polynomials = [ Q.fromTermsP [ ([ (i, toInteger e) | (i, e) <- zip [0 ..] es, e > 0 ], fromIntegral (c - 3)) | (es, c) <- ms ] | ms <- chunk 3 (zip (chunk 3 (picks 4 31)) (picks 7 32)), _ <- [()] ] `upTo` 80
    upTo xs n = take n xs
    chunk n xs = let (a, b) = splitAt n xs in a : chunk n b
    base i = case i of { 0 -> 2; 1 -> 3; _ -> 7 } :: Rational
    val p = val' p (2, 3, 7)
    val' p (a, b, d) = sum [ c * product [ (case i of { 0 -> a; 1 -> b; _ -> d }) ^ e | (i, e) <- m ] | (m, c) <- Q.termsP p ] :: Rational
    evenIn2 p = Q.fromTermsP [ ([ (i, if i == 2 then 2 * e else e) | (i, e) <- m ], c) | (m, c) <- Q.termsP p ]

-- One variable, with roots that are known --------------------------------------------------------------

oneVariable :: [(String, Bool)]
oneVariable =
  [ ("the roots of a product are found, each once, in order", and
      [ maybe False (\found -> length found == length roots && and (zipWith located found roots)) (U.realRoots (expand factors)) | (factors, roots) <- products ])
  , ("roots that are not fractions", fmap length (U.realRoots [-2, 0, 1]) == Just 2 && fmap length (U.realRoots [2, 0, 1]) == Just 0 && fmap length (U.realRoots [-2, 0, 0, 1]) == Just 1 && fmap length (U.realRoots [1, 0, -10, 0, 1]) == Just 4
      && maybe False (all (\r -> case r of { U.Between a b -> a < b && (a * a - 2) * (b * b - 2) < 0; U.ExactRoot _ -> False })) (U.realRoots [-2, 0, 1]))
  , ("a claim about products over the reals", and
      [ (r == U.Holds) == want && isFails r == not want | (as, c, pts) <- decisions, let r = U.decideUnivariate "x" Reals as c, let want = rightAt as c pts ])
  , ("over the whole numbers", and
      [ if rightAt as c pts then not (isFails r) else r /= U.Holds | (as, c, d, pts) <- whole, let r = U.decideUnivariate "x" d as c ]
      && 2 * length [ () | (as, c, d, _) <- whole, U.Unknown _ <- [U.decideUnivariate "x" d as c] ] < length whole)
  , ("a point where a side is not defined does not count", U.decideUnivariate "x" Reals [] (relationOf "1/x^2 > 0") == U.Holds && U.decideUnivariate "x" Reals [] (relationOf "x/x = 1") == U.Holds && U.decideUnivariate "x" Integers [] (relationOf "1/x^2 > 0") == U.Holds && U.decideUnivariate "x" Reals [relationOf "1/x > 0"] (relationOf "x > 0") == U.Holds)
  , ("but every other does", isFails (U.decideUnivariate "x" Reals [] (relationOf "1/x > 0")) && isFails (U.decideUnivariate "x" Reals [] (relationOf "1/x < 2")) && isFails (U.decideUnivariate "x" Integers [] (relationOf "1/(x - 7) < 1")))
  , ("only at a root", isFails (U.decideUnivariate "x" Reals [] (relationOf "(x^2 - 2)^2 > 0")) && U.decideUnivariate "x" Reals [] (relationOf "(x^2 - 2)^2 >= 0") == U.Holds && isFails (U.decideUnivariate "x" Reals [relationOf "x^2 = 2"] (relationOf "x > 0"))
      && U.decideUnivariate "x" Reals [relationOf "x^2 = 2", relationOf "x > 0"] (relationOf "x > 7/5") == U.Holds && U.decideUnivariate "x" Reals [relationOf "x^2 = 2"] (relationOf "x^4 = 4") == U.Holds && isFails (U.decideUnivariate "x" Reals [relationOf "x^2 = 2"] (relationOf "x^4 = 5")))
  , ("over the fractions a root need not be a value", U.decideUnivariate "x" Rationals [] (relationOf "x^2 /= 2") /= U.Holds && not (isFails (U.decideUnivariate "x" Rationals [] (relationOf "x^2 /= 2"))) && isFails (U.decideUnivariate "x" Rationals [] (relationOf "x^2 > 2")))
  , ("terms as fractions of polynomials", and [ fmap (\(p, q) -> U.evalPoly p v / U.evalPoly q v) (U.toRatFun "x" (term t)) == exactValue [("x", v)] (term t) | t <- ["(x + 1)^3/(x - 5)", "x^-2 - 1/(x + 1)", "-x (2 - x)", "3", "(1/x)^3", "x/(1/x)", "(x/2 - 1)^2/3"], v <- [1, 2, 1 / 3, 7] ]
      && isNothing (U.toRatFun "x" (term "1/(x - x)")) && isNothing (U.toRatFun "x" (term "(x - x)^-1")) && isNothing (U.toRatFun "x" (term "y")) && isNothing (U.toRatFun "x" (term "sin(x)")))
  ]
  where
    whole = [ (as, c, d, pts) | (as, c, _) <- decisions, (d, pts) <- [(Naturals, [0 .. 40]), (Integers, [-40 .. 40])] ]
    isFails d = case d of { U.Fails _ -> True; _ -> False }
    located r q = case r of { U.ExactRoot p -> p == q; U.Between a b -> a < q && q < b }

-- | The coefficients of a product, the constant first.
expand :: [[Rational]] -> [Rational]
expand = foldr times [1]
  where
    times a b = foldr add [] [ replicate i 0 ++ map (c *) b | (i, c) <- zip [0 ..] a ]
    add (a : as) (b : bs) = (a + b) : add as bs
    add as [] = as
    add [] bs = bs

asTerm :: [[Rational]] -> Term
asTerm factors = foldl Mul (Num 1) [ foldl Add (Num 0) [ Mul (Num c) (Pow (Var "x") e) | (e, c) <- zip [0 ..] f ] | f <- factors ]

-- | Products of factors, with the roots they were made from in order. Some
-- factors are there more than once, and some have no root.
products :: [([[Rational]], [Rational])]
products =
  [ (concat [ replicate m [negate r, 1] | (r, m) <- rs ] ++ [[if s == 0 then 3 else -2]] ++ [ [k, 1, 1] | k <- take extra [1, 2] ], sort (map fst rs))
  | (i, n, extra, s) <- zip4 [0 .. 119] (picks 5 41) (picks 3 42) (picks 2 43)
  , let rs = nubBy (\a b -> fst a == fst b) (zip (take (n + 1) (drop (7 * i) pool)) (map (+ 1) (drop (3 * i) (picks 3 44)))) ]
  where pool = [ fromIntegral (a - 12) / fromIntegral (b + 1) | (a, b) <- zip (picks 25 45) (picks 4 46) ]

-- | Claims about them, with every root and a point in each gap: every sign there is.
decisions :: [([Relation], Relation, [Rational])]
decisions =
  [ (as, Relation o a (Num 0), points (nub (r1 ++ r2)))
  | ((f1, r1), (f2, r2), o, o', k) <- zip5 products (drop 1 products) (cycle ops) (cycle (drop 2 ops ++ take 2 ops)) (picks 3 47)
  , let (as, a) = case k of
          0 -> ([], asTerm f1)
          1 -> ([Relation o' (asTerm f2) (Num 0)], asTerm f1)
          _ -> ([], Div (asTerm f1) (asTerm f2)) ]
  where points rs = let s = sort rs in s ++ zipWith (\a b -> (a + b) / 2) s (drop 1 s) ++ [minimum s - 1, maximum s + 1]

-- | Is the claim right at each of the points?
rightAt :: [Relation] -> Relation -> [Rational] -> Bool
rightAt as c = all (\p -> any ((/= Just True) . says [("x", p)]) as || says [("x", p)] c /= Just False)

-- Proofs ---------------------------------------------------------------------------------------------------

proofs :: [(String, Bool)]
proofs =
  [ ("each true claim is proved", all (isJust . P.derive . claimOf) trueOnes)
  , ("no claim near one that is proved is proved, if it is wrong at a value tried", not (any (\c -> isJust (P.derive c) && wrongAt c) near) && length near > 250)
  , ("random claims with sums: what is proved is right at every value tried", not (any (\c -> isJust (P.proveWith 4 c) && wrongAt c) (random 700 12)))
  , ("false claims that a missing check would prove", all (isNothing . P.derive . claimOf) false)
  , ("a proof is written out", all (\t -> maybe False (\p -> P.renderProof p /= "" && all (not . null) (lines (P.renderProof p))) (P.derive (claimOf t))) trueOnes)
  , ("a system of equations with a solution that is not negative", and [ P.feasible a b == want | (a, b, want) <-
      [ ([[1, 2], [3, 4]], [5, 11], True), ([[1, 2], [3, 4]], [5, 9], False), ([[1, -1]], [-3], True), ([[-1, -1]], [3], False), ([[1, 1, 1], [1, -1, 0], [0, 1, -1]], [3, 0, 0], True), ([[1, 1], [2, 2]], [1, 3], False), ([[0, 0]], [0], True), ([[0, 0]], [1], False) ] ])
  , ("a closed form is fitted only to what it fits", P.fitRational [ (m, if m == 17 then 1 else fromInteger m) | m <- [0 .. 25] ] == Nothing && P.fitRational [ (m, fromInteger m) | m <- [0 .. 3] ] == Nothing && P.fitRational [ (m, 7) | m <- [2 .. 20] ] == Just ([7], [1]))
  , ("conditions shown by the assumptions, and those that are not", and [ P.conditionShown 3 [("x", Reals), ("n", Naturals)] (map relationOf as) c == want | (as, c, want) <-
      [ (["x > 0"], NonZero x, True), ([], NonZero x, False), (["x >= 0"], Positive x, False), (["x >= 0"], NonNegative x, True), ([], NonNegative n, True), ([], Positive n, False), ([], Positive (Add n (Num 1)), True), ([], Whole n, True), ([], Whole x, False), ([], Whole (Div n (Num 2)), False), ([], Whole (Mul n (Sub n (Num 3))), True), ([], Whole (Num (1 / 2)), False)
      , ([], MayBeEmpty SumOf (Num 0) n, True), ([], MayBeEmpty SumOf (Num 1) n, False), (["n >= 1"], MayBeEmpty SumOf (Num 1) n, True), ([], Within "k" (Num 1) n (NonZero (Var "k")), True), ([], Within "k" (Num 0) n (NonZero (Var "k")), False), ([], Within "k" (Num 1) n (NonZero (Sub (Var "k") n)), False), ([], Within "n" (Num 1) n (Positive (Var "n")), True) ] ])
  -- The verdicts, by trying the values.
  , ("no verdict is wrong at a value tried", and [ case check c of { Proved _ _ -> not (wrongAt c); Refuted _ env -> null env || at c env == Just False; Undecided _ -> True } | c <- random 500 13 ++ take 300 near ])
  , ("what a verdict rests on names every value left out", and
      [ all (\env -> not (all ((== Just True) . says env) (claimAssumptions c)) || isJust (says env (claimConclusion c)) || any ((/= Just True) . conditionHolds . substituteCondition env) conds) (everywhere c)
      | c <- random 700 14 ++ map claimOf trueOnes, Under conds <- [standing c] ])
  , ("and no condition is named that always holds", and [ null [ () | cond <- conds, all (\env -> (conditionHolds (substituteCondition env cond)) == Just True) (everywhere c) ] | t <- trueOnes, let c = claimOf t, Under conds <- [standing c] ])
  , ("a condition that the assumptions give, and one that they nearly give", and [ (null conds) == want | (t, want) <-
      [ ("x > 0 => log(x) = log(x)", True), ("x >= 0 => log(x) = log(x)", False), ("x >= 1 => log(x) = log(x)", True), ("x > -1 => log(x) = log(x)", False), ("x > 0 => sqrt(x) = sqrt(x)", True), ("x >= 0 => sqrt(x) = sqrt(x)", True), ("x >= -1 => sqrt(x) = sqrt(x)", False), ("x > 0 => 1/x = 1/x", True), ("x < 0 => 1/x = 1/x", True), ("x >= 0 => 1/x = 1/x", False), ("x /= 0 => 1/x = 1/x", True), ("x /= 1 => 1/(x - 1) = 1/(x - 1)", True), ("x /= 1 => 1/(x + 1) = 1/(x + 1)", False), ("x < 0 => log(x + 1) = log(x + 1)", False)
      , ("0 < x => log(x) = log(x)", True), ("0 > x => 1/x = 1/x", True), ("x = 2 => log(x) = log(x)", True), ("x^2 = 4 => log(x) = log(x)", False), ("0 = 0 => 1/exp(x) = 1/exp(x)", True), ("0 = 0 => sqrt(x^2) = sqrt(x^2)", True), ("0 = 0 => sqrt(x^3) = sqrt(x^3)", False), ("0 = 0 => log(x^2) = log(x^2)", False), ("0 = 0 => sqrt(abs(x)) = sqrt(abs(x))", True), ("0 = 0 => log(pi) = log(pi)", True), ("0 = 0 => log(sin(x)) = log(sin(x))", False) ]
      , Under conds <- [standing (claimOf ("forall x : real. " ++ t))] ])
  , ("a claim that speaks of nothing", and [ isNothing' (standing (claimOf t)) | t <- ["forall x : real. x > 1, x < 1 => x = x", "forall x y : real. x = y, x > y => x = x", "forall x : real. x < 0, x > -1, x^2 > 1 => x = x", "forall n : nat. n > 2, n < 3 => n = n", "forall x y : real. x > 0, y = -x, y > 0 => x = x", "forall n : nat. n = 1/2 => n = n", "1/0 = 1/0", "log(-1) = log(-1)"] ]
      && and [ not (isNothing' (standing (claimOf t))) | t <- ["forall x : real. x > 1, x < 2 => x = x", "forall n : nat. n > 2, n < 4 => n = n", "forall x : real. x^2 = 2 => x = x", "forall x y : real. y = x^2, y = 2 x, x > 1 => x = 2", "1 = 1"] ])
  , ("answers in words", renderAnswer NotShown /= [] && "Not decided" `isPrefixOf` concat (renderAnswer (Idle "why")) && not (isProof (Idle "why")) && not (isProof NotShown) && renderLean False (claimOf "1 = 1") == ["Not proved in Lean."]
      && renderUnder "Proved" "." [] == ["Proved."] && renderUnder "Proved" "." [NonZero x] == ["Proved, wherever these hold:", "  x /= 0"] && take 1 (renderUnder "Proved" "." [MayBeEmpty SumOf n x]) == ["Proved, with a warning:"] && length (renderUnder "Proved" "." [NonZero x, MayBeEmpty SumOf n x]) == 3 && any ("warning: " `isInfixOf`) (renderUnder "Proved" "." [NonZero x, MayBeEmpty SumOf n x]))
  , ("verdicts in words", map (take 1 . either (const []) renderVerdict . checkText) ["1 = 1", "1 = 2", "forall x : real. x < 2", "1/0 = 1"] == [["Proved (exact arithmetic)."], ["False (exact arithmetic)."], ["False (exact arithmetic): it fails at x = 2."], ["Not decided: a side is not defined, or could not be shown to be."]])
  , ("claims without variables, both ways", and [ isProvedV (check (claimOf (a ++ " " ++ o ++ " " ++ b))) == want && isRefutedV (check (claimOf (a ++ " " ++ o ++ " " ++ b))) == not want | (a, b, v) <- [("pi", "3", GT), ("zeta(3)", "1.2020569031", GT), ("zeta(3)", "1.2020569032", LT), ("sqrt(2)", "1.5", LT), ("2", "3", LT), ("4", "4", EQ), ("sin(1)^2 + cos(1)^2", "1", EQ), ("log(1e400)", "1000", LT)]
      , (o, want) <- [("<", v == LT), (">", v == GT), ("=", v == EQ), ("/=", v /= EQ), ("<=", v /= GT), (">=", v /= LT)], v /= EQ || o `elem` ["=", "/="] || a == "4" ])
  ]
  where
    x = Var "x"
    n = Var "n"
    isNothing' s = case s of { SaysNothing _ -> True; _ -> False }
    isProvedV v = case v of { Proved _ _ -> True; _ -> False }
    isRefutedV v = case v of { Refuted _ _ -> True; _ -> False }
    near = nub (concatMap (nearby . claimOf) trueOnes) ++ thinned (concatMap (nearby . claimOf) PS.proofDevelopment)

-- | Wrong, each where one check of a proof would have to say so.
false :: [String]
false =
  [ "forall n : nat. sum(k = 5 .. n + 1, 1) = sum(k = 5 .. n, 1) + 1", "forall n : nat. sum(k = 2 .. n, 1) = n - 1", "forall n : nat. prod(k = 5 .. n + 1, 2) = 2 prod(k = 5 .. n, 2)", "forall n : nat. sum(k = 1 .. n, k) = sum(k = 0 .. n, k) + 1"
  , "forall n : nat. sum(k = 3 .. n, k) = sum(k = 1 .. n, k) - 3"
  , "forall n : nat. sum(k = 1 .. n, k) / (n - 2) <= 0", "forall n : nat. sum(k = 1 .. n, 1) / (n - 3)^3 <= 0"
  , "forall x y : real. y + 1/x /= 7 => x >= 0", "forall x y : real. y + 1/x > 0 => x > 0", "forall x y : real. y/x > 0 => y > 0", "forall x y : real. x/y >= 1 => x >= y", "forall x y : real. y > 0 => x/y <= x"
  , "forall x y : real. x >= y => x > y", "forall x y : real. x^2 + y^2 > 0", "forall x y : real. x >= 0, y >= 0 => x y > 0", "forall x y : real. x >= 0, y >= 0 => x + y > 0", "forall x y : real. (x - y)^2 > 0", "forall x y : real. x /= y => x > y"
  , "forall x y : real. abs(x) >= y => x >= y", "forall x y : real. abs(x - y) = x - y", "forall x y : real. abs(x + y) = abs(x) + abs(y)", "forall x y : real. x < 0 => abs(x) + y < y"
  , "forall n : nat. n >= 1 => sum(k = 1 .. n, k) > n", "forall n : nat. prod(k = 1 .. n, k) > n", "forall n : nat. sum(k = 0 .. n, k - 1) >= 0", "forall n : nat. prod(k = 0 .. n, k - 1) >= 0", "forall n : nat, x : real. sum(k = 0 .. n, x) = x n", "forall n : nat. n <= 5 => sum(k = 0 .. n, 1) <= 5" ]

-- Lean ---------------------------------------------------------------------------------------------------------

lean :: [(String, Bool)]
lean =
  [ ("each relation and operation has its own sign", and [ L.leanStatement (claimOf ("forall x y : real. " ++ a)) == "∀ (x : ℝ) (y : ℝ), " ++ b | (a, b) <-
      [ ("x < y", "x < y"), ("x <= y", "x ≤ y"), ("x > y", "x > y"), ("x >= y", "x ≥ y"), ("x = y", "x = y"), ("x /= y", "x ≠ y"), ("x + y = x - y", "(x + y) = (x - y)"), ("x y = -x", "(x * y) = (-x)"), ("x / y = x^3", "y ≠ 0 → (x / y) = (x ^ 3)")
      , ("sin(x) = cos(x)", "(Real.sin x) = (Real.cos x)"), ("exp(x) = abs(x)", "(Real.exp x) = |x|"), ("log(x) = sqrt(y)", "0 < x → 0 ≤ y → (Real.log x) = (Real.sqrt y)"), ("x = -3/2", "x = ((-3 : ℝ) / 2)"), ("zeta(x) = y", "(x - (1 : ℝ)) ≠ 0 → (riemannZeta ((x : ℝ) : ℂ)).re = y")
      , ("x > 0, 1/y > 0 => x = y", "y ≠ 0 → x > (0 : ℝ) → ((1 : ℝ) / y) > (0 : ℝ) → x = y"), ("prod(k = -1 .. 2, k) = 0", "(∏ k ∈ Finset.Icc (-1 : ℤ) (2 : ℤ), (k : ℝ)) = (0 : ℝ)") ] ])
  , ("each type of variable", L.leanStatement (claimOf "forall a : nat, b : int, c : rat, d : real. a + b = c + d") == "∀ (a : ℕ) (b : ℤ) (c : ℚ) (d : ℝ), ((a : ℝ) + (b : ℝ)) = ((c : ℝ) + d)")
  , ("which answers of Lean are a proof", and [ map L.outcomeProved (L.judgeFile file (msgs a)) == [want] | (want, a) <- answers ])
  , ("the axioms and the error are those of the attempt", case L.judgeFile two ([L.Message "error" (snd (lines2 0)) "first\nmore", clean2 1] ++ [clean2 0]) of
      [a, b] -> map L.outcomeProved [a, b] == [False, True] && L.outcomeError a == Just "first" && L.outcomeError b == Nothing && L.outcomeAxioms b == Just ["propext"]
      _ -> False)
  , ("a name that begins like another is not that one", case L.judgeFile many (axiomsFor 9) of
      os -> [ i | (i, o) <- zip [0 :: Int ..] os, L.outcomeProved o ] == [9] && length os == 12)
  , ("messages are read from Lean's lines", L.parseMessages (unlines ["not json", "{\"severity\":\"error\",\"pos\":{\"line\":7,\"column\":2},\"data\":\"bad\"}", "{\"severity\":\"warning\",\"data\":\"w\"}", "{\"data\":\"x\"}"]) == [L.Message "error" 7 "bad", L.Message "warning" 0 "w"])
  , ("every theorem of a file states the claim it is for, at its lines", and
      [ let ls = lines (L.fileText f) in and [ let (lo, hi) = L.attemptLines a; own = take (hi - lo + 1) (drop (lo - 1) ls) in take 1 own == ["theorem " ++ L.attemptTheorem a ++ " : " ++ L.attemptStatement a ++ " := by"] && all ("  " `isPrefixOf`) (drop 1 own) && take 1 (drop hi ls) == [""] && ("#print axioms " ++ L.attemptTheorem a) `elem` ls | a <- L.fileAttempts f ]
        && length (nub (map L.attemptTheorem (L.fileAttempts f))) == length (L.fileAttempts f) && take 1 ls == ["import Mathlib"] && "set_option maxHeartbeats 400000" `elem` ls && not ("sorry" `isInfixOf` concat ls) && [ L.attemptStatement a | a <- L.fileAttempts f ] == [ L.leanStatement c | (_, c) <- samples, _ <- L.tactics ++ L.inductionTactics ++ L.zetaTactics ]
      | f <- [L.buildFile samples (L.tactics ++ L.inductionTactics ++ L.zetaTactics), L.buildTimedFile samples (L.tactics ++ L.inductionTactics ++ L.zetaTactics)] ])
  , ("the time of each attempt is between its two clock readings", let f = L.buildTimedFile (take 1 samples) (take 2 L.tactics); clock = [ L.Message "information" i (show (100 * i) ++ "\n") | (i, l) <- zip [1 ..] (lines (L.fileText f)), "#eval" `isPrefixOf` l ] in
      map snd (L.attemptTimes f clock) == [ Just (toInteger (100 * d)) | d <- gaps [ i | L.Message _ i _ <- clock ] ] && map snd (L.attemptTimes f []) == [Nothing, Nothing])
  , ("tactics have names of their own", let ns = map L.tacticName (L.tactics ++ L.inductionTactics ++ L.zetaTactics) in length ns == 11 && length (nub ns) == 11)
  , ("hypotheses are introduced by name, one for each", take 2 (drop 1 (L.theoremText "t" (claimOf "forall x y : real. x > 0, y > 0 => 1/x > 0") tactic1)) == ["  intro x y h1 h2 h3", "  norm_num"])
  ]
  where
    c0 = claimOf "forall x : real. x + 0 = x"
    file = L.buildFile [("a", c0)] (take 1 L.tactics)
    two = L.buildFile [("a", c0)] (take 2 L.tactics)
    many = L.buildFile [ ("a" ++ show i, c0) | i <- [1 .. 12 :: Int] ] (take 1 L.tactics)
    tactic1 = case L.tactics of { (t : _) -> t; [] -> error "no tactics" }
    (lo1, hi1) = case L.fileAttempts file of { (a : _) -> L.attemptLines a; [] -> (0, 0) }
    lines2 i = L.attemptLines (L.fileAttempts two !! i)
    clean2 i = L.Message "information" 90 ("'" ++ L.attemptTheorem (L.fileAttempts two !! i) ++ "' depends on axioms: [propext]")
    axiomsFor i = [L.Message "information" 90 ("'" ++ L.attemptTheorem (L.fileAttempts many !! i) ++ "' does not depend on any axioms")]
    msgs = map (\(s, l, t) -> L.Message s l t)
    ok = ("information", 90, "'attempt1' does not depend on any axioms")
    depends xs = ("information", 90, "'attempt1' depends on axioms: [" ++ xs ++ "]")
    answers =
      [ (True, [ok]), (True, [depends "propext,\n Classical.choice,\n Quot.sound"]), (True, [depends "Classical.choice"]), (False, []), (False, [depends "propext, sorryAx"]), (False, [depends "Lean.ofReduceBool"]), (False, [depends "propext, my.axiom, Quot.sound"])
      , (False, [ok, ("error", lo1, "x")]), (False, [ok, ("error", hi1, "x")]), (True, [ok, ("error", lo1 - 1, "x")]), (True, [ok, ("error", hi1 + 1, "x")]), (True, [ok, ("warning", lo1, "unused variable")])
      , (False, [ok, ("warning", lo1, "declaration uses 'sorry'")]), (False, [ok, ("warning", hi1, "declaration uses `sorry`")]), (True, [ok, ("warning", hi1 + 9, "declaration uses 'sorry'")]), (False, [("information", 90, "'attempt2' does not depend on any axioms")]), (False, [("information", 90, "unknown constant 'attempt1'")]) ]
    samples = [ (i, claimOf t) | (i, t) <- [ ("a", "forall x y : real. x > 0, y > 0 => log(x y) <= log(x/y) + 2 log(y) + 1/x"), ("b", "forall n : nat. sum(k = 1 .. n, k) >= n"), ("c", "zeta(2) + zeta(4) + zeta(0) + zeta(-1) + zeta(-3) + zeta(-5) + zeta(-4) + zeta(3) > 1"), ("d", "forall m : int, q : rat. m^2 + abs(q) + sin(q)^2 + cos(q) + exp(q) + sqrt(q^2) + e < pi"), ("e", "forall x : real. x <= x + 1"), ("f", "forall m n : nat. prod(k = 1 .. n, k) + -sum(k = m .. 9, 2/k) / 2 - 3 < (prod(k = 1 .. n, k))^2 + abs(sum(k = 1 .. n, 1))") ] ]
    gaps xs = zipWith (-) (drop 1 xs) xs

-- The registry -----------------------------------------------------------------------------------------------------

investigated :: String -> G.Entry
investigated t = let c = claimOf t in G.investigate 200 1 c (G.newEntry "C-0001" "test" [] c)

honest :: [String]
honest = ["forall x : real. exp(x) >= 1 + x", "forall x : real. x/x = 1", "forall x y : real. x + y = y + x", "forall x : real. x^2 > 3", "pi > 3", "pi > 4"]

-- | One thing in an entry altered.
changes :: [G.Entry -> G.Entry]
changes =
  [ \e -> e { G.entryStatement = G.entryStatement e ++ " " }, \e -> e { G.entryStatement = if G.entryStatement e == "pi > 4" then "pi > 2" else "pi > 5" }, \e -> e { G.entryFormal = "proved in Lean with Mathlib v4" }, \e -> e { G.entryWarnings = "x > 7" : G.entryWarnings e }, \e -> e { G.entryWarnings = [] }, \e -> e { G.entrySymbols = drop 1 (G.entrySymbols e) }, \e -> e { G.entrySymbols = ("q", "?") : G.entrySymbols e } ]
  ++ [ \e -> e { G.entryStatus = s } | s <- [minBound .. maxBound] ]
  ++ [ \e -> e { G.entryHistory = [ ev { G.eventTo = s } | ev <- G.entryHistory e ] } | s <- [minBound .. maxBound] ]
  ++ [ \e -> e { G.entryHistory = [ ev { G.eventFrom = s } | ev <- G.entryHistory e ] } | s <- [minBound .. maxBound] ]
  ++ [ \e -> e { G.entryHistory = [ ev { G.eventEvidence = g (G.eventEvidence ev) } | ev <- G.entryHistory e ] } | g <- tampered ]

tampered :: [G.Evidence -> G.Evidence]
tampered =
  [ \v -> case v of { G.Searched b s t a h -> G.Searched b s (t - 1) a h; G.Counterexample vs m b s st -> G.Counterexample vs (m ++ "!") b s st; G.Proof m cs -> G.Proof m ("x > 0" : cs); _ -> v }
  , \v -> case v of { G.Searched b s t a h -> G.Searched b s t (a - 1) h; G.Counterexample vs m b s st -> G.Counterexample [ (n, r + 1) | (n, r) <- vs ] m b s st; G.Proof m cs -> G.Proof m (drop 1 cs); _ -> v }
  , \v -> case v of { G.Searched b s t a h -> G.Searched b s t a (h - 1); G.Counterexample vs m b s st -> G.Counterexample vs m b s (st ++ "!"); G.Proof m cs -> G.Proof (m ++ "!") cs; _ -> v }
  , \v -> case v of { G.Counterexample vs m b s st -> G.Counterexample (("zz", 1) : vs) m b s st; _ -> v } ]

registry :: [(String, Bool)]
registry =
  [ ("the status each piece of evidence leads to", and [ either (const Nothing) Just (G.advance s e) == want s k | s <- [minBound .. maxBound], (k, e) <- evidence ])
  , ("a proof recorded for a claim that has none", all caught [ forged "forall x : real. exp(x) >= 1 + x" G.Derived (G.Proof m []) | m <- ["normal form", "exact arithmetic", ""] ] && caught (forged "forall x : real. x^2 >= 1" G.Derived (G.Proof "normal form" [])) && caught (forged "forall x : real. x/x = 1" G.Derived (G.Proof "normal form" [])))
  , ("with other conditions than its own", caught (forged "forall x : real. x/x = 1" G.ConditionallyProved (G.Proof "normal form" ["x > 0"])) && passes ((forged "forall x : real. x/x = 1" G.ConditionallyProved (G.Proof "normal form" ["x /= 0"])) { G.entryWarnings = ["x /= 0"] }))
  , ("a counterexample that is not one", caught (forged "forall x : real. x^2 >= 0" G.Refuted (G.Counterexample [("x", 1)] "exact arithmetic" 200 1 "simple")) && caught (forged "forall n : nat. n >= 0" G.Refuted (G.Counterexample [("n", -1)] "exact arithmetic" 200 1 "simple")) && caught (forged "forall x : real. x > 5" G.Refuted (G.Counterexample [] "exact arithmetic" 200 1 "simple")) && caught (forged "1 = 1" G.Refuted (G.Counterexample [] "exact arithmetic" 0 1 "")))
  , ("every single change to an honest entry is caught", and [ caught (f e) || f e == e | t <- honest, let e = investigated t, f <- changes ] && all (passes . investigated) honest)
  , ("a search too long to make again", caught ((forged "forall x : real. exp(x) >= 1 + x" G.Conjectured (G.Searched 100001 1 3000 3000 3000))))
  , ("Lean's record against Lean's answers", and [ null (G.auditWith run leanEntry) == passed | (run, passed) <-
      [ (G.Ran [(statement, "ring", Right L.standardAxioms)], True), (G.Ran [(statement, "ring", Right (reverse L.standardAxioms))], True), (G.Ran [(statement, "ring", Right ["propext"])], False), (G.Ran [(statement, "ring", Left "no")], False), (G.Ran [(statement, "ring", Right L.standardAxioms), (statement, "ring", Left "no")], False), (G.Ran [("other", "ring", Right L.standardAxioms)], False), (G.Ran [(statement, "norm_num", Right L.standardAxioms)], False), (G.Ran [], False), (G.NotRun, False) ] ])
  , ("a contradiction leaves the status and is kept", let e = G.record (G.Proof "x" []) (investigated "forall x : real. x < 5") in G.entryStatus e == G.Refuted && caught e && any ("contradiction" `isInfixOf`) (G.audit e))
  , ("warnings follow the statement", G.entryWarnings (G.refreshWarnings (investigated "forall x : real. x/x = 1") { G.entryWarnings = [] }) == ["x /= 0"] && null (G.entryWarnings (G.refreshWarnings (investigated "forall x : real. x/x > 1"))))
  , ("a registry with an entry twice", map fst (G.auditRegistry [investigated "1 = 1", investigated "1 = 1"]) == ["C-0001"] && null (G.auditRegistry [investigated "1 = 1", (investigated "1 = 1") { G.entryId = "C-0002" }]))
  , ("every kind of evidence is read back", and [ (parseJson (renderJson (G.registryToJson [e])) >>= G.registryFromJson) == Right [e] | (_, ev) <- evidence, let e = (investigated "1 = 1") { G.entryHistory = [G.Event G.Observed G.Conjectured ev "tool"], G.entryWarnings = ["w"], G.entryRelated = ["r", "s"] } ])
  , ("a broken file is refused, whatever is broken", and [ either (const True) (const False) (G.registryFromJson j) | j <- broken ] && length broken > 25)
  , ("an entry in words", let r = unlines (concatMap (G.renderEntry . investigated) honest ++ G.renderEntry leanEntry ++ G.renderEntry (investigated "1 = 1") { G.entryRelated = ["A", "B"] }) in all (`isInfixOf` r) ["status: refuted", "status: conjectured", "status: symbolically derived", "status: conditionally proved", "status: formally verified; proved in Lean with Mathlib v4", "warning, it rests on: x /= 0", "related: A; B", "[observed -> refuted]", "counterexample x = ", "searched ", "held at", "proved by normal form where x /= 0", "axioms: propext, Classical.choice, Quot.sound"])
  , ("found by its statement", fmap G.entryId (G.findEntry "1 = 1" [investigated "2 = 2", (investigated "1 = 1") { G.entryId = "C-0009" }]) == Just "C-0009" && isNothing (G.findEntry "3 = 3" [investigated "1 = 1"]))
  , ("symbols and their meanings", map fst (G.symbolsOf (claimOf "forall n : nat, m : int, q : rat, x : real. sin(x) + cos(-x) + exp(m) + log(q/2) + sqrt(n) + abs(x)^2 - pi e > 0 * 1")) == ["n", "m", "q", "x", "pi", "e", "sin", "cos", "exp", "log", "sqrt", "abs"] && nub (map snd (take 4 (G.symbolsOf (claimOf "forall n : nat, m : int, q : rat, x : real. n + m + q + x = 0")))) == map ("a variable ranging over " ++) ["the natural numbers 0, 1, 2, ...", "the integers", "the rational numbers", "the real numbers"])
  , ("identifiers go on from the largest", G.nextId [ (investigated "1 = 1") { G.entryId = i } | i <- ["C-0003", "C-0012", "C-0007", "D-99", "C-x"] ] == "C-0013" && G.nextId [ (investigated "1 = 1") { G.entryId = "C-9999" } ] == "C-10000")
  ]
  where
    evidence = [ ("search", G.Searched 10 1 10 5 5), ("empty search", G.Searched 10 2 10 0 0), ("counterexample", G.Counterexample [("x", -3 / 2), ("y", 4)] "m" 5 6 "s"), ("proof", G.Proof "m" []), ("conditional", G.Proof "m" ["c", "d"]), ("attempt", G.Attempt "why"), ("formal", G.Formal "l" "m" "s" "t" ["a", "b"]) ] :: [(String, G.Evidence)]
    want s k = case (k, s) of
      ("search", G.Observed) -> Just G.Conjectured
      ("search", _) -> Just s
      ("empty search", _) -> Just s
      ("attempt", _) -> Just s
      ("counterexample", _) | s `elem` [G.Observed, G.Conjectured, G.Refuted] -> Just G.Refuted
                            | otherwise -> Nothing
      (_, G.Refuted) -> Nothing
      ("proof", _) -> Just (if s == G.FormallyVerified then s else G.Derived)
      ("conditional", _) -> Just (if s `elem` [G.Derived, G.FormallyVerified] then s else G.ConditionallyProved)
      _ -> Just G.FormallyVerified
    forged t s ev = (G.newEntry "C-0001" "test" [] (claimOf t)) { G.entryStatus = s, G.entryHistory = [G.Event G.Observed s ev G.toolVersion] }
    caught = not . null . G.audit
    passes = null . G.audit
    statement = L.leanStatement (claimOf "forall x y : real. x + y = y + x")
    leanEntry = let e = investigated "forall x y : real. x + y = y + x" in G.record (G.Formal "Lean 4" "v4" statement "ring" L.standardAxioms) e
    -- Each field taken away or given another kind of value, at every depth.
    broken = [ JObj [("entries", JArr [JObj fs'])] | (_, ev) <- evidence, JObj fs <- [G.entryJson ((investigated "1 = 1") { G.entryHistory = [G.Event G.Observed G.Conjectured ev "tool"], G.entryWarnings = ["w"], G.entryRelated = ["r"] })]
             , fs' <- [ filter ((/= k) . fst) fs | k <- ["id", "statement", "origin", "status", "formalisation"] ] ++ [ swap k JNull fs | k <- ["id", "statement", "status", "warnings"] ] ++ [ swap k (JArr [JInt 1]) fs | k <- ["related", "warnings", "history"] ] ++ [ swap "symbols" (JObj [("x", JInt 1)]) fs, swap "status" (JStr "proved") fs ]
                       ++ [ swap "history" (JArr [JObj h']) fs | Just (JArr [JObj h]) <- [lookup "history" fs], h' <- [ filter ((/= k) . fst) h | (k, _) <- h, k /= "conditions" ] ++ [ swap k (JArr [JBool True]) h | (k, _) <- h ] ++ [ swap "kind" (JStr "vote") h ] ] ]
    swap k v fs = [ (k', if k' == k then v else v') | (k', v') <- fs ]

-- | Reading, writing and searching ----------------------------------------------------------------------------------------

language :: [(String, Bool)]
language =
  [ ("what is written is read back with the same meaning", and [ either (const False) (\c' -> fmap renderClaim (parseClaim (renderClaim c')) == Right (renderClaim c') && and [ at c' env == at c env | env <- take 25 (thinned (everywhere c)) ]) (parseClaim (renderClaim c)) | c <- random 800 21 ])
  , ("how terms are read", and [ parseTerm a == Right b | (a, b) <-
      [ ("1 - 2 - x", Sub (Num 1 `Sub` Num 2) x), ("x / y / 2", Div (Div x y) (Num 2)), ("x - y + 1", Add (Sub x y) (Num 1)), ("x / y * 2", Mul (Div x y) (Num 2)), ("2 x^2", Mul (Num 2) (Pow x 2)), ("-x^2", Neg (Pow x 2)), ("x^-2", Pow x (-2)), ("x + y x", Add x (Mul y x)), ("(x + y) x", Mul (Add x y) x), ("1.25", Num (5 / 4)), ("1.5e2", Num 150), ("25e-2", Num (1 / 4)), ("1/3", Num (1 / 3)), ("x - -y", Sub x (Neg y)), ("sum(k = 1 .. 3, k) x", Mul (Big SumOf "k" (Num 1) (Num 3) (Var "k")) x), ("0.05", Num (1 / 20)) ] ])
  , ("what cannot be read", all (either (const True) (const False) . parseTerm) ["", "x +", "(x", "x)", "sin x", "sum(k = 1, k)", "sum(x)", "x ^ 1/2 ^", "2 ^ x", "@", "sum(pi = 1 .. 2, 1)", "x^(2", "nat"] && all (either (const True) (const False) . parseClaim) ["x", "1 = ", "forall . 1 = 1", "forall x real. x = 1", "forall x : real x = 1", "1 = 1 = 1", "forall x : real. x > 0 => ", "forall x : real. sum(k = 1 .. 2, j) = x", "forall x : real. x = 1 x = 2 y"])
  , ("each relation is read", [ either (const Nothing) (Just . (\(Relation o _ _) -> o) . claimConclusion) (parseClaim ("1 " ++ s ++ " 2")) | s <- ["=", "/=", "!=", "<", "<=", ">", ">="] ] == map Just [Equal, Unequal, Unequal, Less, AtMost, Greater, AtLeast])
  , ("exact values of functions", and [ exactValue [] (term a) == want | (a, want) <- [ ("sqrt(4/9)", Just (2 / 3)), ("sqrt(2)", Nothing), ("sqrt(-4)", Nothing), ("abs(-7/2)", Just (7 / 2)), ("exp(0)", Just 1), ("exp(1)", Nothing), ("log(1)", Just 0), ("log(2)", Nothing), ("log(0)", Nothing), ("sin(0)", Just 0), ("sin(1)", Nothing), ("cos(0)", Just 1), ("cos(1)", Nothing), ("zeta(0)", Just (-1 / 2)), ("zeta(-1)", Just (-1 / 12)), ("zeta(-2)", Just 0), ("zeta(-3)", Just (1 / 120)), ("zeta(1)", Nothing), ("zeta(-1/2)", Nothing), ("0^0", Just 1), ("0^-1", Nothing), ("(-1)^100001", Just (-1)), ("(-1)^100000", Just 1), ("1^-99999", Just 1), ("0^99999", Just 0), ("2^10000000", Nothing), ("pi", Nothing), ("sum(k = 0 .. 1/2, 1)", Nothing), ("sum(k = 1 .. 200, 1)", Just 200), ("sum(k = 1 .. 201, 1)", Nothing), ("sum(k = 5 .. 1, 1/0)", Just 0), ("prod(k = 5 .. 1, 1/0)", Just 1) ] ])
  , ("roots of fractions", and [ rationalRoot (q * q) == Just (abs q) && (q == 0 || rationalRoot (2 * q * q) == Nothing) && (q == 0 || rationalRoot (negate (q * q)) == Nothing) | q <- take 200 (rationalsFrom 81) ])
  , ("values looked at first", take 4 (trialPoints [("n", Naturals), ("x", Reals)]) == [[("n", 0), ("x", 0)], [("n", 0), ("x", 1)], [("n", 1), ("x", 0)], [("n", 1), ("x", 1)]] || length (nub (take 4 (trialPoints [("n", Naturals), ("x", Reals)]))) == 4)
  , ("a search counts what it saw", and [ let r = search 300 3 c; seen = take (reportTried r) (candidates 3 c); told = map (at c . snd) seen in reportAdmissible r == length (mapMaybe id told) && reportHeld r == length (filter (== Just True) told) && isJust (reportWitness r) == (Just False `elem` told) && maybe True (\(env, _) -> at c env == Just False) (reportWitness r)
      | c <- random 150 22, not (null (claimVariables c)) ])
  , ("a simpler counterexample is still one", and [ at c env' == Just False && size env' <= size env | (t, env) <- [("forall x : real. x < 100", [("x", 12345 / 7)]), ("forall x y : real. x + y < 10", [("x", 1003 / 3), ("y", 998)]), ("forall n : nat. n < 13", [("n", 9999)])], let c = claimOf t, let (env', _) = simplify c (env, "exact arithmetic") ])
  , ("JSON is read as it should be", and [ parseJson a == Right b | (a, b) <- [ ("[1, -2, 0]", JArr [JInt 1, JInt (-2), JInt 0]), (" { \"a\" : true , \"b\" : null, \"c\": false } ", JObj [("a", JBool True), ("b", JNull), ("c", JBool False)]), ("\"\\u0041\\n\\t\\\"\\\\\\/\"", JStr "A\n\t\"\\/"), ("[]", JArr []), ("{}", JObj []) ] ]
      && all (either (const True) (const False) . parseJson) ["", "[1 2]", "{\"a\":}", "{a:1}", "[1]]", "\"\\u12\"", "\"\\ud800x\"", "tru", "-", "\"a", "{\"a\":1,}", "nul"] && field "b" (JObj [("a", JInt 1), ("b", JInt 2)]) == Just (JInt 2) && field "z" (JObj []) == Nothing && field "a" JNull == Nothing)
  ]
  where
    x = Var "x"
    y = Var "y"
    size env = sum [ abs r + fromInteger (denominator r) | (_, r) <- env ]

tests :: [(String, Bool)]
tests = deciding ++ normals ++ oneVariable ++ proofs ++ lean ++ registry ++ language
