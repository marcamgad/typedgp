-- | Dynamical systems and fields with known laws, for measuring
-- "TypedGP.Dynamics" and "TypedGP.Fields".
--
-- Written down on 2026-12-25 before any was run. The first three were used
-- while building; the other six were run once afterwards. The last of them
-- cannot be written as a sum of the terms the method knows, on purpose.
module TypedGP.Systems
  ( System (..)
  , developmentSystems
  , testSystems
  , sampleSystem
    -- * Fields
  , FieldCase (..)
  , developmentFields
  , testFields
  , sampleField
  , fieldTimes
  , fieldPlaces
  ) where

import TypedGP.Dynamics (Equation (..), Series, mkSeries, simulate)
import TypedGP.Fields (Field (..), FieldTerm (..))
import TypedGP.Parse (parseFormula)
import TypedGP.Random (mkSeed, nextGaussian, nextRange)

data System = System
  { syName :: !String
  , syLaws :: ![(String, String)]
    -- ^ State and rate of change.
  , syStart :: ![Double]
  , syStep :: !Double
  , syConserved :: !(Maybe String)
    -- ^ A quantity that stays constant, if there is one this program can write.
  } deriving (Eq, Show)

developmentSystems, testSystems :: [System]
developmentSystems =
  [ System "predator-prey" [("x", "x - 0.5 x y"), ("y", "0.25 x y - 0.75 y")] [2, 1] 0.1 (Just "0.25 x - 0.75 log(x) + 0.5 y - log(y)")
  , System "oscillator" [("x", "v"), ("v", "-2 x")] [1, 0] 0.05 (Just "2 x^2 + v^2")
  , System "logistic" [("n", "0.8 n - 0.2 n^2")] [0.3] 0.1 Nothing
  ]
testSystems =
  [ System "van-der-pol" [("x", "y"), ("y", "1.5 y - x - 1.5 x^2 y")] [0.5, 0.5] 0.05 Nothing
  , System "pendulum" [("a", "w"), ("w", "-4 sin(a)")] [2, 0] 0.05 (Just "0.5 w^2 - 4 cos(a)")
  , System "duffing" [("x", "v"), ("v", "x - x^3")] [1.6, 0] 0.05 (Just "0.5 v^2 - 0.5 x^2 + 0.25 x x x x")
  , System "epidemic" [("s", "-1.2 s i"), ("i", "1.2 s i - 0.3 i")] [0.99, 0.01] 0.15 (Just "s + i - 0.25 log(s)")
  , System "tumbling" [("p", "0.5 q r"), ("q", "-0.8 p r"), ("r", "0.3 p q")] [1, 0.4, 1] 0.1 (Just "0.8 p^2 + 0.5 q^2")
  , System "saturation" [("s", "-2 s / (0.5 + s)")] [3] 0.02 Nothing
  ]

-- | Two hundred rows from a start near the usual one, with noise as a share of
-- each state's spread.
sampleSystem :: Double -> Int -> System -> Either String (Series, [Equation])
sampleSystem noise seed s = do
  rates <- mapM (parseFormula names . snd) (syLaws s)
  let laws = [ Equation n r [] | (n, r) <- zip names rates ]
      (start, s1) = through (\x g -> let (k, g1) = nextRange 0.9 1.1 g in (x * k, g1)) (syStart s) (mkSeed (fromIntegral seed * 104729 + 17))
      times = [ fromIntegral k * syStep s | k <- [0 .. 199 :: Int] ]
      path = simulate laws times start
      spreads = [ spreadOf [ x | (j, x) <- concatMap (zip [0 :: Int ..]) path, j == i ] | i <- [0 .. length names - 1] ]
      (noisy, _) = through (\row g -> through (\(x, d) h -> let (e, h1) = nextGaussian h in (x + noise * d * e, h1)) (zip row spreads) g) path s1
  series <- mkSeries ("t" : names) (zipWith (:) times noisy)
  Right (series, laws)
  where
    names = map fst (syLaws s)
    through f xs g0 = case xs of
      [] -> ([], g0)
      (x : rest) -> let { (y, g1) = f x g0; (ys, g2) = through f rest g1 } in (y : ys, g2)
    spreadOf xs = let n = fromIntegral (max 1 (length xs)); m = sum xs / n in sqrt (sum [ (x - m) * (x - m) | x <- xs ] / n)

-- | Fields with known equations. The first two were used while building; the
-- other four were run once afterwards. The last contains a term outside the
-- library, on purpose.
data FieldCase = FieldCase
  { fcName :: !String
  , fcLaw :: ![(Double, FieldTerm)]
  , fcValues :: Double -> [[Double]]
    -- ^ Rows of values on 'fieldTimes' and 'fieldPlaces', for a factor near 1
    -- that changes the start.
  }

fieldTimes, fieldPlaces :: [Double]
fieldTimes = [ fromIntegral i * 0.05 | i <- [0 .. 60 :: Int] ]
fieldPlaces = [ fromIntegral i * 0.2 | i <- [0 .. 100 :: Int] ]

