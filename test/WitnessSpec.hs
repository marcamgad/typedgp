-- | Values that are hard to find (W50), conditions that cannot fail (W51), and
-- work counted by the length of numbers, without a clock (W53). Every group has
-- its opposite beside it: claims that speak of nothing, conditions that can fail.
module WitnessSpec (tests) where


import TypedGP.Exact.Check (Verdict (..), checkText)
import TypedGP.Exact.Search (SearchReport (..), search)
import TypedGP.Exact.Standing (Standing (..), standing)
import TypedGP.Exact.Term (parseClaim)

tests :: [(String, Bool)]
tests =
  [ ("speaks of a value: " ++ t, says t (\s -> case s of { Under _ -> True; _ -> False })) | t <- hard ]
  ++ [ ("speaks of nothing: " ++ t, says t (\s -> case s of { SaysNothing _ -> True; _ -> False })) | t <- empty ]
  ++ [ ("and is not proved: " ++ t, case checkText t of { Right (Proved _ _) -> False; Right _ -> True; _ -> False }) | t <- empty ]
  ++ [ ("a condition that cannot fail is not named: " ++ t, says t (== Under [])) | t <- never ]
  ++ [ ("a condition that can fail is named: " ++ t, says t (\s -> case s of { Under (_ : _) -> True; _ -> False })) | t <- can ]
  ++ [ ("a search on long numbers ends at the limit on work: " ++ t, case parseClaim t of
          Right c -> let r = search 3000 1 c in reportStopped r && reportTried r < 1000
          _ -> False) | t <- long ]
  ++ [ ("a search on ordinary numbers tries all values: " ++ t, case parseClaim t of
          Right c -> let r = search 3000 1 c in not (reportStopped r) && reportTried r == 3000
          _ -> False) | t <- short ]
  where
    says t p = either (const False) (p . standing) (parseClaim t)

-- | True, and about some value; each was "says nothing" before, or is close to
-- one that was.
hard :: [String]
hard =
  [ "forall x : real. exp(x) = 2 => exp(x) + 1 = 3"
  , "forall y : real, c : rat. y^2 = 23 => y^4 = 23^2"
  , "forall t : real, x : int. t^2 = 2 => t^3 = 2 * t"
  , "forall x : real. x^3 = 5 => x^6 = 25"
  , "forall x : real. log(x) = 3 => log(x)^2 = 9"
  , "forall x : real. sqrt(x) = pi => x = x"
  , "forall x : real. cos(x) = x => cos(x)^2 = x^2"
  , "forall x : real. x * exp(x) = 1 => x = x"
  , "forall x : real. x^5 - x = 1 => x^5 = x + 1"
  , "forall x : real. exp(x)^2 - 3 * exp(x) + 1 = 0 => x = x"
  , "forall x : real. cos(x) = 1, x > 100 => cos(x)^2 = 1"
  , "forall x : real. sin(x) = 1, x < -50 => sin(x)^2 = 1"
  , "forall x : real. abs(x - pi) = e, x > 0 => x = x"
  , "forall x y : real. x + y = 3, x * y = 1 => x^2 + y^2 = 7"
  , "forall x y : real. x^2 + y^2 = 7, x = 2 * y => x = x"
  , "forall x y : real. exp(x) = y, y = 7 => x = x"
  , "forall x y : real. x < y, y < x + 1/10^9 => x < y"
  , "forall x : rat. x^2 > 2, x^2 < 2 + 1/10^9, x > 0 => x > 0"
  , "forall n : nat. n^2 > 10^12, n^2 < 10^12 + 3 * 10^6 => n > 0"
  , "forall a : int. a >= 7^806, a < 7^806 + 1 => a = 7^806"
  , "forall x : real. sqrt(-((x - 3^1143)^2)) = 0"
  , "forall v : real. sqrt(cos(v - 64 * 10^390) - 1) = 0"
  , "forall x : real. sqrt(sin(x - 33/2) - 1) = 0"
  , "forall c a : real. c <= 10^489 + 87, a <= 5^1231, c + a >= 10^489 + 87 + 5^1231 => c = 10^489 + 87"
  , "forall w : rat. 18 * w = 18 * 38 + 1 => w > 38"
  , "forall x : rat. (x - 10^518) >= 0 => -log(x - 10^518) = log(1 / (x - 10^518))"
  , "forall m : nat. 5 * m - 5 * 11^1470 > 0 => (5 * m - 5 * 11^1470)^-2 > 0"
  ]

