-- | The 100 equations of the Feynman set, in two halves. Rows 1 to 50 were the
-- blind test for version 3; rows 51 to 100, further down, are the test for the
-- comparison with other systems.
--
-- __Written down on 2026-12-25, before any version 3 change to the engine
-- existed, and not to be run on it until the engine is frozen.__ Every other
-- suite here has by now influenced a design decision.
--
-- The rule for inclusion was fixed so that nothing could be picked: rows 1 to
-- 50 of Table IV of Udrescu and Tegmark (2020), arXiv:1905.11481, in the
-- paper's order. That includes equations this language has no word for (two
-- need an arcsine) and some that are a single product.
--
-- Sampling is this package's, not the paper's: 100 points where they had up to
-- a million, uniform on 1 to 5 as in the paper. The paper narrows the range
-- \"for certain equations\" to keep them defined but does not say how in its
-- text. The choices made here are the comments that start with @Range@. So
-- scores are __not comparable with published ones__.
module TypedGP.Feynman
  ( feynmanSuite
  , feynmanRest
  ) where

import TypedGP.Benchmark (NoiseModel (..), Problem (..))
import TypedGP.Expr (VarName)

-- | A problem with one range for all inputs. Where an equation needs an input
-- to stay below another, the truth divides that input by a stated number, so
-- that every column keeps the common range.
row :: String -> String -> [VarName] -> ([Double] -> Double) -> Problem
row name formula vars f = Problem
  { probName = "feynman-" ++ name
  , probFamily = "feynman"
  , probFormula = formula
  , probVariables = vars
  , probRelevant = vars
  , probTruth = \env -> f [maybe 0 id (lookup v env) | v <- vars]
  , probDomain = (1, 5)
  , probExtrapolation = (5, 8)
  , probNoise = Noiseless
  }

narrow :: (Double, Double) -> (Double, Double) -> Problem -> Problem
narrow inside beyond p = p { probDomain = inside, probExtrapolation = beyond }

f1 :: (Double -> Double) -> [Double] -> Double
f1 f vs = case vs of { [a] -> f a; _ -> 0 }

f2 :: (Double -> Double -> Double) -> [Double] -> Double
f2 f vs = case vs of { [a, b] -> f a b; _ -> 0 }

f3 :: (Double -> Double -> Double -> Double) -> [Double] -> Double
f3 f vs = case vs of { [a, b, c] -> f a b c; _ -> 0 }

f4 :: (Double -> Double -> Double -> Double -> Double) -> [Double] -> Double
f4 f vs = case vs of { [a, b, c, d] -> f a b c d; _ -> 0 }

f5 :: (Double -> Double -> Double -> Double -> Double -> Double) -> [Double] -> Double
f5 f vs = case vs of { [a, b, c, d, e] -> f a b c d e; _ -> 0 }

f6 :: (Double -> Double -> Double -> Double -> Double -> Double -> Double) -> [Double] -> Double
f6 f vs = case vs of { [a, b, c, d, e, g] -> f a b c d e g; _ -> 0 }

