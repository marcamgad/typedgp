-- | A short claim can hold a number, a power or a nest of sums that no computer
-- can work out. These tests ask three things: that such a claim is answered, that
-- the answer is not wrong where a machine number runs over, and that whatever
-- still takes too long is given up without a verdict.
module LimitSpec (tests) where

import Control.Concurrent (threadDelay)
import Control.Exception (evaluate)
import Data.List (isInfixOf, isPrefixOf)
import Data.Ratio (denominator, numerator)
import System.IO.Unsafe (unsafePerformIO)
import System.Timeout (timeout)

import TypedGP.Exact.Check (check, renderVerdict)
import TypedGP.Exact.Limits (budgetLimit, withinWork)
import TypedGP.Exact.Normal (Outcome (..), compareTerms)
import TypedGP.Exact.Registry
import TypedGP.Exact.Standing (prove, renderAnswer)
import TypedGP.Exact.Term
import TypedGP.Random (Seed, mkSeed, nextInt)

claimOf :: String -> Claim
claimOf t = either (error . ((t ++ ": ") ++)) id (parseClaim t)

checks, proves :: String -> String
checks t = unlines (renderVerdict (check (claimOf t)))
proves t = unlines (renderAnswer (prove (claimOf t)))

-- | Worked out in ten seconds; a normal answer takes one, on a computer that
-- is doing nothing else.
answered :: String -> Maybe String
answered = answeredIn 10

