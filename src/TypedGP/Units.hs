-- | Units of measurement, and what they say about a law before any search.
--
-- A law cannot depend on whether lengths are written in metres or in feet.
-- That forces it into the form
--
-- > y = U * f(p1, p2, ...)
--
-- where @U@ is a product of powers of the inputs with the units of @y@, and
-- every @p@ is a product of powers without units (Buckingham 1914). There are
-- fewer @p@ than inputs, by the number of independent units, so the search for
-- @f@ is smaller than the search for @y@, and no candidate can add metres to
-- seconds.
--
-- This module works out @U@ and the @p@, and checks a finished formula. The
-- search itself does not know that units exist.
module TypedGP.Units
  ( Dimension
  , Unit (..)
  , parseUnit
  , parseUnits
  , renderDimension
  , constantsOfNature
  , dimensionOf
  , neededUnits
  , Reduction (..)
  , reductions
  , reduceDataset
  , restore
  ) where

import Data.Char (isAlpha, isDigit, isSpace)
import Data.List (sortOn, subsequences)
import Data.Ratio (denominator, numerator)

import TypedGP.Canonical (Term (..), terms)
import TypedGP.Data.Dataset (DataPoint (..), Dataset, datasetPoints, datasetVariables, mkDataset, parseDouble, splitOn)
import TypedGP.Expr (Expr (..), VarName, childrenOf, mapChildren)

-- | Exponents of the base units, in alphabetical order, none of them zero.
type Dimension = [(String, Rational)]

-- | A unit is a dimension and its size in base units: a kilometre is 1000 m.
data Unit = Unit
  { unitSize :: !Double
  , unitDimension :: !Dimension
  } deriving (Eq, Show)

plus, minus :: Dimension -> Dimension -> Dimension
plus a b = [ (n, p) | n <- merge (map fst a) (map fst b), let p = at n a + at n b, p /= 0 ]
  where
    merge xs [] = xs
    merge [] ys = ys
    merge (x : xs) (y : ys)
      | x < y = x : merge xs (y : ys)
      | x > y = y : merge (x : xs) ys
      | otherwise = x : merge xs ys
minus a b = plus a (power (-1) b)

at :: String -> Dimension -> Rational
at n = maybe 0 id . lookup n

power :: Rational -> Dimension -> Dimension
power k d = [ (n, k * p) | (n, p) <- d, k * p /= 0 ]

timesUnit :: Unit -> Unit -> Unit
timesUnit (Unit s d) (Unit t e) = Unit (s * t) (plus d e)

raise :: Rational -> Unit -> Unit
raise k (Unit s d) = Unit (s ** fromRational k) (power k d)

-- Reading units -----------------------------------------------------------

known :: [(String, Unit)]
known =
  [ (n, Unit 1 [(n, 1)]) | n <- ["m", "s", "K", "A", "mol", "cd", "kg"] ] ++
  [ ("g", Unit 1.0e-3 [("kg", 1)]), ("t", Unit 1000 [("kg", 1)])
  , ("min", Unit 60 [("s", 1)]), ("h", Unit 3600 [("s", 1)]), ("day", Unit 86400 [("s", 1)])
  , ("L", Unit 1.0e-3 [("m", 3)]), ("bar", Unit 1.0e5 pascal)
  , ("ft", Unit 0.3048 [("m", 1)]), ("in", Unit 0.0254 [("m", 1)])
  , ("Hz", Unit 1 [("s", -1)]), ("N", Unit 1 newton), ("Pa", Unit 1 pascal)
  , ("J", Unit 1 joule), ("W", Unit 1 (minus joule [("s", 1)]))
  , ("C", Unit 1 [("A", 1), ("s", 1)]), ("V", Unit 1 volt)
  , ("ohm", Unit 1 ohm), ("F", Unit 1 (minus [("A", 1), ("s", 1)] volt))
  , ("H", Unit 1 (plus ohm [("s", 1)])), ("Wb", Unit 1 (plus volt [("s", 1)]))
  , ("T", Unit 1 (minus (plus volt [("s", 1)]) [("m", 2)]))
  , ("eV", Unit 1.602176634e-19 joule), ("rad", Unit 1 []), ("deg", Unit (pi / 180) [])
  ]
  where
    newton = [("kg", 1), ("m", 1), ("s", -2)]
    pascal = [("kg", 1), ("m", -1), ("s", -2)]
    joule  = [("kg", 1), ("m", 2), ("s", -2)]
    volt   = minus joule [("A", 1), ("s", 1)]
    ohm    = minus volt [("A", 1)]

