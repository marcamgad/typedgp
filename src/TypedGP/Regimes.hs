-- | Laws with a corner or a jump, for measuring "TypedGP.Pieces".
--
-- Written down on 2026-12-25 before any was run. The first group was used while
-- building. The second was run once afterwards.
module TypedGP.Regimes (regimesDevelopment, regimesTest) where

import TypedGP.Benchmark (NoiseModel (..), Problem (..))
import TypedGP.Eval (eval)
import TypedGP.Parse (parseFormula)

regimesDevelopment, regimesTest :: [Problem]
regimesDevelopment =
  [ law "ramp" ["x"] "(x - 2) + abs(x - 2)"
  , law "surcharge" ["x", "y"] "x y + 2 + 2 (x - 3) / abs(x - 3)"
  , law "ceiling" ["x", "y"] "0.5 (x y + 6 - abs(x y - 6))"
  , law "gears" ["x"] "0.5 (x + 9 / x) + 0.5 (9 / x - x) (x - 2) / abs(x - 2)"
  ]
regimesTest =
  [ law "tax" ["x"] "0.15 ((x - 2) + abs(x - 2)) + 0.1 x"
  , law "yield" ["x"] "0.5 (2 x + 5 - abs(2 x - 5))"
  , law "regime" ["x"] "0.5 (x^2 + 3 x + abs(x^2 - 3 x))"
  , law "valve" ["x", "y"] "y (2.5 + 1.5 (x - 2.5) / abs(x - 2.5))"
  , law "shipping" ["x", "y"] "2 x + y + 2.5 + 2.5 (x - 3) / abs(x - 3)"
  , law "phase" ["x", "y"] "0.5 (x + sqrt(x) + 4) + 0.5 (x - sqrt(x) - 4) (y - 3) / abs(y - 3)"
  , law "stall" ["x", "y"] "0.5 (x^2 y + 8 / x) + 0.5 (8 / x - x^2 y) (x - 2) / abs(x - 2)"
  , law "winner" ["x", "y"] "0.5 (x + 2 y + abs(x - 2 y))"
  ]

law :: String -> [String] -> String -> Problem
law name names formula = Problem
  { probName = "regime-" ++ name
  , probFamily = "regimes"
  , probFormula = formula
  , probVariables = names
  , probRelevant = names
  , probTruth = \env -> either (const 0) (eval env) (parseFormula names formula)
  , probDomain = (1, 5)
  , probExtrapolation = (5, 8)
  , probNoise = Noiseless
  }
