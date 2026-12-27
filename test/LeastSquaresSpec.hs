module LeastSquaresSpec (tests) where

import TypedGP.LeastSquares
import TypedGP.Vector (Vec, at, dot, fromList, generate, mapVec, zipVec)

near :: Double -> Double -> Double -> Bool
near tolerance a b = abs (a - b) <= tolerance * (1 + abs b)

xs :: Vec
xs = generate 60 (\i -> -3 + 0.1 * fromIntegral i)

lineIs :: Double -> Double -> Line -> Bool
lineIs a b (Line a' b') = near 1.0e-9 a' a && near 1.0e-9 b' b

contaminated :: Vec
contaminated = generate 60 (\i ->
  let v = -3 + 0.1 * fromIntegral i in if i `mod` 15 == 7 then 500 else 3 * v + 1)

tests :: [(String, Bool)]
tests =
  [ ("a line is recovered", lineIs (-4) 2.5 (fitLine xs (mapVec (\v -> 2.5 * v - 4) xs)))
  , ("a constant column gets slope 0 and the mean",
      lineIs 7 0 (fitLine (generate 60 (const 3)) (generate 60 (const 7))))
  , ("rounding dust is not amplified into a slope",
      lineSlope (fitLine (generate 60 (\i -> 1.0e6 + 1.0e-10 * fromIntegral (i `mod` 2))) xs) == 0)
  , ("empty columns are fine", fitLine (fromList []) (fromList []) == Line 0 0)
  , ("an infinite column cannot produce a NaN",
      lineIs 0 0 (fitLine (generate 60 (const (1 / 0))) (generate 60 (const 0))))
  , ("least squares is dragged by outliers", not (lineIs 1 3 (fitLine xs contaminated)))
  , ("the robust line is not",
      let Line a b = fitLineRobust 5 xs contaminated in near 1.0e-3 a 1 && near 1.0e-3 b 3)
  , ("polynomial coefficients are solved exactly",
      let sq = mapVec (\v -> v * v) xs
          cube = zipVec (*) sq xs
          y = generate 60 (\i -> let v = -3 + 0.1 * fromIntegral i in 7 - 2 * v + 3 * v * v + 0.25 * v * v * v)
          fit = fitLinear [xs, sq, cube] y
      in near 1.0e-10 (lfIntercept fit) 7
           && and (zipWith (near 1.0e-10) (lfCoefficients fit) [-2, 3, 0.25])
           && lfSumSquares fit < 1.0e-18)
  , ("a duplicated column gets coefficient 0",
      let fit = fitLinear [xs, xs] (mapVec (* 4) xs)
      in case lfCoefficients fit of
           [a, b] -> near 1.0e-9 a 4 && b == 0
           _      -> False)
  , ("the residual is orthogonal to every column",
      let sq = mapVec (\v -> v * v) xs
          fit = fitLinear [xs, sq] (mapVec (\v -> exp v) xs)
      in abs (dot (lfResidual fit) xs) < 1.0e-8 && abs (dot (lfResidual fit) sq) < 1.0e-8)
  , ("no columns means the mean",
      near 1.0e-12 (lfIntercept (fitLinear [] (generate 4 fromIntegral))) 1.5)
  , ("frequency and phase are refined, amplitude solved",
      let y = mapVec (\v -> 2 * sin (3 * v + 0.5) + 1) xs
          fit = fitSeparable anyFit Nothing 60 wave y [2.8, 0]
      in case (sfParameters fit, lfCoefficients (sfLinear fit)) of
           ([w, p], [a]) -> near 1.0e-6 w 3 && near 1.0e-6 p 0.5 && near 1.0e-6 a 2
           _             -> False)
  , ("a power law is solved from a poor start",
      let ps = generate 60 (\i -> 0.5 + 0.05 * fromIntegral i)
          y = mapVec (\v -> 4 * v ** 1.7) ps
          fit = fitSeparable anyFit Nothing 60 (\q -> [mapVec (** (sum q)) ps]) y [0.4]
      in near 1.0e-8 (sum (sfParameters fit)) 1.7)
  , ("the result is never worse than the start",
      let y = mapVec (\v -> tanh (5 * v)) xs
          at0 = lfSumSquares (sfLinear (fitSeparable anyFit Nothing 0 wave y [1, 1]))
      in and [ lfSumSquares (sfLinear (fitSeparable anyFit Nothing k wave y [1, 1])) <= at0 | k <- [1 .. 20] ])
  , ("a giant sine posing as a parabola is refused",
      let y = mapVec (\v -> 3 * v * v - 2 * v + 7) xs
          column = mapVec (\v -> sin (0.0022 * v + 1.5701)) xs
          Line _ b = fitLine column y
      in not (withinCancellation 100 y [column] [b])
           && withinCancellation 100 y [mapVec (\v -> v * v) xs, xs] [3, -2])
  , ("steps to refused fits are not taken",
      sfParameters (fitSeparable (\_ _ -> False) Nothing 60 wave (mapVec sin xs) [2, 0]) == [2, 0])
  , ("a parameter the coefficient absorbs does not disturb the others",
      let ps = generate 60 (\i -> 0.1 * fromIntegral i)
          y = mapVec (\v -> 6 / (v + 1.5)) ps
          fit = fitSeparable anyFit Nothing 60
                  (\q -> case q of { [k, s] -> [mapVec (\v -> k / (v + s)) ps]; _ -> [] }) y [5, 0.7]
      in case sfParameters fit of
           [k, s] -> k == 5 && near 1.0e-7 s 1.5
           _      -> False)
  , ("rows of weight 0 have no say",
      let y = mapVec (\v -> 2 * v * v - v + 4) xs
          spoiled = generate 60 (\i -> if i `mod` 7 == 0 then 1.0e4 else maybe 0 id (at y i))
          w = generate 60 (\i -> if i `mod` 7 == 0 then 0 else 1)
          fit = fitLinearWeighted (Just w) [xs, mapVec (\v -> v * v) xs] spoiled
      in near 1.0e-9 (lfIntercept fit) 4
           && and (zipWith (near 1.0e-9) (lfCoefficients fit) [-1, 2]))
  , ("equal weights change nothing",
      let y = mapVec exp xs
          a = fitLinear [xs] y
          b = fitLinearWeighted (Just (generate 60 (const 3))) [xs] y
      in and (zipWith (near 1.0e-10) (lfIntercept a : lfCoefficients a) (lfIntercept b : lfCoefficients b)))
  , ("solving needs a pivot", solveSymmetric [[0, 1], [1, 0]] [2, 3] == Just [3, 2])
  , ("a singular system is Nothing", solveSymmetric [[1, 2], [2, 4]] [1, 1] == Nothing)
  ]
  where
    anyFit _ _ = True
    wave ps = case ps of
      [w, p] -> [mapVec (\v -> sin (w * v + p)) xs]
      _      -> []
