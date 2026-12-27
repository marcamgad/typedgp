-- | A canonical algebraic form: a sum of products with numeric coefficients.
--
-- == How this differs from "TypedGP.Simplify"
--
-- 'TypedGP.Simplify.simplify' may be applied anywhere because it never
-- changes a value by even one bit. That rules out most real algebra:
-- @(x + 2) + 3@ to @x + 5@ is not bit-exact, and expanding a product can
-- differ completely once an intermediate hits the magnitude clamp.
--
-- The rewrites here are identities of __real arithmetic under the engine's
-- definitions__ (@x ^ p@ is @|x| ^ p@, @log@ and @sqrt@ take magnitudes).
-- They hold wherever neither form divides by zero, takes the log of zero or
-- reaches the clamp, and up to rounding. So a result of this module is a
-- /proposal/: callers must rescore it, or check it numerically with
-- 'agreesOn', before letting it replace anything. Every caller does.
--
-- == What it is for
--
--   * Exposing the additive terms of a formula, so that their coefficients
--     can be solved by regression.
--   * Reading a result: @m * (v * (v - 1.9991) / 1.9997 + v)@ is kinetic
--     energy, and this makes that visible.
--   * Deciding whether two runs found the same law ("TypedGP.Consensus").
module TypedGP.Canonical
  ( -- * Terms
    Term (..)
  , terms
  , fromTerms
  , maxTerms

    -- * Whole expressions
  , canonicalise
  , agreesOn
  ) where

import Data.List (partition, sortBy, sortOn)

import TypedGP.Columns (predictions)
import TypedGP.Data.Dataset (Dataset)
import TypedGP.Expr (Expr (..), countNodes, provablyNonNegative)
import TypedGP.Vector (foldVec, foldVec2, size)

-- | A coefficient times a product of powers. An empty product is the
-- constant term. Factors are sorted and distinct, and no exponent is 0.
data Term = Term
  { termCoefficient :: !Double
  , termFactors :: ![(Expr, Double)]
  } deriving (Eq, Show)

-- | Products are expanded only up to this many terms. Beyond it the product
-- is kept as an opaque factor: expansion is exponential in the worst case.
maxTerms :: Int
maxTerms = 16

canonicalise :: Expr -> Expr
canonicalise = fromTerms . terms

-- | Do two formulas predict the same values on a dataset, to a tolerance
-- relative to the size of the predictions?
agreesOn :: Double -> Dataset -> Expr -> Expr -> Bool
agreesOn tolerance ds a b = worst <= tolerance * (1.0e-300 + largest)
  where
    pa = predictions ds a
    pb = predictions ds b
    worst = foldVec2 (\acc x y -> max acc (abs (x - y))) (if size pa == 0 then 1 else 0) pa pb
    largest = foldVec (\acc x -> max acc (abs x)) 0 pa

-- Building terms ---------------------------------------------------------------

constant :: Double -> [Term]
constant c = [Term c [] | c /= 0]

-- | An opaque factor raised to a power.
atom :: Expr -> Double -> [Term]
atom base expo = [Term 1 [(base, expo)]]

addTerms :: [Term] -> [Term] -> [Term]
addTerms a b = collect (a ++ b)

scale :: Double -> [Term] -> [Term]
scale k ts = [Term (k * c) fs | Term c fs <- ts, k * c /= 0]

-- | Merge equal products, drop what cancelled, and fix the order.
--
-- \"Cancelled\" is relative to what went in: @1/3 + 1/3 - 2/3@ leaves dust,
-- not zero.
collect :: [Term] -> [Term]
collect ts = go (sortOn termFactors ts)
  where
    go (Term c fs : rest) =
      let (same, others) = span ((== fs) . termFactors) rest
          values = c : map termCoefficient same
          total = sum values
          biggest = maximum (map abs values)
      in [Term total fs | abs total > 1.0e-12 * biggest] ++ go others
    go [] = []

multiply :: [Term] -> [Term] -> Maybe [Term]
multiply a b
  | length a * length b > maxTerms = Nothing
  | otherwise = Just (collect [timesTerm x y | x <- a, y <- b])

timesTerm :: Term -> Term -> Term
timesTerm (Term c fs) (Term d gs) = tidyFactors (c * d) (fs ++ gs)

