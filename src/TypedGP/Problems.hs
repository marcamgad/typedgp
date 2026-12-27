-- | The extended benchmark: 28 problems the core suite says nothing about.
--
-- __Written before any version 2 setting was chosen, and not used to choose
-- one.__ The core suite is where the engine is tuned; this one is where it
-- is examined. Keep it that way: a problem that has influenced a default
-- belongs in "TypedGP.Benchmark", not here.
--
-- Sources: Nguyen (Uy et al. 2011), Keijzer (2003), Pagie and Hogeweg
-- (1997), and formulas in the style of the Feynman set (Udrescu and Tegmark
-- 2020). Sampling follows this package's protocol, 100 random points, not
-- the original papers', so scores here are __not comparable with published
-- ones__; only with other runs of this program.
module TypedGP.Problems
  ( extendedSuite
  , livermoreSuite
  ) where

import TypedGP.Benchmark (NoiseModel (..), Problem (..))
import TypedGP.Eval (Env)
import TypedGP.Expr (VarName)

-- | Problems over named variables, all relevant.
problem :: String -> String -> String -> [VarName] -> (Double, Double) -> (Double, Double) -> ([Double] -> Double) -> Problem
problem family name formula vars domain beyond f = Problem
  { probName = name
  , probFamily = family
  , probFormula = formula
  , probVariables = vars
  , probRelevant = vars
  , probTruth = f . valuesOf vars
  , probDomain = domain
  , probExtrapolation = beyond
  , probNoise = Noiseless
  }

valuesOf :: [VarName] -> Env -> [Double]
valuesOf vars env = [maybe 0 id (lookup v env) | v <- vars]

one :: (Double -> Double) -> [Double] -> Double
one f vs = case vs of { (a : _) -> f a; _ -> 0 }

two :: (Double -> Double -> Double) -> [Double] -> Double
two f vs = case vs of { (a : b : _) -> f a b; _ -> 0 }

three :: (Double -> Double -> Double -> Double) -> [Double] -> Double
three f vs = case vs of { (a : b : c : _) -> f a b c; _ -> 0 }

four :: (Double -> Double -> Double -> Double -> Double) -> [Double] -> Double
four f vs = case vs of { (a : b : c : d : _) -> f a b c d; _ -> 0 }