prefixes :: [(Char, Double)]
prefixes = [('n', 1.0e-9), ('u', 1.0e-6), ('m', 1.0e-3), ('c', 1.0e-2), ('k', 1.0e3), ('M', 1.0e6), ('G', 1.0e9)]

-- | Reads @kg m^2 / s^2@, @J@, @km/h@, @1@. As in print, everything after a
-- slash up to the next one is below it: @J/mol K@ is @J/(mol K)@. An unknown
-- name such as @dollar@ or @person@ is taken as a base unit of its own if it is
-- written in braces, @{dollar}@; anywhere else it is an error, because it is
-- more often a typing mistake.
parseUnit :: String -> Either String Unit
parseUnit text = case splitOn '/' text of
  [] -> Left "an empty unit"
  (top : below) -> do
    above <- side top
    under <- mapM side below
    Right (foldl timesUnit above (map (raise (-1)) under))
  where
    side s = do
      factors <- mapM factor (words (map spaced s))
      if null factors then Left ("an empty part in the unit " ++ show text) else Right (foldr1 timesUnit factors)
    spaced c = if c == '*' then ' ' else c

    factor w = case break (== '^') w of
      ("1", "") -> Right (Unit 1 [])
      (name, "") -> trailing name
      (name, _ : e) -> do
        u <- named name
        k <- maybe (Left ("cannot read the exponent in " ++ show w)) Right (fraction (filter (`notElem` "()") e))
        Right (raise k u)
    -- m2 for m^2
    trailing w = case span (not . isDigit) w of
      (name, digits) | not (null name), not (null digits), all isDigit digits, last name /= '}' ->
        fmap (raise (fromIntegral (wholeOf digits))) (named name)
      _ -> named w

    named w
      | ('{' : rest) <- w, not (null rest), last rest == '}', all isAlpha (init rest), length rest > 1 =
          Right (Unit 1 [(init rest, 1)])
      | Just u <- lookup w known = Right u
      | (p : rest) <- w, Just k <- lookup p prefixes, Just (Unit s d) <- lookup rest known = Right (Unit (k * s) d)
      | otherwise = Left ("unknown unit " ++ show w ++ "; write {" ++ filter isAlpha w ++ "} to make it a unit of its own")

fraction :: String -> Maybe Rational
fraction s = parseDouble s >>= nearFraction

wholeOf :: String -> Int
wholeOf = foldl (\n c -> 10 * n + (fromEnum c - fromEnum '0')) 0

-- | @m=kg, v=km/h@
parseUnits :: String -> Either String [(VarName, Unit)]
parseUnits text = mapM one (filter (any (not . isSpace)) (splitOn ',' text))
  where
    one part = case break (== '=') part of
      (name, _ : u) | [n] <- words name -> fmap ((,) n) (parseUnit u)
      _ -> Left ("expected NAME=UNIT, got " ++ show part)

renderDimension :: Dimension -> String
renderDimension [] = "1"
renderDimension d = unwords (map one (filter ((> 0) . snd) d ++ filter ((< 0) . snd) d))
  where
    one (n, 1) = n
    one (n, p)
      | denominator p == 1 = n ++ "^" ++ show (numerator p)
      | otherwise = n ++ "^(" ++ show (numerator p) ++ "/" ++ show (denominator p) ++ ")"

-- | Constants a law may need and a table of measurements never lists.
constantsOfNature :: [(String, (Double, String))]
constantsOfNature =
  [ ("c", (299792458, "m/s")), ("G", (6.67430e-11, "m^3 / kg s^2")), ("h", (6.62607015e-34, "J s"))
  , ("hbar", (1.054571817e-34, "J s")), ("kB", (1.380649e-23, "J/K")), ("R", (8.314462618, "J / mol K"))
  , ("qe", (1.602176634e-19, "C")), ("eps0", (8.8541878128e-12, "F/m")), ("mu0", (1.25663706212e-6, "H/m"))
  , ("g0", (9.80665, "m/s^2")), ("sigma", (5.670374419e-8, "W / m^2 K^4"))
  ]

-- Checking a formula --------------------------------------------------------

