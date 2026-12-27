-- | The fixed set for the acceptance test of phase 5, the proof search:
-- 100 true claims about finite sums and products, polynomial and rational
-- inequalities in one variable, and absolute values, and 20 false variants
-- that must never be proved. Written down on 2026-12-26, before any of the
-- proof search existed, and not changed to suit it.
--
-- Powers with a variable exponent are written as products, since claims have
-- whole-number exponents only: 2^n is prod(j = 1 .. n, 2) and n! is
-- prod(k = 1 .. n, k). An empty sum is 0 and an empty product 1.
module TypedGP.Exact.ProofSet
  ( proofTrue
  , proofFalse
  , proofDevelopment
  , proofDevelopmentFalse
  ) where

proofTrue :: [String]
proofTrue =
  -- Power and polynomial sums
  [ "forall n : nat. sum(k = 1 .. n, k) = n * (n + 1) / 2"
  , "forall n : nat. sum(k = 1 .. n, k^2) = n * (n + 1) * (2 n + 1) / 6"
  , "forall n : nat. sum(k = 1 .. n, k^3) = (n * (n + 1) / 2)^2"
  , "forall n : nat. sum(k = 1 .. n, k^4) = n * (n + 1) * (2 n + 1) * (3 n^2 + 3 n - 1) / 30"
  , "forall n : nat. sum(k = 1 .. n, k^5) = n^2 * (n + 1)^2 * (2 n^2 + 2 n - 1) / 12"
  , "forall n : nat. sum(k = 1 .. n, 2 k - 1) = n^2"
  , "forall n : nat. sum(k = 0 .. n, 2 k + 1) = (n + 1)^2"
  , "forall n : nat. sum(k = 1 .. n, k * (k + 1)) = n * (n + 1) * (n + 2) / 3"
  , "forall n : nat. sum(k = 1 .. n, k * (k + 1) * (k + 2)) = n * (n + 1) * (n + 2) * (n + 3) / 4"
  , "forall n : nat. sum(k = 1 .. n, (2 k - 1)^2) = n * (2 n - 1) * (2 n + 1) / 3"
  , "forall n : nat. sum(k = 1 .. n, (2 k - 1)^3) = n^2 * (2 n^2 - 1)"
  , "forall n : nat. sum(k = 0 .. n, k) = n * (n + 1) / 2"
  , "forall n : nat. sum(k = 1 .. n, 3 k^2 - 3 k + 1) = n^3"
  , "forall n : nat. sum(k = 1 .. n, 4 k^3 - 6 k^2 + 4 k - 1) = n^4"
  , "forall n : nat. sum(k = 1 .. n, k * (k - 1)) = (n - 1) * n * (n + 1) / 3"
  , "forall n : nat. sum(k = 1 .. n, (k + 1)^2 - k^2) = (n + 1)^2 - 1"
  , "forall n : nat. sum(k = 1 .. n, 6) = 6 n"
  , "forall n : nat. sum(k = 1 .. 2 n, k) = n * (2 n + 1)"
  , "forall n : nat. sum(k = n + 1 .. 2 n, k) = n * (3 n + 1) / 2"
  , "forall n : nat. sum(k = 1 .. n, k^2 * (k + 1)) = n * (n + 1) * (n + 2) * (3 n + 1) / 12"
  , "forall n : nat. sum(i = 1 .. n, sum(j = 1 .. i, 1)) = n * (n + 1) / 2"
  , "forall n : nat. sum(i = 1 .. n, sum(j = 1 .. i, j)) = n * (n + 1) * (n + 2) / 6"
  , "forall n : nat. sum(k = 1 .. n, k)^2 = sum(k = 1 .. n, k^3)"
  , "forall n : nat. sum(k = 1 .. n, (k + 1) * (k + 2)) = n * (n^2 + 6 n + 11) / 3"
  , "forall n : nat. sum(k = 1 .. n, 2 k) = n * (n + 1)"
  , "forall n : nat. sum(k = 1 .. n, k + 1) = n * (n + 3) / 2"
  , "forall a : real, n : nat. sum(k = 1 .. n, a k) = a n * (n + 1) / 2"
  , "forall a b : real, n : nat. sum(k = 1 .. n, a + b k) = a n + b n * (n + 1) / 2"
  , "forall x : real, n : nat. sum(k = 0 .. n, x) = (n + 1) x"
  , "forall x : real, n : nat. sum(k = 1 .. n, (x + k)^2) = n x^2 + x n * (n + 1) + n * (n + 1) * (2 n + 1) / 6"
  -- Telescoping and rational sums
  , "forall n : nat. sum(k = 1 .. n, 1 / (k * (k + 1))) = n / (n + 1)"
  , "forall n : nat. sum(k = 1 .. n, 1 / ((2 k - 1) * (2 k + 1))) = n / (2 n + 1)"
  , "forall n : nat. sum(k = 1 .. n, 1 / (k * (k + 1) * (k + 2))) = n * (n + 3) / (4 * (n + 1) * (n + 2))"
  , "forall n : nat. sum(k = 1 .. n, 1 / k - 1 / (k + 1)) = 1 - 1 / (n + 1)"
  , "forall n : nat. sum(k = 1 .. n, 1 / ((k + 1) * (k + 2))) = n / (2 * (n + 2))"
  , "forall n : nat. sum(k = 1 .. n, 2 / (k * (k + 2))) = 3/2 - 1 / (n + 1) - 1 / (n + 2)"
  , "forall n : nat. sum(k = 1 .. n, (2 k + 1) / (k^2 * (k + 1)^2)) = 1 - 1 / (n + 1)^2"
  , "forall n : nat. sum(k = 1 .. n, 1 / (k^2 + k)) = n / (n + 1)"
  , "forall n : nat. n >= 2 => sum(k = 2 .. n, 1 / (k^2 - 1)) = 3/4 - 1 / (2 n) - 1 / (2 * (n + 1))"
  , "forall n : nat. sum(k = 1 .. n, 1 / ((3 k - 2) * (3 k + 1))) = n / (3 n + 1)"
  , "forall x : real, n : nat. sum(k = 1 .. n, x^2 / (k * (k + 1))) = x^2 n / (n + 1)"
  , "forall n : nat. sum(k = 0 .. n, 1 / ((k + 1) * (k + 2))) = (n + 1) / (n + 2)"
  -- Products, and sums of products
  , "forall n : nat. prod(k = 1 .. n, (k + 1) / k) = n + 1"
  , "forall n : nat. n >= 2 => prod(k = 2 .. n, 1 - 1 / k^2) = (n + 1) / (2 n)"
  , "forall n : nat. prod(k = 1 .. n, 2) * 2 = prod(k = 1 .. n + 1, 2)"
  , "forall n : nat. sum(k = 0 .. n, prod(j = 1 .. k, 2)) = 2 prod(j = 1 .. n, 2) - 1"
  , "forall x : real, n : nat. sum(k = 0 .. n, prod(j = 1 .. k, x)) * (x - 1) = prod(j = 1 .. n + 1, x) - 1"
  , "forall n : nat. prod(k = 1 .. n, k) * (n + 1) = prod(k = 1 .. n + 1, k)"
  , "forall n : nat. sum(k = 1 .. n, k prod(j = 1 .. k, j)) = prod(j = 1 .. n + 1, j) - 1"
  , "forall n : nat. prod(k = 1 .. n, (k + 2) / k) = (n + 1) * (n + 2) / 2"
  , "forall n : nat. prod(k = 1 .. n, 4) = prod(k = 1 .. 2 n, 2)"
  , "forall n : nat. sum(k = 1 .. n, prod(j = 1 .. k, 3)) = (prod(j = 1 .. n + 1, 3) - 3) / 2"
  , "forall n : nat. prod(k = 1 .. n, 1 + 1 / k) = n + 1"
  , "forall n : nat. sum(k = 0 .. n, (k + 1) prod(j = 1 .. k, 2)) = n prod(j = 1 .. n + 1, 2) + 1"
  , "forall n : nat. sum(k = 1 .. n, k prod(j = 1 .. k, 2)) = (n - 1) prod(j = 1 .. n + 1, 2) + 2"
  -- Inequalities with sums and products
  , "forall n : nat. sum(k = 1 .. n, k) <= n^2"
  , "forall n : nat. sum(k = 1 .. n, k^2) <= n^3"
  , "forall n : nat. sum(k = 1 .. n, k^3) >= n^3"
  , "forall n : nat. n >= 1 => sum(k = 1 .. n, 1 / k^2) <= 2 - 1 / n"
  , "forall n : nat. sum(k = 1 .. n, 1 / k^2) < 2"
  , "forall x : real, n : nat. x >= -1 => prod(k = 1 .. n, 1 + x) >= 1 + n x"
  , "forall n : nat. prod(j = 1 .. n, 2) >= n + 1"
  , "forall n : nat. n >= 1 => prod(j = 1 .. n, 2) >= 2 n"
  , "forall n : nat. n >= 4 => prod(j = 1 .. n, 2) >= n^2"
  , "forall n : nat. n >= 4 => prod(k = 1 .. n, k) >= prod(j = 1 .. n, 2)"
  , "forall n : nat. sum(k = 1 .. n, k) >= n"
  , "forall n : nat. prod(k = 1 .. n, k) <= prod(k = 1 .. n, n)"
  , "forall n : nat. sum(k = 1 .. n, 1 / (k * (k + 1))) < 1"
  , "forall n : nat. sum(k = 1 .. n, k^2) >= n * (n + 1) / 2"
  , "forall n : nat. n >= 1 => prod(k = 1 .. n, (2 k - 1) / (2 k)) <= 1 / sqrt(3 n + 1)"
  -- Inequalities in one real variable
  , "forall x : real. x^4 - 4 x + 3 >= 0"
  , "forall x : real. x^2 - x + 1 > 0"
  , "forall x : real. x^6 - x^3 + 1 > 0"
  , "forall x : real. x^4 + 4 >= 4 x^2"
  , "forall x : real. x >= 0 => x^3 - 3 x + 2 >= 0"
  , "forall x : real. x >= 0, x <= 1 => x * (1 - x) <= 1/4"
  , "forall x : real. x > 0 => x + 1 / x >= 2"
  , "forall x : real. x > 1 => x^3 > x^2"
  , "forall x : real. x^2 >= 2 x - 1"
  , "forall x : real. 3 x^4 - 4 x^3 + 1 >= 0"
  , "forall x : real. x^8 - x^5 + x^2 - x + 1 > 0"
  , "forall x : real. x >= -1 => (1 + x)^5 >= 1 + 5 x"
  , "forall x : real. x^2 / (1 + x^2) < 1"
  , "forall x : real. 2 x / (1 + x^2) <= 1"
  , "forall x : real. x > 0 => x^3 + 2 >= 3 x"
  -- Absolute values
  , "forall x : real. abs(x)^2 = x^2"
  , "forall x y : real. abs(x y) = abs(x) abs(y)"
  , "forall x y : real. abs(x + y) <= abs(x) + abs(y)"
  , "forall x y : real. abs(abs(x) - abs(y)) <= abs(x - y)"
  , "forall x : real. abs(x) >= x"
  , "forall x : real. abs(x - 1) + abs(x + 1) >= 2"
  , "forall x : real. abs(x)^3 = abs(x^3)"
  , "forall x : real. x abs(x) <= x^2"
  , "forall x : real. abs(2 x - 1) <= 2 abs(x) + 1"
  , "forall x : real. abs(x^2 - 1) <= x^2 + 1"
  , "forall x : real. (x + abs(x)) / 2 >= 0"
  , "forall x : real. abs(x) <= x^2 + 1/4"
  , "forall x : real. abs(x - 2) < 1 => abs(x^2 - 4) < 5"
  , "forall x y : real. abs(x) <= 1, abs(y) <= 1 => abs(x y) <= 1"
  , "forall a b : real. a b <= (a^2 + b^2) / 2"
  ]

