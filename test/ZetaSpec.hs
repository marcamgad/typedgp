-- | Ball arithmetic, complex balls, ζ, Z(t) and the zeros (version 4, phase 6).
-- Every check that a known value lies in an enclosure compares exact rationals.
module ZetaSpec (tests) where

import Data.Maybe (isNothing)
import Data.Ratio ((%))

import TypedGP.Exact.Ball
import TypedGP.Exact.Complex
import TypedGP.Exact.Zeta
import TypedGP.Exact.ZetaZeros (publishedAccuracy, publishedZeros)
import TypedGP.Exact.BallEval (ballDecision, evalBall)
import TypedGP.Exact.Check (Verdict (..), check)
import TypedGP.Exact.Interval (Interval (..), evalInterval)
import TypedGP.Exact.Lean (leanTerm)
import TypedGP.Exact.Normal (Condition (..), conditionsOf)
import qualified TypedGP.Exact.Riemann as R
import TypedGP.Exact.Term
import TypedGP.Random (Seed, mkSeed, nextInt)

tests :: [(String, Bool)]
tests =
  -- Ball arithmetic
  [ ("ball: + - * / and squares contain the exact results", all arithmetic (pairsOf 1500 (mkSeed 3)))
  , ("ball: square roots bracket the exact value", all rootOk (take 500 (rationals (mkSeed 5))))
  , ("ball: whole numbers and binary fractions are exact", radQ (approxRational 30 (5 % 8)) == 0 && radQ (exactInteger 12345) == 0)
  , ("ball: reciprocal of a ball containing zero is refused", isNothing (recipB 60 (intervalBall 60 (-1 % 10) (1 % 10))))
  , ("ball: rounding keeps the value inside", all (\q -> containsQ (roundTo 12 (approxRational 200 q)) q) (take 300 (rationals (mkSeed 7))))
  -- Constants against published digits
  , ("pi to 50 digits", digits (piB 200) piDigits)
  , ("log 2 to 50 digits", digits (ln2B 200) ln2Digits)
  , ("e to 50 digits", maybe False (`digits` eDigits) (expB 200 (exactInteger 1)))
  , ("pi at 200 bits is narrow", radQ (piB 200) < 1 % (2 ^ (180 :: Int)))
  -- Elementary functions
  , ("exp(log x) contains x", all expLog (take 200 (positives (mkSeed 9))))
  , ("cos^2 + sin^2 contains 1, including large arguments", all pythagoras (map (* 37) (take 200 (rationals (mkSeed 11)))))
  , ("4 atan(1) overlaps pi", maybe False (\a -> overlaps (mulIntB 120 4 a) (piB 120)) (atanB 120 (exactInteger 1)))
  , ("atan(x) + atan(1/x) overlaps pi/2", all atanPair (take 200 (positives (mkSeed 13))))
  , ("low and high precision agree", all agree (take 200 (rationals (mkSeed 15))))
  , ("log of a nonpositive ball is refused", isNothing (logB 60 (exactInteger 0)) && isNothing (logB 60 (intervalBall 60 (-1) 1)))
  -- ζ at known points
  , ("zeta(2) overlaps pi^2/6", realAt 2 (\z -> overlaps z (divByInt (sqrB 120 (piB 120)) 6)))
  , ("zeta(4) overlaps pi^4/90", realAt 4 (\z -> overlaps z (divByInt (sqrB 120 (sqrB 120 (piB 120))) 90)))
  , ("zeta(3) to 25 digits (Apery's constant)", realAt 3 (\z -> overlaps z (decimalBall zeta3Digits)))
  , ("zeta(1/2) to 25 digits", realAt (1 % 2) (\z -> overlaps z (decimalBall zetaHalfDigits)))
  , ("zeta(0) = -1/2, zeta(-1) = -1/12, zeta(-3) = 1/120", realAt 0 (`containsQ` (-1 % 2)) && realAt (-1) (`containsQ` (-1 % 12)) && realAt (-3) (`containsQ` (1 % 120)))
  , ("trivial zeros at -2 and -4", realAt (-2) (`containsQ` 0) && realAt (-4) (`containsQ` 0))
  , ("enclosures are narrow", realAt 2 (\z -> radQ z < 1 % (10 ^ (25 :: Int))))
  , ("the pole at 1 is refused", isNothing (zeta 96 (exactC 96 1 0)))
  , ("zeta(conj s) = conj zeta(s)", conjugate)
  , ("the functional equation holds at -1/2 + 3i", functional)
  -- Z(t) and zeros
  , ("Z(t) is real: the imaginary part contains 0", all reality [10, 14, 50, 100, 200, 333])
  , ("Z changes sign at the first zero", zSignAt (14134 % 1000) /= zSignAt (14135 % 1000) && zSignAt (14134 % 1000) /= Nothing)
  , ("N(30) = 3 by the argument principle", maybe False (\(b, _) -> containsQ b 3 && radQ b < 1 % 4) (countZeros 96 30))
  , ("the first 10 zeros are complete and match the published heights", firstTen)
  , ("Bernoulli numbers", map bernoulli [0, 1, 2, 4, 12] == [1, -1 % 2, 1 % 6, -1 % 30, -691 % 2730])
  -- Phase 7: zeta in the claim language, and the known results
  , ("zeta reads and prints", fmap renderTerm (parseTerm "zeta(3) + 1") == Right "zeta(3) + 1")
  , ("zeta at 0 and the negative whole numbers is exact", exactValue [] (Fn Zeta (Num (-3))) == Just (1 % 120) && exactValue [] (Fn Zeta (Num 0)) == Just (-1 % 2) && exactValue [] (Fn Zeta (Num (-2))) == Just 0 && isNothing (exactValue [] (Fn Zeta (Num 2))))
  , ("zeta at 1 has no value", isNothing (exactValue [] (Fn Zeta (Num 1))) && isNothing (evalBall 128 (Fn Zeta (Num 1))) && isNothing (evalInterval [] (Fn Zeta (Num 1))))
  , ("zeta(x) is defined only where x is not 1", conditionsOf (Fn Zeta (Var "x")) == [NonZero (Sub (Var "x") (Num 1))])
  , ("the interval of zeta(2) contains pi^2/6", maybe False (\(Interval a b) -> a <= 1.6449340668482264 && 1.6449340668482264 <= b && b - a < 1.0e-12) (evalInterval [] (Fn Zeta (Num 2))))
  , ("ball decision settles what doubles cannot", ballDecision (rel Less (Fn Zeta (Num 3)) (Num (12020569032 % 10000000000))) == Just True && ballDecision (rel Greater (Fn Zeta (Num 3)) (Num (12020569031 % 10000000000))) == Just True)
  , ("ball decision never proves an equation", ballDecision (rel Equal (Fn Zeta (Num 2)) (Div (Pow Pi 2) (Num 6))) == Nothing)
  , ("checker: true zeta claims never refuted, false ones refuted", all (not . refuted) R.zetaClaimsTrue && all refuted R.zetaClaimsFalse)
  , ("zeta(-1) = -1/12 names the formula it uses", verdictOf "zeta(-1) = -1/12" == Just (Proved "exact arithmetic, with zeta(-n) = -B_(n+1)/(n+1)" []))
  , ("zeta in Lean is the real part of riemannZeta", leanTerm [] (Fn Zeta (Num 2)) == "(riemannZeta (((2 : ℝ) : ℝ) : ℂ)).re")
  , ("known results R01 to R13 and R16 check in full", and [ R.resultPassed r == R.resultCases r && R.resultCases r > 0 | k <- R.knownResults, R.knownId k `elem` quick, let r = R.checkKnown noZeros k ])
  , ("eighteen known results, each with what it rests on", length R.knownResults == 18 && all (not . null . R.knownRestsOn) R.knownResults)
  ]
  where
    arithmetic (a, b) =
      let x = approxRational 40 a
          y = approxRational 40 b
          p = 40
       in containsQ (addB p x y) (a + b) && containsQ (subB p x y) (a - b)
            && containsQ (mulB p x y) (a * b) && containsQ (sqrB p x) (a * a)
            && (b == 0 || maybe False (`containsQ` (a / b)) (divB p x y))
    rootOk q = let a = abs q in case sqrtB 50 (approxRational 50 a) of
      Just r -> lowerQ r <= 0 || (lowerQ r * lowerQ r <= a && upperQ r * upperQ r >= a)
      Nothing -> False
    expLog q = maybe False (`containsQ` q) (logB 80 (approxRational 80 q) >>= expB 80)
    pythagoras q = case cosSinB 80 (approxRational 80 q) of
      Just (c, s) -> containsQ (addB 80 (sqrB 80 c) (sqrB 80 s)) 1
      Nothing -> False
    atanPair q = case (atanB 80 (approxRational 80 q), atanB 80 (approxRational 80 (1 / q))) of
      (Just a, Just b) -> overlaps (addB 80 a b) (scale2 (-1) (piB 80))
      _ -> False
    agree q = and
      [ both (expB 40 x40) (expB 160 x160)
      , both (fst <$> cosSinB 40 x40) (fst <$> cosSinB 160 x160)
      , both (atanB 40 x40) (atanB 160 x160)
      , both (logB 40 (absPlus x40)) (logB 160 (absPlus x160)) ]
      where
        x40 = approxRational 40 (q / 8)
        x160 = approxRational 160 (q / 8)
        absPlus v = addB 200 (sqrB 200 v) (exactInteger 1)
        both (Just u) (Just v) = overlaps u v
        both _ _ = False
    divByInt b n = divInt 120 b n
    realAt s f = case zeta 96 (exactC 96 s 0) of
      Just (CBall re im) -> f re && containsQ im 0
      Nothing -> False
    conjugate = case (zeta 96 (exactC 96 (3 % 10) 5), zeta 96 (exactC 96 (3 % 10) (-5))) of
      (Just (CBall a b), Just (CBall c d)) -> overlaps a c && overlaps b (negB d)
      _ -> False
    -- ζ(s) = 2^s π^(s-1) sin(πs/2) Γ(1-s) ζ(1-s)
    functional = maybe False id $ do
      let p = 100
          s = exactC p (-1 % 2) 3
          one = realC (exactInteger 1)
          oneMinus = subC p one s
      lhs <- zeta p s
      z1 <- zeta p oneMinus
      lg <- logGamma p oneMinus
      gamma <- expC p lg
      twoS <- expC p (scaleC p (ln2B p) s)
      logPi <- logB p (piB p)
      piS <- expC p (scaleC p logPi (subC p s one))
      let w = scaleC p (scale2 (-1) (piB p)) s
          iw = mulC p (CBall (exactInteger 0) (exactInteger 1)) w
      e1 <- expC p iw
      e2 <- expC p (negC iw)
      -- sin w = (e^(iw) - e^(-iw)) / (2i)
      sinW <- divC p (subC p e1 e2) (CBall (exactInteger 0) (exactInteger 2))
      let rhs = foldl1 (mulC p) [twoS, piS, sinW, gamma, z1]
          CBall a b = lhs
          CBall c d = rhs
      Just (overlaps a c && overlaps b d && radQ a < 1 % (10 ^ (15 :: Int)))
    reality t = maybe False (\(_, zi) -> containsQ zi 0) (hardyZ 96 (exactInteger t))
    zSignAt t = fst <$> zSign 96 t
    firstTen =
      let r = findZeros 96 10 (1 % (2 ^ (40 :: Int)))
          near (lo, hi) g = lo - publishedAccuracy <= g && g <= hi + publishedAccuracy
       in zrComplete r && length (zrEnclosures r) == 10 && and (zipWith near (zrEnclosures r) publishedZeros)
    digits b ds = overlaps b (decimalBall ds)
    -- A decimal string, and the interval of its last digit.
    decimalBall ds =
      let (w, f) = break (== '.') ds
          fracDigits = drop 1 f
          n = read (filter (/= '-') (w ++ fracDigits)) :: Integer
          sgn = if take 1 ds == "-" then -1 else 1
          scale = 10 ^ length fracDigits :: Integer
          lo = sgn * n % scale
       in intervalBall 300 (lo - 1 % scale) (lo + 1 % scale)
    piDigits = "3.14159265358979323846264338327950288419716939937510"
    ln2Digits = "0.69314718055994530941723212145817656807550013436025"
    eDigits = "2.71828182845904523536028747135266249775724709369995"
    zeta3Digits = "1.2020569031595942853997381615114"
    zetaHalfDigits = "-1.4603545088095868128894991525152"

rationals :: Seed -> [Rational]
rationals s0 = let (a, s1) = nextInt 2000001 s0
                   (b, s2) = nextInt 997 s1
                in (toInteger a - 1000000) % (toInteger b + 1) : rationals s2

positives :: Seed -> [Rational]
positives = map (\q -> abs q + 1 % 1000) . rationals

pairsOf :: Int -> Seed -> [(Rational, Rational)]
pairsOf n s = take n (pairUp (rationals s))
  where
    pairUp (a : b : rest) = (a, b) : pairUp rest
    pairUp _ = []

rel :: Op -> Term -> Term -> Relation
rel = Relation

refuted :: String -> Bool
refuted t = case verdictOf t of
  Just (Refuted _ _) -> True
  _ -> False

verdictOf :: String -> Maybe Verdict
verdictOf t = either (const Nothing) (Just . check) (parseClaim t)

quick :: [String]
quick = ["R01", "R02", "R03", "R04", "R05", "R06", "R07", "R08", "R09", "R10", "R11", "R12", "R13", "R16"]

-- | The quick results do not use the zeros.
noZeros :: ZeroReport
noZeros = ZeroReport [] 0 Nothing False 0 0