-- | Combine powers of equal bases, and merge exponentials into one.
tidyFactors :: Double -> [(Expr, Double)] -> Term
tidyFactors c0 factors =
  let (exponentials, others) = partition isExp factors
      argument = foldl addTerms [] [scale e (terms a) | (Exp a, e) <- exponentials]
      (shift, rest) = splitConstant argument
      expFactor = [(Exp (fromTerms rest), 1) | not (null rest)]
      gathered = gather (sortOn fst (map normalPower others))
      -- Merging can turn |x| * |x| into x^2, so normalise once more.
      settled = gather (sortOn fst (map normalPower gathered))
  in Term (c0 * exp shift) (sortOn fst (settled ++ expFactor))
  where
    isExp (Exp _, _) = True
    isExp _          = False

    gather ((b, e) : (b', e') : more) | b == b' = gather ((b, e + e') : more)
    gather ((b, e) : more) = [(b, e) | abs e > 1.0e-12] ++ gather more
    gather [] = []

-- | @|u|^2k@ is @u^2k@.
normalPower :: (Expr, Double) -> (Expr, Double)
normalPower (Abs u, e) | isEven e = (u, e)
normalPower (u, e) = (u, e)

isWhole, isEven :: Double -> Bool
isWhole e = abs e < 1.0e6 && e == fromIntegral (round e :: Int)
isEven e = isWhole e && even (round e :: Int)

splitConstant :: [Term] -> (Double, [Term])
splitConstant ts =
  let (constants, rest) = partition (null . termFactors) ts
  in (sum (map termCoefficient constants), rest)