feynmanSuite :: [Problem]
feynmanSuite =
  [ row "I.6.20a" "exp(-t^2/2)/sqrt(2 pi)" ["t"] (f1 (\t -> exp (-(t * t) / 2) / sqrt (2 * pi)))
  , row "I.6.20" "exp(-t^2/(2 s^2))/(sqrt(2 pi) s)" ["t", "s"]
      (f2 (\t s -> exp (-(t * t) / (2 * s * s)) / (sqrt (2 * pi) * s)))
  , row "I.6.20b" "exp(-(t-u)^2/(2 s^2))/(sqrt(2 pi) s)" ["t", "u", "s"]
      (f3 (\t u s -> exp (-((t - u) * (t - u)) / (2 * s * s)) / (sqrt (2 * pi) * s)))
  , row "I.8.14" "sqrt((x2-x1)^2 + (y2-y1)^2)" ["x1", "x2", "y1", "y2"]
      (f4 (\a b c d -> sqrt ((b - a) * (b - a) + (d - c) * (d - c))))
  -- Range 1 to 2 for every column, and the second point is its column plus 2,
  -- so the two never meet.
  , narrow (1, 2) (2, 3) $
    row "I.9.18" "G m1 m2 / ((x2 - x1 + 2)^2 + (y2 - y1 + 2)^2 + (z2 - z1 + 2)^2)"
      ["m1", "m2", "G", "x1", "x2", "y1", "y2", "z1", "z2"]
      (\vs -> case vs of
          [m1, m2, g, x1, x2, y1, y2, z1, z2] ->
            let sq u = (u + 2) * (u + 2)
            in g * m1 * m2 / (sq (x2 - x1) + sq (y2 - y1) + sq (z2 - z1))
          _ -> 0)
  -- Range: v is its column divided by 6, c is at least 1.
  , row "I.10.7" "m / sqrt(1 - (v/6)^2/c^2)" ["m", "v", "c"]
      (f3 (\m v c -> m / sqrt (1 - v * v / (36 * c * c))))
  , row "I.11.19" "x1 y1 + x2 y2 + x3 y3" ["x1", "x2", "x3", "y1", "y2", "y3"]
      (f6 (\a b c d e g -> a * d + b * e + c * g))
  , row "I.12.1" "mu n" ["mu", "n"] (f2 (*))
  , row "I.12.2" "q1 q2 / (4 pi eps r^2)" ["q1", "q2", "eps", "r"]
      (f4 (\a b e r -> a * b / (4 * pi * e * r * r)))
  , row "I.12.4" "q1 / (4 pi eps r^2)" ["q1", "eps", "r"] (f3 (\q e r -> q / (4 * pi * e * r * r)))
  , row "I.12.5" "q2 ef" ["q2", "ef"] (f2 (*))
  , row "I.12.11" "q (ef + b v sin(t))" ["q", "ef", "b", "v", "t"]
      (f5 (\q e b v t -> q * (e + b * v * sin t)))
  , row "I.13.4" "m (v^2 + u^2 + w^2) / 2" ["m", "v", "u", "w"]
      (f4 (\m v u w -> 0.5 * m * (v * v + u * u + w * w)))
  , row "I.13.12" "G m1 m2 (1/r2 - 1/r1)" ["m1", "m2", "r1", "r2", "G"]
      (f5 (\m1 m2 r1 r2 g -> g * m1 * m2 * (1 / r2 - 1 / r1)))
  , row "I.14.3" "m g z" ["m", "g", "z"] (f3 (\m g z -> m * g * z))
  , row "I.14.4" "k x^2 / 2" ["k", "x"] (f2 (\k x -> 0.5 * k * x * x))
  , row "I.15.3x" "(x - (u/6) t) / sqrt(1 - (u/6)^2/c^2)" ["x", "u", "c", "t"]
      (f4 (\x u c t -> (x - u / 6 * t) / sqrt (1 - u * u / (36 * c * c))))
  , row "I.15.3t" "(t - (u/6) x/c^2) / sqrt(1 - (u/6)^2/c^2)" ["x", "c", "u", "t"]
      (f4 (\x c u t -> (t - u / 6 * x / (c * c)) / sqrt (1 - u * u / (36 * c * c))))
  , row "I.15.10" "m (v/6) / sqrt(1 - (v/6)^2/c^2)" ["m", "v", "c"]
      (f3 (\m v c -> m * v / 6 / sqrt (1 - v * v / (36 * c * c))))
  , row "I.16.6" "(u + v) / (1 + u v/c^2)" ["c", "v", "u"] (f3 (\c v u -> (u + v) / (1 + u * v / (c * c))))
  , row "I.18.4" "(m1 r1 + m2 r2) / (m1 + m2)" ["m1", "m2", "r1", "r2"]
      (f4 (\a b r s -> (a * r + b * s) / (a + b)))
  , row "I.18.12" "r f sin(t)" ["r", "f", "t"] (f3 (\r f t -> r * f * sin t))
  , row "I.18.16" "m r v sin(t)" ["m", "r", "v", "t"] (f4 (\m r v t -> m * r * v * sin t))
  , row "I.24.6" "m (w^2 + w0^2) x^2 / 4" ["m", "w", "w0", "x"]
      (f4 (\m w w0 x -> 0.25 * m * (w * w + w0 * w0) * x * x))
  , row "I.25.13" "q / c" ["q", "c"] (f2 (/))
  -- Range 0.1 to 0.9 for the refractive ratio and the angle.
  , narrow (0.1, 0.9) (0.9, 1.1) $
    row "I.26.2" "arcsin(n sin(t))" ["n", "t"] (f2 (\n t -> asin (n * sin t)))
  , row "I.27.6" "1 / (1/d1 + n/d2)" ["d1", "d2", "n"] (f3 (\a b n -> 1 / (1 / a + n / b)))
  , row "I.29.4" "w / c" ["w", "c"] (f2 (/))
  , row "I.29.16" "sqrt(x1^2 + x2^2 - 2 x1 x2 cos(t1 - t2))" ["x1", "x2", "t1", "t2"]
      (f4 (\a b t u -> sqrt (a * a + b * b - 2 * a * b * cos (t - u))))
  , row "I.30.3" "i0 sin(n t/2)^2 / sin(t/2)^2" ["i0", "t", "n"]
      (f3 (\i t n -> let r = sin (n * t / 2) / sin (t / 2) in i * r * r))
  -- Range: the wavelength is its column divided by 6.
  , row "I.30.5" "arcsin(l / (6 n d))" ["l", "d", "n"] (f3 (\l d n -> asin (l / (6 * n * d))))
  , row "I.32.5" "q^2 a^2 / (6 pi eps c^3)" ["q", "a", "eps", "c"]
      (f4 (\q a e c -> q * q * a * a / (6 * pi * e * c * c * c)))
  -- Range: the second frequency is its column plus 5, so they never meet.
  , row "I.32.17" "eps c ef^2/2 (8 pi r^2/3) w^4/(w^2 - (w0+5)^2)^2" ["eps", "c", "ef", "r", "w", "w0"]
      (f6 (\e c f r w w0 ->
            let gap = w * w - (w0 + 5) * (w0 + 5)
            in 0.5 * e * c * f * f * (8 * pi * r * r / 3) * (w * w * w * w / (gap * gap))))
  , row "I.34.8" "q v b / p" ["q", "v", "b", "p"] (f4 (\q v b p -> q * v * b / p))
  , row "I.34.10" "w / (1 - v/(6 c))" ["c", "v", "w"] (f3 (\c v w -> w / (1 - v / (6 * c))))
  , row "I.34.14" "(1 + v/(6c)) / sqrt(1 - (v/(6c))^2) w" ["c", "v", "w"]
      (f3 (\c v w -> let b = v / (6 * c) in (1 + b) / sqrt (1 - b * b) * w))
  , row "I.34.27" "h w" ["h", "w"] (f2 (*))
  , row "I.37.4" "i1 + i2 + 2 sqrt(i1 i2) cos(d)" ["i1", "i2", "d"]
      (f3 (\a b d -> a + b + 2 * sqrt (a * b) * cos d))
  , row "I.38.12" "4 pi eps h^2 / (m q^2)" ["m", "q", "h", "eps"]
      (f4 (\m q h e -> 4 * pi * e * h * h / (m * q * q)))
  , row "I.39.10" "3 pf v / 2" ["pf", "v"] (f2 (\p v -> 1.5 * p * v))
  -- Range 2 to 5 here and in I.43.43, to keep gamma - 1 away from zero.
  , narrow (2, 5) (5, 8) $
    row "I.39.11" "pf v / (g - 1)" ["g", "pf", "v"] (f3 (\g p v -> p * v / (g - 1)))
  , row "I.39.22" "n k t / v" ["n", "t", "v", "k"] (f4 (\n t v k -> n * k * t / v))
  , row "I.40.1" "n0 exp(-m g x / (k t))" ["n0", "m", "x", "t", "g", "k"]
      (f6 (\n m x t g k -> n * exp (-(m * g * x) / (k * t))))
  , row "I.41.16" "h w^3 / (pi^2 c^2 (exp(h w/(k t)) - 1))" ["w", "t", "h", "c", "k"]
      (f5 (\w t h c k -> h * w * w * w / (pi * pi * c * c * (exp (h * w / (k * t)) - 1))))
  , row "I.43.16" "mu q ve / d" ["mu", "q", "ve", "d"] (f4 (\m q v d -> m * q * v / d))
  , row "I.43.31" "mob k t" ["mob", "t", "k"] (f3 (\m t k -> m * k * t))
  , narrow (2, 5) (5, 8) $
    row "I.43.43" "k v / (a (g - 1))" ["g", "k", "a", "v"] (f4 (\g k a v -> k * v / (a * (g - 1))))
  , row "I.44.4" "n k t log(v2/v1)" ["n", "k", "t", "v1", "v2"]
      (f5 (\n k t a b -> n * k * t * log (b / a)))
  , row "I.47.23" "sqrt(g p / rho)" ["g", "p", "rho"] (f3 (\g p r -> sqrt (g * p / r)))
  , row "I.48.20" "m c^2 / sqrt(1 - (v/6)^2/c^2)" ["m", "v", "c"]
      (f3 (\m v c -> m * c * c / sqrt (1 - v * v / (36 * c * c))))
  ]

