-- | Reading formulas, and deciding when two of them are one law.
module LawSpec (tests) where

import Data.Either (isLeft)

import TypedGP.Benchmark (Problem (..), generateClean, normalisedRmse, problemsNamed)
import TypedGP.Data.Dataset (Dataset, mkDataset)
import TypedGP.Equivalence (Comparison (..), Equivalence (..), compareLaws)
import TypedGP.Eval (eval)
import TypedGP.Expr (Expr (..))
import TypedGP.Feynman (feynmanRest, feynmanSuite)
import TypedGP.Laws (lawOf)
import TypedGP.Parse (parseFormula)
import TypedGP.Pretty (pretty)
import TypedGP.Problems (extendedSuite, livermoreSuite)
import TypedGP.Random (mkSeed)

parsed :: String -> Expr
parsed text = either error id (parseFormula ["x", "y"] text)

at :: Double -> Double -> String -> Double
at a b = eval [("x", a), ("y", b)] . parsed

grid :: (Double, Double) -> Dataset
grid (low, high) = either error id (mkDataset ["x", "y"]
  [ ([spot i, spot j], 0) | i <- [0 .. 8], j <- [0 .. 8] ])
  where spot k = low + (high - low) * (fromIntegral (k :: Int) + 0.37) / 9

level :: String -> String -> Equivalence
level a b = cmpLevel (compareLaws [grid (0.5, 3), grid (3, 6)] (parsed a) (parsed b))

tests :: [(String, Bool)]
tests =
  [ ("precedence and associativity", at 2 3 "x + y * x ^ 2 - 8 / 4 / 2" == 13)
  , ("minus binds looser than power", at 2 0 "-x^2" == -4)
  , ("power is right associative", at 2 0 "2^3^2" == 512)
  , ("a whole power of a negative number keeps its sign",
      at (-2) 0 "x^3" == -8 && at (-2) 0 "x^7" == -128 && at (-2) 0 "x^-1" == -0.5)
  , ("juxtaposition multiplies", at 2 3 "2x y (x + 1)" == 36 && at 2 3 "1/2 x y^2" == 9)
  , ("numbers with exponents, and an e that is not one",
      at 1 0 "1.5e-3 x" == 1.5e-3 && isLeft (parseFormula ["x"] "2 e"))
  , ("max, min and pi", at 2 5 "max(x, y) - min(x, y) + 0 pi" == 3)
  , ("a finite sum", at 2 0 "sum(i=1..4, x * i)" == 20)
  , ("a variable may be named like a function", fmap (eval [("exp", 3)]) (parseFormula ["exp"] "2 exp") == Right 6)
  , ("errors are reported, not guessed at",
      all (isLeft . parseFormula ["x"]) ["", "x +", "(x", "x)", "q", "sin x", "x $ 2", "max(x)"])
  , ("what is printed can be read back", and
      [ parseFormula ["x", "y"] (pretty e) == Right e || sameValues e
      | e <- map parsed [ "3x^2 - 2x + 7", "x / (y + 1)", "exp(-x) * sin(2y + 1)", "abs(x)^1.5 / y^2"
                        , "sqrt(x) - log(y) - (x - y)", "-(x + y) / 3" ] ])
  , ("every truth that can be written agrees with its data", all truthful written)
  , ("the ones that cannot are known",
      [probName p | p <- everything, lawOf p == Nothing] == ["step", "feynman-I.26.2", "feynman-I.30.5"])

  , ("identical", level "x + y" "x + y" == Identical)
  , ("same form", level "x (x + y)" "x y + x^2" == SameForm)
  , ("same fraction", level "1 / (1/x + y)" "x / (1 + x y)" == SameFraction)
  , ("trigonometry is proved", level "2 sin(x) cos(x)" "sin(2x)" == SameByIdentity)
  , ("same values are found without a proof", level "tanh(x)" "(exp(2x) - 1) / (exp(2x) + 1)" == SameValues)
  , ("imprecise constants keep the structure", level "x y" "0.9998 x y + 0.0095" == SameStructure)
  , ("a ratio of polynomials bent onto an exponential is not the exponential",
      cmpLevel (compareLaws [grid (0, 1), grid (1, 3)] (parsed "exp(x)") (parsed "(1 + 0.5 x + 0.1 x^2 + 0.0083 x^3) / (1 - 0.5 x + 0.1 x^2 - 0.0083 x^3)")) == Different)
  , ("inner constants too", level "2 exp(-0.5 x) + y" "1.97 exp(-0.493 x) + 1.01 y" == SameStructure)
  , ("a spare term is not the same structure", level "x y" "0.99 x y + 0.01 x" == Different)
  , ("nor is a missing one", level "x y + 0.01 x" "x y" == Different)
  , ("nor a good imitation", level "x^3" "3.1 sinh(x) - 4 x" == Different)
  , ("the constant error is that of the worst constant",
      case cmpConstantError (compareLaws [grid (0.5, 3)] (parsed "2 x y") (parsed "2.2 x y + 0.1")) of
        Just e  -> abs (e - 0.2 / 2.2) < 1.0e-6
        Nothing -> False)
  ]
  where
    sameValues e = case parseFormula ["x", "y"] (pretty e) of
      Right back -> and [ abs (eval env back - eval env e) < 1.0e-9
                        | a <- [0.3, 1.7], b <- [0.6, 2.2], let env = [("x", a), ("y", b)] ]
      Left _ -> False

everything, written :: [Problem]
everything = problemsNamed [] ++ extendedSuite ++ livermoreSuite ++ feynmanSuite ++ feynmanRest
written = [p | p <- everything, lawOf p /= Nothing]

truthful :: Problem -> Bool
truthful p = case (lawOf p, fst (generateClean p (probDomain p) 50 (mkSeed 5))) of
  (Just law, Right ds) -> normalisedRmse (\env -> eval env law) ds < 1.0e-12
  _ -> False