answeredIn :: Int -> String -> Maybe String
answeredIn seconds s = unsafePerformIO (timeout (seconds * 1000000) (evaluate (length s `seq` s)))
{-# NOINLINE answeredIn #-}

both :: String -> [Maybe String]
both t = [answered (checks t), answered (proves t)]

-- | Called proved by neither way, and answered.
neverProved :: String -> Bool
neverProved t = all (maybe False (not . ("Proved" `isPrefixOf`))) (both t)

neverRefuted :: String -> Bool
neverRefuted t = maybe False (not . ("False" `isPrefixOf`)) (answered (checks t))

-- | The variable to the power 64, that to the power 64, and so on.
tower :: Int -> String -> String
tower n x = iterate (\t -> "(" ++ t ++ ")^64") x !! n

-- | The value modulo a prime, by the meaning of the operations alone: huge
-- powers are quick there. 'Nothing' where something is divided by 0.
modulo :: Integer -> Integer -> Term -> Maybe Integer
modulo p x t = case t of
  Num r -> (\d -> numerator r * d `mod` p) <$> inverse (denominator r)
  Var _ -> Just (x `mod` p)
  Neg a -> (\u -> negate u `mod` p) <$> go a
  Add a b -> (\u v -> (u + v) `mod` p) <$> go a <*> go b
  Sub a b -> (\u v -> (u - v) `mod` p) <$> go a <*> go b
  Mul a b -> (\u v -> u * v `mod` p) <$> go a <*> go b
  Div a b -> do { u <- go a; v <- go b >>= inverse; Just (u * v `mod` p) }
  Pow a k | k >= 0 -> (`power` k) <$> go a
          | otherwise -> (`power` negate k) <$> (go a >>= inverse)
  _ -> Nothing
  where
    go = modulo p x
    inverse u = if u `mod` p == 0 then Nothing else Just (power (u `mod` p) (p - 2))
    power u k = case k of
      0 -> 1
      _ | even k -> power (u * u `mod` p) (k `div` 2)
        | otherwise -> u * power u (k - 1) `mod` p

-- | Terms with few numbers and exponents, so that many pairs are equal.
someTerms :: Int -> Seed -> [Term]
someTerms n s0 = take n (go s0)
  where
    go s = let (t, s') = term (3 :: Int) s in t : go s'
    pick xs s = let (i, s') = nextInt (length xs) s in (head' (drop i xs), s')
    head' xs = case xs of { (x : _) -> x; [] -> Num 0 }
    leaf = pick [Var "x", Var "x", Num 2, Num 3, Num 4, Num 6, Num (-2), Num (1 / 2), Num 2018, Num 1]
    exponents = [2, 3, 65, 2 ^ (33 :: Int), 2 ^ (33 :: Int) + 1, 2 ^ (34 :: Int), 2 ^ (64 :: Int), 2 ^ (64 :: Int) + 1, -1, -(2 ^ (33 :: Int))]
    term d s
      | d == 0 = leaf s
      | otherwise = case nextInt 7 s of
          (0, s1) -> leaf s1
          (k, s1) | k <= 3 -> let (a, s2) = term (d - 1) s1; (i, s3) = nextInt (length exponents) s2
                              in (Pow a (sum (take 1 (drop i exponents))), s3)
                  | otherwise -> let (a, s2) = term (d - 1) s1; (b, s3) = term (d - 1) s2
                                 in ((case k of { 4 -> Mul; 5 -> Add; _ -> Div }) a b, s3)

-- | How many pairs the normal form calls equal, and those that are not.
equalPairs :: (Int, [(Term, Term)])
equalPairs = (length same, [ (a, b) | (a, b) <- same, x <- [3, 12345678901], Just u <- [modulo prime x a], Just v <- [modulo prime x b], u /= v ])
  where
    terms = someTerms 400 (mkSeed 5)
    same = [ (a, b) | (i, a) <- zip [0 :: Int ..] terms, b <- drop (i + 1) terms, a /= b, compareTerms a b == Same ]
    prime = 2 ^ (127 :: Int) - 1

tests :: [(String, Bool)]
tests =
  [ ("answered: " ++ take 90 t, all (/= Nothing) (both t)) | t <- heavy ]
  ++
  -- Exponents beyond 2^64: x^(2^66) and x^(2^67) differ at 2.
  [ ("false: a power of 2^66 is one of 2^67", neverProved ("forall x : real. " ++ tower 11 "x" ++ " = (" ++ tower 11 "x" ++ ")^2"))
  , ("false: the same inside a sum", neverProved ("forall x : real. " ++ tower 11 "x" ++ " + x = (" ++ tower 11 "x" ++ ")^2 + x"))
  , ("false: the same under a sine", neverProved ("forall x : real. sin(" ++ tower 11 "x" ++ ") = sin((" ++ tower 11 "x" ++ ")^2)"))
  , ("false: the same with a root", neverProved ("forall x : real. x > 0 => sqrt(" ++ tower 11 "x" ++ ") = " ++ tower 11 "x"))
  , ("false: the same with two variables", neverProved ("forall x y : real. (" ++ tower 11 "x" ++ ") * y = (" ++ tower 11 "y" ++ ") * y"))
  ]
  ++ [ ("false: " ++ t, neverProved t) | t <- false ]
  ++ [ ("true: " ++ t, neverRefuted t) | t <- true ]
  ++ [ ("proved: " ++ take 90 t, maybe False ("Proved" `isPrefixOf`) (answered (f t))) | (f, ts) <- [(checks, byForm), (proves, byRoots)], t <- ts ]
  ++
  -- A sum has a value only if its limits are whole and it is not too long.
  [ ("the work of a sum without a value is not counted out: " ++ t, answered (either id (show . (< 100) . workOf []) (parseTerm t)) == Just "True") | t <- noValue ]
  ++
  [ ("answered: " ++ t, all (/= Nothing) (both t)) | t <- fractional ]
  ++
  [ ("a search on sums with fractional limits tries as many values as any other: " ++ t
    , fmap (isInfixOf "limit on work") (answered (checks t)) == Just False) | t <- fractional ]
  ++
  -- No clock ends a check (W53), so that each check ends by itself.
  [ ("ends by itself, and soon: " ++ t, answeredIn 60 (f t) /= Nothing) | (f, ts) <- [(checks, onceLongChecks), (proves, onceLongProofs)], t <- ts ]
  ++
  [ ("time in which the computer does something else is not counted", unsafePerformIO (withinWork (10 ^ (15 :: Int)) (unsafePerformIO (threadDelay 2500000 >> pure 'a'))) == Just 'a') ]
  ++
  [ ("property: terms with enormous powers called equal are equal (" ++ show (fst equalPairs) ++ " pairs, " ++ show (length (snd equalPairs)) ++ " wrong)", fst equalPairs > 100 && null (snd equalPairs)) ]
  ++
  [ ("a search with an enormous budget is not confirmed, soon", refused (audited (Searched enormous 1 enormous enormous enormous)))
  , ("nor a counterexample found with one", refused (answered (unlines (audit (record (Counterexample [("x", 0)] "exact arithmetic" enormous 1 "simple") (newEntry "C-0001" "test" [] false1))))))
  , ("one more than the limit is refused", refused (audited (Searched (budgetLimit + 1) 1 0 0 0)))
  , ("a search with a small budget is confirmed", null (audit (investigate 100 1 open (newEntry "C-0001" "test" [] open))))
  , ("a search that ends at the limit on work says so, and ends there again"
    , let e = investigate 3000 1 nested (newEntry "C-0001" "test" [] nested)
      in case [ t | Event { eventEvidence = Searched _ _ t _ _ } <- entryHistory e ] of
           [t] -> t < 3000 && null (audit e) && "limit on work" `isInfixOf` unlines (renderVerdict (check nested))
           _ -> False)
  , ("work beyond the last limit is given up", given 20000000 (sum [1 .. 100000000 :: Integer]) == Nothing)
  , ("and work within it is not", given 20000000 (sum [1 .. 1000 :: Integer]) == Just 500500)
  , ("a large number is read as it is written", [ parseTerm t | t <- ["1e9000", "25e-3"] ] == [Right (Num (10 ^ (9000 :: Int))), Right (Num (1 / 40))])
  , ("one too large to write out is a power of ten, and is written and read as one",
      and [ fmap renderTerm (parseTerm t) == Right s && (parseTerm s == parseTerm t) | (t, s) <- [("2.5e10000", "(5/2) * 10^10000"), ("1e-10000", "1 * 10^-10000"), ("(3e10000)^2", "(3 * 10^10000)^2")] ])
  , ("zero with any power of ten is zero", parseTerm "0e99999999999" == Right (Num 0))
  ]
  where
    false1 = claimOf "forall x : real. x > 1"
    enormous = 10 ^ (15 :: Int)
    open = claimOf "forall x : real. x * sin(1/x) <= 1"
    nested = claimOf "forall n : nat. sum(i = 1 .. n, sum(j = 1 .. n, sum(k = 1 .. n, i * j * k))) >= 0"
    audited ev = answered (unlines (audit (record ev (newEntry "C-0001" "test" [] open))))
    refused = maybe False ("more than the 100000 that are tried again" `isInfixOf`)
    given bytes x = unsafePerformIO (withinWork bytes x)

-- | Work that a clock of 30 seconds once ended.
onceLongChecks, onceLongProofs :: [String]
onceLongChecks =
  [ "forall nu : real. (nu - 1)*sum(j = 0..199, prod(k = 1..j, nu)) = nu^200 - 1"
  , "forall m : real. m > 200 => 0 < prod(k = 1..200, (m - k))"
  , "forall top : nat. top >= 0 => sum(h = 0..top, 10^(-1100)*h) = 10^(-1100)*top*(top + 1)/2" ]
onceLongProofs =
  [ "forall z kk : nat. sum(h = z..kk, 10^1124*(-(5/2)*h)) = sum(h = z + 1..kk, 10^1124*(-(5/2)*(z + kk - h)))" ]

-- | Each of these ran for more than ten seconds before step C1.5.
heavy :: [String]
heavy =
  [ "2^10000000000 > 1"
  , "1e9999999999 > 1"
  , "1e-9999999999 > 0"
  , "((((2^1000)^1000)^1000)^1000) > 1"
  , "0.1^100000000 > 0"
  , "e^10000000000 > 1"
  , "sqrt(2)^1000000000 > 1"
  , "sqrt(2^30000001) > 1"
  , "10^-400 * e^-9999999999 > 0"
  , "sin(1)^1180591620717411303424 < 1"
  , "sin(10^-9999999999) > 0"
  , "zeta(2 + 10^-9999999999) > 0"
  , "prod(k = 1 .. 200, k^100000) > 0"
  , "sum(i = 1 .. 200, sum(j = 1 .. 200, sum(k = 1 .. 200, sum(l = 1 .. 200, i*j*k*l)))) > 0"
  , "sum(i = 1 .. 200, sum(j = 1 .. 200, sum(k = 1 .. 200, sum(l = 1 .. 200, exp(i*j*k*l))))) > 0"
  , "forall x : real. x^10000000000 >= 0"
  , "forall x : real. (x+1)^100000 = (1+x)^100000"
  , "forall x : real. exp(x)^1000000 > 0"
  , "forall x : real. x > 2^9999999999 => x > 1"
  , "forall x : real. x = 1e9999999999 => x > 1"
  , "forall x : real. 1e99999999999 * x = x * 1e99999999999"
  , "forall x : real. " ++ tower 5 "2" ++ " * x = x * " ++ tower 5 "2"
  , "forall x : real. (2^1000000 * x + 1)^64 = (1 + x * 2^1000000)^64"
  , "forall x y z u : real. (x+y+z+u+1)^64 = (1+u+z+y+x)^64"
  , "forall x y z : real. (x+y+z+1)^32 * (x-y-z+1)^32 = (x-y-z+1)^32 * (x+y+z+1)^32"
  , "forall x y z u : real. x > 0 => sqrt(x+y+z+u+1)^64 = (x+y+z+u+1)^32"
  , "forall a b c d f g h i : real. a > 1000 => a + b^2 + c^2 + d^2 + f^2 + g^2 + h^2 + i^2 > 0"
  , "forall a b c d f g h i j k l m : int. a > 1000 => a > sin(b)"
  ]

noValue :: [String]
noValue =
  [ "sum(k = 1/10^30 .. 1/10^30 + 1/2, 1)"
  , "sum(k = 1/7 .. 10^40, 1)"
  , "prod(k = 10^20 + 1/3 .. 10^20 + 2/3, k)"
  , "sum(k = 1/10^30 .. 1/10^30 + 3, sum(j = 1 .. 200, j))"
  , "sum(k = 0 .. 900, sum(j = 0 .. 900, j))"
  , "sum(k = 1 .. 10^30, sum(j = 1 .. 10^30, j))"
  ]

fractional :: [String]
fractional =
  [ "forall x : real. 1 = sum(i = x .. x + 1/2, 1)"
  , "forall c : rat. sum(k = c .. c + 1/2, 1) = 1"
  , "forall z : real. 2 * z = 5 => 0 + cos(z) = sum(z = 1 .. z, 1) + cos(z)"
  , "forall x : real. x > 1/10^20 => prod(i = x/3 .. x, sum(j = i .. x, 1)) >= 0"
  ]

-- | Equations between powers too large to work out.
byForm :: [String]
byForm =
  [ "2^18014398509481984 = 4^9007199254740992"
  , "12^19999999998 = 3^19999999998 * 2^39999999996"
  , "2^10000000001 + 2^10000000000 + 1 = 3 * 2^10000000000 + 1"
  , "(3/2)^129127208515966861313 / (3/2)^129127208515966861312 = 3/2"
  , "1e9999999999 * 1e-9999999999 = 1"
  , "((((2^1000)^1000)^1000)^1000)^1000 = 2^1000000000000000"
  , "forall x : real. x^12884901891 * x^4611686018427387906 = x^4611686031312289797"
  , "forall x y : real. (7*x*y)^4294967296 = 7^4294967296 * x^4294967296 * y^4294967296"
  , "forall x : real. (-x)^340282366920938463463374607431768211457 = -x^340282366920938463463374607431768211457"
  , "forall x y : real. ((x + y)^2)^18446744073709551616 = (y + x)^36893488147419103232"
  , "forall x : real. (10^18446744073709551616 + 1) * x - 10^18446744073709551616 * x = x"
  ]

-- | One variable, and numbers of very different sizes; or an even power.
byRoots :: [String]
byRoots =
  [ "forall x : real. x > 0, x < 1e-1000 => x < 1e-999"
  , "forall x : real. x > 0, x < 1e-5000 => x < 1e-4999"
  , "forall x : real. x^2 < 1e-5000 => x < 1e-2000"
  , "forall x : real. x > 1 => x > 1 - 1e-3000"
  , "forall x : real. x^10000000000 >= 0"
  , "forall x y : real. x^10000000000 * y^36893488147419103232 >= 0"
  ]

-- | False, with exponents around the ends of a 64-bit number.
false :: [String]
false =
  [ "2^9223372036854775808 < 1"
  , "2^-9223372036854775809 > 1"
  , "2^18446744073709551616 = 1"
  , "2^18446744073709551617 = 2"
  , "exp(2^39)^100000000 < 1"
  , "sqrt(2)^18446744073709551616 <= 1"
  , "log(3)^36893488147419103232 = 1"
  , "sin(1)^18446744073709551616 > 1/2"
  , "1e9999999999999999999999 < 1"
  , "1e-9999999999999999999999 > 1"
  , "2^4611686018427387904 * 2^4611686018427387904 < 1"
  , "2^18014398509481985 = 4^9007199254740992"
  , "6^19999999998 = 3^19999999998 * 2^19999999997"
  , "(-3)^10000000001 = 3^10000000001"
  , "1009^10000000000 = 1013^10000000000"
  , "2^10000000001 + 2^10000000000 + 1 = 3 * 2^10000000000"
  , "forall x : real. (-x)^10000000001 = x^10000000001"
  , "forall x : real. x^10000000001 >= 0"
  , "forall x : real. x^10000000000 > 0"
  , "forall x y : real. x^10000000001 * y^10000000000 >= 0"
  , "forall x y : real. (x + y)^10000000000 = (x - y)^10000000000"
  , "forall x : real. (2*x)^10000000000 = 2 * x^10000000000"
  , "forall x : real. x > 0, x < 1e-4999 => x < 1e-5000"
  ]

-- | True, and close to them.
true :: [String]
true =
  [ "2^9223372036854775808 > 1"
  , "2^-9223372036854775809 < 1"
  , "2^18446744073709551616 /= 1"
  , "sqrt(2)^18446744073709551616 > 1"
  , "sin(1)^18446744073709551616 < 1/2"
  , "1e9999999999999999999999 > 1"
  , "sin(10^-9999999999) < 1"
  ]