-- | The additive terms of an expression, in canonical order.
terms :: Expr -> [Term]
terms expr = case expr of
  Const c -> constant c
  Var _   -> atom expr 1
  Add a b -> addTerms (terms a) (terms b)
  Sub a b -> addTerms (terms a) (scale (-1) (terms b))
  Mul a b -> case multiply (terms a) (terms b) of
    Just ts -> ts
    Nothing -> product2 (whole (terms a)) (whole (terms b))
  Div a b -> case terms b of
    []  -> atom (Div (canonicalise a) (Const 0)) 1
    tsb ->
      let reciprocal = power (whole tsb) (-1)
      in case multiply (terms a) [reciprocal] of
           Just ts -> ts
           Nothing -> product2 (whole (terms a)) reciprocal
  Pow a (Const k)
    | k == 0 -> constant 1
    | k == 2, tsa <- terms a, length tsa > 1, Just ts <- multiply tsa tsa -> ts
    | otherwise -> positivePower (terms a) k
  Pow a b -> case (terms a, terms b) of
    -- A constant base makes it an exponential: c^u = exp(u log c).
    ([Term c []], tsb) | c /= 0 -> terms (Exp (fromTerms (scale (log (abs c)) tsb)))
    (tsa, tsb) -> atom (Pow (magnitude (fromTerms tsa)) (fromTerms tsb)) 1
  Sqrt a -> positivePower (terms a) 0.5
  Exp a  ->
    let (shift, rest) = splitConstant (terms a)
        c = exp shift
    in if isInfinite c || c == 0
         then atom (Exp (fromTerms (terms a))) 1
         else [Term c [(Exp (fromTerms rest), 1) | not (null rest)]]
  Log a  -> logarithm (terms a)
  Sin a  -> sinusoid 0 (terms a)
  Cos a  -> sinusoid (pi / 2) (terms a)
  Tanh a -> odd' Tanh (terms a)
  Abs a  -> positivePower (terms a) 1
  Gamma a -> atom (Gamma (canonicalise a)) 1
  Zeta a  -> atom (Zeta (canonicalise a)) 1
  -- Left exactly as it is. Rewriting inside a binder would have to respect
  -- scope, and nothing downstream needs it.
  Sum {} -> atom expr 1
  where
    product2 x y = [timesTerm x y]

    -- A sum as a single factor, with its leading coefficient pulled out so
    -- that 2x + 6 and x + 3 share a base.
    whole :: [Term] -> Term
    whole [t] = t
    whole ts  = case leading ts of
      0 -> Term 0 []
      k -> Term k [(fromTerms (scale (1 / k) ts), 1)]

    power :: Term -> Double -> Term
    power (Term c fs) e = tidyFactors (signum c * abs c ** e) [(b, x * e) | (b, x) <- fs]

    leading :: [Term] -> Double
    leading ts = case [termCoefficient t | t <- ts, not (null (termFactors t))] of
      (c : _) -> c
      []      -> sum (map termCoefficient ts)

    -- |t|^k, which is what Pow, Sqrt and Abs all are in this language.
    positivePower :: [Term] -> Double -> [Term]
    positivePower [] k = if k > 0 then [] else constant 1
    positivePower ts k =
      let Term c fs = whole ts
      in [ tidyFactors (abs c ** k)
             [ if isEven (x * k) then (b, x * k)
               else if isEven x then (b, x * k) `evenBase` b
               else (magnitude b, x * k)
             | (b, x) <- fs ] ]

    -- (u^2)^0.5 is |u|, so a fractional or odd power of an even power needs
    -- the magnitude back.
    evenBase :: (Expr, Double) -> Expr -> (Expr, Double)
    evenBase (_, e) b = (magnitude b, e)

    magnitude :: Expr -> Expr
    magnitude u
      | provablyNonNegative u = u
      | otherwise             = Abs u

    logarithm :: [Term] -> [Term]
    logarithm ts = case whole ts of
      Term c fs | c /= 0 ->
        foldl addTerms (constant (log (abs c))) (map logFactor fs)
      _ -> atom (Log (Const 0)) 1

    logFactor :: (Expr, Double) -> [Term]
    logFactor (Exp u, e) = scale e (terms u)
    logFactor (Abs u, e) = scale e (atom (Log u) 1)
    logFactor (u, e)     = scale e (atom (Log u) 1)

    -- f(-u) = -f(u): make the leading coefficient positive.
    odd' :: (Expr -> Expr) -> [Term] -> [Term]
    odd' f ts
      | null ts      = []
      | leading ts < 0 = scale (-1) (atom (f (fromTerms (scale (-1) ts))) 1)
      | otherwise    = atom (f (fromTerms ts)) 1

    -- sin(u + phase) with a positive leading coefficient in u and the phase
    -- in (-pi/2, pi/2]. Cosine is the same function a quarter turn on, so
    -- both spellings of one wave arrive at one form.
    sinusoid :: Double -> [Term] -> [Term]
    sinusoid extra ts
      | null rest = constant (sin (shift + extra))
      | leading rest < 0 = wave (-1) (scale (-1) rest) (negate (shift + extra))
      | otherwise = wave 1 rest (shift + extra)
      where
        (shift, rest) = splitConstant ts

    wave :: Double -> [Term] -> Double -> [Term]
    wave sign u phase =
      let turns = fromIntegral (round (phase / pi) :: Integer) :: Double
          reduced0 = phase - turns * pi
          flips = if even (round turns :: Integer) then 1 else -1
          (reduced, flips')
            | reduced0 <= negate (pi / 2) + 1.0e-9 = (pi / 2, negate flips)
            | abs (reduced0 - pi / 2) <= 1.0e-9    = (pi / 2, flips)
            | abs reduced0 <= 1.0e-12              = (0, flips)
            | otherwise                            = (reduced0, flips)
          body | reduced == pi / 2 = Cos (fromTerms u)
               | otherwise = Sin (fromTerms (u ++ constant reduced))
      in scale (sign * flips') (atom body 1)

-- Back to an expression -----------------------------------------------------------

-- | Rebuild an expression: highest-order terms first, the constant last,
-- and subtraction instead of adding a negative.
fromTerms :: [Term] -> Expr
fromTerms ts = case sortBy display ts of
  []       -> Const 0
  (t : rest) -> foldl append (single t) rest
  where
    append acc t
      | termCoefficient t < 0 = Sub acc (single t { termCoefficient = negate (termCoefficient t) })
      | otherwise             = Add acc (single t)

    display a b =
      compare (rank a) (rank b) <> compare (termFactors a) (termFactors b)
    rank (Term _ fs)
      | null fs   = (1 :: Int, 0, 0)
      | otherwise = (0, negate (sum (map snd fs)), sum (map (countNodes . fst) fs))

    single (Term c fs) =
      let (above, below) = partition ((> 0) . snd) fs
          top = productOf above
          bottom = productOf [(b, negate e) | (b, e) <- below]
      in case (top, bottom) of
           (Nothing, Nothing) -> Const c
           (Just n, Nothing)  -> coefficient c n
           (Nothing, Just d)  -> Div (Const c) d
           (Just n, Just d)   -> Div (coefficient c n) d

    coefficient c e
      | c == 1    = e
      | otherwise = Mul (Const c) e

    productOf fs = case map raised fs of
      []       -> Nothing
      (p : ps) -> Just (foldl Mul p ps)

    -- Whole powers of a possibly negative base must not go through Pow,
    -- which takes the magnitude first: x * x * x is a cube, x ^ 3 is not.
    raised (b, e)
      | e == 1 = b
      | isWhole e, e <= 4 = foldl Mul b (replicate (round e - 1) b)
      | isEven e = Pow (Mul b b) (Const (e / 2))
      | isWhole e, not (provablyNonNegative b) =
          Mul b (Pow (Mul b b) (Const ((e - 1) / 2)))
      | otherwise = case b of
          Abs u -> Pow u (Const e)
          _     -> Pow b (Const e)
