-- | From a found formula to exact statements (W03), and the verdict that there
-- is no reliable law (W33).
module ChainSpec (tests) where

import Data.List (isInfixOf)

import TypedGP.Chain
import TypedGP.Constants (analyseConstants)
import TypedGP.Data.Dataset
import TypedGP.Exact.Term (Claim (..), renderClaim, renderTerm)
import TypedGP.Expr (Expr (..))
import TypedGP.Random
import TypedGP.Reliable

tests :: [(String, Bool)]
tests =
  [ ("decimals become the simplest fractions in their intervals", fmap (renderTerm . elTerm) law == Right "(3/4) * (x * x) + 2 * x")
  , ("the error hardly grows", either (const False) (\l -> elErrorAfter l <= 1.05 * elErrorBefore l) law)
  , ("a constant that is certain is not rounded away",
      fmap (renderTerm . elTerm) (exactLaw exactRows (Mul (Const 0.123) (Var "x")) Nothing) == Right "(123/1000) * x")
  , ("a sine is refused", either ("whole powers" `isInfixOf`) (const False) (exactLaw noisy (Sin (Var "x")) Nothing))
  , ("a root is refused: the search takes the magnitude first", either (const True) (const False) (exactLaw noisy (Sqrt (Var "x")) Nothing))
  , ("a rising law is said to rise", "it never falls as x rises" `elem` names)
  , ("and has two bounds", all (`elem` names) ["it is never below", "it is never above"])
  , ("a law with a pole on the box is not given bounds",
      map fst (either (const []) (statements exactRows . elTerm) (exactLaw exactRows (Div (Const 1) (Sub (Var "x") (Const 2))) Nothing)) `elem` [[], ["the formula is defined: it never divides by 0"]])
  , ("the box lies around the rows", any (\(_, c) -> "x >= 0, x <= 4" `isInfixOf` renderClaim c) made)
  , ("the second point has a name of its own", and [ length (claimVariables c) `elem` [1, 2] | (_, c) <- made ])
  , ("the same numbers agree", sameNumbers noisy found found)
  , ("another law does not", not (sameNumbers noisy found (Var "x")))
  , ("no doubt about a law with noise", null (doubts noisy found))
  , ("nor about an exact one", null (doubts exactRows (Mul (Const 0.123) (Var "x"))))
  , ("a constant says nothing", doubts noisy (Const 3) /= [])
  , ("but is a law where nothing changes", null (doubts (rows (const 3) (repeat 0)) (Const 3)))
  , ("a random walk is doubted", any ("depend on each other" `isInfixOf`) (doubts walk (Mul (Const 0.5) (Var "x"))))
  , ("a formula carried by one row is doubted", any ("few rows" `isInfixOf`) (doubts spiked (Div (Const 1) (Add (Mul (Const 1000) (Pow (Sub (Var "x") (Const 2)) (Const 2))) (Const 0.001)))))
  ]
  where
    rows f noise = either error id (mkDataset ["x"] [ ([x], f x + e) | (i, e) <- zip [0 .. 80 :: Int] noise, let x = fromIntegral i / 20 ])
    noisy = rows (\x -> 0.75 * x * x + 2 * x) (map (0.05 *) (uniform 5))
    exactRows = rows (0.123 *) (repeat 0)
    walk = rows (const 0) (scanl (+) 0 (uniform 6))
    spiked = rows (\x -> 1 / (1000 * (x - 2) ^ (2 :: Int) + 0.001)) (map (3 *) (uniform 7))
    found = Add (Mul (Const 0.7523) (Mul (Var "x") (Var "x"))) (Mul (Const 1.994) (Var "x"))
    law = exactLaw noisy found (analyseConstants noisy found)
    made = either (const []) (statements noisy . elTerm) law
    names = map fst made
    uniform k = go (mkSeed k) where go s = let (v, s') = nextRange (-1) 1 s in v : go s'
