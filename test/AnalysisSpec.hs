-- | What can be said about a formula once it is found, the statistics used to
-- compare engines, and the neural guide.
module AnalysisSpec (tests) where

import Data.Either (isLeft)

import TypedGP.Config
import TypedGP.Data.Dataset
import TypedGP.Equivalence
import TypedGP.Evolution
import TypedGP.Expr
import TypedGP.Gen.Grow (Method (..), genExpr)
import TypedGP.Grammar (legal, parseRules, repair)
import TypedGP.Guide
import TypedGP.Identify
import TypedGP.Ops.Mutation (pointMutation)
import TypedGP.Optimise (fitWith, sumSquares)
import TypedGP.Parse (parseFormula)
import TypedGP.Random (mkSeed, nextGaussian)
import TypedGP.Statistics
import TypedGP.Symmetry

parsed :: String -> Expr
parsed = either error id . parseFormula ["x", "y", "z"]

-- | Forty points without any pattern, x and y and z between 1 and 4.
table :: (Double -> Double -> Double -> Double) -> Dataset
table f = either error id (mkDataset ["x", "y", "z"] [ ([x, y, z], f x y z) | i <- [0 .. 39 :: Int]
  , let { x = 1 + fromIntegral (i * 7 `mod` 40) / 13.3; y = 1 + fromIntegral (i * 23 `mod` 41) / 13.7; z = 1 + fromIntegral (i * 11 `mod` 37) / 12.3 } ])

