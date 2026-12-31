-- | Between which numbers a term lies (W51). A range that is too narrow would drop
-- a condition that can fail, so every kind has its near miss beside it, and
-- ranges are compared with values at many points.
module RangeSpec (tests) where

import Data.List (nub)
import Data.Maybe (mapMaybe)

import TypedGP.Exact.Ball (lowerQ, upperQ)
import TypedGP.Exact.BallEval (evalBall)
import TypedGP.Exact.Range
import TypedGP.Exact.Standing (Standing (..), standing)
import TypedGP.Exact.Term

tests :: [(String, Bool)]
tests =
  [ ("a condition that cannot fail is not named: " ++ t, says t (== Under [])) | t <- never ]
  ++ [ ("a condition that can fail is named: " ++ t, says t (\s -> case s of { Under (_ : _) -> True; SaysNothing _ -> False; _ -> False })) | t <- can ]
  ++ [ ("ranges hold every value, terms " ++ show k ++ " and on", all inside part) | (k, part) <- zip [0 :: Int, 200 ..] (chunks 200 terms) ]
  ++ [ ("enough values were compared", compared > 40000)
     , ("many ranges have an end", length (filter (hasEnd . rangeOf types facts) terms) > length terms `div` 3) ]
  where
    says t p = either (const False) (p . standing) (parseClaim t)
    hasEnd (Range a b) = a /= Open || b /= Open
    compared = sum [ length (valuesOf t) | t <- terms ]

chunks :: Int -> [a] -> [[a]]
chunks n xs = case splitAt n xs of
  (a, []) -> [a]
  (a, b) -> a : chunks n b

-- | Real x above 1/2, real y up to 3 in size, natural n that is not 0.
types :: [(String, Domain)]
types = [("x", Reals), ("y", Reals), ("n", Naturals)]

facts :: [Relation]
facts = [Relation Greater (Var "x") (Num (1 / 2)), Relation AtMost (Pow (Var "y") 2) (Num 9), Relation Unequal (Var "n") (Num 0)]

points :: [[(String, Rational)]]
points = [ [("x", x), ("y", y), ("n", n)] | (i, x) <- zip [0 :: Int ..] xs, (j, y) <- zip [0 ..] ys, (k, n) <- zip [0 ..] [1, 2, 7], (i + j + k) `mod` 3 == 0 ]
  where
    xs = [501 / 1000, 1, 11 / 7, 2, 22 / 7, 9, 40]
    ys = [-3, -22 / 7 + 1 / 5, -3 / 2, -1 / 1000, 0, 1, 11 / 7, 3]

-- | Every term of two layers over a few leaves, and some of a third.
terms :: [Term]
terms = nub (two ++ [ f t | (i, t) <- zip [0 :: Int ..] two, i `mod` 7 == 0, f <- outer ])
  where
    leaves = [Var "x", Var "y", Var "n", Num 1, Num (-2 / 3), Num 0]
    one = [ f t | t <- leaves, f <- outer ] ++ leaves
    two = [ g a b | (i, a) <- zip [0 :: Int ..] one, (j, b) <- zip [0 ..] one, (i * 3 + j) `mod` 11 == 0, g <- [Add, Sub, Mul, Div] ] ++ [ f t | t <- one, f <- outer ]
    outer = [Neg, (`Pow` 2), (`Pow` 3), (`Pow` (-1)), (`Pow` (-2)), Fn Sin, Fn Cos, Fn Exp, Fn Log, Fn Sqrt, Fn Abs]

-- | The least and the greatest the value can be, where it can be worked out.
valuesOf :: Term -> [(Rational, Rational)]
valuesOf t = mapMaybe (\env -> let u = substitute env t in case exactValue [] u of
  Just q -> Just (q, q)
  Nothing -> (\b -> (lowerQ b, upperQ b)) <$> evalBall 128 u) points

-- | Only a value that is surely outside counts against a range; one known
-- exactly may not be an end that is said not to be reached.
inside :: Term -> Bool
inside t = all fits (valuesOf t)
  where
    Range lo hi = rangeOf types facts t
    fits (a, b) = above a b && below a b
    above a b = case lo of { Open -> True; At q c -> b > q || (b == q && (c || a < b)) }
    below a b = case hi of { Open -> True; At q c -> a < q || (a == q && (c || a < b)) }

self :: String -> String -> String
self vars t = "forall " ++ vars ++ " (" ++ t ++ ") / (" ++ t ++ ") = 1"