-- | Rows 51 to 100 of the same table, in the paper's order: the test for the
-- comparison with other systems (version 4, phase 8).
--
-- __Written down on 2026-12-27, after the engine was frozen, and before any
-- system had been run on it.__ The rule is the same as above, so again nothing
-- was picked. Every column that the paper writes as h-bar is called @h@. The
-- ranges changed to keep an equation defined are the comments that start with
-- @Range@.
feynmanRest :: [Problem]
feynmanRest =
  [ row "I.50.26" "x1 (cos(w t) + a cos(w t)^2)" ["x1", "w", "t", "a"]
      (f4 (\x w t a -> x * (cos (w * t) + a * cos (w * t) * cos (w * t))))
  , row "II.2.42" "k (t2 - t1) a / d" ["k", "t1", "t2", "a", "d"]
      (f5 (\k t u a d -> k * (u - t) * a / d))
  , row "II.3.24" "p / (4 pi r^2)" ["p", "r"] (f2 (\p r -> p / (4 * pi * r * r)))
  , row "II.4.23" "q / (4 pi eps r)" ["q", "eps", "r"] (f3 (\q e r -> q / (4 * pi * e * r)))
  , row "II.6.11" "pd cos(t) / (4 pi eps r^2)" ["eps", "pd", "t", "r"]
      (f4 (\e p t r -> p * cos t / (4 * pi * e * r * r)))
  , row "II.6.15a" "3 pd z sqrt(x^2 + y^2) / (4 pi eps r^5)" ["eps", "pd", "r", "x", "y", "z"]
      (f6 (\e p r x y z -> 3 * p * z * sqrt (x * x + y * y) / (4 * pi * e * r * r * r * r * r)))
  , row "II.6.15b" "3 pd cos(t) sin(t) / (4 pi eps r^3)" ["eps", "pd", "t", "r"]
      (f4 (\e p t r -> 3 * p * cos t * sin t / (4 * pi * e * r * r * r)))
  , row "II.8.7" "3 q^2 / (20 pi eps d)" ["q", "eps", "d"] (f3 (\q e d -> 3 * q * q / (20 * pi * e * d)))
  , row "II.8.31" "eps ef^2 / 2" ["eps", "ef"] (f2 (\e f -> 0.5 * e * f * f))
  , row "II.10.9" "s / (eps (1 + chi))" ["s", "eps", "chi"] (f3 (\s e c -> s / (e * (1 + c))))
  -- Range: the first frequency is its column plus 5, so the two never meet.
  , row "II.11.3" "q ef / (m ((w0+5)^2 - w^2))" ["q", "ef", "m", "w0", "w"]
      (f5 (\q e m a w -> q * e / (m * ((a + 5) * (a + 5) - w * w))))
  , row "II.11.17" "n0 (1 + pd ef cos(t) / (k tm))" ["n0", "k", "tm", "t", "pd", "ef"]
      (f6 (\n k u t p e -> n * (1 + p * e * cos t / (k * u))))
  , row "II.11.20" "n pd^2 ef / (3 k t)" ["n", "pd", "ef", "k", "t"]
      (f5 (\n p e k t -> n * p * p * e / (3 * k * t)))
  -- Range 0.1 to 1 here and in the next row, so that n a stays below 3.
  , narrow (0.1, 1) (1, 1.5) $
    row "II.11.27" "n a eps ef / (1 - n a/3)" ["n", "a", "eps", "ef"]
      (f4 (\n a e f -> n * a * e * f / (1 - n * a / 3)))
  , narrow (0.1, 1) (1, 1.5) $
    row "II.11.28" "1 + n a / (1 - n a/3)" ["n", "a"] (f2 (\n a -> 1 + n * a / (1 - n * a / 3)))
  , row "II.13.17" "i / (2 pi eps c^2 r)" ["eps", "c", "i", "r"]
      (f4 (\e c i r -> i / (2 * pi * e * c * c * r)))
  -- Range: the speed is its column divided by 6, here and in II.13.34.
  , row "II.13.23" "p / sqrt(1 - (v/6)^2/c^2)" ["p", "v", "c"]
      (f3 (\p v c -> p / sqrt (1 - v * v / (36 * c * c))))
  , row "II.13.34" "p (v/6) / sqrt(1 - (v/6)^2/c^2)" ["p", "v", "c"]
      (f3 (\p v c -> p * v / 6 / sqrt (1 - v * v / (36 * c * c))))
  , row "II.15.4" "-(m b cos(t))" ["m", "b", "t"] (f3 (\m b t -> negate (m * b * cos t)))
  , row "II.15.5" "-(pd ef cos(t))" ["pd", "ef", "t"] (f3 (\p e t -> negate (p * e * cos t)))
  -- Range: the speed is its column divided by 6.
  , row "II.21.32" "q / (4 pi eps r (1 - v/(6 c)))" ["q", "eps", "r", "v", "c"]
      (f5 (\q e r v c -> q / (4 * pi * e * r * (1 - v / (6 * c)))))
  -- Range 3 to 5, and the frequency is twice its column, so the root is real.
  , narrow (3, 5) (5, 8) $
    row "II.24.17" "sqrt((2 w)^2/c^2 - pi^2/d^2)" ["w", "c", "d"]
      (f3 (\w c d -> sqrt (4 * w * w / (c * c) - pi * pi / (d * d))))
  , row "II.27.16" "eps c ef^2" ["eps", "c", "ef"] (f3 (\e c f -> e * c * f * f))
  , row "II.27.18" "eps ef^2" ["eps", "ef"] (f2 (\e f -> e * f * f))
  , row "II.34.2a" "q v / (2 pi r)" ["q", "v", "r"] (f3 (\q v r -> q * v / (2 * pi * r)))
  , row "II.34.2" "q v r / 2" ["q", "v", "r"] (f3 (\q v r -> 0.5 * q * v * r))
  , row "II.34.11" "g q b / (2 m)" ["g", "q", "b", "m"] (f4 (\g q b m -> g * q * b / (2 * m)))
  , row "II.34.29a" "q h / (4 pi m)" ["q", "h", "m"] (f3 (\q h m -> q * h / (4 * pi * m)))
  , row "II.34.29b" "g mu b jz / h" ["g", "mu", "b", "jz", "h"] (f5 (\g m b j h -> g * m * b * j / h))
  , row "II.35.18" "n0 / (exp(m b/(k t)) + exp(-m b/(k t)))" ["n0", "k", "t", "m", "b"]
      (f5 (\n k t m b -> let u = m * b / (k * t) in n / (exp u + exp (negate u))))
  , row "II.35.21" "n mu tanh(mu b/(k t))" ["n", "mu", "b", "k", "t"]
      (f5 (\n m b k t -> n * m * tanh (m * b / (k * t))))
  , row "II.36.38" "mu b/(k t) + mu a m/(eps c^2 k t)" ["mu", "b", "k", "t", "a", "eps", "c", "m"]
      (\vs -> case vs of
          [u, b, k, t, a, e, c, m] -> u * b / (k * t) + u * a * m / (e * c * c * k * t)
          _ -> 0)
  , row "II.37.1" "mu (1 + chi) b" ["mu", "chi", "b"] (f3 (\m c b -> m * (1 + c) * b))
  , row "II.38.3" "y a x / d" ["y", "a", "x", "d"] (f4 (\y a x d -> y * a * x / d))
  , row "II.38.14" "y / (2 (1 + s))" ["y", "s"] (f2 (\y s -> y / (2 * (1 + s))))
  , row "III.4.32" "1 / (exp(h w/(k t)) - 1)" ["h", "w", "k", "t"]
      (f4 (\h w k t -> 1 / (exp (h * w / (k * t)) - 1)))
  , row "III.4.33" "h w / (exp(h w/(k t)) - 1)" ["h", "w", "k", "t"]
      (f4 (\h w k t -> h * w / (exp (h * w / (k * t)) - 1)))
  , row "III.7.38" "2 mu b / h" ["mu", "b", "h"] (f3 (\m b h -> 2 * m * b / h))
  , row "III.8.54" "sin(e t/h)^2" ["e", "t", "h"] (f3 (\e t h -> sin (e * t / h) * sin (e * t / h)))
  , row "III.9.52" "pd ef t/h sin((w - w0) t/2)^2 / ((w - w0) t/2)^2" ["pd", "ef", "t", "h", "w", "w0"]
      (f6 (\p e t h w w0 -> let u = (w - w0) * t / 2 in p * e * t / h * (sin u / u) * (sin u / u)))
  , row "III.10.19" "mu sqrt(bx^2 + by^2 + bz^2)" ["mu", "bx", "by", "bz"]
      (f4 (\m a b c -> m * sqrt (a * a + b * b + c * c)))
  , row "III.12.43" "n h" ["n", "h"] (f2 (*))
  , row "III.13.18" "2 e d^2 k / h" ["e", "d", "k", "h"] (f4 (\e d k h -> 2 * e * d * d * k / h))
  , row "III.14.14" "i0 (exp(q v/(k t)) - 1)" ["i0", "q", "v", "k", "t"]
      (f5 (\i q v k t -> i * (exp (q * v / (k * t)) - 1)))
  , row "III.15.12" "2 u (1 - cos(k d))" ["u", "k", "d"] (f3 (\u k d -> 2 * u * (1 - cos (k * d))))
  , row "III.15.14" "h^2 / (2 e d^2)" ["h", "e", "d"] (f3 (\h e d -> h * h / (2 * e * d * d)))
  , row "III.15.27" "2 pi a / (n d)" ["a", "n", "d"] (f3 (\a n d -> 2 * pi * a / (n * d)))
  , row "III.17.37" "b (1 + a cos(t))" ["b", "a", "t"] (f3 (\b a t -> b * (1 + a * cos t)))
  , row "III.19.51" "-(m q^4 / (2 (4 pi eps)^2 h^2 n^2))" ["m", "q", "h", "n", "eps"]
      (f5 (\m q h n e -> negate (m * q * q * q * q / (2 * (4 * pi * e) * (4 * pi * e) * h * h * n * n))))
  , row "III.21.20" "-(p q a / m)" ["p", "q", "a", "m"] (f4 (\p q a m -> negate (p * q * a / m)))
  ]
