{-# LANGUAGE CPP #-}
-- | The Riemann zeta function with proven error bounds, Hardy's Z function, and
-- the enclosure and counting of zeros on the critical line.
--
-- __ζ(s)__ by Euler–Maclaurin summation, for @Re s > -2M@:
--
-- > ζ(s) = Σ_{n<N} n^-s + N^(1-s)/(s-1) + N^-s/2
-- >        + Σ_{k=1..M} B_2k/(2k)! · s(s+1)…(s+2k-2) · N^(-s-2k+1) + R
--
-- With @p = 2M+1@ the remainder is
-- @R = ∫_N^∞ f^(p)(x) B̃_p(x)/p! dx@ up to sign, for @f(x) = x^-s@, and the
-- Fourier series of the periodic Bernoulli function gives
-- @|B̃_p(x)| <= 2 p! ζ(p) / (2π)^p@. Since
-- @f^(p)(x) = -s(s+1)…(s+2M) x^(-s-2M-1)@,
--
-- > |R| <= 2 ζ(2M+1) / (2π)^(2M+1) · |s(s+1)…(s+2M)| · N^(-σ-2M) / (σ+2M).
--
-- We use @ζ(2M+1) <= 1.21@ (true for @2M+1 >= 3@) and @2π > 6.28@.
--
-- __log Γ(z)__ by Stirling's series with @K@ terms, after shifting @z@ by
-- @log Γ(z) = log Γ(z+m) - Σ_{j<m} log(z+j)@, which holds for the principal
-- branches when @Re z > 0@. The remainder is at most @sec^(2K+2)(½ ph z)@
-- times the first omitted term (DLMF 5.11(ii)); for @Re z > 0@ that factor is
-- at most @2^(K+1)@.
--
-- __Z(t)__ @= e^(iθ(t)) ζ(1/2 + it)@ with @θ(t) = Im log Γ(1/4 + it/2) - (t/2) log π@,
-- which is real for real @t@. A sign change of Z encloses a zero of ζ on the
-- critical line.
--
-- __Counting.__ For @T@ not the height of a zero,
-- @N(T) = θ(T)/π + 1 + Δ/π@, where @Δ@ is the change in the argument of ζ
-- along the segments from 2 to @2 + iT@ to @1/2 + iT@, starting from 0 at 2.
-- On @Re s = 2@, @|ζ(s) - 1| <= ζ(2) - 1 < 1@, so the first segment ends at the
-- principal argument. The second is covered by boxes whose image under ζ (a
-- rectangle from the ball arithmetic) lies in an open half-plane; there the
-- argument changes by the difference of its values at the ends. When the count
-- equals the number of sign changes found below @T@, every zero below @T@ is
-- simple, on the critical line, and enclosed.
--
-- Nothing in this module uses published zeros. "TypedGP.Exact.ZetaZeros" holds
-- them for comparison only.
module TypedGP.Exact.Zeta
  ( zeta
  , zetaWith
  , logGamma
  , logGammaWith
  , theta
  , hardyZ
  , zSign
  , countZeros
  , ZeroReport (..)
  , findZeros
  , bernoulli
  , defaultPrec
  ) where

#if !MIN_VERSION_base(4,20,0)
import Data.List (foldl')
#endif
import Data.Ratio ((%))

import TypedGP.Exact.Ball
import TypedGP.Exact.Complex

-- | Working precision for zeros, in bits.
defaultPrec :: Prec
defaultPrec = 96

-- | Bernoulli numbers @B_0, B_1 = -1/2, B_2, …@, exactly.
bernoullis :: [Rational]
bernoullis = go 0 []
  where
    go :: Integer -> [Rational] -> [Rational]
    go m acc = let b = next m acc in b : go (m + 1) (acc ++ [b])
    next 0 _ = 1
    next m acc =
      let binoms = scanl (\c k -> c * (m + 1 - k) `div` (k + 1)) 1 [0 ..]
       in negate (sum (zipWith (\c b -> fromInteger c * b) binoms acc)) / fromInteger (m + 1)

bernoulli :: Int -> Rational
bernoulli n
  | n < 0 = 0
  | otherwise = case drop n bernoullis of
      (b : _) -> b
      [] -> 0

-- | Natural logarithms of 1, 2, 3, … at 200 bits, computed once.
logTable :: [Maybe Ball]
logTable = map (logB 200 . exactInteger) [1 ..]

logOf :: Prec -> Integer -> Maybe Ball
logOf p n
  | p <= 190 && n <= 100000 = case drop (fromInteger n - 1) logTable of
      (v : _) -> roundTo p <$> v
      [] -> Nothing
  | otherwise = logB p (exactInteger n)

-- | @n^-s@, from a logarithm of @n@.
powNeg :: Prec -> Ball -> CBall -> Maybe CBall
powNeg p l s = expC p (negC (scaleC p l s))

-- | ζ(s) with a proven bound. 'Nothing' at or near the pole @s = 1@, or where
-- the parameters cannot be chosen.
zeta :: Prec -> CBall -> Maybe CBall
zeta p s = zetaWith m bigN p s
  where
    m = toInteger (p `div` 2 + 5)
    size = magnitudeUpperC s + fromInteger (2 * m)
    bigN = max 10 (ceiling (size / (314 % 100)) + 1) :: Integer

-- | With @M@ correction terms and the sum below @N@, at least 1 and 2. The bound
-- holds for any choice; 'zeta' chooses them so that the remainder is far below
-- the rounding. With small ones the remainder is most of the bound, which is how
-- the tests see whether it is right.
zetaWith :: Integer -> Integer -> Prec -> CBall -> Maybe CBall
zetaWith m bigN p s@(CBall sigma _)
  | m < 1 || bigN < 2 = Nothing
  | sigmaLow + fromInteger (2 * m) <= 0 = Nothing
  | otherwise = do
      partialTerms <- mapM (\n -> logOf wp n >>= \l -> powNeg wp l s) [2 .. bigN - 1]
      logN <- logOf wp bigN
      ns <- powNeg wp logN s
      let partial = foldl' (addC wp) (realC (exactInteger 1)) partialTerms
          nB = exactInteger bigN
      tail1 <- divC wp (scaleC wp nB ns) (subC wp s one)
      let tail2 = scaleC wp (scale2 (-1) (exactInteger 1)) ns
          -- pochs !! (k-1) = s(s+1)…(s+2k-2), for k = 1 .. M+1.
          pochs = take (fromInteger m + 1) (iterate step (s, 1 :: Integer))
          step (q, k) = (mulC wp q (mulC wp (shift (2 * k - 1)) (shift (2 * k))), k + 1)
          shift j = addC wp s (realC (exactInteger j))
          emTerm (q, k) =
            let coeff = bernoulli (fromInteger (2 * k)) / fromInteger (factorial (2 * k) * bigN ^ (2 * k - 1))
             in scaleC wp (approxRational wp coeff) (mulC wp q ns)
          em = foldl' (addC wp) (realC (exactInteger 0)) (map emTerm (take (fromInteger m) pochs))
          lastPoch = case drop (fromInteger m) pochs of
            ((q, _) : _) -> magnitudeUpperC q
            [] -> 0
          bound =
            2 * (121 % 100) * (100 % 628) ^ (2 * m + 1) * lastPoch * magnitudeUpperC ns
              / fromInteger (bigN ^ (2 * m)) / (sigmaLow + fromInteger (2 * m))
          total = addC wp (addC wp partial tail1) (addC wp tail2 em)
          CBall re im = total
      Just (CBall (roundTo p (addErrorQ wp re bound)) (roundTo p (addErrorQ wp im bound)))
  where
    wp = p + 20
    one = realC (exactInteger 1)
    sigmaLow = lowerQ sigma

factorial :: Integer -> Integer
factorial n = product [1 .. n]

-- | The principal log Γ(z), for @Re z > 0@.
logGamma :: Prec -> CBall -> Maybe CBall
logGamma p = logGammaWith (p `div` 4 + 6) (toRational (max 40 (p `div` 2))) p

-- | With @K@ terms of the series, at least 1, after a shift to where @|z|@ is at
-- least the given radius. As with 'zetaWith', the bound holds for any choice.
logGammaWith :: Int -> Rational -> Prec -> CBall -> Maybe CBall
logGammaWith bigK radius p z@(CBall a _)
  | bigK < 1 = Nothing
  | not (isPositive a) = Nothing
  | otherwise = do
      shifts <- mapM (\j -> logC wp (addC wp z (realC (exactInteger j)))) [0 .. shiftBy - 1]
      logW <- logC wp w
      invW <- recipC wp w
      let invW2 = mulC wp invW invW
          powers = iterate (mulC wp invW2) invW
          term k pw = scaleC wp (approxRational wp (bernoulli (2 * k) / fromIntegral (2 * k * (2 * k - 1)))) pw
          series = foldl' (addC wp) (realC (exactInteger 0)) (zipWith term [1 .. bigK] powers)
          half = realC (scale2 (-1) (exactInteger 1))
          main1 = subC wp (mulC wp (subC wp w half) logW) w
          lw = magnitudeLowerC w
          bound =
            abs (bernoulli (2 * bigK + 2)) / fromIntegral ((2 * bigK + 2) * (2 * bigK + 1))
              * (1 / lw) ^ (2 * bigK + 1) * 2 ^ (bigK + 1)
      logTwoPi <- logB wp (scale2 1 (piB wp))
      let stirling = addC wp (addC wp main1 (realC (scale2 (-1) logTwoPi))) series
          shifted = foldl' (subC wp) stirling shifts
          CBall re im = shifted
      if lw <= 0 then Nothing else
        Just (CBall (roundTo p (addErrorQ wp re bound)) (roundTo p (addErrorQ wp im bound)))
  where
    wp = p + 20
    shiftBy =
      if magnitudeLowerC z >= radius then 0 else max 0 (ceiling (radius - lowerQ a)) :: Integer
    w = addC wp z (realC (exactInteger shiftBy))

-- | The Riemann–Siegel theta function.
theta :: Prec -> Ball -> Maybe Ball
theta p t = do
  CBall _ im <- logGamma wp (CBall (scale2 (-2) (exactInteger 1)) (scale2 (-1) t))
  logPi <- logB wp (piB wp)
  Just (roundTo p (subB wp im (mulB wp (scale2 (-1) t) logPi)))
  where
    wp = p + 10

-- | Hardy's Z(t), and the imaginary part of @e^(iθ) ζ(1/2+it)@, which is zero
-- for real @t@; the second is returned as a check.
hardyZ :: Prec -> Ball -> Maybe (Ball, Ball)
hardyZ p t = do
  th <- theta wp t
  (c, s) <- cosSinB wp th
  CBall re im <- zeta wp (CBall (scale2 (-1) (exactInteger 1)) t)
  let z = subB wp (mulB wp c re) (mulB wp s im)
      zi = addB wp (mulB wp s re) (mulB wp c im)
  Just (roundTo p z, roundTo p zi)
  where
    wp = p + 10

-- | The sign of Z(t), when the enclosure decides it.
zSign :: Prec -> Rational -> Maybe (Ordering, Rational)
zSign p t = do
  (z, _) <- hardyZ p (approxRational (p + 64) t)
  if isPositive z then Just (GT, midQ z)
    else if isNegative z then Just (LT, midQ z)
    else Nothing

-- | N(T), the number of zeros with @0 < Im s < T@, as a ball; and the number of
-- ζ evaluations used. 'Nothing' if an evaluation fails or a piece of the
-- horizontal segment cannot be resolved.
countZeros :: Prec -> Rational -> Maybe (Ball, Int)
countZeros p bigT = do
  th <- theta wp tB
  start <- zeta wp (CBall (exactInteger 2) tB)
  let CBall startRe startIm = start
  argStart <- if isPositive startRe then divB wp startIm startRe >>= atanB wp else Nothing
  let pieces = [(2 - (k + 1) % 8, 2 - k % 8) | k <- [0 .. 11]]
  (delta, evals) <- walk pieces start (0 :: Int) (exactInteger 0)
  piW <- Just (piB wp)
  total <- divB wp (addB wp th (addB wp argStart delta)) piW
  Just (roundTo p (addB wp total (exactInteger 1)), evals + 2)
  where
    wp = p + 10
    tB = approxRational (p + 64) bigT
    point sigma = zeta wp (CBall (approxRational wp sigma) tB)
    -- Pieces run from right to left; @zHi@ is ζ at the right end.
    walk [] _ n acc = Just (acc, n)
    walk ((lo, hi) : rest) zHi n acc = do
      (d, zLo, n') <- piece (20 :: Int) lo hi zHi
      walk rest zLo (n + n') (addB wp acc d)
    piece depth lo hi zHi = do
      zLo <- point lo
      box <- zeta wp (CBall (intervalBall wp lo hi) tB)
      let tryPlane = do
            q <- halfPlane box
            aHi <- argIn wp q zHi
            aLo <- argIn wp q zLo
            Just (subB wp aLo aHi)
      case tryPlane of
        Just d -> Just (d, zLo, 2)
        Nothing
          | depth <= 0 -> Nothing
          | otherwise -> do
              let midS = (lo + hi) / 2
              (d1, zMid, n1) <- piece (depth - 1) midS hi zHi
              (d2, zLo', n2) <- piece (depth - 1) lo midS zMid
              Just (addB wp d1 d2, zLo', n1 + n2 + 2)

-- | The result of 'findZeros'.
data ZeroReport = ZeroReport
  { zrEnclosures :: [(Rational, Rational)]
    -- ^ Disjoint intervals of heights; Z changes sign in each, so each
    -- contains a zero of ζ on the critical line.
  , zrHeight :: Rational
    -- ^ The height @T@ up to which zeros were counted.
  , zrCount :: Maybe Ball
    -- ^ N(T) from the argument principle.
  , zrComplete :: Bool
    -- ^ The count is a single whole number equal to the number of enclosures:
    -- these are all the zeros below @T@, each simple and on the line.
  , zrEvaluations :: Int
  , zrRounds :: Int
  }

-- | A grid spacing: a quarter of the mean gap between zeros near @t@.
spacing :: Int -> Rational -> Rational
spacing refine t = fromInteger (round (gap * 65536)) / 65536
  where
    l = maybe 1 midQ (logB 30 (approxRational 30 (max 20 t / (628318 % 100000))))
    gap = (628318 % 100000) / max (1 % 2) l / 4 / fromInteger (2 ^ refine)

-- | Enclose the first @k@ zeros on the critical line to width @tol@, and prove
-- by counting that there are no others below them. The grid is refined
-- (up to three times) when the count shows zeros were missed.
findZeros :: Prec -> Int -> Rational -> ZeroReport
findZeros p k tol = attempt 0
  where
    attempt refine =
      let (brackets, evals1) = scan refine
          found = take k brackets
          height = case drop (k - 1) brackets of
            ((_, b, _, _) : _) -> b
            [] -> 0
          counted = if length found == k && k > 0 then countZeros p height else Nothing
          wholeCount = counted >>= single . fst
          complete = wholeCount == Just (toInteger k)
          (encl, evals2) = refineAll found
          report = ZeroReport
            { zrEnclosures = encl
            , zrHeight = height
            , zrCount = fst <$> counted
            , zrComplete = complete
            , zrEvaluations = evals1 + evals2 + maybe 0 snd counted
            , zrRounds = refine + 1
            }
       in if complete || refine >= 3 || length found < k then report else attempt (refine + 1)
    single b =
      let lo = ceiling (lowerQ b) :: Integer
          hi = floor (upperQ b) :: Integer
       in if lo == hi then Just lo else Nothing
    -- Sign changes on a grid from t = 1, until k + 1 are found or t > limit.
    limit = 10000 :: Rational
    scan refine = go (1 :: Rational) Nothing [] (0 :: Int)
      where
        go t prev acc n
          | length acc >= k || t > limit = (reverse acc, n)
          | otherwise = case sample t of
              Nothing -> (reverse acc, n + 3)
              Just (t', sg, v, used) ->
                let acc' = case prev of
                      Just (tp, sp, vp) | sp /= sg -> (tp, t', vp, v) : acc
                      _ -> acc
                 in go (t' + spacing refine t') (Just (t', sg, v)) acc' (n + used)
    -- Try a point and two nearby ones, in case Z is too close to zero.
    sample t = firstJust [(t + j * nudge, j') | (j, j') <- zip [0, 1, 2] [1 :: Int ..]]
    nudge = 1 % 1048576
    firstJust [] = Nothing
    firstJust ((t, used) : rest) = case zSign p t of
      Just (sg, v) -> Just (t, sg, v, used)
      Nothing -> firstJust rest
    refineAll = foldr (\br (es, n) -> let (e, m) = illinois br in (e : es, n + m)) ([], 0)
    -- The Illinois variant of regula falsi; signs are proven, the secant
    -- only chooses the next point.
    illinois (a0, b0, va0, vb0) = loop a0 va0 b0 vb0 (0 :: Int) (0 :: Int) (60 :: Int)
      where
        loop a fa b fb side n fuel
          | abs (b - a) <= tol || fuel <= 0 = ((min a b, max a b), n)
          | otherwise =
              let w = abs (b - a)
                  raw = if fb == fa then (a + b) / 2 else (a * fb - b * fa) / (fb - fa)
                  lo = min a b + w / 1024
                  hi = max a b - w / 1024
                  c = dyadicRound (max lo (min hi raw))
               in case zSign p c of
                    Nothing ->
                      let c2 = dyadicRound ((a + b) / 2)
                       in case zSign p c2 of
                            Nothing -> ((min a b, max a b), n + 2)
                            Just (sg, v) -> keep c2 sg v (n + 2) (0 :: Int)
                    Just (sg, v) -> keep c sg v (n + 1) side
          where
            keep c sg v n' sideNow
              | (v > 0) == (fb > 0) && sg /= EQ =
                  loop a (if sideNow == -1 then fa / 2 else fa) c v (-1) n' (fuel - 1)
              | otherwise =
                  loop c v b (if sideNow == 1 then fb / 2 else fb) 1 n' (fuel - 1)
    dyadicRound x = fromInteger (round (x * 2 ^ (64 :: Int))) / 2 ^ (64 :: Int)
