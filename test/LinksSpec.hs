-- | Formulas found by regression on a transformed target.
module LinksSpec (tests) where

import TypedGP.Config (Config (..), defaultConfig, version2Engine)
import TypedGP.Data.Dataset (DataPoint (..), Dataset, datasetPoints, mkDataset)
import TypedGP.Equivalence (Comparison (..), Equivalence (..), compareLaws)
import TypedGP.Eval (eval)
import TypedGP.Evolution (EvolutionResult (..), evolve)
import TypedGP.Expr (Expr (..), flatten)
import TypedGP.Fitness (undefinedShare)
import TypedGP.Links (linked)
import TypedGP.Parse (parseFormula)
import TypedGP.Pretty (pretty)
import TypedGP.Random (mkSeed, nextGaussian, nextRange)
import TypedGP.Solve (present)

parsed :: String -> Expr
parsed text = either error id (parseFormula ["x", "y"] text)

-- | Eighty rows of a law, with noise as a share of nothing in particular.
rowsOf :: Double -> (Double, Double) -> String -> Dataset
rowsOf noise (low, high) text = either error id (mkDataset ["x", "y"] (go (80 :: Int) (mkSeed 77)))
  where
    law = parsed text
    go 0 _ = []
    go k s0 =
      let (a, s1) = nextRange low high s0
          (b, s2) = nextRange low high s1
          (e, s3) = nextGaussian s2
      in ([a, b], eval [("x", a), ("y", b)] law + noise * e) : go (k - 1) s3

found :: (Double, Double) -> String -> Bool
found range text = any same (linked ds)
  where
    ds = rowsOf 0 range text
    same e = cmpLevel (compareLaws [ds] (parsed text) e) <= SameValues

run :: Config -> Dataset -> Maybe EvolutionResult
run cfg ds = either (const Nothing) Just
  (evolve cfg { cfgVariables = ["x", "y"], cfgPopulationSize = 60, cfgGenerations = 6, cfgTargetFitness = 0 } ds (mkSeed 3))

tests :: [(String, Bool)]
tests =
  -- One law per link, none of them a benchmark problem.
  [ ("a plain sum", found (1, 4) "2 x^2 y - 3 y + 1")
  , ("a reciprocal", found (1, 4) "1 / (0.3 x + 0.7 y^2 + 2)")
  , ("a root", found (1, 4) "sqrt(3 x^2 + x y + 5)")
  , ("one over a root", found (1, 4) "1 / sqrt(2 x + y^2)")
  , ("an exponential of a sum", found (1, 3) "4 exp(0.3 x^2 - 0.8 y)")
  , ("a product of powers", found (1, 4) "3 x^1.5 / y^0.7")
  , ("a logarithm of a sum", found (1, 4) "log(x^2 + 3 y)")
  , ("a ratio of sums", found (1, 4) "(2 x + y) / (1 + 0.5 x y)")
  , ("a negative target", found (1, 4) "-1 / (0.3 x + 0.7 y^2 + 2)")
  , ("targets of both signs do not break the links that need one sign",
      all finite (linked (rowsOf 0 (-2, 2) "x y")))
  , ("no rows, no candidates", null (linked (either error id (mkDataset ["x", "y"] []))))
  , ("the same data give the same candidates",
      let ds = rowsOf 0.1 (1, 4) "x / y" in linked ds == linked ds)

  , ("an exact law skips evolution",
      fmap erGenerationsRun (run defaultConfig (rowsOf 0 (1, 4) "1 / (0.3 x + 0.7 y^2 + 2)")) == Just 0)
  , ("a noisy one does not",
      fmap erGenerationsRun (run defaultConfig (rowsOf 0.01 (1, 4) "1 / (0.3 x + 0.7 y^2 + 2)")) == Just 6)
  , ("version 2 does not have it",
      fmap erGenerationsRun (run (version2Engine defaultConfig) (rowsOf 0 (1, 4) "1 / (0.3 x + 0.7 y^2 + 2)")) == Just 6)

  , ("a protected logarithm is written with its magnitude",
      pretty (shown "6 log(x)") == "6 * log(abs(x))")
  , ("and a root", pretty (shown "sqrt(x) + y") `elem` ["sqrt(abs(x)) + y", "y + sqrt(abs(x))", "y + abs(x) ^ 0.5"])
  , ("where the data do not need it, nothing is added",
      not (any isAbs (flatten (present defaultConfig positive (parsed "6 log(x)")))))
  , ("what is reported is defined on its own rows", undefinedShare signed (shown "log(x) + sqrt(x y)") == 0)
  -- Every tenth target is far off, which invites terms that explode on one row.
  , ("a formula undefined on the rows it was fitted to does not win",
      and [ undefinedShare (spoiled k) (erBestSimplified r) == 0
          | k <- [1 .. 6], Just r <- [run defaultConfig (spoiled k)] ])
  , ("while the formula as it was is not", undefinedShare signed (parsed "log(x) + sqrt(x y)") > 0)
  ]
  where
    spoiled k = either error id (mkDataset ["x", "y"]
      [ (map snd (dpInputs p), dpTarget p + (if i `mod` 10 == k then 40 else 0))
      | (i, p) <- zip [0 :: Int ..] (datasetPoints (rowsOf 0.1 (-2, 2) "x y + 2")) ])
    signed = rowsOf 0 (-3, 3) "3 log(x^2)"
    positive = rowsOf 0 (1, 3) "6 log(x)"
    plainScale = defaultConfig { cfgLinearScaling = False }
    shown = present plainScale signed . parsed
    isAbs e = case e of { Abs _ -> True; _ -> False }
    finite e = all (\v -> not (isNaN v || isInfinite v)) [eval [("x", a), ("y", b)] e | a <- [-1, 0, 1], b <- [-1, 0, 2]]
