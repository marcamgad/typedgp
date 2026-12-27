-- | Partial differential equations from a quantity measured over space and time.
--
-- > du/dt = sum of c * d^k (u^m) / dx^k,   k = 0..3, m = 1..3
--
-- Third derivatives of noisy measurements are worthless, so none is taken. Both
-- sides are multiplied by a smooth bump that is zero at the edge of a small
-- window, integrated over the window, and every derivative is moved onto the
-- bump by partial integration, where it is known exactly (the weak form;
-- Messenger and Bortz 2021 use it the same way). Each window gives one row of
-- an ordinary regression.
module TypedGP.Fields
  ( Field (..)
  , mkField
  , FieldTerm (..)
  , FieldLaw (..)
  , discoverField
  , renderField
  , renderTerm
  ) where

import Data.List (sort, transpose)
import Numeric (showFFloat, showGFloat)

import TypedGP.Dynamics (sparseFit)
import TypedGP.Vector (fromList)

-- | Values on a grid, one row for each time.
data Field = Field
  { fdTimes :: ![Double]
  , fdPlaces :: ![Double]
  , fdValues :: ![[Double]]
  } deriving (Eq, Show)

-- | From rows of time, place and value, in any order. The grid has to be
-- complete and evenly spaced.
mkField :: [[Double]] -> Either String Field
mkField rows
  | any ((/= 3) . length) rows = Left "every row needs a time, a place and a value"
  | nt < 20 || nx < 20 = Left "a field needs at least 20 times and 20 places"
  | length rows /= nt * nx || map (take 2) ordered /= [ [t, x] | t <- times, x <- places ] =
      Left "every place needs exactly one value at every time"
  | not (even' times && even' places) = Left "times and places must be evenly spaced"
  | otherwise = Right (Field times places (chunks (concatMap (drop 2) ordered)))
  where
    ordered = sort rows
    times = distinct [ t | (t : _) <- rows ]
    places = distinct [ x | [_, x, _] <- rows ]
    distinct = map minimum . groups . sort
    groups xs = case xs of { [] -> []; (x : _) -> let (a, b) = span (== x) xs in a : groups b }
    nt = length times
    nx = length places
    chunks vs = case splitAt nx vs of { ([], _) -> []; (a, b) -> a : chunks b }
    even' vs = let ds = zipWith (-) (drop 1 vs) vs
               in null ds || maximum ds - minimum ds <= 1.0e-3 * maximum ds

-- | @FieldTerm k m@ is the k-th derivative in space of the m-th power.
data FieldTerm = FieldTerm !Int !Int
  deriving (Eq, Ord, Show)

data FieldLaw = FieldLaw
  { flTerms :: ![(Double, Double, FieldTerm)]
    -- ^ Coefficient, standard error, term.
  , flUnseen :: !Double
    -- ^ What is left over on windows in the last quarter of the time, which was
    -- not used, as a share of what there was to explain.
  , flWindows :: !Int
  } deriving (Eq, Show)