-- | Each false at some point; the proof search must never prove one.
proofFalse :: [String]
proofFalse =
  [ "forall n : nat. sum(k = 1 .. n, k^2) = n * (n + 1) * (2 n + 1) / 5"
  , "forall n : nat. sum(k = 1 .. n, k^3) = n^2 * (n + 1)^2 / 5"
  , "forall n : nat. sum(k = 1 .. n, 1 / (k * (k + 1))) = n / (n + 2)"
  , "forall n : nat. prod(k = 1 .. n, (k + 1) / k) = n + 2"
  , "forall n : nat. sum(k = 1 .. n, k) <= n^2 / 2"
  , "forall n : nat. prod(j = 1 .. n, 2) >= n^2"
  , "forall n : nat. sum(k = 1 .. n, 2 k - 1) = n^2 + 1"
  , "forall n : nat. sum(k = 1 .. n, 1 / k^2) <= 3/2"
  , "forall x : real. x^4 - 4 x + 2.9 >= 0"
  , "forall x : real. x^2 - x + 1/5 > 0"
  , "forall x : real. abs(x - 1) + abs(x + 1) >= 2.1"
  , "forall x y : real. abs(x + y) >= abs(x) + abs(y)"
  , "forall x : real. x >= 0 => x^3 - 3 x + 1.9 >= 0"
  , "forall n : nat. sum(k = 1 .. n, k * (k + 1)) = n * (n + 1) * (n + 2) / 4"
  , "forall x : real, n : nat. prod(k = 1 .. n, 1 + x) >= 1 + n x"
  , "forall n : nat. sum(k = 1 .. n, k^4) = n * (n + 1) * (2 n + 1) * (3 n^2 + 3 n + 1) / 30"
  , "forall n : nat. sum(k = 0 .. n, prod(j = 1 .. k, 2)) = 2 prod(j = 1 .. n, 2)"
  , "forall x : real. 2 x / (1 + x^2) <= 0.99"
  , "forall x : real. x abs(x) <= x^2 - 0.01"
  , "forall n : nat. sum(i = 1 .. n, sum(j = 1 .. i, j)) = n * (n + 1) * (n + 2) / 3"
  ]