-- | The 22 Livermore problems (Mundhenk et al. 2021), a published list.
--
-- Added after the extended suite had exposed a weakness and before the fix
-- for it was run on anything, so that the fix could be judged on problems
-- that had no part in it. Domains follow the paper except where a function is
-- steep enough there that a normalised error would only measure one end.
livermoreSuite :: [Problem]
livermoreSuite =
  [ single 1 "1/3 + x + sin(x^2)" (-3, 3) (3, 5) (\x -> 1 / 3 + x + sin (x * x))
  , single 2 "sin(x^2) cos(x) - 2" (-1, 1) (-2, 2) (\x -> sin (x * x) * cos x - 2)
  , single 3 "sin(x^3) cos(x^2) - 1" (-1, 1) (-2, 2) (\x -> sin (x * x * x) * cos (x * x) - 1)
  , single 4 "log(x+1) + log(x^2+1) + log(x)" (0.05, 2) (2, 4)
      (\x -> log (x + 1) + log (x * x + 1) + log x)
  , double 5 "x^4 - x^3 + x^2 - y" (0, 1) (1, 2) (\x y -> x^four' - x^three' + x * x - y)
  , single 6 "4x^4 + 3x^3 + 2x^2 + x" (-1, 1) (-2, 2)
      (\x -> x * (1 + x * (2 + x * (3 + 4 * x))))
  , single 7 "sinh(x)" (-1, 1) (-2, 2) sinh
  , single 8 "cosh(x)" (-1, 1) (-2, 2) cosh
  , single 9 "x + x^2 + x^3 + x^4 + x^5 + x^6 + x^7 + x^8 + x^9" (-1, 1) (-1.5, 1.5) (powers 9)
  , double 10 "6 sin(x) cos(y)" (0, 1) (1, 2) (\x y -> 6 * sin x * cos y)
  , double 11 "x^2 y^2 / (x + y)" (0.1, 1) (1, 2) (\x y -> x * x * y * y / (x + y))
  , double 12 "x^5 / y^3" (0.5, 1.5) (1.5, 2.5) (\x y -> x^five / y^three')
  , single 13 "x^(1/3)" (0, 4) (4, 8) (** (1 / 3))
  , single 14 "x^3 + x^2 + x + sin(x) + sin(x^2)" (-1, 1) (-2, 2)
      (\x -> powers 3 x + sin x + sin (x * x))
  , single 15 "x^(1/5)" (0, 4) (4, 8) (** (1 / 5))
  , single 16 "x^(2/5)" (0, 4) (4, 8) (** (2 / 5))
  , double 17 "4 sin(x) cos(y)" (0, 1) (1, 2) (\x y -> 4 * sin x * cos y)
  , single 18 "sin(x^2) cos(x) - 5" (-1, 1) (-2, 2) (\x -> sin (x * x) * cos x - 5)
  , single 19 "x^5 + x^4 + x^2 + x" (-1, 1) (-2, 2) (\x -> x^five + x^four' + x * x + x)
  , single 20 "exp(-x^2)" (-1, 1) (-2, 2) (\x -> exp (negate (x * x)))
  , single 21 "x + x^2 + x^3 + x^4 + x^5 + x^6 + x^7 + x^8" (-1, 1) (-1.5, 1.5) (powers 8)
  , single 22 "exp(-0.5 x^2)" (-1, 1) (-2, 2) (\x -> exp (-0.5 * x * x))
  ]
  where
    single :: Int -> String -> (Double, Double) -> (Double, Double) -> (Double -> Double) -> Problem
    single k formula inside beyond f = problem "livermore" (label k) formula ["x"] inside beyond (one f)
    double :: Int -> String -> (Double, Double) -> (Double, Double) -> (Double -> Double -> Double) -> Problem
    double k formula inside beyond f = problem "livermore" (label k) formula ["x", "y"] inside beyond (two f)
    label k = "livermore-" ++ show k
    powers :: Int -> Double -> Double
    powers k x = sum [x ^ i | i <- [1 .. k]]
    three', four', five :: Int
    three' = 3
    four' = 4
    five = 5

extendedSuite :: [Problem]
extendedSuite =
  -- Polynomials of rising degree.
  [ problem "nguyen" "nguyen-1" "x^3 + x^2 + x" ["x"] (-1, 1) (-2, 2)
      (one (\x -> x*x*x + x*x + x))
  , problem "nguyen" "nguyen-4" "x^6 + x^5 + x^4 + x^3 + x^2 + x" ["x"] (-1, 1) (-2, 2)
      (one (\x -> x * (1 + x * (1 + x * (1 + x * (1 + x * (1 + x)))))))
  , problem "nguyen" "nguyen-5" "sin(x^2) cos(x) - 1" ["x"] (-1, 1) (-2, 2)
      (one (\x -> sin (x * x) * cos x - 1))
  , problem "nguyen" "nguyen-6" "sin(x) + sin(x + x^2)" ["x"] (-1, 1) (-2, 2)
      (one (\x -> sin x + sin (x + x * x)))
  , problem "nguyen" "nguyen-7" "log(x + 1) + log(x^2 + 1)" ["x"] (0, 2) (2, 4)
      (one (\x -> log (x + 1) + log (x * x + 1)))
  , problem "nguyen" "nguyen-9" "sin(x) + sin(y^2)" ["x", "y"] (0, 1) (1, 2)
      (two (\x y -> sin x + sin (y * y)))
  , problem "nguyen" "nguyen-10" "2 sin(x) cos(y)" ["x", "y"] (0, 1) (1, 2)
      (two (\x y -> 2 * sin x * cos y))
  , problem "nguyen" "nguyen-12" "x^4 - x^3 + y^2/2 - y" ["x", "y"] (0, 1) (1, 2)
      (two (\x y -> x*x*x*x - x*x*x + 0.5*y*y - y))
  , problem "keijzer" "keijzer-4" "x^3 exp(-x) cos(x) sin(x) (sin(x)^2 cos(x) - 1)" ["x"]
      (0, 10) (10, 14)
      (one (\x -> x*x*x * exp (negate x) * cos x * sin x * (sin x * sin x * cos x - 1)))
  , problem "keijzer" "keijzer-11" "x y + sin((x - 1)(y - 1))" ["x", "y"] (-3, 3) (-5, 5)
      (two (\x y -> x * y + sin ((x - 1) * (y - 1))))
  , problem "keijzer" "keijzer-14" "8 / (2 + x^2 + y^2)" ["x", "y"] (-3, 3) (-6, 6)
      (two (\x y -> 8 / (2 + x * x + y * y)))
  , problem "pagie" "pagie-1" "1 / (1 + x^-4) + 1 / (1 + y^-4)" ["x", "y"] (0.2, 5) (5, 8)
      (two (\x y -> 1 / (1 + 1 / (x*x*x*x)) + 1 / (1 + 1 / (y*y*y*y))))

  -- Physical laws.
  , problem "physics" "gravitation" "6.674 m1 m2 / r^2" ["m1", "m2", "r"] (1, 5) (5, 8)
      (three (\a b r -> 6.674 * a * b / (r * r)))
  , problem "physics" "kinetic" "m (u^2 + v^2 + w^2) / 2" ["m", "u", "v", "w"] (1, 5) (5, 8)
      (four (\m u v w -> 0.5 * m * (u * u + v * v + w * w)))
  , problem "physics" "gaussian" "exp(-(x - m)^2 / (2 s^2)) / (sqrt(2 pi) s)" ["x", "m", "s"] (1, 3) (3, 4)
      (three (\x m s -> exp (negate ((x - m) * (x - m)) / (2 * s * s)) / (sqrt (2 * pi) * s)))
  , problem "physics" "relativity" "m / sqrt(1 - v^2)" ["m", "v"] (0.1, 0.95) (0.95, 0.99)
      (two (\m v -> m / sqrt (1 - v * v)))
  , problem "physics" "lens" "1 / (1/a + n/b)" ["a", "b", "n"] (1, 5) (5, 8)
      (three (\a b n -> 1 / (1 / a + n / b)))
  , problem "physics" "ideal-gas" "8.314 n T / V" ["n", "T", "V"] (1, 5) (5, 8)
      (three (\n t v -> 8.314 * n * t / v))
  , problem "physics" "damped" "3 exp(-0.4t) cos(2.5t)" ["t"] (0, 8) (8, 12)
      (one (\t -> 3 * exp (-0.4 * t) * cos (2.5 * t)))
  , problem "physics" "planck" "x^3 / (exp(x) - 1)" ["x"] (0.5, 10) (10, 15)
      (one (\x -> x * x * x / (exp x - 1)))
  , problem "physics" "michaelis" "5 s / (2 (1 + i/3) + s)" ["s", "i"] (0.1, 6) (6, 10)
      (two (\s i -> 5 * s / (2 * (1 + i / 3) + s)))

  -- Structure the core suite lacks.
  , problem "waves" "two-tone" "sin(2x) + 0.5 sin(7x)" ["x"] (-3, 3) (3, 6)
      (one (\x -> sin (2 * x) + 0.5 * sin (7 * x)))
  , problem "piecewise" "hinge" "max(0, x - 1)" ["x"] (-3, 5) (5, 10)
      (one (\x -> max 0 (x - 1)))
  , problem "piecewise" "step" "1 if x > 0.5, else 0" ["x"] (-3, 3) (-6, 6)
      (one (\x -> if x > 0.5 then 1 else 0))
  , problem "singular" "resonance" "1 / ((x - 2)^2 + 0.05)" ["x"] (0, 4) (4, 8)
      (one (\x -> 1 / ((x - 2) * (x - 2) + 0.05)))
  , (problem "wide" "ten-inputs" "3a b - 2c + d^2"
      ["a", "b", "c", "d", "e", "f", "g", "h", "k", "l"] (-2, 2) (-4, 4)
      (four (\a b c d -> 3 * a * b - 2 * c + d * d)))
      { probRelevant = ["a", "b", "c", "d"] }

  -- Units: the same difficulty at an inconvenient scale.
  , problem "units" "large-units" "2.0e6 x^2 + 5.0e6 x" ["x"] (-3, 3) (-6, 6)
      (one (\x -> 2.0e6 * x * x + 5.0e6 * x))
  , problem "units" "small-units" "3.0e-5 exp(0.7x)" ["x"] (-1, 3) (3, 6)
      (one (\x -> 3.0e-5 * exp (0.7 * x)))
  ]
