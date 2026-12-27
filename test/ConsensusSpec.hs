module ConsensusSpec (tests) where

import TypedGP.Config (Config (..), defaultConfig)
import TypedGP.Consensus
import TypedGP.Data.Dataset (Dataset, mkDataset, splitDataset)
import TypedGP.Expr (Expr (..))
import TypedGP.Random (mkSeed)

x :: Expr
x = Var "x"

c :: Double -> Expr
c = Const

curve :: Dataset
curve = either error id
  (mkDataset ["x"] [([v], 3 * v * v - 2 * v + 7) | v <- [-3, -2.9 .. 3]])

positive :: Dataset
positive = either error id (mkDataset ["x"] [([v], v) | v <- [0.5, 0.7 .. 6]])

parabolaA, parabolaB, line :: Expr
parabolaA = Add (Mul (c 3) (Mul x x)) (c 7)
parabolaB = Add (c 6.9) (Mul x (Mul x (c 3.1)))
line = Add (Mul (c 2) x) (c 1)

result :: Either String Consensus
result =
  let (training, held, s) = splitDataset 0.25 (mkSeed 1) curve
      cfg = defaultConfig { cfgVariables = ["x"], cfgPopulationSize = 120, cfgGenerations = 12 }
  in consensus cfg training (Just held) (s : map mkSeed [2 .. 5])

holds :: (Consensus -> Bool) -> Bool
holds p = either (const False) p result

tests :: [(String, Bool)]
tests =
  [ ("the same terms with other constants are one law", sameLaw [curve] parabolaA parabolaB)
  , ("different terms are different laws", not (sameLaw [curve] parabolaA line))
  , ("one function written two ways is one law",
      sameLaw [positive] (Exp (Mul (c 2) (Log x))) (Mul x x))
  , ("...but not on data where one of them breaks down (log 0)",
      not (sameLaw [curve] (Exp (Mul (c 2) (Log x))) (Mul x x)))
  , ("grouping keeps order and loses nothing",
      groupByLaw id [curve] [parabolaA, line, parabolaB, line] == [[parabolaA, parabolaB], [line, line]])
  , ("every run is counted once", holds (\r -> sum (map fnSupport (csFindings r)) == 5 && csRuns r == 5))
  , ("findings are ranked on the training split",
      holds (\r -> let fs = map fnFitness (csFindings r) in and (zipWith (<=) fs (drop 1 fs))))
  , ("the leader is at distance 0 from itself",
      holds (\r -> all ((== 0) . fnInside) (take 1 (csFindings r))))
  , ("a parabola is agreed on by most runs", holds (\r -> any ((>= 3) . fnSupport) (take 1 (csFindings r))))
  , ("agreement is earned: what is the same for every seed takes no part",
      let cfg = defaultConfig { cfgVariables = ["x"], cfgPopulationSize = 11, cfgGenerations = 0 }
          hard = either error id (mkDataset ["x"]
            [([v], v * v * v * v - 3 * v * v * v + 9 * sin (3 * v + 0.5)) | v <- [-3, -2.9 .. 3]])
          with b = consensus cfg { cfgStepwise = b } hard Nothing (map mkSeed [1 .. 6])
          searched = either (const []) (\r -> [(fnFormula f, fnSupport f) | f <- csFindings r, fnSupport f > 0])
      in searched (with True) == searched (with False) && length (searched (with True)) > 1)
  , ("what regression builds is listed, and named as such", holds (any fnRegression . csFindings))
  , ("every rival comes with a place to measure",
      holds (\r -> and [ fnDecisive f /= Nothing | f <- drop 1 (csFindings r), fnInside f > 1.0e-3 ]))
  , ("the holdout is reported", holds (all ((/= Nothing) . fnHoldoutError) . csFindings))
  , ("no seeds is an error, not a crash",
      either (const True) (const False) (consensus defaultConfig { cfgVariables = ["x"] } curve Nothing []))
  ]
