-- | Trigonometric identities: addition, multiple angles, and
-- @sin^2 + cos^2 = 1@.
--
-- Every wave is written as a polynomial in the sine and cosine of its smallest
-- parts, and squares of cosines are replaced. Two formulas that then have the same
-- canonical form are equal everywhere, up to rounding of the constants. The reverse
-- does not hold: if they differ, nothing has been shown.
module TypedGP.Identities (expandedWaves) where

import Data.List (nub)

import TypedGP.Canonical (Term (..), canonicalise, fromTerms, terms)
import TypedGP.Expr (Expr (..), flatten, mapChildren)
import TypedGP.Pretty (pretty)

-- | Both formulas, with waves taken apart in the same way. 'Nothing' if neither has
-- a wave.
expandedWaves :: Expr -> Expr -> Maybe (Expr, Expr)
expandedWaves a b
  | null waves = Nothing
  | otherwise = Just (settle (convert u), settle (convert v))
  where
    u = canonicalise a
    v = canonicalise b
    waves = [ t | e <- flatten u ++ flatten v, Just x <- [argument e], t <- terms x, not (null (termFactors t)) ]
    -- The slowest wave in each direction. The others count as multiples of it.
    slowest fs = minimum [ abs (termCoefficient t) | t <- waves, termFactors t == fs ]

    convert e = case e of
      Sin x -> fst (parts x)
      Cos x -> snd (parts x)
      _ -> mapChildren convert e
    argument e = case e of { Sin x -> Just x; Cos x -> Just x; _ -> Nothing }
    parts x =
      let ts = terms x
          phase = sum [ termCoefficient t | t <- ts, null (termFactors t) ]
      in foldl joined (Const (sin phase), Const (cos phase)) (map wave [ t | t <- ts, not (null (termFactors t)) ])
    -- Sine and cosine of a sum.
    joined (s, c) (s', c') = (Add (Mul s c') (Mul c s'), Sub (Mul c c') (Mul s s'))
    wave (Term c fs) =
      let base = slowest fs
          ratio = abs c / base
          n = round ratio :: Int
          sign x = if c < 0 then Mul (Const (-1)) x else x
          part k = let name = pretty (fromTerms [Term k fs]) in (Var ("sin " ++ name), Var ("cos " ++ name))
          (s, co) | n >= 1 && n <= 6 && abs (ratio - fromIntegral n) < 1.0e-9 = foldl joined (part base) (replicate (n - 1) (part base))
                  | otherwise = part (abs c)
      in (sign s, co)

-- | Multiply out, replace the squares of cosines, and drop rounding dust.
settle :: Expr -> Expr
settle = go (8 :: Int) . canonicalise
  where
    go 0 e = e
    go k e = let e' = dusted (canonicalise (squares e)) in if e' == e then e else go (k - 1) e'
    squares e = foldl Add (Const 0) [ foldl Mul (Const (termCoefficient t)) (map power (termFactors t)) | t <- terms e ]
    power (Var n, p) | take 4 n == "cos ", p >= 2, p == fromIntegral (round p :: Int) =
      let one = Sub (Const 1) (Pow (Var ("sin " ++ drop 4 n)) (Const 2))
      in Mul one (Pow (Var n) (Const (p - 2)))
    power (b, p) = Pow (mapChildren squaresInside b) (Const p)
    squaresInside e = if null (nub [ () | Var n <- flatten e, take 4 n == "cos " ]) then e else squares e
    dusted e = let ts = terms e
                   big = maximum (0 : map (abs . termCoefficient) ts)
               in fromTerms [ t | t <- ts, abs (termCoefficient t) > 1.0e-12 * big ]
