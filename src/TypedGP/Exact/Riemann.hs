-- | The Riemann module: known results about ζ and the primes, each checked by
-- proven enclosures or exact arithmetic, with what the check rests on. The
-- list is fixed in docs/RIEMANN_RESEARCH_PLAN.md, section 3.
--
-- Nothing here bears on the Riemann Hypothesis itself. A check at finitely
-- many points, or over a finite range, shows the statement there and nowhere
-- else.
module TypedGP.Exact.Riemann
  ( Known (..)
  , knownResults
  , Result (..)
  , checkKnown
  , primesUpTo
  , zetaClaimsTrue
  , zetaClaimsFalse
  ) where

import Data.Ratio ((%))

import TypedGP.Exact.Ball
import TypedGP.Exact.Complex
import TypedGP.Exact.Zeta
import TypedGP.Exact.ZetaZeros (publishedAccuracy, publishedZeros)

data Known = Known
  { knownId :: String
  , knownStatement :: String
  , knownCheck :: String
    -- ^ What TypedGP checks.
  , knownLean :: [String]
    -- ^ Mathlib theorems whose statements are the result.
  , knownRestsOn :: [String]
    -- ^ What the check depends on.
  }

data Result = Result
  { resultId :: String
  , resultPassed :: Int
  , resultCases :: Int
  , resultDetail :: String
  }

prec :: Prec
prec = 128

knownResults :: [Known]
knownResults =
  [ Known "R01" "zeta(2) = pi^2/6" "enclosure overlaps that of pi^2/6" ["riemannZeta_two"] [em]
  , Known "R02" "zeta(4) = pi^4/90" "enclosure overlaps that of pi^4/90" ["riemannZeta_four"] [em]
  , Known "R03" "zeta(2k) = (-1)^(k+1) 2^(2k-1) pi^(2k) B_2k / (2k)!, k = 1..10" "enclosures overlap, each k" ["riemannZeta_two_mul_nat"] [em, "Bernoulli numbers by their recurrence, exactly"]
  , Known "R04" "zeta(0) = -1/2, zeta(-n) = -B_(n+1)/(n+1), n = 1..20" "enclosure contains the exact rational" ["riemannZeta_zero", "riemannZeta_neg_nat_eq_bernoulli'"] [em]
  , Known "R05" "zeta(-2n) = 0, n = 1..20" "enclosure contains 0" ["riemannZeta_neg_two_mul_nat_add_one"] [em]
  , Known "R06" "zeta(1-s) = 2 (2 pi)^(-s) Gamma(s) cos(pi s/2) zeta(s)" "both sides at 12 complex points; enclosures overlap" ["riemannZeta_one_sub"] [em, st]
  , Known "R07" "Euler product bounds for real s > 1, primes up to 1000" "both inequalities proven at s = 2, 3, 4, 3/2" ["riemannZeta_eulerProduct_tprod"] [em, "primes by trial division"]
  , Known "R08" "Dirichlet series tail bounds for real s > 1, N = 100" "both inequalities proven at s = 3/2, 2, 3" ["zeta_eq_tsum_one_div_nat_cpow"] [em]
  , Known "R09" "zeta(s) /= 0 for Re s > 1" "enclosures exclude 0 at 44 points" ["riemannZeta_ne_zero_of_one_lt_re"] [em]
  , Known "R10" "(s - 1) zeta(s) -> 1 as s -> 1" "|(s-1) zeta(s) - 1| <= |s - 1| proven at 13 points" ["riemannZeta_residue_one"] [em]
  , Known "R11" "zeta(conj s) = conj zeta(s)" "enclosures overlap at 10 points" ["riemannZeta_conj"] [em]
  , Known "R12" "zeta(x) > 0 for real x > 1" "proven at 6 points" ["riemannZeta_pos_of_one_lt"] [em]
  , Known "R13" "zeta(x) < 0 for real 0 < x < 1" "proven at 5 points" [] [em]
  , Known "R14" "the first 100 nontrivial zeros are on the critical line, simple, and the only ones below them" "sign changes and the argument principle; Odlyzko's table for comparison" [] [em, st, "argument principle by boxes (docs/ZETA.md, section 4)"]
  , Known "R15" "|S(T)| <= 0.112 log T + 0.278 log log T + 2.510 (Trudgian 2014)" "between each pair of consecutive zeros of R14, with N(T) known exactly" [] ["R14", st]
  , Known "R16" "Bertrand: a prime in (n, 2n] for every n >= 1" "exact, n <= 100000" ["Nat.exists_prime_lt_and_le_two_mul"] ["primes by trial division"]
  , Known "R17" "Rosser-Schoenfeld: pi(x) > x/log x for x >= 17, pi(x) < 1.25506 x/log x for x > 1" "whole numbers x <= 100000, proven logarithms" [] ["primes by trial division", "logarithms by ball arithmetic"]
  , Known "R18" "Lagarias: sigma(n) <= H_n + exp(H_n) log H_n, equivalent to RH" "n <= 10000, strict for n > 1" [] ["exp and log by ball arithmetic"]
  ]
  where
    em = "Euler-Maclaurin remainder bound (docs/ZETA.md, section 2)"
    st = "Stirling remainder bound (DLMF 5.11(ii))"

