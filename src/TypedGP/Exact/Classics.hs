{-# LANGUAGE CPP #-}
-- | Sequences for version 4, phase 4.
--
-- 'classics' is the held-out acceptance set: 50 classical sequences, written
-- down on 2026-12-26 before the recurrence guesser existed, and not run until
-- the guesser was finished. 40 satisfy a linear recurrence with polynomial
-- coefficients (they are holonomic), and a recurrence must be found for each;
-- 10 do not, and nothing may be found for them.
--
-- 'development' is a separate set, used while the guesser was being built.
--
-- Every sequence is computed from a definition, not typed in, so that a typing
-- error cannot plant a false answer. Where the definition is a recurrence
-- (Fibonacci, Hermite values), the guesser has to find it again from the
-- numbers alone.
module TypedGP.Exact.Classics
  ( Sequence (..)
  , classics
  , development
  , binomial
  , factorial
  ) where

-- foldl' is in the Prelude from base 4.20 (GHC 9.10).
#if !MIN_VERSION_base(4,20,0)
import Data.List (foldl')
#endif
import Data.Ratio ((%))

data Sequence = Sequence
  { seqName :: String
  , seqDefinition :: String
  , seqHolonomic :: Bool
    -- ^ Whether a linear recurrence with polynomial coefficients exists, as
    -- known from the literature; not decided by TypedGP.
  , seqTerms :: [Rational]
    -- ^ The terms from index 0, as long a list as wanted.
  }

held :: String -> String -> [Integer] -> Sequence
held name def xs = Sequence name def True (map fromInteger xs)

notHeld :: String -> String -> [Integer] -> Sequence
notHeld name def xs = Sequence name def False (map fromInteger xs)

factorial :: Integer -> Integer
factorial n = product [1 .. n]

binomial :: Integer -> Integer -> Integer
binomial n k
  | k < 0 || n < 0 || k > n = 0
  | otherwise = foldl' (\acc i -> acc * (n - i + 1) `div` i) 1 [1 .. min k (n - k)]

catalan :: Integer -> Integer
catalan n = binomial (2 * n) n `div` (n + 1)

-- | Terms of a(n) = c1 a(n-1) + ... + ck a(n-k) from the first k terms.
linear :: [Integer] -> [Integer] -> [Integer]
linear cs = go
  where
    go window = case window of
      (x : rest) -> x : go (rest ++ [sum (zipWith (*) cs (reverse window))])
      [] -> []

nats :: [Integer]
nats = [0 ..]

-- | Element i of an infinite list, used to memoise; 0 past the end.
at :: [Integer] -> Integer -> Integer
at xs i = case drop (fromInteger i) xs of
  (x : _) -> x
  [] -> 0

lastOf :: [Integer] -> Integer
lastOf = foldl' (\_ x -> x) 0

doubleFactorialOdd :: Integer -> Integer
doubleFactorialOdd k = product [1, 3 .. 2 * k - 1]

motzkin :: Integer -> Integer
motzkin n = sum [ binomial n (2 * k) * catalan k | k <- [0 .. n `div` 2] ]

largeSchroeder :: Integer -> Integer
largeSchroeder n = sum [ binomial (n + k) (2 * k) * catalan k | k <- [0 .. n] ]

primes :: [Integer]
primes = [ p | p <- [2 ..], all (\d -> p `mod` d /= 0) (takeWhile (\d -> d * d <= p) [2 ..]) ]

divisors :: Integer -> [Integer]
divisors n = [ d | d <- [1 .. n], n `mod` d == 0 ]

totient :: Integer -> Integer
totient n = fromIntegral (length [ k | k <- [1 .. n], gcd k n == 1 ])

-- | Bell numbers by the Bell triangle: each row starts with the last entry of
-- the row before, and adds that row's entries one at a time.
bell :: [Integer]
bell = [ x | (x : _) <- iterate (\row -> scanl (+) (lastOf row) row) [1] ]

-- | Partitions of n, by Euler's pentagonal number theorem.
partitions :: [Integer]
partitions = ps
  where
    ps = map p nats
    p 0 = 1
    p n = sum [ sign k * (at ps (n - g) + (if n - g' >= 0 then at ps (n - g') else 0))
              | k <- takeWhile (\k -> k * (3 * k - 1) `div` 2 <= n) [1 ..]
              , let g = k * (3 * k - 1) `div` 2
              , let g' = k * (3 * k + 1) `div` 2 ]
    sign k = if odd k then 1 else -1

-- | Ordered Bell (Fubini) numbers: a(0) = 1, a(n) = sum over k >= 1 of C(n,k) a(n-k).
fubini :: [Integer]
fubini = fs
  where
    fs = map f nats
    f 0 = 1
    f n = sum [ binomial n k * at fs (n - k) | k <- [1 .. n] ]

-- | Euler zigzag numbers by the Seidel-Entringer triangle.
zigzag :: [Integer]
zigzag = map lastOf (iterate (\row -> scanl (+) 0 (reverse row)) [1])

-- | Bernoulli numbers, B(1) = -1/2, from: sum over k <= m of C(m+1, k) B(k) = 0.
bernoulli :: [Rational]
bernoulli = bs
  where
    bs = map b nats
    b 0 = 1
    b m = negate (sum [ fromInteger (binomial (m + 1) k) * bAt k | k <- [0 .. m - 1] ]) / fromInteger (m + 1)
    bAt k = case drop (fromInteger k) bs of
      (x : _) -> x
      [] -> 0

-- | Hermite values H(n, x) at an integer x, by their defining recurrence.
hermite :: Integer -> [Integer]
hermite x = go 1 (2 * x) 1
  where
    go a b n = a : go b (2 * x * b - 2 * n * a) (n + 1)

-- | The held-out acceptance set.
classics :: [Sequence]
classics =
  [ held "Fibonacci" "F(0) = 0, F(1) = 1, F(n) = F(n-1) + F(n-2)" (linear [1, 1] [0, 1])
  , held "Lucas" "L(0) = 2, L(1) = 1, L(n) = L(n-1) + L(n-2)" (linear [1, 1] [2, 1])
  , held "Pell" "P(0) = 0, P(1) = 1, P(n) = 2 P(n-1) + P(n-2)" (linear [2, 1] [0, 1])
  , held "Tribonacci" "0, 0, 1, then the sum of the three before" (linear [1, 1, 1] [0, 0, 1])
  , held "Padovan" "1, 1, 1, then a(n) = a(n-2) + a(n-3)" (linear [0, 1, 1] [1, 1, 1])
  , held "Jacobsthal" "0, 1, then a(n) = a(n-1) + 2 a(n-2)" (linear [1, 2] [0, 1])
  , held "powers of 2" "2^n" [ 2 ^ n | n <- nats ]
  , held "3^n - 1" "3^n - 1" [ 3 ^ n - 1 | n <- nats ]
  , held "squares" "n^2" [ n * n | n <- nats ]
  , held "triangular numbers" "n (n + 1) / 2" [ n * (n + 1) `div` 2 | n <- nats ]
  , held "cubes" "n^3" [ n ^ (3 :: Int) | n <- nats ]
  , held "factorials" "n!" (map factorial nats)
  , held "odd double factorials" "(2n - 1)!! = 1 * 3 * ... * (2n - 1)" (map doubleFactorialOdd nats)
  , held "Catalan" "C(2n, n) / (n + 1)" (map catalan nats)
  , held "Motzkin" "sum over k of C(n, 2k) Catalan(k)" (map motzkin nats)
  , held "central binomial" "C(2n, n)" [ binomial (2 * n) n | n <- nats ]
  , held "central trinomial" "sum over k of C(n, 2k) C(2k, k)" [ sum [ binomial n (2 * k) * binomial (2 * k) k | k <- [0 .. n `div` 2] ] | n <- nats ]
  , held "large Schroeder" "sum over k of C(n + k, 2k) Catalan(k)" (map largeSchroeder nats)
  , held "little Schroeder" "1, then half the large Schroeder number" (1 : [ largeSchroeder n `div` 2 | n <- [1 ..] ])
  , held "central Delannoy" "sum over k of C(n, k) C(n + k, k)" [ sum [ binomial n k * binomial (n + k) k | k <- [0 .. n] ] | n <- nats ]
  , held "Apery numbers for zeta(3)" "sum over k of C(n, k)^2 C(n + k, k)^2" [ sum [ (binomial n k * binomial (n + k) k) ^ (2 :: Int) | k <- [0 .. n] ] | n <- nats ]
  , held "Apery numbers for zeta(2)" "sum over k of C(n, k)^2 C(n + k, k)" [ sum [ binomial n k ^ (2 :: Int) * binomial (n + k) k | k <- [0 .. n] ] | n <- nats ]
  , held "Franel" "sum over k of C(n, k)^3" [ sum [ binomial n k ^ (3 :: Int) | k <- [0 .. n] ] | n <- nats ]
  , held "derangements" "sum over k of (-1)^k n! / k!" [ sum [ (-1) ^ k * (factorial n `div` factorial k) | k <- [0 .. n] ] | n <- nats ]
  , held "involutions" "sum over k of C(n, 2k) (2k - 1)!!" [ sum [ binomial n (2 * k) * doubleFactorialOdd k | k <- [0 .. n `div` 2] ] | n <- nats ]
  , Sequence "harmonic numbers" "1 + 1/2 + ... + 1/n" True [ sum [ 1 % k | k <- [1 .. n] ] | n <- nats ]
  , held "Fine" "F(0) = 1, F(n) = (Catalan(n) - F(n-1)) / 2" fine
  , held "Riordan" "r(0) = 1, r(n+1) = Motzkin(n) - r(n)" riordan
  , held "Baxter" "B(n+1), B(n) = sum over k of C(n+1,k-1) C(n+1,k) C(n+1,k+1) / (C(n+1,1) C(n+1,2))" [ baxter (n + 1) | n <- nats ]
  , held "hexagonal numbers" "n (2n - 1)" [ n * (2 * n - 1) | n <- nats ]
  , held "pentagonal numbers" "n (3n - 1) / 2" [ n * (3 * n - 1) `div` 2 | n <- nats ]
  , held "square pyramidal numbers" "0^2 + 1^2 + ... + n^2" [ sum [ k * k | k <- [0 .. n] ] | n <- nats ]
  , held "2^n + n" "2^n + n" [ 2 ^ n + n | n <- nats ]
  , held "n 2^n" "n 2^n" [ n * 2 ^ n | n <- nats ]
  , held "C(3n, n)" "C(3n, n)" [ binomial (3 * n) n | n <- nats ]
  , held "ternary trees" "C(3n, n) / (2n + 1)" [ binomial (3 * n) n `div` (2 * n + 1) | n <- nats ]
  , notHeld "2^(n^2)" "2^(n^2), which grows faster than any holonomic sequence" [ 2 ^ (n * n) | n <- nats ]
  , notHeld "Bell" "set partitions, by the Bell triangle" bell
  , notHeld "partitions" "partitions of n" partitions
  , notHeld "primes" "the (n+1)-th prime" primes
  , notHeld "Euler totient" "phi(n + 1)" [ totient (n + 1) | n <- nats ]
  , notHeld "number of divisors" "d(n + 1)" [ fromIntegral (length (divisors (n + 1))) | n <- nats ]
  , held "Hermite values" "H(n, 1): H(0) = 1, H(1) = 2, H(n+1) = 2 H(n) - 2n H(n-1)" (hermite 1)
  , held "Chebyshev values" "T(n, 2): T(0) = 1, T(1) = 2, T(n+1) = 4 T(n) - T(n-1)" (linear [4, -1] [1, 2])
  , notHeld "sum of divisors" "sigma(n + 1)" [ sum (divisors (n + 1)) | n <- nats ]
  , notHeld "Fubini" "ordered set partitions" fubini
  , notHeld "Euler zigzag" "alternating permutations, by the Seidel-Entringer triangle" zigzag
  , Sequence "Bernoulli B(2n)" "B(2n), by the Akiyama-Tanigawa algorithm" False [ b | (i, b) <- zip [0 :: Integer ..] bernoulli, even i ]
  , held "n! + 1" "n! + 1" [ factorial n + 1 | n <- nats ]
  , held "left factorials" "0! + 1! + ... + (n-1)!" [ sum (map factorial [0 .. n - 1]) | n <- nats ]
  ]
  where
    fine = 1 : zipWith (\c f -> (c - f) `div` 2) (map catalan [1 ..]) fine
    riordan = 1 : zipWith (-) (map motzkin nats) riordan
    baxter n = sum [ binomial (n + 1) (k - 1) * binomial (n + 1) k * binomial (n + 1) (k + 1) | k <- [1 .. n] ]
                 `div` (binomial (n + 1) 1 * binomial (n + 1) 2)

-- | Used while building the guesser; disjoint from 'classics'.
development :: [Sequence]
development =
  [ held "5^n - 2^n" "5^n - 2^n" [ 5 ^ n - 2 ^ n | n <- nats ]
  , held "fourth powers" "n^4" [ n ^ (4 :: Int) | n <- nats ]
  , held "(n + 2)! / 2" "(n + 2)! / 2" [ factorial (n + 2) `div` 2 | n <- nats ]
  , held "C(2n + 1, n)" "C(2n + 1, n)" [ binomial (2 * n + 1) n | n <- nats ]
  , held "2, 3 recurrence" "1, 1, then a(n) = 2 a(n-1) + 3 a(n-2)" (linear [2, 3] [1, 1])
  , held "sum of fourth powers of binomials" "sum over k of C(n, k)^4" [ sum [ binomial n k ^ (4 :: Int) | k <- [0 .. n] ] | n <- nats ]
  , Sequence "reciprocals" "1 / (n + 1)" True [ 1 % (n + 1) | n <- nats ]
  , held "n^2 3^n" "n^2 3^n" [ n * n * 3 ^ n | n <- nats ]
  , held "sums of k! 2^k" "sum over k <= n of k! 2^k" [ sum [ factorial k * 2 ^ k | k <- [0 .. n] ] | n <- nats ]
  , notHeld "distinct partitions" "partitions of n into distinct parts" distinct
  , notHeld "binary weight" "number of ones in n written in binary" [ weight n | n <- nats ]
  ]
  where
    weight 0 = 0
    weight n = n `mod` 2 + weight (n `div` 2)
    -- q(n, m): partitions of n into distinct parts at most m, memoised by rows.
    distinct = [ q n n | n <- nats ]
    table = [ [ entry n m | m <- nats ] | n <- nats ]
    q n m = case drop (fromInteger n) table of
      (row : _) -> at row (min n m)
      [] -> 0
    entry :: Integer -> Integer -> Integer
    entry 0 _ = 1
    entry _ 0 = 0
    entry n m
      | m > n = q n n
      | otherwise = q n (m - 1) + q (n - m) (m - 1)