-- | The units of a formula when every number in it is a plain number, or why it
-- has none.
dimensionOf :: [(VarName, Dimension)] -> Expr -> Either String Dimension
dimensionOf units = go
  where
    go expr = case expr of
      Const _ -> Right []
      Var v   -> maybe (Left ("no units were given for " ++ v)) Right (lookup v units)
      Add a b -> same "add" a b
      Sub a b -> same "subtract" a b
      Mul a b -> plus <$> go a <*> go b
      Div a b -> minus <$> go a <*> go b
      Pow a b -> do
        base <- go a
        plain "an exponent" b
        case b of
          _ | null base -> Right []
          Const c | Just k <- nearFraction c -> Right (power k base)
          _ -> Left ("raises " ++ renderDimension base ++ " to a power that is not a simple fraction")
      Sqrt a  -> power (1 / 2) <$> go a
      Abs a   -> go a
      Sum i lo hi body -> do
        plain "a bound" lo
        plain "a bound" hi
        dimensionOf ((i, []) : units) body
      _ -> mapM_ (plain "the argument of a function") (childrenOf expr) >> Right []

    same what (Const 0) b = what `seq` go b
    same what a (Const 0) = what `seq` go a
    same what a b = do
      da <- go a
      db <- go b
      if da == db then Right da
        else Left ("would " ++ what ++ " " ++ renderDimension da ++ " and " ++ renderDimension db)

    plain what e = go e >>= \d ->
      if null d then Right () else Left ("uses " ++ renderDimension d ++ " as " ++ what)

-- | For each term of a sum, the units its coefficient has to carry for the
-- formula to have the given units. All plain numbers: the law is consistent as
-- it stands. A 'Left' cannot be repaired by any choice of units.
neededUnits :: [(VarName, Dimension)] -> Dimension -> Expr -> [(Expr, Either String Dimension)]
neededUnits units target expr =
  [ (shown, fmap (minus target) (dimensionOf units shown))
  | t <- terms expr
  , let shown = foldr times (Const 1) [ if p == 1 then f else Pow f (Const p) | (f, p) <- termFactors t ] ]
  where
    times a (Const 1) = a
    times a b = Mul a b

-- | A fraction with a denominator up to 12, if the number is one.
nearFraction :: Double -> Maybe Rational
nearFraction x
  | isNaN x || isInfinite x || abs x > 1000 = Nothing
  | otherwise = case [ r | q <- [1 .. 12 :: Integer], let p = round (x * fromInteger q) :: Integer
                         , let r = fromInteger p / fromInteger q, abs (fromRational r - x) < 1.0e-9 ] of
      (r : _) -> Just r
      []      -> Nothing

-- Reducing a problem --------------------------------------------------------

-- | One way of writing the law as @scale * f(groups)@.
data Reduction = Reduction
  { rdScale :: ![(VarName, Rational)]
    -- ^ Powers of the inputs whose product has the units of the target.
  , rdGroups :: ![(VarName, [(VarName, Rational)])]
    -- ^ Named products without units.
  } deriving (Eq, Show)

-- | The ways of reducing a problem, simplest exponents first. Each picks a set
-- of inputs whose units are independent and span the rest, and measures all
-- other inputs in terms of them. They describe the same laws, but @f@ can be
-- simpler in one than in another.
--
-- 'Left' if no product of inputs has the units of the target: then a constant
-- with units is missing from the problem.
reductions :: [(VarName, Dimension)] -> Dimension -> Either String [Reduction]
reductions units target
  | null found = Left ("no combination of the inputs has the units " ++ renderDimension target
      ++ ". The law needs a constant with units that is not in the data; name it with --constants.")
  | otherwise = Right (sortOn cost found)
  where
    names = map fst units
    rank = maximum (0 : [ length s | s <- candidateSets, fullRank (map dimensionFor s) ])
    -- Never more independent units than base units.
    bases = length (foldr merge [] (map (map fst . snd) units))
    merge xs acc = [ x | x <- xs, x `notElem` acc ] ++ acc
    candidateSets = [ s | s <- subsequences names, length s <= bases ]
    dimensionFor n = maybe [] id (lookup n units)
    found = [ Reduction u groups
            | s <- candidateSets, length s == rank, fullRank [ dimensionFor n | n <- s ]
            , let basis = [ (n, dimensionFor n) | n <- s ]
            , Just u <- [combination basis target]
            , Just groups <- [ sequence [ fmap (\ws -> (label k, (n, 1) : [ (v, -w) | (v, w) <- ws ]))
                                               (combination basis (dimensionFor n))
                                        | (k, n) <- zip [1 :: Int ..] (filter (`notElem` s) names) ] ] ]
    label k = head' [ c | c <- [ "p" ++ replicate j '_' ++ show k | j <- [0 ..] ], c `notElem` names ]
    head' xs = case xs of { (x : _) -> x; [] -> "p" }
    cost r = sum [ weigh p | (_, p) <- rdScale r ++ concatMap snd (rdGroups r) ]
    weigh p = abs (fromRational p) + (if denominator p == 1 then 0 else 2) :: Double