-- | Check one result. R14 and R15 use the zeros found by 'findZeros', passed
-- in because they take most of a minute to find.
checkKnown :: ZeroReport -> Known -> Result
checkKnown zeros known = case knownId known of
  "R01" -> cases "R01" [overlapsReal 2 (scaledPi 2 (1 % 6))]
  "R02" -> cases "R02" [overlapsReal 4 (scaledPi 4 (1 % 90))]
  "R03" -> cases "R03" [ overlapsReal (fromInteger (2 * j)) (scaledPi (2 * j) (evenValue j)) | j <- [1 .. 10] ]
  "R04" -> cases "R04" [ maybe False (`containsQ` exactNegative n) (zetaReal (negate (fromInteger n))) | n <- [0 .. 20] ]
  "R05" -> cases "R05" [ maybe False (`containsQ` 0) (zetaReal (negate (fromInteger (2 * n)))) | n <- [1 .. 20 :: Integer] ]
  "R06" -> cases "R06" (map functional functionalPoints)
  "R07" -> cases "R07" (map eulerProduct [2, 3, 4, 3 % 2])
  "R08" -> cases "R08" (map dirichlet [3 % 2, 2, 3])
  "R09" -> cases "R09" [ maybe False (not . hasZeroC) (zeta prec (exactC prec s t)) | s <- [101 % 100, 11 % 10, 3 % 2, 2], t <- [0, 10 .. 100] ]
  "R10" -> cases "R10" (map residue ([ (1 + h, 0) | j <- [1 .. 6 :: Int], h <- [1 % (10 ^ j), negate (1 % (10 ^ j))] ] ++ [(1, 1 % 1000)]))
  "R11" -> cases "R11" (map conjugate [(1 % 2, 3), (2, 1), (1 % 10, 25), (3 % 4, 14), (5, 50), (1 % 2, 100), (9 % 10, 7), (3, 2), (1 % 3, 60), (3 % 2, 40)])
  "R12" -> cases "R12" [ maybe False isPositive (zetaReal x) | x <- [1001 % 1000, 3 % 2, 2, 5, 10, 50] ]
  "R13" -> cases "R13" [ maybe False isNegative (zetaReal x) | x <- [1 % 1000, 1 % 4, 1 % 2, 3 % 4, 999 % 1000] ]
  "R14" -> zerosResult
  "R15" -> trudgian
  "R16" -> bertrand
  "R17" -> rosserSchoenfeld
  "R18" -> lagarias
  other -> Result other 0 1 "no check for this id"
  where
    cases ident bs = Result ident (length (filter id bs)) (length bs) ""
    zetaReal x = (\(CBall re _) -> re) <$> zeta prec (exactC prec x 0)
    overlapsReal x v = maybe False (overlaps v) (zetaReal x)
    -- c pi^n.
    scaledPi :: Integer -> Rational -> Ball
    scaledPi n c = mulB prec (approxRational prec c) (powerB (piB prec) n)
    powerB b n = foldl (\acc _ -> mulB prec acc b) (exactInteger 1) [1 .. n]
    evenValue j = (-1) ^ (j + 1) * 2 ^ (2 * j - 1) * bernoulli (fromInteger (2 * j)) / fromInteger (product [1 .. 2 * j])
    exactNegative n
      | n == 0 = -1 % 2
      | otherwise = negate (bernoulli (fromInteger n + 1)) / fromInteger (n + 1)

    -- R06: ζ(1-s) against 2 (2π)^(-s) Γ(s) cos(πs/2) ζ(s).
    functionalPoints =
      [ (1 % 2, 1), (2, 3), (3 % 10, 10), (3 % 4, 20), (3 % 2, -4), (1 % 4, 1 % 2)
      , (5 % 2, 7), (1 % 10, 15), (9 % 10, 30), (1 % 3, -12), (2, -1 % 2), (7 % 10, 50) ]
    functional (a, b) = maybe False id $ do
      let p = prec
          s = exactC p a b
          one = realC (exactInteger 1)
      lhs <- zeta p (subC p one s)
      z <- zeta p s
      gamma <- logGamma p s >>= expC p
      logTwoPi <- logB p (scale2 1 (piB p))
      power <- expC p (negC (scaleC p logTwoPi s))
      let w = scaleC p (scale2 (-1) (piB p)) s
          iw = mulC p (CBall (exactInteger 0) (exactInteger 1)) w
      e1 <- expC p iw
      e2 <- expC p (negC iw)
      let cosW = scaleC p (scale2 (-1) (exactInteger 1)) (addC p e1 e2)
          rhs = foldl1 (mulC p) [realC (exactInteger 2), power, gamma, cosW, z]
          CBall x y = lhs
          CBall u v = rhs
      Just (overlaps x u && overlaps y v)

    -- R07: Π_(p≤P) (1 - p^-s)^-1 < ζ(s) < that + P^(1-s)/(s-1).
    eulerProduct s = maybe False id $ do
      z <- zetaReal s
      factors <- mapM (\q -> do
                         l <- logB prec (exactInteger q)
                         pw <- expB prec (negB (mulB prec (approxRational prec s) l))
                         recipB prec (subB prec (exactInteger 1) pw))
                      (primesUpTo 1000)
      let prodB = foldl (mulB prec) (exactInteger 1) factors
      tailB <- powerReal 1000 (1 - s) >>= \v -> divB prec v (approxRational prec (s - 1))
      Just (upperQ prodB < lowerQ z && upperQ z < lowerQ (addB prec prodB tailB))
    powerReal n e = do
      l <- logB prec (exactInteger n)
      expB prec (mulB prec (approxRational prec e) l)

    -- R08: (N+1)^(1-s)/(s-1) < ζ(s) - Σ_(n≤N) n^-s < N^(1-s)/(s-1).
    dirichlet s = maybe False id $ do
      z <- zetaReal s
      terms <- mapM (\n -> powerReal n (negate s)) [1 .. 100]
      let d = subB prec z (foldl (addB prec) (exactInteger 0) terms)
      lowB <- powerReal 101 (1 - s) >>= \v -> divB prec v (approxRational prec (s - 1))
      highB <- powerReal 100 (1 - s) >>= \v -> divB prec v (approxRational prec (s - 1))
      Just (upperQ lowB < lowerQ d && upperQ d < lowerQ highB)

    -- R10: |(s-1) ζ(s) - 1| <= |s - 1|.
    residue (a, b) = maybe False id $ do
      let s = exactC prec a b
          h = subC prec s (realC (exactInteger 1))
      z <- zeta prec s
      let CBall x y = subC prec (mulC prec h z) (realC (exactInteger 1))
          size = abs (a - 1) + abs b
          -- |re| + |im| bounds the modulus from above; |s - 1| is at least
          -- the larger of |a - 1| and |b|.
      Just (magnitudeQ x + magnitudeQ y <= max (abs (a - 1)) (abs b) && size > 0)

    conjugate (a, b) = case (zeta prec (exactC prec a b), zeta prec (exactC prec a (negate b))) of
      (Just (CBall x y), Just (CBall u v)) -> overlaps x u && overlaps y (negB v)
      _ -> False

    zerosResult =
      let encl = zrEnclosures zeros
          agrees (lo, hi) g = lo - publishedAccuracy <= g && g <= hi + publishedAccuracy
          agreeing = length (filter id (zipWith agrees encl publishedZeros))
          ok = zrComplete zeros && length encl == 100
       in Result "R14" (if ok then agreeing else 0) 100
            (show (length encl) ++ " enclosed; complete: " ++ show (zrComplete zeros)
              ++ "; " ++ show agreeing ++ " agree with the published table")

    -- R15: between zeros k and k+1, N(T) = k exactly, so S(T) = k - θ(T)/π - 1.
    trudgian =
      let encl = zrEnclosures zeros
          heights = [ (k, (hi + lo') / 2) | (k, (_, hi), (lo', _)) <- zip3 [1 :: Integer ..] encl (drop 1 encl) ]
                      ++ [ (toInteger (length encl), zrHeight zeros) | zrComplete zeros ]
          one (k, t) = do
            th <- theta prec (approxRational prec t)
            sB <- divB prec th (piB prec)
            let s = subB prec (exactInteger (k - 1)) sB
            lt <- logB prec (approxRational prec t)
            llt <- logB prec lt
            let bound = addB prec (addB prec (mulB prec (approxRational prec (112 % 1000)) lt)
                                             (mulB prec (approxRational prec (278 % 1000)) llt))
                                  (approxRational prec (2510 % 1000))
            Just (magnitudeQ s < lowerQ bound, magnitudeQ s)
          results = map one heights
          passed = length [ () | Just (True, _) <- results ]
          largest = maximum (0 : [ m | Just (_, m) <- results ])
       in Result "R15" (if zrComplete zeros then passed else 0) (max 1 (length heights))
            ("largest |S(T)| found: " ++ decimalUp 4 largest ++ "; the bound is at least 2.51")

    bertrand =
      let ps = primesUpTo 200003
          pairsOk = [ q <= 2 * p | (p, q) <- zip ps (drop 1 ps), p <= 100000 ]
       in Result "R16" (length (filter id pairsOk) + 1) (length pairsOk + 1)
            "consecutive primes p < q with p <= 100000 satisfy q <= 2p, which covers every n in [p, q); n = 1 has 2"

    rosserSchoenfeld =
      let counts = scanl1 (+) [ if isPrimeIn x then 1 else 0 | x <- [1 .. 100000] ] :: [Integer]
          isPrimeIn = primeTest
          checkAt (x, c)
            | x < 2 = True
            | otherwise = maybe False id $ do
                l <- logB 64 (exactInteger x)
                let cl = mulB 64 (exactInteger c) l
                    upperOk = upperQ cl < 125506 % 100000 * fromInteger x
                    lowerOk = x < 17 || lowerQ cl > fromInteger x
                Just (upperOk && lowerOk)
          rows = zip [1 ..] counts
          passed = length (filter checkAt rows)
       in Result "R17" passed (length rows) "both inequalities at every whole number x from 1 to 100000 (the lower one from 17)"

    lagarias =
      let n0 = 10000 :: Integer
          harmonics = scanl1 (addB 96) [ divInt 96 (exactInteger 1) n | n <- [1 .. n0] ]
          checkAt (n, h) = maybe False id $ do
            e <- expB 96 h
            l <- logB 96 h
            let rhs = addB 96 h (mulB 96 e l)
                d = subB 96 (exactInteger (sigma n)) rhs
            Just (if n == 1 then containsQ d 0 else upperQ d < 0)
          rows = zip [1 ..] harmonics
          passed = length (filter checkAt rows)
       in Result "R18" passed (length rows) "strict for 2 <= n <= 10000; equality at n = 1"