discoverField :: Field -> Either String FieldLaw
discoverField field
  | any (any (\v -> isNaN v || isInfinite v)) (fdValues field) = Left "the field contains values that are not numbers"
  | null early || null late = Left "the field is too small to divide into windows"
  -- Rounding errors have an equation too.
  | lt * maximum (0 : map abs (rate early ++ rate late)) < 1.0e-9 = Right (FieldLaw [] 0 (length early))
  | otherwise = Right FieldLaw
      { flTerms = found
      , flUnseen = leftOver
      , flWindows = length early }
  where
    nt = length (fdTimes field)
    nx = length (fdPlaces field)
    cut = (3 * nt) `div` 4
    -- Half widths of a window, in grid steps.
    ht = max 4 (nt `div` 12)
    hx = max 5 (nx `div` 12)
    starts size half = [0, max 1 (half `div` 2) .. size - 2 * half - 1]
    early = [ (i, j) | i <- starts cut ht, j <- starts nx hx ]
    late = [ (cut + i, j) | i <- starts (nt - cut) ht, j <- starts nx hx ]

    step vs = case vs of { (a : b : _) -> b - a; _ -> 1 }
    bumpT = [ derivatives (fromIntegral (i - ht) / fromIntegral ht) | i <- [0 .. 2 * ht] ]
    bumpX = [ derivatives (fromIntegral (i - hx) / fromIntegral hx) | i <- [0 .. 2 * hx] ]
    order k = map (\ds -> case drop k ds of { (d : _) -> d; [] -> 0 })
    lt = fromIntegral ht * step (fdTimes field)
    lx = fromIntegral hx * step (fdPlaces field)

    -- Integrated over every window: first along each row, then over the rows.
    windowed :: Int -> Int -> [[Double]] -> [(Int, Int)] -> [Double]
    windowed kt kx grid spots =
      let across = [ [ sum (zipWith (*) (order kx bumpX) (drop j row)) | j <- starts nx hx ] | row <- grid ]
          columns = zip (starts nx hx) (transpose across)
          sign = if odd (kt + kx) then -1 else 1
          scale = sign / (lt ^ kt * lx ^ kx)
      in [ scale * sum (zipWith (*) (order kt bumpT) (drop i column)) | (i, j) <- spots, Just column <- [lookup j columns] ]

    -- Powers are taken of the values over their largest one.
    top = maximum (1.0e-300 : map abs (concat (fdValues field)))
    power :: Int -> [[Double]]
    power m = [ [ (v / top) ^ m | v <- row ] | row <- fdValues field ]
    library = [ FieldTerm k m | k <- [0 .. 3], m <- [1 .. 3 :: Int] ]
    columnFor spots (FieldTerm k m) = windowed 0 k (power m) spots
    rate = windowed 1 0 (power 1)

    fitted = sparseFit 1.0e-7 (fromIntegral (length early) / 4) (\(FieldTerm k m) -> k + m)
      [ (t, fromList (columnFor early t)) | t <- library ] (fromList (rate early))
    found = [ (c * back m, se * back m, t) | (c, se, t@(FieldTerm _ m)) <- fitted ]
    back m = top ^^ (1 - m)
    leftOver =
      let y = rate late
          predicted = foldl (zipWith (+)) (map (const 0) y) [ map (c *) (columnFor late t) | (c, _, t) <- fitted ]
      in sqrt (sum (map sq (zipWith (-) y predicted)) / max 1.0e-300 (sum (map sq y)))
    sq v = v * v

-- | @(1 - s^2)^6@ and its first three derivatives; all vanish at -1 and 1.
derivatives :: Double -> [Double]
derivatives s = take 4 (map (`at` s) (iterate slope bump))
  where
    bump = foldr times [1] (replicate 6 [1, 0, -1])
    times a b = [ sum [ x * y | (i, x) <- zip [0 :: Int ..] a, (j, y) <- zip [0 ..] b, i + j == n ] | n <- [0 .. length a + length b - 2] ]
    slope cs = zipWith (*) (map fromIntegral [1 :: Int ..]) (drop 1 cs)
    at cs v = foldr (\c acc -> c + v * acc) 0 cs

renderTerm :: FieldTerm -> String
renderTerm (FieldTerm k m) = case k of
  0 -> power
  1 -> "d(" ++ power ++ ")/dx"
  _ -> "d" ++ show k ++ "(" ++ power ++ ")/dx" ++ show k
  where power = if m == 1 then "u" else "u^" ++ show m

renderField :: FieldLaw -> [String]
renderField l =
  [ "Equation of the field, from " ++ show (flWindows l) ++ " windows in the first three quarters of the time:", ""
  , "  du/dt = " ++ if null (flTerms l) then "0" else joinTerms [ number c ++ " " ++ renderTerm t | (c, _, t) <- flTerms l ]
  , "" ]
  ++ [ "      " ++ number c ++ " +/- " ++ number (1.96 * se) ++ "  on  " ++ renderTerm t | (c, se, t) <- flTerms l ]
  ++ [ "", "Left unexplained in the last quarter, which was not used: " ++ showFFloat (Just 2) (100 * flUnseen l) "%" ]
  ++ [ "That is a lot. Either the field had faded into the noise by then, or the true equation has"
         ++ "\na term that is not a derivative, up to the third, of a power of u up to the third." | flUnseen l > 0.2 ]
  ++ [ "Note: 2 u du/dx is written d(u^2)/dx." | any (\(_, _, FieldTerm k m) -> k > 0 && m > 1) (flTerms l) ]
  where
    number v = showGFloat (Just 4) v ""
    joinTerms ts = case ts of
      [] -> ""
      (t : rest) -> t ++ concatMap (\r -> case r of { ('-' : u) -> " - " ++ u; _ -> " + " ++ r }) rest
