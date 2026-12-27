-- | A user's formula beside the discovered one.
module CompareSpec (tests) where

import TypedGP.Compare
import TypedGP.Config (Config (..), defaultConfig)
import TypedGP.Data.Dataset (Dataset, mkDataset)
import TypedGP.Equivalence (Equivalence (..))
import TypedGP.Eval (eval)
import TypedGP.Expr (Expr (..))
import TypedGP.Parse (parseFormula)
import TypedGP.Random (mkSeed, nextGaussian, nextRange)

parsed :: String -> Expr
parsed = either error id . parseFormula ["x"]

-- | Sixty rows of @3 x^2 + 1@ on 1 to 4, with a little noise.
rows :: Dataset
rows = either error id (mkDataset ["x"] (go (60 :: Int) (mkSeed 9)))
  where
    go 0 _ = []
    go k s = let (v, s1) = nextRange 1 4 s; (e, s2) = nextGaussian s1
             in ([v], 3 * v * v + 1 + 0.2 * e) : go (k - 1) s2

against :: String -> Versus
against = versus defaultConfig { cfgVariables = ["x"] } rows Nothing (parsed "3 x^2 + 1") . parsed

tests :: [(String, Bool)]
tests =
  [ ("the same law in other words is recognised", vsLevel (against "1 + 3 x x") <= SameValues)
  , ("and has no place where it differs", vsDecisive (against "1 + 3 x x") == Nothing)
  , ("other constants, same shape", vsLevel (against "2.7 x^2 + 2") == SameStructure)
  , ("a positive input stays positive when looking beyond the data",
      vsLevel (versus defaultConfig positive Nothing (Pow (Var "x") (Const 3)) (parsed "x^3")) <= SameValues)
  , ("the user's constants are not refitted", vsOtherError (against "2.7 x^2 + 2") > 0.5)
  , ("the data favour the true law over a line", vsEvidence (against "15 x - 13") > 7)
  , ("and say so when the user is right",
      vsEvidence (versus defaultConfig rows Nothing (parsed "15 x - 13") (parsed "3 x^2 + 1")) < -7)
  , ("the decisive place is within the data and is where they differ",
      case vsDecisive (against "15 x - 13") of
        Just ([("x", v)], f, o) -> v >= 1 && v <= 4 && abs (f - o) > 2
                                     && abs (o - eval [("x", v)] (parsed "15 x - 13")) < 1.0e-9
        _ -> False)
  , ("a formula undefined on the data is flagged", vsOtherUndefined (against "sqrt(x - 2)") > 0)
  ]
  where
    positive = either error id (mkDataset ["x"] [([v], v * v * v) | v <- [0.1, 0.35 .. 10]])