-- | Primes up to a bound, by trial division by smaller primes.
primesUpTo :: Integer -> [Integer]
primesUpTo n = takeWhile (<= n) primes

primes :: [Integer]
primes = 2 : filter primeTest [3, 5 ..]

primeTest :: Integer -> Bool
primeTest x
  | x < 2 = False
  | otherwise = all (\p -> x `mod` p /= 0) (takeWhile (\p -> p * p <= x) primes)

-- | The sum of the divisors.
sigma :: Integer -> Integer
sigma n = sum (concat [ if d * d == n then [d] else [d, n `div` d] | d <- takeWhile (\d -> d * d <= n) [1 ..], n `mod` d == 0 ])

-- | Claims with zeta for TypedGP's checker and for Lean: true ones, and false
-- ones that neither should prove.
zetaClaimsTrue, zetaClaimsFalse :: [String]
zetaClaimsTrue =
  [ "zeta(2) = pi^2/6", "zeta(4) = pi^4/90", "zeta(0) = -1/2", "zeta(-1) = -1/12", "zeta(-3) = 1/120"
  , "zeta(-5) = -1/252", "zeta(-2) = 0", "zeta(-4) = 0", "zeta(3) > 0", "zeta(2) < 2", "zeta(2) > 8/5"
  , "zeta(4) < zeta(2)" ]
zetaClaimsFalse =
  [ "zeta(2) = 1645/1000", "zeta(-1) = 1/12", "zeta(4) > 11/10", "zeta(0) = 1/2", "zeta(3) < 0" ]