never :: [String]
never =
  [ self "x : real." "23 + sin(x)", self "x : real." "cos(x) - 1001/1000", self "x : real." "exp(x) + 1/1000", self "x : real." "exp(x) + exp(-x)"
  , self "x : real. x > 1 =>" "log(x)", self "x : real. x > 0 =>" "exp(x) - 1", self "x : real. x < 0 =>" "exp(x) - 1", self "x : real. x > 0, x < 3 =>" "sin(x)"
  , self "x : real. abs(x) < 3/2 =>" "cos(x)", self "x : real. x^2 < 9, x > 0 =>" "sin(x)", self "x y : real. x > y, y >= 1 =>" "log(x)"
  , self "x : real." "sin(x)^2 - 2 * sin(x) + 5/4", self "x : real." "sin(x)^2 + sin(x) - 3", self "x : real." "3/2 + sin(x) + cos(x)", self "x : real." "3 * sin(x) - 4 * cos(x) + 51/10"
  , self "x y : real." "x^2 + exp(y)", self "x y : real." "abs(x) + y^2 + 1/7", self "n : nat." "n + sqrt(n) + 1", self "n m : int." "2 * n + 4 * m + 1", self "n m : int." "n^2 - 3 * m - 2"
  , self "n : nat. n > 0 =>" "log(n + 1)", self "x : real." "5 - 4 / (1 + x^2)", self "x : real." "2 * exp(-x^2) - 3"
  , "forall x : real. sqrt(1 - sin(x)) = sqrt(1 - sin(x))", "forall x : real. sqrt(1 + cos(x)) = sqrt(1 + cos(x))", "forall x : real. log(exp(x) + 1) = log(1 + exp(x))"
  , "forall x : real. sqrt(5 + 3 * sin(x) - 4 * cos(x)) = sqrt(5 - 4 * cos(x) + 3 * sin(x))", "forall x : real. sqrt(2 - cos(x)) = sqrt(2 - cos(x))", "forall x : real. x >= 0 => sqrt(exp(x) - 1) = sqrt(exp(x) - 1)"
  , "forall x : real. log(2 + sin(x)) = log(sin(x) + 2)" ]

-- | At the edge, or just beyond it.
can :: [String]
can =
  [ self "x : real." "1 + sin(x)", self "x : real." "cos(x) - 1", self "x : real." "cos(x) - 999/1000", self "x : real." "exp(x) - 1/1000", self "x : real." "exp(x) - exp(-x)"
  , self "x : real. x > 0 =>" "log(x)", self "x : real. x >= 1 =>" "log(x)", self "x : real. x >= 0 =>" "exp(x) - 1", self "x : real. x > -1 =>" "exp(x) - 1", self "x : real. x > 0, x < 4 =>" "sin(x)"
  , self "x : real. abs(x) < 8/5 =>" "cos(x)", self "x : real. x^2 < 9 =>" "sin(x)", self "x y : real. x > y, y >= 0 =>" "log(x)"
  , self "x : real." "sin(x)^2 - 2 * sin(x) + 1", self "x : real." "sin(x)^2 + sin(x) - 2", self "x : real." "7/5 + sin(x) + cos(x)", self "x : real." "3 * sin(x) - 4 * cos(x) + 5", self "x y : real." "3/2 + sin(x) + cos(y)"
  , self "x y : real." "x^2 + abs(y)", self "x y : real." "abs(x) - y^2 - 1/7", self "n : nat." "n + sqrt(n)", self "n m : int." "2 * n + 4 * m + 2", self "n m : int." "n^2 - 3 * m - 1", self "n m : rat." "2 * n + 4 * m + 1"
  , self "n : nat." "log(n + 1)", self "x : real." "4 - 4 / (1 + x^2)", self "x : real." "2 * exp(-x^2) - 2"
  , "forall x : real. sqrt(999/1000 - sin(x)) = sqrt(999/1000 - sin(x))", "forall x : real. log(1 - sin(x)) = log(1 - sin(x))", "forall x : real. log(exp(x) - 1) = log(-1 + exp(x))"
  , "forall x : real. sqrt(49/10 + 3 * sin(x) - 4 * cos(x)) = sqrt(49/10 - 4 * cos(x) + 3 * sin(x))", "forall x : real. x > -1 => sqrt(exp(x) - 1) = sqrt(exp(x) - 1)"
  , "forall x : real. log(1 + sin(x)) = log(sin(x) + 1)" ]
