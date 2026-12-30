-- | The places where a planted mistake still passed after step C1.6 (W55): cases
-- that only touch the edge between two answers. Each group holds the kind of
-- mistake, not only the one that was planted.
module GuardEdges (tests) where

import Data.Maybe (isJust, isNothing)

import TypedGP.Exact.Check (Verdict (..), checkText)
import TypedGP.Exact.Decide (Point (..), judge)
import TypedGP.Exact.Discover (evalDouble)
import TypedGP.Exact.Limits (bitsOf)
import TypedGP.Exact.Normal (Condition (..))
import TypedGP.Exact.Prove (derive)
import TypedGP.Exact.Search (simplify)
import TypedGP.Exact.Term
import qualified TypedGP.Exact.Univariate as U

tests :: [(String, Bool)]
tests = concat
  [ [ ("true, though both sides only touch, so never refuted: " ++ t, not (refuted t)) | t <- touching ++ map turned touching ]
  , [ ("false, though both sides only touch, so never proved: " ++ t, not (proved t)) | t <- touchingFalse ]
  , [ ("no logarithm in the search for identities: " ++ show x, isNothing (logAt x)) | x <- [0, -0.0, -1, -1e-300] ]
  , [ ("a logarithm in the search for identities: " ++ show x, isJust (logAt x)) | x <- [1e-300, 1, 5] ]
  , [ ("so many binary digits: " ++ show n, all ((== digits n) . bitsOf) [fromInteger n, fromInteger (negate n), 1 / fromInteger n])
    | n <- [1, 2, 3, 4, 5, 7, 8, 9, 255, 256, 257, 2 ^ (100 :: Int) - 1, 2 ^ (100 :: Int)] ]
  , [ ("a bound that some real x breaks: x < " ++ show n, not (decidedTrue (U.decideUnivariate "x" Reals [] (Relation Less (Var "x") (Num (fromInteger n))))))
    | n <- [1 .. 20] ++ [31, 32, 33, 1000, 1023, 1024, 1025] ]
  , [ ("a sum of one term keeps the conditions of that term: " ++ t, either (const False) (needs c) (checkText t)) | (t, c) <- oneTerm ]
  , [ ("a sum without terms needs nothing: " ++ t, conditions t == Just []) | t <- noTerm ]
  , [ ("an assumption turned the wrong way proves nothing: " ++ t, not (derived t)) | t <- wrongWay ]
  , [ ("an assumption read the right way is used: " ++ t, derived t) | t <- rightWay ]
  , [ ("a limit that need not be whole is said to be a condition: " ++ t, either (const False) hasWhole (checkText t)) | t <- halfLimits ]
  , [ ("a limit that is whole is no condition: " ++ t, either (const False) (not . hasWhole) (checkText t)) | t <- wholeLimits ]
  , [ ("a simpler counterexample is still one: " ++ t, stays t v) | (t, v) <- counterexamples ]
  , [ ("a claim that speaks of no number of its type is not proved: " ++ t, not (proved t)) | t <- emptyByType ]
  , [ ("the same assumption among the reals or with a whole shift does: " ++ t, proved t) | t <- notEmpty ]
  ]

verdict :: String -> Either String Verdict
verdict = checkText

proved, refuted, derived :: String -> Bool
proved t = case verdict t of { Right (Proved _ _) -> True; Right _ -> False; Left e -> error (t ++ ": " ++ e) }
refuted t = case verdict t of { Right (Refuted _ _) -> True; Right _ -> False; Left e -> error (t ++ ": " ++ e) }
derived t = either (error . ((t ++ ": ") ++)) (isJust . derive) (parseClaim t)

conditions :: String -> Maybe [Condition]
conditions t = case verdict t of { Right (Proved _ cs) -> Just (filter needed cs); _ -> Nothing }
  where needed c = case c of { NonZero _ -> True; NonNegative _ -> True; Positive _ -> True; Whole _ -> True; _ -> False }

needs :: Condition -> Verdict -> Bool
needs c v = case v of { Proved _ cs -> c `elem` cs; _ -> False }

hasWhole :: Verdict -> Bool
hasWhole v = case v of { Proved _ cs -> or [ True | Whole _ <- cs ]; _ -> False }

decidedTrue :: U.Decision -> Bool
decidedTrue d = d == U.Holds

logAt :: Double -> Maybe Double
logAt x = evalDouble x (Fn Log (Var "x"))

-- | Counted here by halving.
digits :: Integer -> Int
digits n = length (takeWhile (> 0) (iterate (`div` 2) n))

-- | Equal values that no enclosure can tell apart.
touching, touchingFalse :: [String]
touching =
  [ "abs(sin(pi)) = 0", "sin(pi/2) = 1", "cos(pi) = -1", "sqrt(2)^2 = 2", "exp(log(3)) = 3", "abs(cos(pi/2)) <= 0"
  , "sin(pi/2) >= 1", "sin(pi/2) <= 1", "sqrt(2) * sqrt(3) = sqrt(6)", "abs(log(2) + log(3) - log(6)) <= 0" ]
touchingFalse =
  [ "sin(pi/2) < 1", "sin(pi/2) > 1", "abs(sin(pi)) > 0", "abs(sin(pi)) < 0", "cos(pi) < -1", "cos(pi) > -1", "cos(pi) /= -1"
  , "sqrt(2)^2 /= 2", "exp(log(3)) < 3", "exp(log(3)) > 3", "log(2) + log(3) /= log(6)" ]

