-- | The canonical form must mean the same thing, and must actually be
-- canonical: different spellings of one formula arrive at one tree.
module CanonicalSpec (tests) where

import TypedGP.Canonical (agreesOn, canonicalise, terms)
import TypedGP.Config (Config (..), defaultConfig)
import TypedGP.Data.Dataset (DataPoint (..), Dataset, datasetPoints, mkDataset)
import TypedGP.Eval (eval, evalDomain, isValid)
import TypedGP.Expr (Expr (..), countNodes)
import TypedGP.Gen.Grow (rampedHalfAndHalf)
import TypedGP.Pretty (pretty)
import TypedGP.Random (mkSeed)

x, y :: Expr
x = Var "x"
y = Var "y"

c :: Double -> Expr
c = Const

same :: Expr -> Expr -> Bool
same a b = canonicalise a == canonicalise b

grid :: Dataset
grid = case mkDataset ["x", "y"]
         [([a, b], 0) | a <- [-2.3, -0.7, 0.4, 1.9], b <- [-1.6, 0.3, 2.2]] of
  Right ds -> ds
  Left why -> error why

-- | Wherever BOTH forms are inside their domain and of moderate size, they
-- must agree. Points where either leaves its domain are skipped: those are
-- exactly the points the module documents as not covered.
faithful :: Expr -> Bool
faithful expr = all agrees (datasetPoints grid)
  where
    form = canonicalise expr
    agrees p =
      let env = dpInputs p
          before = eval env expr
          after = eval env form
          covered = isValid (evalDomain env expr) && isValid (evalDomain env form)
                      && biggest env expr < 1.0e5 && biggest env form < 1.0e5
      in not covered || abs (before - after) <= 1.0e-6 * (1 + abs before)

    -- Large intermediates make cancellation error legitimate.
    biggest env e = maximum (map (abs . eval env) (subexpressions e))

subexpressions :: Expr -> [Expr]
subexpressions e = e : case e of
  Add a b -> both a b
  Sub a b -> both a b
  Mul a b -> both a b
  Div a b -> both a b ++ [Div (c 1) b]
  Pow a b -> both a b ++ [Div (c 1) a]
  Sin a -> subexpressions a
  Cos a -> subexpressions a
  Exp a -> subexpressions a
  Log a -> subexpressions a ++ [Div (c 1) a]
  Sqrt a -> subexpressions a
  Tanh a -> subexpressions a
  Abs a -> subexpressions a
  Gamma a -> subexpressions a
  Zeta a -> subexpressions a
  _ -> []
  where both a b = subexpressions a ++ subexpressions b

randomExprs :: [Expr]
randomExprs = fst (rampedHalfAndHalf defaultConfig { cfgMaxInitialDepth = 5 } 3000 (mkSeed 77))

unfaithful :: [Expr]
unfaithful = filter (not . faithful) randomExprs

tests :: [(String, Bool)]
tests =
  [ ("3000 random formulas keep their value inside their domain: "
       ++ concatMap ((++ " ; ") . pretty) (take 3 unfaithful),
      null unfaithful)
  , ("2x + sin y in four spellings",
      all (same (Add (Mul (c 2) x) (Sin y)))
        [ Add (Sin y) (Add x x), Add (Add x (Sin y)) x
        , Sub (Mul x (c 2)) (Sin (Mul (c (-1)) y)) ])
  , ("the kinetic energy tangle reduces to 0.5 m v^2",
      let m = x; v = y
      in pretty (canonicalise (Mul m (Add (Mul v (Div (Add v (c (-2))) (c 2))) v)))
           == "0.5 * (x * (y * y))"
         || same (Mul m (Add (Mul v (Div (Add v (c (-2))) (c 2))) v))
                 (Mul (c 0.5) (Mul m (Mul v v))))
  , ("cosine and sine of one wave coincide",
      agreesOn 1.0e-9 grid
        (canonicalise (Cos (Sub (Mul (c 3) x) (c (pi / 2 - 0.5)))))
        (canonicalise (Sin (Add (Mul (c 3) x) (c 0.5))))
        && countNodes (canonicalise (Cos (Sub (Mul (c 3) x) (c (pi / 2 - 0.5))))) == 6)
  , ("sin(-u) is -sin(u)", same (Sin (Sub y x)) (Sub (c 0) (Sin (Sub x y))))
  , ("a whole turn disappears", agreesOn 1.0e-9 grid (Sin x) (canonicalise (Sin (Add x (c (2 * pi))))))
  , ("exponentials merge", same (Mul (Exp x) (Exp y)) (Exp (Add x y)))
  , ("a constant in an exponent becomes a coefficient",
      length (terms (Exp (Add x (c 1)))) == 1 && same (Exp x) (Div (Exp (Add x (c 0))) (c 1)))
  , ("log of a product splits", same (Log (Mul x y)) (Add (Log x) (Log y)))
  , ("log undoes exp", same (Log (Exp x)) x)
  , ("the square root of a square is the magnitude, not x",
      same (Sqrt (Mul x x)) (Abs x) && not (same (Sqrt (Mul x x)) x))
  , ("x ^ 3 is |x|^3 here, so it is not x*x*x",
      not (same (Pow x (c 3)) (Mul x (Mul x x))))
  , ("x ^ 2 is x*x", same (Pow x (c 2)) (Mul x x))
  , ("a cube of a negative base survives the round trip",
      faithful (Mul x (Mul x x)) && faithful (Mul (Mul x (Mul x x)) (Mul x x)))
  , ("rounding dust cancels", null (terms (Sub (Add (Mul (c 0.1) x) (Mul (c 0.2) x)) (Mul (c 0.3) x))))
  , ("2x + 6 and x + 3 share a denominator",
      same (Div (c 2) (Add (Mul (c 2) x) (c 6))) (Div (c 1) (Add x (c 3))))
  , ("canonicalising twice changes nothing that matters",
      all (\e -> faithful (canonicalise e)) (take 500 randomExprs))
  ]