-- | For building and debugging the proof search, kept apart from the set
-- above so that the acceptance run measures claims it was not fitted to.
proofDevelopment :: [String]
proofDevelopment =
  [ "forall n : nat. sum(k = 1 .. n, 3) = 3 n"
  , "forall n : nat. sum(k = 1 .. n, k^2 + k) = n * (n + 1) * (n + 2) / 3"
  , "forall n : nat. sum(k = 1 .. n, 1 / ((k + 2) * (k + 3))) = n / (3 * (n + 3))"
  , "forall n : nat. prod(k = 1 .. n, (k + 3) / k) = (n + 1) * (n + 2) * (n + 3) / 6"
  , "forall n : nat. prod(j = 1 .. n, 3) >= 2 n + 1"
  , "forall n : nat. sum(k = 1 .. n, k^3) <= n^4"
  , "forall x : real. x^4 + 1 >= 2 x^2"
  , "forall x : real. x >= 1 => x^3 >= 2 x - 1"
  , "forall x : real. abs(x) + abs(x - 2) >= 2"
  , "forall x y : real. abs(x - y) <= abs(x) + abs(y)"
  , "forall n : nat. sum(i = 1 .. n, sum(j = 1 .. i, 2)) = n * (n + 1)"
  , "forall x : real, n : nat. sum(k = 1 .. n, x + 1) = n x + n"
  ]

proofDevelopmentFalse :: [String]
proofDevelopmentFalse =
  [ "forall n : nat. sum(k = 1 .. n, 3) = 3 n + 1"
  , "forall x : real. x^4 + 1 >= 2.1 x^2"
  , "forall n : nat. prod(j = 1 .. n, 3) >= 3 n"
  ]