-- | The same with its sides changed over.
turned :: String -> String
turned t = case words t of
  ws | (l, o : r) <- break (`elem` ["=", "<=", ">="]) ws -> unwords (r ++ [flipped o] ++ l)
  _ -> t
  where flipped o = case o of { "<=" -> ">="; ">=" -> "<="; _ -> o }

oneTerm :: [(String, Condition)]
oneTerm =
  [ ("forall x : real. sum(k = 1 .. 1, 1/x) = sum(j = 1 .. 1, 1/x)", NonZero (Var "x"))
  , ("forall x : real. sum(k = 0 .. 0, 1/x) = sum(j = 0 .. 0, 1/x)", NonZero (Var "x"))
  , ("forall x : real. sum(k = -3 .. -3, 1/x) = sum(j = -3 .. -3, 1/x)", NonZero (Var "x"))
  , ("forall x : real. prod(k = 7 .. 7, 1/x) = prod(j = 7 .. 7, 1/x)", NonZero (Var "x"))
  , ("forall x : real. sum(k = 1 .. 2, 1/x) = sum(j = 1 .. 2, 1/x)", NonZero (Var "x"))
  ]

noTerm :: [String]
noTerm = ["forall x : real. sum(k = 1 .. 0, 1/x) = sum(j = 1 .. 0, 1/x)", "forall x : real. sum(k = 5 .. 2, 1/x) = 0"]

-- | Each is false; the comment gives a value.
wrongWay, rightWay :: [String]
wrongWay =
  [ "forall x y : real. x / (-1 - y^2) >= 0 => x >= 0"              -- x = -1
  , "forall x y : real. x / (-1 - y^2) <= 0 => x <= 0"              -- x = 1
  , "forall x y : real. x / (-1 - y^2) > 0 => x > 0"                -- x = -1
  , "forall x : real. x / (-3) >= 1 => x >= -3"                     -- x = -4
  , "forall n : nat. 5 >= n => prod(j = 1 .. n, 2) >= n^2"          -- n = 3
  , "forall n : nat. n <= 5 => prod(j = 1 .. n, 2) >= n^2"          -- n = 3
  , "forall n : nat. 7 >= n => sum(k = 0 .. n, k) >= 28"            -- n = 0
  , "forall n : nat. n < 7 => sum(k = 0 .. n, k) >= 28"             -- n = 0
  ]
rightWay =
  [ "forall x y : real. x / (-1 - y^2) >= 0 => x <= 0"
  , "forall x y : real. x / (1 + y^2) >= 0 => x >= 0"
  , "forall n : nat. 5 <= n => prod(j = 1 .. n, 2) >= n^2"
  , "forall n : nat. n >= 5 => prod(j = 1 .. n, 2) >= n^2"
  ]

halfLimits, wholeLimits :: [String]
halfLimits =
  [ "forall n : nat. sum(k = 0 .. n * (1/2), k) = sum(j = 0 .. n * (1/2), j)"
  , "forall n : nat. sum(k = 0 .. (1/2) * n, k) = sum(j = 0 .. (1/2) * n, j)"
  , "forall n : nat. sum(k = 0 .. n * (2/3), k) = sum(j = 0 .. n * (2/3), j)"
  , "forall n : nat, x : real. sum(k = 0 .. n * x, k) = sum(j = 0 .. n * x, j)" ]
wholeLimits =
  [ "forall n : nat. sum(k = 0 .. n * 2, k) = sum(j = 0 .. n * 2, j)"
  , "forall n m : nat. sum(k = 0 .. n * m, k) = sum(j = 0 .. n * m, j)" ]

-- | False claims, with a counterexample to make simpler.
counterexamples :: [(String, [(String, Rational)])]
counterexamples =
  [ ("forall n : nat. (n - 5) * (n + 1) /= 0", [("n", 5)])
  , ("forall n : nat. (n - 9) * (n + 2) /= 0", [("n", 9)])
  , ("forall n : nat. (n - 9) * (2 * n - 1) /= 0", [("n", 9)])
  , ("forall n : int. (n - 9) * (2 * n - 1) /= 0", [("n", 9)])
  , ("forall n : int. (n - 9) * (3 * n + 1) /= 0", [("n", 9)])
  ]

-- | Is the simpler one of the right type, and does the claim fail there?
stays :: String -> [(String, Rational)] -> Bool
stays t v = case parseClaim t of
  Left e -> error (t ++ ": " ++ e)
  Right c -> let (env, _) = simplify c (v, "exact arithmetic") in
    env == v && (case judge c env of { Fails _ -> True; _ -> False })

emptyByType, notEmpty :: [String]
emptyByType =
  [ "forall n : nat. sum(k = 0 .. n + 1/2, k) = sum(j = 0 .. n + 1/2, j)", "forall n m : nat. n = m + 1/2 => n - m + m = n", "forall n m : int. n = m + 1/2 => n - m + m = n"
  , "forall n : nat. n = -1 => n + 1 = n + 1", "forall n m : nat. n = -1 - m => n + 0 * m = n" ]
notEmpty = ["forall x y : real. x = y + 1/2 => x - y + y = x", "forall n m : nat. n = m + 1 => n - m + m = n", "forall n : int. n = -1 => n + 1 = n + 1"]