-- | About no value, some only just.
empty :: [String]
empty =
  [ "forall x : real. exp(x) = -2 => exp(x) = exp(x)"
  , "forall x : real. exp(x) = 0 => exp(x) = exp(x)"
  , "forall y : rat. y^2 = 23 => y^4 = 23^2"
  , "forall y : rat, c : real. y^2 = 23 => y^4 = 23^2"
  , "forall x : rat. exp(x) = 2 => exp(x) + 1 = 3"
  , "forall x : real. x^4 = -5 => x^8 = 25"
  , "forall x : real. sqrt(x) = -1 => sqrt(x) = sqrt(x)"
  , "forall x : real. cos(x) = x, x > 1 => cos(x)^2 = x^2"
  , "forall x : real. cos(x) = x, x < 73/100 => cos(x)^2 = x^2"
  , "forall x : rat. x^5 - x = 1 => x^5 = x + 1"
  , "forall x : real. exp(x)^2 - 3 * exp(x) + 3 = 0 => x = x"
  , "forall x : real. exp(x) = x => x = x"
  , "forall x : real. exp(x) <= x + 1, x > 0 => x = x"
  , "forall x : rat. cos(x) = 1, x > 100 => cos(x)^2 = 1"
  , "forall x : real. sin(x) = 1 + 1/10^30 => sin(x)^2 = sin(x)^2"
  , "forall x y : real. x + y = 2, x * y = 1 + 1/10^30 => x = x"
  , "forall x y : real. x < y, y < x => x < y"
  , "forall x : rat. x^2 > 2, x^2 < 2 => x = x"
  , "forall n : nat. n^2 > 10^12, n^2 < 10^12 + 2 * 10^6 + 1 => n > 0"
  , "forall a : int. a > 7^806, a < 7^806 + 1 => a = a"
  , "forall x : real. log(x) = 3, x < 20 => log(x)^2 = 9"
  , "forall x : real. x^2 = 2, x^2 = 3 => x = x"
  , "forall x : real. x^2 = 2 => x / (x^2 - 2) = x / (x^2 - 2)"
  , "forall x : real. exp(x) = 2 => 1 / (exp(x) - 2) = 1 / (exp(x) - 2)"
  , "forall x : real. abs(x) = -pi => x = x"
  ]

never :: [String]
never =
  [ "forall c : rat. (c^2 - 37)^-2 > 0"
  , "forall c a : rat. a >= 0 => (c^2 - 47) / (c^2 - 47) = 1"
  , "forall i : nat. (i^2 - 10^393) / (i^2 - 10^393) = 1"
  , "forall c : rat. (c^3 - 2) / (c^3 - 2) = 1"
  , "forall c : int. (2 * c - 1) / (2 * c - 1) = 1"
  , "forall n : nat. (n + 1/2) / (n + 1/2) = 1"
  , "forall x : rat. cos(38 * x + 4) / cos(38 * x + 4) = 1"
  , "forall x : rat, w : nat. cos(x - 4.45) / cos(x - 4.45) = 1"
  , "forall x : rat. (sin(x) - 1) / (sin(x) - 1) = 1"
  , "forall x : rat. x /= 0 => sin(x) / sin(x) = 1"
  , "forall x : rat. x > 0 => (exp(x) - 2) / (exp(x) - 2) = 1"
  , "forall c : rat. log((c^2 - 2)^2) = log((c^2 - 2)^2)"
  , "forall m : nat. m /= 11^1470 => (5 * m - 5 * 11^1470) / (5 * m - 5 * 11^1470) = 1"
  ]

can :: [String]
can =
  [ "forall c : real. (c^2 - 37)^-2 > 0"
  , "forall c : rat. (c^2 - 36)^-2 > 0"
  , "forall i : nat. (i^2 - 10^394) / (i^2 - 10^394) = 1"
  , "forall c : rat. (2 * c - 1) / (2 * c - 1) = 1"
  , "forall c : rat. (8 * c^3 - 27) / (8 * c^3 - 27) = 1"
  , "forall x : real. cos(38 * x + 4) / cos(38 * x + 4) = 1"
  , "forall x : rat, y : real. cos(x + y) / cos(x + y) = 1"
  , "forall x : rat. sin(38 * x + 4) / sin(38 * x + 4) = 1"
  , "forall x : rat. (cos(x) - 1) / (cos(x) - 1) = 1"
  , "forall x : rat. (exp(x) - 1) / (exp(x) - 1) = 1"
  , "forall x : rat. x > 0 => log(x) / log(x) = 1"
  , "forall x : rat. cos(pi * x) / cos(pi * x) = 1"
  , "forall x : rat. cos(sqrt(x)) / cos(sqrt(x)) = 1"
  , "forall m : nat. m /= 11^1470 + 1 => (5 * m - 5 * 11^1470) / (5 * m - 5 * 11^1470) = 1"
  ]

-- | From the seven runs that a clock once ended.
long :: [String]
long =
  [ "forall nu : real. (nu - 1)*sum(j = 0..199, prod(k = 1..j, nu)) = nu^200 - 1"
  , "forall m : real. m > 200 => 0 < prod(k = 1..200, (m - k))"
  ]

short :: [String]
short =
  [ "forall x : real. x * sin(1/x) <= 1"
  , "forall x y : rat. (x + y)^2 + 1 > 0"
  , "forall n : nat. sum(k = 1 .. n, k^2) >= 0"
  , "forall x : real. x^8 + x^3 + 5 > 0"
  ]