developmentFields, testFields :: [FieldCase]
developmentFields =
  [ FieldCase "heat" [(0.5, FieldTerm 2 1)] (solved (\_ d2 u -> 0.5 * d2 u) waves)
  , FieldCase "drift" [(-1.5, FieldTerm 1 1), (0.3, FieldTerm 2 1)] (solved (\d1 d2 u -> 0.3 * d2 u - 1.5 * d1 u) waves)
  ]
testFields =
  [ FieldCase "burgers" [(-0.5, FieldTerm 1 2), (0.2, FieldTerm 2 1)] (solved (\d1 d2 u -> 0.2 * d2 u - 0.5 * d1 (map' (\v -> v * v) u)) waves)
  , FieldCase "fisher" [(1, FieldTerm 0 1), (-1, FieldTerm 0 2), (0.4, FieldTerm 2 1)]
      (solved (\_ d2 u -> 0.4 * d2 u + map' (\v -> v - v * v) u) (\k x -> 0.1 * k + 0.6 * exp (negate (sq (x - 6 * k))) + 0.3 * exp (negate (sq (x - 14)))))
  , FieldCase "korteweg-de-vries" [(-3, FieldTerm 1 2), (-1, FieldTerm 3 1)] (\k -> [ [ solitons k t x | x <- fieldPlaces ] | t <- fieldTimes ])
  , FieldCase "forced" [] (solved (\_ d2 u -> 0.3 * d2 u - map' (3 *) (map' sin (map' (2 *) u))) waves)
  ]
  where sq v = v * v

waves :: Double -> Double -> Double
waves k x = 1 + 0.8 * k * sin (2 * pi * x / 20) + 0.6 * sin (2 * pi * 2 * x / 20 + k) + 0.4 * k * cos (2 * pi * 3 * x / 20)

-- | Two waves of different height, one overtaking the other, in closed form.
solitons :: Double -> Double -> Double -> Double
solitons c t x = 2 * (f2 * f - f1 * f1) / (f * f)
  where
    (p, q) = (1.3 * c, 0.8)
    e1 = exp (p * (x - 5) - p * p * p * t)
    e2 = exp (q * (x - 9) - q * q * q * t)
    a = ((p - q) / (p + q)) * ((p - q) / (p + q))
    f = 1 + e1 + e2 + a * e1 * e2
    f1 = p * e1 + q * e2 + a * (p + q) * e1 * e2
    f2 = p * p * e1 + q * q * e2 + a * (p + q) * (p + q) * e1 * e2

newtype Ring = Ring [Double]

map' :: (Double -> Double) -> Ring -> Ring
map' f (Ring vs) = Ring (map f vs)

instance Num Ring where
  Ring a + Ring b = Ring (zipWith (+) a b)
  Ring a * Ring b = Ring (zipWith (*) a b)
  abs = map' abs
  signum = map' signum
  negate = map' negate
  fromInteger n = Ring (repeat (fromInteger n))
instance Fractional Ring where
  recip = map' recip
  fromRational r = Ring (repeat (fromRational r))

-- | A periodic field on 0 to 20, by fourth-order differences on the same grid
-- and small Runge-Kutta steps. Every other method would do; what matters is
-- that its error is far below the noise.
solved :: ((Ring -> Ring) -> (Ring -> Ring) -> Ring -> Ring) -> (Double -> Double -> Double) -> Double -> [[Double]]
solved rate start k = [ us ++ take 1 us | Ring us <- take (length fieldTimes) (iterate (advance (10 :: Int)) (Ring (map (start k) (take 100 fieldPlaces)))) ]
  where
    h = 0.2
    dt = 0.005
    shifted n (Ring vs) = let m = length vs; j = n `mod` max 1 m in Ring (drop j vs ++ take j vs)
    d1 u = (8 * (shifted 1 u - shifted (-1) u) - (shifted 2 u - shifted (-2) u)) / Ring (repeat (12 * h))
    d2 u = (16 * (shifted 1 u + shifted (-1) u) - (shifted 2 u + shifted (-2) u) - 30 * u) / Ring (repeat (12 * h * h))
    f = rate d1 d2
    advance 0 u = u
    advance n u =
      let k1 = f u
          k2 = f (u + step (dt / 2) k1)
          k3 = f (u + step (dt / 2) k2)
          k4 = f (u + step dt k3)
          Ring vs = u + step (dt / 6) (k1 + 2 * k2 + 2 * k3 + k4)
      in sum vs `seq` advance (n - 1) (Ring vs)
    step s = map' (s *)

-- | With noise as a share of the field's spread.
sampleField :: Double -> Int -> FieldCase -> Field
sampleField noise seed c = Field fieldTimes fieldPlaces (fst (rows clean s1))
  where
    (k, s1) = nextRange 0.9 1.1 (mkSeed (fromIntegral seed * 7907 + 3))
    clean = fcValues c k
    flat = concat clean
    m = sum flat / fromIntegral (length flat)
    d = sqrt (sum [ (v - m) * (v - m) | v <- flat ] / fromIntegral (length flat))
    rows [] s = ([], s)
    rows (r : rs) s = let { (r', s') = one r s; (rs', s'') = rows rs s' } in (r' : rs', s'')
    one [] s = ([], s)
    one (v : vs) s = let { (e, s') = nextGaussian s; (vs', s'') = one vs s' } in (v + noise * d * e : vs', s'')
