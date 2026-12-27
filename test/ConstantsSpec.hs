-- | Precision of constants, and the odds given for simple values.
module ConstantsSpec (tests) where

import TypedGP.Constants
import TypedGP.Data.Dataset (Dataset, mkDataset)
import TypedGP.Eval (eval)
import TypedGP.Expr (Expr (..), VarName)
import TypedGP.Random (Seed, chance, mkSeed, nextGaussian, nextRange, pick)

-- | @a x^2 + b sin y + c@
law :: Double -> Double -> Double -> Expr
law a b c = Add (Mul (Const a) (Mul (Var "x") (Var "x"))) (Add (Mul (Const b) (Sin (Var "y"))) (Const c))

sample :: Int -> Double -> Expr -> Seed -> Dataset
sample count noise truth = either error id . mkDataset names . go count
  where
    names = ["x", "y"] :: [VarName]
    go 0 _ = []
    go n s =
      let (x, s1) = nextRange (-2) 2 s
          (y, s2) = nextRange (-2) 2 s1
          (e, s3) = nextGaussian s2
      in ([x, y], eval (zip names [x, y]) truth + noise * e) : go (n - 1) s3

-- | A true constant: simple half the time, as the odds assume.
constant :: Seed -> (Double, Seed)
constant s =
  let (simple, s1) = chance 0.5 s
      (v, s2) = nextRange (-6) 6 s1
      (q, s3) = maybe (1, s2) id (pick [1, 1, 1, 1, 2, 2, 3, 4, 5, 10] s2)
  in if simple then (fromIntegral (round (v * q) :: Int) / q, s3) else (v, s3)

-- | Odds offered, and whether the value was the true one.
offers :: [(Double, Bool)]
offers = concat [ trial k noise | k <- [1 .. 250], noise <- [0.06, 0.3] ]
  where
    trial k noise =
      let (a, s1) = constant (mkSeed (k * 7 + 1))
          (b, s2) = constant s1
          (c, s3) = nextRange (-3) 3 s2
          ds = sample 75 noise (law a b c) s3
          right m = any (\t -> abs (t - siTo m) < 1.0e-9) [a, b]
      in maybe [] (\r -> [(siOdds m, right m) | m <- crSimplifications r, siTo m /= 0])
           (analyseConstants ds (law (a + 0.01) (b - 0.02) (c + 0.02)))

-- | How often the 95% interval holds the true constant.
coverage :: Double
coverage = share [ esLow e <= t && t <= esHigh e
                 | k <- [1 .. 200], Just r <- [analyseConstants (sample 40 0.5 truth (mkSeed (900 + k))) (law 1.4 (-2.2) 0.9)]
                 , (e, t) <- zip (crEstimates r) [1.37, -2.11, 0.83] ]
  where truth = law 1.37 (-2.11) 0.83

share :: [Bool] -> Double
share bs = fromIntegral (length (filter id bs)) / fromIntegral (max 1 (length bs))

tests :: [(String, Bool)]
tests =
  [ ("a 95% interval holds the truth about 95% of the time", coverage > 0.92 && coverage < 0.98)
  -- Over 8000 trials: 76% right at odds of 3 to 9 (which promise 75 to 90%),
  -- 93% above 9. The bounds leave room for the smaller sample here.
  , ("odds of 3 to 9 are right about 3 times in 4",
      length low > 50 && share low >= 0.68)
  , ("odds above 9 are right at least 9 times in 10", length high > 50 && share high >= 0.9)
  , ("noise of a known law is tidied away",
      fmap crSimplest (analyseConstants (sample 80 0.05 (law 3 2 0) (mkSeed 4)) (law 2.98 2.03 0.02))
        == Just (Add (Mul (Const 3) (Mul (Var "x") (Var "x"))) (Mul (Const 2) (Sin (Var "y")))))
  , ("an arbitrary constant is left alone",
      case analyseConstants (sample 80 0.05 (law 3.137 2 0) (mkSeed 4)) (law 3.1 2.03 0.02) of
        Just r  -> 3.137 `notElem` map siTo (crSimplifications r)
                     && all ((/= 3) . siTo) (crSimplifications r)
        Nothing -> False)
  , ("constants that make up for each other are reported as undetermined",
      case analyseConstants (sample 80 0.05 (Mul (Const 3) (Var "x")) (mkSeed 4))
             (Mul (Const 1.7) (Mul (Const 1.8) (Var "x"))) of
        Just r  -> map esError (crEstimates r) == [Nothing, Nothing]
        Nothing -> False)
  , ("no answer for an exact fit",
      analyseConstants (sample 80 0 (law 3.1 2 0.3) (mkSeed 4)) (law 3.1 2 0.3) == Nothing)
  , ("nor with too few rows",
      analyseConstants (sample 9 0.1 (law 3.1 2.2 0.3) (mkSeed 4)) (law 3.1 2.2 0.3) == Nothing)
  ]
  where
    low = [r | (o, r) <- offers, o < 9]
    high = [r | (o, r) <- offers, o >= 9]
