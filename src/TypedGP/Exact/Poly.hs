-- | Polynomials with rational coefficients in numbered indeterminates.
--
-- A polynomial is a sorted list of monomials with nonzero coefficients, so two
-- polynomials are equal exactly when their lists are. That is what makes this a
-- decision procedure: no tolerance, no rounding.
module TypedGP.Exact.Poly
  ( Poly
  , Monomial
  , zeroP
  , constP
  , varP
  , addP
  , subP
  , negP
  , scaleP
  , mulP
  , powP
  , isZeroP
  , constantOf
  , termCount
  , leadingCoefficient
  , evalP
  , substituteSquare
  , renderP
  , termsP
  , fromTermsP
  ) where

import Data.List (sortBy)
import Data.Ord (comparing)
import Data.Ratio (denominator, numerator)

-- | Indeterminates with positive exponents, by number.
type Monomial = [(Int, Int)]

newtype Poly = Poly [(Monomial, Rational)]
  deriving (Eq, Ord, Show)

zeroP :: Poly
zeroP = Poly []

constP :: Rational -> Poly
constP c = Poly [ ([], c) | c /= 0 ]

varP :: Int -> Poly
varP i = Poly [([(i, 1)], 1)]

addP :: Poly -> Poly -> Poly
addP (Poly a) (Poly b) = Poly (merge a b)
  where
    merge [] ys = ys
    merge xs [] = xs
    merge xa@((m, c) : xs) ya@((n, d) : ys) = case compare m n of
      LT -> (m, c) : merge xs ya
      GT -> (n, d) : merge xa ys
      EQ -> let s = c + d in if s == 0 then merge xs ys else (m, s) : merge xs ys

negP :: Poly -> Poly
negP (Poly a) = Poly [ (m, negate c) | (m, c) <- a ]

subP :: Poly -> Poly -> Poly
subP a b = addP a (negP b)

scaleP :: Rational -> Poly -> Poly
scaleP k (Poly a)
  | k == 0 = zeroP
  | otherwise = Poly [ (m, k * c) | (m, c) <- a ]

mulP :: Poly -> Poly -> Poly
mulP (Poly a) (Poly b) = Poly (collect (sortBy (comparing fst) [ (times m n, c * d) | (m, c) <- a, (n, d) <- b ]))

times :: Monomial -> Monomial -> Monomial
times [] ys = ys
times xs [] = xs
times xa@((i, p) : xs) ya@((j, q) : ys) = case compare i j of
  LT -> (i, p) : times xs ya
  GT -> (j, q) : times xa ys
  EQ -> (i, p + q) : times xs ys

collect :: [(Monomial, Rational)] -> [(Monomial, Rational)]
collect ((m, c) : (n, d) : rest) | m == n = collect ((m, c + d) : rest)
collect ((m, c) : rest) = [ (m, c) | c /= 0 ] ++ collect rest
collect [] = []

powP :: Poly -> Int -> Poly
powP p n
  | n <= 0 = constP 1
  | even n = let h = powP p (n `div` 2) in mulP h h
  | otherwise = mulP p (powP p (n - 1))

-- | The monomials and their coefficients, none zero.
termsP :: Poly -> [(Monomial, Rational)]
termsP (Poly a) = a

-- | A polynomial from monomials in any order, each with its variables in
-- increasing order; like ones are added.
fromTermsP :: [(Monomial, Rational)] -> Poly
fromTermsP ts = Poly (collect (sortBy (comparing fst) [ (m, c) | (m, c) <- ts, c /= 0 ]))

isZeroP :: Poly -> Bool
isZeroP (Poly a) = null a

constantOf :: Poly -> Maybe Rational
constantOf (Poly a) = case a of
  [] -> Just 0
  [([], c)] -> Just c
  _ -> Nothing

termCount :: Poly -> Int
termCount (Poly a) = length a

-- | The coefficient of the last monomial in the order: a fixed choice, used to
-- fix signs.
leadingCoefficient :: Poly -> Rational
leadingCoefficient (Poly a) = case reverse a of
  ((_, c) : _) -> c
  [] -> 0

evalP :: (Int -> Rational) -> Poly -> Rational
evalP value (Poly a) = sum [ c * product [ value i ^ p | (i, p) <- m ] | (m, c) <- a ]

-- | Replace the square of indeterminate @i@ by @n / d@. The result is a numerator
-- and a denominator, which is a power of @d@.
substituteSquare :: Int -> (Poly, Poly) -> Poly -> (Poly, Poly)
substituteSquare i (n, d) (Poly a)
  | top == 0 = (Poly a, constP 1)
  | otherwise = (foldr (addP . term) zeroP a, powP d top)
  where
    power m = maybe 0 id (lookup i m)
    top = maximum (0 : [ power m `div` 2 | (m, _) <- a ])
    term (m, c) =
      let k = power m
          rest = Poly [ ([ (j, q) | (j, q) <- m, j /= i ] `times` [ (i, 1) | odd k ], c) ]
      in rest `mulP` powP n (k `div` 2) `mulP` powP d (top - k `div` 2)

renderP :: (Int -> String) -> Poly -> String
renderP name (Poly a) = case a of
  [] -> "0"
  _ -> foldr1 (\x y -> x ++ " + " ++ y) [ coefficient c m ++ unwords [ name i ++ (if p == 1 then "" else "^" ++ show p) | (i, p) <- m ] | (m, c) <- a ]
  where
    coefficient c m
      | null m = fraction c
      | c == 1 = ""
      | otherwise = fraction c ++ " "
    fraction c = if denominator c == 1 then show (numerator c) else "(" ++ show (numerator c) ++ "/" ++ show (denominator c) ++ ")"