noisy :: Double -> (Double -> Double -> Double -> Double) -> Dataset
noisy size f = let ds = table f in withPoints ds (go (mkSeed 9) (datasetPoints ds))
  where go _ [] = []
        go s (p : ps) = let (e, s') = nextGaussian s in p { dpTarget = dpTarget p + size * e } : go s' ps

found :: String -> [Symmetry]
found = symmetries (table (\_ _ _ -> 0)) . parsed

level :: String -> String -> Equivalence
level a b = cmpLevel (compareLaws [table (\_ _ _ -> 0)] (parsed a) (parsed b))

near :: Double -> Double -> Double -> Bool
near tolerance a b = abs (a - b) <= tolerance

scales :: [(String, Double)] -> Double -> [Symmetry] -> Bool
scales ws d ss = or [ near 1.0e-4 d e && map fst ws == map fst vs && and (zipWith (near 1.0e-4) (map snd ws) (map snd vs)) | Scaling vs e <- ss ]

config :: Config
config = defaultConfig { cfgVariables = ["x", "y", "z"], cfgPopulationSize = 60, cfgGenerations = 5, cfgRefineCount = 5 }

weighted :: String -> Config
weighted text = either error id (maybe (Left "no flag") id (engineFlag "--weights" text config))

trees :: Config -> [Expr]
trees cfg = go (80 :: Int) (mkSeed 4)
  where go 0 _ = []
        go n s = let (e, s') = genExpr cfg Full 5 s in e : go (n - 1) s'

uses :: String -> Expr -> Bool
uses op e = op `elem` map opName (flatten e)

lessons :: Int -> Int -> [([Double], [Double])]
lessons from n = [ fst (lesson (mkSeed (fromIntegral i))) | i <- [from .. from + n - 1] ]

tests :: [(String, Bool)]
tests =
  -- Symmetries
  [ ("a power law gives its power", scales [("x", 1)] 2 (found "3 x^2"))
  , ("gravity scales as mass, and as distance to the minus two",
      let s = found "x y / z^2" in scales [("x", 1)] 1 s && scales [("z", 1), ("x", 2)] 0 s && scales [("y", 1), ("x", -1)] 0 s)
  , ("a difference is unchanged by a shift", or [ map fst ws == ["y", "x"] && all (near 1.0e-6 1 . snd) ws | Shift ws <- found "exp(x - y)" ])
  , ("a distance is unchanged by a turn", Rotation "x" "y" `elem` found "sqrt(x^2 + y^2) + z")
  , ("and an ellipse is not", null [ () | Rotation _ _ <- found "x^2 + 2 y^2" ])
  , ("exchange", Exchange "x" "y" `elem` found "x y + z" && notElem (Exchange "x" "z") (found "x y + z"))
  , ("even and odd", Even "x" `elem` found "x^2 + y" && Odd "x" `elem` found "x^3" && null [ () | v <- found "x^2 + x", v `elem` [Even "x", Odd "x"] ])
  , ("a logarithm is not even just because the program protects it", Even "x" `notElem` found "log(x)")
  , ("a sum of unlike powers has no scaling in one input", null [ () | Scaling [_] _ <- found "x + x^2" ])
  , ("a constant has none", null (found "3"))
  , ("every symmetry can be written", all (not . null . renderSymmetry) (concatMap found ["x y / z^2", "exp(x - y)", "x^2 + y^2", "x^3"]))

  -- Identifiability
  , ("a straight line is well determined", case identify (noisy 0.1 (\x _ _ -> 2.3 * x + 0.7)) (parsed "2.3 x + 0.7") of
      Just r -> all closed (idProfiles r) && and (zipWith inside [2.3, 0.7] (idProfiles r))
      Nothing -> False)
  , ("two constants that only appear as a product are not", case identify (noisy 0.1 (\x _ _ -> 3 * x)) (parsed "1.5 x * 2.1") of
      Just r -> not (null (idCorrelated r)) && any (not . closed) (idProfiles r)
      Nothing -> False)
  , ("no answer for an exact fit, or without constants",
      identify (table (\x _ _ -> 2.5 * x)) (parsed "2.5 x") == Nothing && identify (noisy 0.1 (\x _ _ -> x)) (parsed "x") == Nothing)
  , ("the profiles are written out", maybe False ((== 2) . length . take 2 . renderIdentified) (identify (noisy 0.1 (\x _ _ -> 2.3 * x + 0.7)) (parsed "2.3 x + 0.7")))

  -- Optimisers
  , ("every optimiser finds a decay", and
      [ sumSquares ds (fitWith m (mkSeed 1) ds (parsed "2.1 exp(-0.5 x) + 0.4")) < 1.0e-8 | m <- [minBound .. maxBound] ])
  , ("none makes a fit worse", and
      [ sumSquares ds (fitWith m (mkSeed 1) ds e) <= sumSquares ds e | m <- [minBound .. maxBound], e <- map parsed ["1.3 sin(2.2 x)", "x^0.3 / (y + 0.1)", "3", "x"] ])

  -- Trigonometric identities
  , ("double angle", level "2 sin(x) cos(x)" "sin(2x)" == SameByIdentity)
  , ("sum of angles", level "sin(x + y)" "sin(x) cos(y) + cos(x) sin(y)" == SameByIdentity)
  , ("squares add up to one", level "cos(x)^2" "1 - sin(x)^2" == SameByIdentity)
  , ("half angle", level "sin(1.5 x)^2" "0.5 - 0.5 cos(3 x)" == SameByIdentity)
  , ("different waves stay different", all ((>= SameStructure) . uncurry level) [("sin(x)", "sin(2x)"), ("sin(x) cos(y)", "sin(x + y)"), ("cos(x)^2", "sin(x)^2")])
  , ("no trigonometry is claimed where there is none", level "(x^2)^0.5 * x" "x * x" /= SameByIdentity)

  -- Statistics
  , ("sign test", near 1.0e-12 (signTest 9 0) (2 / 512) && signTest 0 0 == 1 && near 1.0e-12 (signTest 3 2) 1 && signTest 4 1 == signTest 1 4)
  , ("Holm", and (zipWith (near 1.0e-12) (holm [0.01, 0.04, 0.03]) [0.03, 0.06, 0.06]) && null (holm []) && holm [0.9, 0.8] == [1, 1])
  , ("the interval holds the mean", let p = paired [0.1, 0.3, -0.1, 0.2, 0, 0.4] in paLow p <= paDifference p && paDifference p <= paHigh p && paBetter p == 4 && paWorse p == 1)
  , ("no differences, no claim", let p = paired [0, 0, 0] in paLow p == 0 && paHigh p == 0 && paP p == 1)

  -- Operator weights and the guide
  , ("weight 0 rules an operator out of random formulas", not (any (uses "sin") (trees (weighted "sin=0"))) && any (uses "sin") (trees config))
  , ("and out of mutation", not (any (uses "+") [ fst (pointMutation (weighted "+=0") (parsed "x * y - z / x") (mkSeed s)) | s <- [1 .. 60] ]))
  , ("weights that cannot be read are refused", all (maybe False isLeft . (\t -> engineFlag "--weights" t config)) ["sin", "sine=1", "sin=-1", "sin=x"])
  , ("a function can be ruled out altogether", case parseRules "sin in law" of
      Right r -> not (legal r (parsed "x + sin(y)")) && legal r (repair r (parsed "x + sin(y)")) && legal r (parsed "cos(x)")
      Left _ -> False)
  , ("the evidence has a fixed length and is finite", let sizes = [ length (evidence d) | d <- [table (\x _ _ -> x), table (\_ _ _ -> 1), noisy 1 (\x y z -> x * y / z)] ]
      in all (== maximum sizes) sizes && not (any (\v -> isNaN v || isInfinite v) (evidence (table (\_ _ _ -> 1)))))
  , ("the guide only shifts the odds", all (\(op, w) -> op `elem` operators && w >= 0.25 && w <= 4) (guidance (table (\x y _ -> sin x + y))))
  , ("the shipped network does better than guessing on random laws", let scores = [ a | (op, a) <- discrimination trained (lessons 50000 200), op /= "sqrt" ]
      in sum scores / fromIntegral (length scores) > 0.7)
  , ("training repeats exactly", encode (train 1 (lessons 1 30) (mkSeed 2)) == encode (train 1 (lessons 1 30) (mkSeed 2)))
  , ("the guide is off by default", not (cfgGuide defaultConfig) && null (cfgOperatorWeights defaultConfig))
  , ("and repeatable when on", let go = evolve config { cfgGuide = True } (noisy 0.2 (\x y _ -> x * y)) (mkSeed 3)
      in fmap erBestSimplified go == fmap erBestSimplified go && either (const False) (const True) go)
  ]
  where
    ds = table (\x _ _ -> 3 * exp (-0.9 * x) + 0.2)
    closed p = pfLow p /= Nothing && pfHigh p /= Nothing
    inside v p = maybe True (<= v) (pfLow p) && maybe True (>= v) (pfHigh p)
