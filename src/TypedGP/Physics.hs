-- | Sixteen laws of physics with the units of every quantity.
--
-- For measuring what "TypedGP.Units" is worth. Written down on 2026-12-25
-- before any of them was run, and none of them is in another suite. The target
-- of the comparison was fixed at the same time: the same engine with and
-- without units, share of runs that find the law.
module TypedGP.Physics (physicsSuite, physicsSecond) where

import TypedGP.Benchmark (NoiseModel (..), Problem (..))
import TypedGP.Eval (eval)
import TypedGP.Parse (parseFormula)

-- | Each problem with its units, as the user would type them.
physicsSuite :: [(Problem, String, String)]
physicsSuite =
  [ law "projectile" "v^2 sin(2 a) / g" "v=m/s, a=rad, g=m/s^2" "m"
  , law "pendulum" "2 pi sqrt(l / g)" "l=m, g=m/s^2" "s"
  , law "stokes" "6 pi mu r v" "mu=Pa s, r=m, v=m/s" "N"
  , law "bernoulli" "p + rho v^2 / 2 + rho g h" "p=Pa, rho=kg/m^3, v=m/s, g=m/s^2, h=m" "Pa"
  , law "poiseuille" "pi p r^4 / (8 mu l)" "p=Pa, r=m, mu=Pa s, l=m" "m^3/s"
  , law "escape" "sqrt(2 k m / r)" "k=m^3/kg s^2, m=kg, r=m" "m/s"
  , law "kepler" "2 pi sqrt(a^3 / (k m))" "a=m, k=m^3/kg s^2, m=kg" "s"
  , law "capillary" "2 s cos(t) / (rho g r)" "s=N/m, t=rad, rho=kg/m^3, g=m/s^2, r=m" "m"
  , law "settling" "2 r^2 g (a - b) / (9 mu)" "r=m, g=m/s^2, a=kg/m^3, b=kg/m^3, mu=Pa s" "m/s"
  , law "rocket" "v log((a + b) / a)" "v=m/s, a=kg, b=kg" "m/s"
  , law "vibration" "sqrt(k (a + b) / (a b))" "k=N/m, a=kg, b=kg" "1/s"
  , law "impedance" "sqrt(r^2 + (w l - 1 / (w c))^2)" "r=ohm, w=1/s, l=H, c=F" "ohm"
  , law "beam" "f l^3 / (3 e i)" "f=N, l=m, e=Pa, i=m^4" "m"
  , law "doppler" "f (c + a) / (c + b)" "f=Hz, c=m/s, a=m/s, b=m/s" "Hz"
  , law "radiation" "s a (t^4 - u^4)" "s=W/m^2 K^4, a=m^2, t=K, u=K" "W"
  , law "altitude" "k m n / (r + h)^2" "k=m^3/kg s^2, m=kg, n=kg, r=m, h=m" "N"
  ]

-- | Eight more, written down after the sixteen had shown that dividing by the
-- scale ruins noisy data, and before the repair was tried on anything.
physicsSecond :: [(Problem, String, String)]
physicsSecond =
  [ law "drag" "0.5 rho v^2 a k" "rho=kg/m^3, v=m/s, a=m^2, k=1" "N"
  , law "thermal" "l a d t" "l=m, a=1/K, d=K, t=1" "m"
  , law "jet" "rho a v (v - u)" "rho=kg/m^3, a=m^2, v=m/s, u=m/s" "N"
  , law "fall" "h + v t - g t^2 / 2" "h=m, v=m/s, t=s, g=m/s^2" "m"
  , law "lamp" "u^2 r / (r + s)^2" "u=V, r=ohm, s=ohm" "W"
  , law "waves" "sqrt(g l / (2 pi) + 2 pi s / (rho l))" "g=m/s^2, l=m, s=N/m, rho=kg/m^3" "m/s"
  , law "rod" "m l^2 / 12 + m d^2" "m=kg, l=m, d=m" "kg m^2"
  , law "piston" "p a + m g" "p=Pa, a=m^2, m=kg, g=m/s^2" "N"
  ]

law :: String -> String -> String -> String -> (Problem, String, String)
law name formula units target =
  ( Problem
      { probName = "physics-" ++ name
      , probFamily = "physics"
      , probFormula = formula
      , probVariables = names
      , probRelevant = names
      , probTruth = \env -> either (const 0) (eval env) (parseFormula names formula)
      , probDomain = (1, 5)
      , probExtrapolation = (5, 8)
      , probNoise = Noiseless
      }
  , units, target )
  where names = [ takeWhile (/= '=') w | w <- words units, '=' `elem` w ]
