{-# LANGUAGE CPP #-}
-- | Linear recurrences with polynomial coefficients, guessed from exact terms.
--
-- A recurrence of order r and degree d is
--
-- >  p_r(n) a(n+r) + ... + p_1(n) a(n+1) + p_0(n) a(n) = 0
--
-- with each p_i a polynomial of degree at most d. Its (r+1)(d+1) coefficients
-- are unknowns, and every n gives one linear equation in them, so a recurrence
-- is a vector in the null space of a matrix built from the terms. Shapes are
-- tried smallest first. For each, the null space of the first equations is
-- found modulo a large prime, which is fast, and only a vector that also holds
-- modulo the prime on every later equation is computed again exactly over the
-- rationals. A recurrence is reported only if it holds exactly on at least
-- 'checkedAtLeast' equations that were not used to find it.
--
-- This finds a recurrence when one of the tried shapes exists and there are
-- enough terms. "Nothing found" means only that no shape up to the limit fits;
-- it is not a proof that the sequence has no recurrence.
module TypedGP.Exact.Recurrence
  ( Recurrence (..)
  , Guess (..)
  , ClosedForm (..)
  , guess
  , defaultUnknowns
  , checkedAtLeast
  , renderRecurrence
  , renderClosedForm
  , renderPolynomial
  , closedForm
  , closedFormValue
  , holdsOn
  , rationalRoots
  ) where

import Data.List (sortOn, tails)
-- foldl' is in the Prelude from base 4.20 (GHC 9.10).
#if !MIN_VERSION_base(4,20,0)
import Data.List (foldl')
#endif
import Data.Ratio (denominator, numerator, (%))

data Recurrence = Recurrence
  { recOrder :: !Int
  , recDegree :: !Int
  , recPolynomials :: ![[Integer]]
    -- ^ p_0 .. p_r, each as coefficients of 1, n, n^2, ...; integers with no
    -- common factor, and the leading polynomial's top coefficient positive.
  }
  deriving (Eq, Show)

data Guess = Guess
  { guessFound :: !(Maybe Recurrence)
  , guessTerms :: !Int
    -- ^ Terms given.
  , guessFitted :: !Int
    -- ^ Equations used to find the recurrence.
  , guessChecked :: !Int
    -- ^ Later equations it was checked on, exactly.
  , guessShapes :: !Int
    -- ^ Shapes tried.
  , guessLimit :: !Int
    -- ^ The largest number of unknowns tried.
  , guessClosed :: !(Maybe ClosedForm)
  }
  deriving (Show)

-- | A closed form, checked on every given term.
data ClosedForm
  = Exponential [(Rational, Int, Rational)]
    -- ^ The sum of c n^j b^n over the triples (c, j, b).
  | Hypergeometric Rational Rational [Rational] [Rational]
    -- ^ @Hypergeometric a0 c tops bottoms@ is a0 c^n times the product of the
    -- rising factorials (t)_n over the tops, divided by those over the bottoms.
  deriving (Eq, Show)

-- | The largest number of unknowns, (r+1)(d+1), tried by default.
defaultUnknowns :: Int
defaultUnknowns = 40

-- | Equations a recurrence must hold on beyond those used to find it.
checkedAtLeast :: Int
checkedAtLeast = 10

-- | Extra equations beyond the number of unknowns, used when fitting.
extraFitted :: Int
extraFitted = 2

-- | The prime for the fast pass: 2^61 - 1.
prime :: Integer
prime = 2305843009213693951

guess :: Int -> [Rational] -> Guess
guess limit xs = go shapes 0
  where
    total = length xs
    shapes = sortOn (\(r, d) -> ((r + 1) * (d + 1), r))
               [ (r, d) | r <- [1 .. limit], d <- [0 .. limit], (r + 1) * (d + 1) <= limit
                        , (r + 1) * (d + 1) + extraFitted + checkedAtLeast + r <= total ]
    go [] tried = Guess Nothing total 0 0 tried limit Nothing
    go ((r, d) : rest) tried = case tryShape xs r d of
      Just (rec, fitted, checked) -> Guess (Just rec) total fitted checked (tried + 1) limit (closedForm rec xs)
      Nothing -> go rest (tried + 1)

-- | Equation k: the coefficients of the unknowns, ordered p_0's then p_1's.
equations :: [Rational] -> Int -> Int -> [[Rational]]
equations xs r d =
  [ [ fromIntegral k ^ j * a | a <- window, j <- [0 .. d] ]
  | (k, w) <- zip [0 :: Integer ..] (tails xs), let window = take (r + 1) w, length window == r + 1 ]

tryShape :: [Rational] -> Int -> Int -> Maybe (Recurrence, Int, Int)
tryShape xs r d = fit (unknowns + extraFitted)
  where
    unknowns = (r + 1) * (d + 1)
    rows = equations xs r d
    count = length rows
    fit f
      | f + checkedAtLeast > count = Nothing
      | otherwise = case mapM (mapM modular) (take f rows) of
          Nothing -> exact f
          Just modRows -> case nullModular modRows unknowns of
            [] -> Nothing
            [v] -> if all (\row -> maybe True (\mr -> dotModular mr v == 0) (mapM modular row)) (drop f rows)
                     then exact f
                     else Nothing
            _ -> fit (f + 1)
    exact f = case nullRational (take f rows) unknowns of
      [v] | all (\row -> sum (zipWith (*) row v) == 0) (drop f rows) ->
              let rec = normalise r d v
              in if all (all (== 0)) (take 1 (reverse (recPolynomials rec))) then Nothing
                 else Just (rec, f, count - f)
      _ -> Nothing

modular :: Rational -> Maybe Integer
modular q
  | denominator q `mod` prime == 0 = Nothing
  | otherwise = Just (numerator q `mod` prime * inverse (denominator q `mod` prime) `mod` prime)

inverse :: Integer -> Integer
inverse a = power a (prime - 2)
  where
    power _ 0 = 1
    power b e
      | even e = let h = power b (e `div` 2) in h * h `mod` prime
      | otherwise = b * power b (e - 1) `mod` prime

dotModular :: [Integer] -> [Integer] -> Integer
dotModular a b = foldl' (\acc (x, y) -> (acc + x * y) `mod` prime) 0 (zip a b)

-- | Reduced row echelon form, by a generic elimination: the field operations
-- are passed in. Returns the pivot rows with their pivot columns.
echelon :: (Eq a, Num a) => (a -> a) -> (a -> a) -> Int -> [[a]] -> [(Int, [a])]
echelon recip' reduce width = go 0 []
  where
    go col done remaining
      | col >= width = reverse done
      | otherwise = case break (\row -> reduce (row !! col) /= 0) remaining of
          (_, []) -> go (col + 1) done remaining
          (before, pivotRow : after) ->
            let scale = recip' (pivotRow !! col)
                pivot = map (\x -> reduce (x * scale)) pivotRow
                clear row = let c = row !! col in if reduce c == 0 then row else zipWith (\x p -> reduce (x - c * p)) row pivot
                done' = [ (pc, clear row) | (pc, row) <- done ]
            in go (col + 1) ((col, pivot) : done') (map clear (before ++ after))

-- | A basis of the null space, from the reduced echelon form: one vector for
-- each column without a pivot.
nullFrom :: Num a => Int -> [(Int, [a])] -> [[a]]
nullFrom width pivots =
  [ [ if c == free then 1 else maybe 0 (\row -> negate (row !! free)) (lookup c pivots) | c <- [0 .. width - 1] ]
  | free <- [0 .. width - 1], free `notElem` map fst pivots ]

nullModular :: [[Integer]] -> Int -> [[Integer]]
nullModular rows width = map (map (`mod` prime)) (nullFrom width (echelon inverse (`mod` prime) width rows))

nullRational :: [[Rational]] -> Int -> [[Rational]]
nullRational rows width = nullFrom width (echelon recip id width rows)

-- | Integer coefficients with no common factor, leading coefficient positive.
normalise :: Int -> Int -> [Rational] -> Recurrence
normalise r d v = Recurrence r d (chunks scaled)
  where
    common = foldl' lcm 1 (map denominator v)
    ints = [ numerator (x * fromInteger common) | x <- v ]
    g = foldl' gcd 0 ints
    reduced = if g == 0 then ints else map (`div` g) ints
    lead = case filter (/= 0) (reverse reduced) of
      (x : _) -> signum x
      [] -> 1
    scaled = map (* lead) reduced
    chunks [] = []
    chunks ys = take (d + 1) ys : chunks (drop (d + 1) ys)

-- | Does the recurrence hold on every equation the terms give?
holdsOn :: Recurrence -> [Rational] -> Bool
holdsOn rec xs = and
  [ sum [ fromInteger (evalPoly p k) * a | (p, a) <- zip (recPolynomials rec) window ] == 0
  | (k, w) <- zip [0 :: Integer ..] (tails xs), let window = take (recOrder rec + 1) w, length window == recOrder rec + 1 ]

evalPoly :: [Integer] -> Integer -> Integer
evalPoly cs n = foldr (\c acc -> c + n * acc) 0 cs

-- Closed forms ---------------------------------------------------------------

-- | A closed form for a recurrence of constant coefficients whose
-- characteristic polynomial has only rational roots, none zero, or for one of
-- order 1 whose polynomials split into rational linear factors; checked on
-- every term.
closedForm :: Recurrence -> [Rational] -> Maybe ClosedForm
closedForm rec xs = case [ c | c <- candidates, all (\(k, x) -> closedFormValue c k == Just x) (zip [0 ..] xs) ] of
  (c : _) -> Just c
  [] -> Nothing
  where
    candidates = maybe [] pure exponential ++ maybe [] pure hypergeometric
    polys = recPolynomials rec
    order = recOrder rec
    exponential
      | recDegree rec == 0 || all (\p -> all (== 0) (drop 1 p)) polys = do
          let charPoly = map (fromInteger . head0) polys
          roots <- rationalRoots charPoly
          if sum (map snd roots) /= order || any ((== 0) . fst) roots then Nothing else Just ()
          let basis = [ (j, b) | (b, m) <- sortOn (negate . abs . fst) roots, j <- [m - 1, m - 2 .. 0] ]
              system = [ [ fromIntegral k ^ j * b ^ k | (j, b) <- basis ] ++ [x] | (k, x) <- zip [0 :: Integer ..] (take order xs) ]
          coefficients <- solve order system
          Just (Exponential [ (c, j, b) | (c, (j, b)) <- zip coefficients basis, c /= 0 ])
      | otherwise = Nothing
    hypergeometric = case polys of
      [p0, p1] -> do
        (lead0, roots0) <- splits (map fromInteger p0)
        (lead1, roots1) <- splits (map fromInteger p1)
        a0 <- case xs of
          (x : _) | x /= 0 -> Just x
          _ -> Nothing
        -- p1(n) a(n+1) = -p0(n) a(n): the ratio is -lead0/lead1 times
        -- prod (n - root0) / prod (n - root1); n - root is n + t with t = -root.
        let tops = [ negate z | z <- roots0 ]
            bottoms = [ negate z | z <- roots1 ]
        if any (\t -> t <= 0 && denominator t == 1) bottoms then Nothing else Just ()
        Just (Hypergeometric a0 (negate lead0 / lead1) tops bottoms)
      _ -> Nothing
    head0 (c : _) = c
    head0 [] = 0
    splits p = do
      roots <- rationalRoots p
      let degree = length (dropWhileEnd0 p) - 1
      if sum (map snd roots) /= degree then Nothing else Just ()
      lead <- case reverse (dropWhileEnd0 p) of
        (l : _) -> Just l
        [] -> Nothing
      Just (lead, concat [ replicate m z | (z, m) <- roots ])
    dropWhileEnd0 = reverse . dropWhile (== 0) . reverse

-- | Value at index n, or Nothing where a power of zero or a division by zero
-- would be needed.
closedFormValue :: ClosedForm -> Integer -> Maybe Rational
closedFormValue cf n = case cf of
  Exponential ts -> Just (sum [ c * fromInteger n ^ j * b ^ n | (c, j, b) <- ts ])
  Hypergeometric a0 c tops bottoms ->
    let den = product [ rising b n | b <- bottoms ]
    in if den == 0 then Nothing else Just (a0 * c ^ n * product [ rising t n | t <- tops ] / den)
  where
    rising x k = product [ x + fromInteger i | i <- [0 .. k - 1] ]

-- | Solve a square system given as augmented rows, if it has one solution.
solve :: Int -> [[Rational]] -> Maybe [Rational]
solve width rows =
  let pivots = echelon recip id width rows
  in if map fst pivots == [0 .. width - 1] then Just [ last' row | (_, row) <- pivots ] else Nothing
  where
    last' = foldl' (\_ x -> x) 0

-- | The rational roots of a polynomial (coefficients from the constant up) with
-- their multiplicities; Nothing if its coefficients are too large to search.
rationalRoots :: [Rational] -> Maybe [(Rational, Int)]
rationalRoots p0
  | all (== 0) p0 = Nothing
  | otherwise = go (integral p0)
  where
    integral p = let m = foldl' lcm 1 (map denominator p) in map (\c -> numerator (c * fromInteger m)) p
    go p =
      let q = reverse (dropWhile (== 0) (reverse p))
          zeros = length (takeWhile (== 0) q)
          rest = drop zeros q
      in case rest of
           [] -> Just []
           [_] -> Just [ (0, zeros) | zeros > 0 ]
           (c0 : _) -> do
             let lead = last rest
             if abs c0 > 10 ^ (12 :: Int) || abs lead > 10 ^ (12 :: Int) then Nothing else Just ()
             let cands = [ s * (a % b) | a <- divisorsOf (abs c0), b <- divisorsOf (abs lead), s <- [1, -1], gcd a b == 1 ]
                 found = multiplicities (map fromInteger rest) cands
             Just ([ (0, zeros) | zeros > 0 ] ++ found)
    divisorsOf m = let small = [ d | d <- takeWhile (\d -> d * d <= m) [1 ..], m `mod` d == 0 ]
                   in foldr (\d acc -> d : (if d * d == m then acc else m `div` d : acc)) [] small
    multiplicities p cands = [ (z, m) | z <- cands, let m = count p z, m > 0 ]
    count p z = case divideBy p z of
      Just p' -> 1 + count p' z
      Nothing -> 0 :: Int
    -- Synthetic division by (n - z), if z is a root.
    divideBy :: [Rational] -> Rational -> Maybe [Rational]
    divideBy p z
      | length p < 2 = Nothing
      | otherwise =
          let hi = reverse p
              qs = scanl1 (\acc c -> acc * z + c) hi
              remainder = last qs
          in if remainder == 0 then Just (reverse (init qs)) else Nothing

-- Rendering --------------------------------------------------------------

renderPolynomial :: [Integer] -> String
renderPolynomial cs = case [ (j, c) | (j, c) <- reverse (zip [0 :: Int ..] cs), c /= 0 ] of
  [] -> "0"
  (first : rest) -> start first ++ concatMap more rest
  where
    start (j, c) = (if c < 0 then "-" else "") ++ body j (abs c)
    more (j, c) = (if c < 0 then " - " else " + ") ++ body j (abs c)
    body 0 c = show c
    body j c = (if c == 1 then "" else show c) ++ "n" ++ (if j == 1 then "" else "^" ++ show j)

renderRecurrence :: Recurrence -> String
renderRecurrence rec = joined ++ " = 0"
  where
    parts = [ (p, i) | (i, p) <- reverse (zip [0 :: Int ..] (recPolynomials rec)), any (/= 0) p ]
    joined = case parts of
      [] -> "0"
      (first : rest) -> term True first ++ concatMap (term False) rest
    term isFirst (p, i) =
      let negative = all (<= 0) p
          shown = if negative then map negate p else p
          sign | isFirst = if negative then "-" else ""
               | otherwise = if negative then " - " else " + "
          monomial = length (filter (/= 0) shown) == 1
          factor
            | shown == [1] = ""
            | monomial = renderPolynomial shown ++ " "
            | otherwise = "(" ++ renderPolynomial shown ++ ") "
      in sign ++ factor ++ "a(n" ++ (if i == 0 then "" else "+" ++ show i) ++ ")"

renderClosedForm :: ClosedForm -> String
renderClosedForm cf = case cf of
  Exponential [] -> "0"
  Exponential (t : ts) -> first t ++ concatMap more ts
  Hypergeometric a0 c tops bottoms ->
    let front = factorOf a0 ++ (if c == 1 then "" else base c ++ "^n")
        num = unwords [ "(" ++ rat t ++ ")_n" | t <- tops ]
        den = unwords [ "(" ++ rat b ++ ")_n" | b <- bottoms ]
        upper = unwords (filter (not . null) [front, num])
    in (if null upper then "1" else upper) ++ (if null den then "" else " / " ++ (if length bottoms > 1 then "(" ++ den ++ ")" else den))
  where
    first (c, j, b) = (if c < 0 then "-" else "") ++ piece (abs c) j b
    more (c, j, b) = (if c < 0 then " - " else " + ") ++ piece (abs c) j b
    piece c j b =
      let factors = [ "n" ++ (if j == 1 then "" else "^" ++ show j) | j > 0 ] ++ [ base b ++ "^n" | b /= 1 ]
      in case factors of
           [] -> rat c
           _ -> (if c == 1 then "" else rat c ++ " ") ++ unwords factors
    factorOf a = if a == 1 then "" else rat a
    base b = if b < 0 || denominator b /= 1 then "(" ++ rat b ++ ")" else rat b
    rat q = if denominator q == 1 then show (numerator q) else show (numerator q) ++ "/" ++ show (denominator q)