fullRank :: [Dimension] -> Bool
fullRank ds = and [ combination [ (show j, d) | (j, d) <- others i ] di == Nothing | (i, di) <- indexed ]
  where
    indexed = zip [0 :: Int ..] ds
    others i = [ x | x@(j, _) <- indexed, j < i ]

-- | Exponents with which the given units multiply to the wanted one. Exact
-- elimination on fractions; free exponents are set to 0.
combination :: [(VarName, Dimension)] -> Dimension -> Maybe [(VarName, Rational)]
combination basis wanted = fmap (filter ((/= 0) . snd)) (solve (map fst basis) rows)
  where
    base = foldr (\n acc -> if n `elem` acc then acc else n : acc) [] (map fst wanted ++ concatMap (map fst . snd) basis)
    rows = [ ([ at n d | (_, d) <- basis ], at n wanted) | n <- base ]
    solve [] rest = if all ((== 0) . snd) rest then Just [] else Nothing
    solve (v : vs) rest = case break ((/= 0) . lead . fst) rest of
      (_, []) -> fmap ((v, 0) :) (solve vs [ (drop 1 r, b) | (r, b) <- rest ])
      (before, (r, b) : after) -> do
        let k = lead r
            pivot = (map (/ k) (drop 1 r), b / k)
            clear (q, c) = (zipWith (\x y -> x - lead q * y) (drop 1 q) (fst pivot), c - lead q * snd pivot)
        others <- solve vs (map clear (before ++ after))
        Just ((v, snd pivot - sum (zipWith (*) (fst pivot) (map snd others))) : others)
    lead r = case r of { (x : _) -> x; [] -> 0 }

-- | The table of @y / scale@ against the groups. Fails if a power cannot be
-- taken on some row, such as the root of a negative input.
reduceDataset :: Reduction -> Dataset -> Either String Dataset
reduceDataset r ds = mapM row (datasetPoints ds) >>= mkDataset names
  where
    -- A law with no group left is a constant. A dataset needs a column.
    names = if null (rdGroups r) then datasetVariables ds else map fst (rdGroups r)
    row p = do
      u <- amount (dpInputs p) (rdScale r)
      gs <- if null (rdGroups r) then Right (map snd (dpInputs p))
              else mapM (amount (dpInputs p) . snd) (rdGroups r)
      if u == 0 then Left "an input that carries the units is zero on some row"
        else Right (gs, dpTarget p / u)
    amount env ws = do
      parts <- mapM (\(v, k) -> raised k (maybe 0 id (lookup v env))) ws
      Right (product parts)
    raised k x
      | denominator k == 1, x /= 0 || k > 0 = Right (x ^^ numerator k)
      | x > 0 = Right (x ** fromRational k)
      | otherwise = Left "an input that has to be raised to a negative or broken power is zero or negative on some row"

-- | Undo the reduction in a formula for @y / scale@.
restore :: Reduction -> Expr -> Expr
restore r f = Mul (asProduct (rdScale r)) (go f)
  where
    go e = case e of
      Var v | Just ws <- lookup v (rdGroups r) -> asProduct ws
      _ -> mapChildren go e

-- | A product of powers with the negative ones below a line.
asProduct :: [(VarName, Rational)] -> Expr
asProduct ws = case (side [ w | w <- ws, snd w > 0 ], side [ (v, -k) | (v, k) <- ws, k < 0 ]) of
  (Nothing, Nothing) -> Const 1
  (Just a, Nothing)  -> a
  (Nothing, Just b)  -> Div (Const 1) b
  (Just a, Just b)   -> Div a b
  where
    side [] = Nothing
    side xs = Just (foldr1 Mul (map one xs))
    one (v, k)
      | denominator k == 1, k <= 4 = foldr1 Mul (replicate (fromInteger (numerator k)) (Var v))
      | otherwise = Pow (Var v) (Const (fromRational k))
