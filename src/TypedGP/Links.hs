-- | Formulas that are an outer function of a sum, found by regression.
--
-- Regression finds @a f(x) + b g(x)@ in one step and cannot find
-- @1 / (a f(x) + b g(x))@ at all. But a law of the second kind is one of the
-- first kind for @1 / y@. So the target is transformed, a sum is fitted, and
-- the transformation is undone:
--
-- > log y  = sum      products of powers, exponentials, Gaussians
-- > 1 / y  = sum      parallel combinations, resonances, saturation
-- > y^2    = sum      distances and other roots
-- > 1/y^2  = sum      one over a root
-- > exp y  = sum      logarithms of a sum
-- > y Q = P           ratios, which are linear in the coefficients of both
--
-- The idea is old (it is how a slide rule fits a power law), and for symbolic
-- regression it is in AI Feynman (Udrescu and Tegmark 2020).
--
-- Two things need care. Transforming the target transforms the noise, so each
-- row is weighted by how much the transformation stretched it there. And
-- which sum? The list of terms is long and the data are few, so terms are
-- added a few at a time ('select') from short lists before long ones, and the
-- final choice is by description length, which charges for every term.
--
-- What comes out is a set of candidates and nothing more. They are refined and
-- scored on the original target like any other formula.
module TypedGP.Links
  ( linked
    -- * Pieces, for testing
  , Column (..)
  , select
  , library
  ) where

import TypedGP.Columns (predictions)
import TypedGP.Data.Dataset (Dataset, datasetSize, datasetTargets, datasetVariables)
import TypedGP.Expr (Expr (..))
import TypedGP.LeastSquares (LinearFit (..), fitLinearWeighted)
import TypedGP.Vector (Vec, dot, foldVec, mapVec, zipVec)

-- | A candidate term with its values.
data Column = Column
  { columnExpr :: Expr
  , columnValues :: !Vec
  }

-- | A way of looking at the target.
data Link = Link
  { linkForward :: Double -> Double
  , linkSlope :: Double -> Double
    -- ^ How much the transformation stretches an error at this value.
  , linkBack :: Double -> [(Double, Expr)] -> Expr
    -- ^ The formula for the target, from an intercept and weighted terms.
  }

-- | Candidate formulas for a dataset, most promising first within each link.
linked :: Dataset -> [Expr]
linked ds
  | rows < 10 || null (datasetVariables ds) = []
  | otherwise = concatMap through links ++ ratios
  where
    rows = datasetSize ds
    target = datasetTargets ds
    lowest = foldVec min (1 / 0) target
    highest = foldVec max (-1 / 0) target
    largest = max (abs lowest) (abs highest)
    oneSign = lowest > 0 || highest < 0
    side = if lowest > 0 then 1 else -1
    -- From few plain terms to many: a short list is searched reliably, a long
    -- one contains more laws. Each is tried on its own.
    stages = library ds
    most = max 1 (min 8 (rows `div` 6))

    links =
      [ Link id (const 1) weighted ]
      ++ [ l | oneSign
             , l <- [ Link (log . abs) (\y -> 1 / abs y) (\a ts -> exponential (side * exp a) ts)
                    , Link (1 /) (\y -> 1 / (y * y)) (\a ts -> Div (Const 1) (weighted a ts))
                    , Link (\y -> 1 / (y * y)) (\y -> 2 / abs (y * y * y))
                        (\a ts -> Div (Const side) (Sqrt (weighted a ts))) ] ]
      ++ [ Link (\y -> y * y) (\y -> 2 * max (1.0e-3 * largest) (abs y))
             (\a ts -> times (if highest > 0 then 1 else -1) (Sqrt (weighted a ts)))
         | lowest >= 0 || highest <= 0 ]
      ++ [ Link exp exp (\a ts -> Log (weighted a ts)) | largest < 30 ]

    through link =
      [ linkBack link a terms'
      | let z = mapVec (linkForward link) target
            fair = normalised (mapVec (\y -> let s = linkSlope link y in 1 / (s * s)) target)
      , finite z, finite fair
      -- Without weights as well. On exact data every weighting has the same
      -- answer, and two routes to it are better than one.
      , (w, offers) <- (fair, stages) : [(flat, take 2 stages) | linkSlope link 1 /= linkSlope link 2]
      , chosen <- concatMap (\offer -> select most w offer z) offers ++ dense w z
      , Just (a, terms') <- [settle w z chosen] ]

    -- y (1 + Q) = P, so y = P - y Q: ordinary terms, and terms times y.
    ratios =
      [ Div (weighted a above) (Add (Const 1) (weighted 0 below))
      | chosen <- concatMap (\offer -> select most flat (offer ++ scaled offer) target) stages ++ pade
      , Just (a, terms') <- [settleTagged flat target chosen]
      , let above = [(c, e) | (c, (False, e)) <- terms']
            below = [(negate c, e) | (c, (True, e)) <- terms']
      , not (null below) ]
    flat = mapVec (const 1) target
    scaled offer = [ Column (marked (columnExpr c)) v
             | c <- offer, let v = zipVec (*) target (columnValues c), finite v ]
    settleTagged w z chosen = fmap (fmap (map untag)) (settle w z chosen)
    untag (c, e) = case e of
      Mul (Var "") inner -> (c, (True, inner))
      _                  -> (c, (False, e))
    marked = Mul (Var "")

    -- Every power up to some degree at once. Adding powers one at a time is
    -- unreliable, because each looks much like the next.
    powers = [ [ Column (monomial v k) u
               | k <- [1 .. d], let u = predictions ds (monomial v k), finite u ]
             | [v] <- [datasetVariables ds], d <- [3 .. min 10 (rows `div` 5)] ]
    dense w z = [ p | p <- powers, solvesExactly w z p ]
    pade = [ p ++ q | p <- take 4 powers
                    , let q = [ Column (marked (columnExpr c)) (zipVec (*) target (columnValues c)) | c <- p ]
                    , 3 * (length p + length q) <= rows, solvesExactly flat target (p ++ q) ]
    solvesExactly w z p = lfSumSquares (fitted w z p) <= 1.0e-16 * lfSumSquares (fitted w z [])

-- | Fit, then drop the terms that contribute nothing, and fit again.
settle :: Vec -> Vec -> [Column] -> Maybe (Double, [(Double, Expr)])
settle w z = go
  where
    unit = sqrt (dot (zipVec (*) w z) z)
    go columns
      | any (not . usable) (lfIntercept fit : coefficients) = Nothing
      | null columns = Nothing
      | length kept < length columns = go kept
      | otherwise = Just (intercept, zip coefficients (map columnExpr columns))
      where
        fit = fitted w z columns
        coefficients = lfCoefficients fit
        weightOf (c, col) = abs c * sqrt (dot (zipVec (*) w (columnValues col)) (columnValues col))
        kept = [ col | (c, col) <- zip coefficients columns, weightOf (c, col) > 1.0e-7 * unit ]
        a = lfIntercept fit
        intercept = if abs a * sqrt (foldVec (+) 0 w) > 1.0e-8 * unit then a else 0

fitted :: Vec -> Vec -> [Column] -> LinearFit
fitted w z columns = fitLinearWeighted (Just w) (map columnValues columns) z

-- | Choose terms for a weighted regression, returning a few alternatives of
-- different length.
--
-- Terms are added one at a time, always the one that helps most /given those
-- already in/. After each addition every earlier choice is reconsidered and
-- swapped if something fits better in its place: the best single term is often
-- not part of the best pair. For the shorter lists pairs are replaced as well.
--
-- There is no test for luck here, on purpose. The terms of one law are often
-- worthless one by one, so stopping at the first poor step would miss it.
-- Whether a set is worth its length is settled by the caller, on the target.
select :: Int -> Vec -> [Column] -> Vec -> [[Column]]
select most w columns z = reverse (climb [] whole)
  where
    roots = mapVec sqrt w
    total = foldVec (+) 0 w
    centred v = let m = dot w v / total in zipVec (\r u -> r * (u - m)) roots v
    y = centred z
    whole = dot y y
    candidates =
      [ Candidate c v s
      | c <- columns
      , let v = centred (columnValues c)
            s = dot v v
      , s > 1.0e-20 * dot w (mapVec (\u -> u * u) (columnValues c)) ]

    -- Each set found, longest first in the end.
    climb chosen left
      | length chosen >= most || left <= 1.0e-22 * whole = []
      | otherwise = case bestGiven chosen of
          Nothing -> []
          Just extra ->
            let (set, now) = pairwise (improve 3 (chosen ++ [extra]))
            in if now < left then climb set now ++ [map source set] else []

    improve :: Int -> [Candidate] -> ([Candidate], Double)
    improve rounds set
      | rounds <= 0 || length set < 2 || now <= 1.0e-20 * whole = (set, now)
      | after < now * (1 - 1.0e-6) = improve (rounds - 1) swapped
      | otherwise = (set, now)
      where
        now = remaining set
        swapped = foldl swap set [0 .. length set - 1]
        after = remaining swapped
    -- Take out every pair in turn, refill, and keep the best outcome.
    pairwise (set, now)
      | length set < 3 || length set > 6 || length candidates > 400 || now <= 1.0e-20 * whole = (set, now)
      | otherwise = foldl better (set, now)
          [ improve 2 (refill (refill [c | (k, c) <- zip [0 ..] set, k /= i, k /= j]))
          | i <- [0 .. length set - 2], j <- [i + 1 .. length set - 1] ]
      where better a b = if snd b < snd a * (1 - 1.0e-9) then b else a
    refill set = maybe set (\c -> set ++ [c]) (bestGiven set)

    swap set i = case splitAt i set of
      (before, _ : later) | Just c <- bestGiven (before ++ later) -> before ++ c : later
      _ -> set

    remaining set = let (_, r) = residual set in dot r r

    -- An orthonormal basis of the chosen columns, and what they leave of z.
    residual set = (basis, foldl without y basis)
      where basis = orthonormal (map values set)

    bestGiven set = case foldl better Nothing candidates of
      Just (_, c) -> Just c
      Nothing     -> Nothing
      where
        (basis, r) = residual set
        better best c
          | square <= 1.0e-10 * norm c || not (usable gain) = best
          | otherwise = case best of
              Just (g, _) | g >= gain -> best
              _ -> Just (gain, c)
          where
            square = norm c - sum [let p = dot q (values c) in p * p | q <- basis]
            d = dot r (values c)
            gain = d * d / square

data Candidate = Candidate
  { source :: Column
  , values :: !Vec
  , norm :: !Double
  }

without :: Vec -> Vec -> Vec
without v q = let p = dot q v in zipVec (\a b -> a - p * b) v q

orthonormal :: [Vec] -> [Vec]
orthonormal = foldl add []
  where
    add done v =
      let u = foldl without (foldl without v done) done
          s = sqrt (dot u u)
      in if s > 1.0e-10 * sqrt (dot v v) then done ++ [mapVec (/ s) u] else done

-- | The terms on offer, as three lists, each containing the one before:
--
--   1. products of powers up to total degree four;
--   2. the same with negative powers, and logarithms;
--   3. products of up to two simple functions of different inputs.
--
-- Only terms defined on every row. With many inputs the longer products are
-- left out: the list would grow past what the data can tell apart.
library :: Dataset -> [[Column]]
library ds = map columns [polynomial, laurent, polynomial ++ laurentOnly ++ others]
  where
    columns es = [ Column e v | e <- es, Just v <- [column e] ]
    polynomial = map product' (filter (all (> 0) . map snd) powers)
    laurentOnly = map product' (filter (any (< 0) . map snd) powers)
    laurent = polynomial ++ laurentOnly ++ [Log (Var n) | n <- names]
    others = [ f | us <- perName, f <- us ]
      ++ if many > 8 then [] else
         [ product2 a b | (i, us) <- numbered perName, (j, vs) <- numbered whole, i /= j
                        , a <- us, b <- vs, i < j || plain b ]
    whole = [ [monomial n k | k <- [1, 2, -1, -2]] ++ us | (n, us) <- zip names perName ]
    plain e = case e of
      Var _   -> True
      Mul _ _ -> True
      Div _ _ -> True
      _       -> False
    product' ps = foldr1' product2 [monomial n k | (n, k) <- ps]
    foldr1' op es = case es of { [] -> Const 1; (p : rest) -> foldl op p rest }

    -- At most three inputs in one product, two if there are many.
    powers = [ ps | ps <- choose (if many > 6 then 2 else 3 :: Int) names, not (null ps)
                  , sum (map (abs . snd) ps) <= (4 :: Int) ]
    choose _ [] = [[]]
    choose 0 _  = [[]]
    choose k (n : rest) = choose k rest
      ++ [ (n, p) : more | p <- [1, 2, 3, 4, -1, -2, -3, -4], more <- choose (k - 1) rest ]
    names = datasetVariables ds
    many = length names
    perName = [ [ e | e <- functions n, Just _ <- [column e] ] | n <- names ]
    numbered = zip [0 :: Int ..]

    functions n = [ f (Var n) | f <- [Log, Sqrt, Sin, Cos, Exp] ] ++ [Exp (Mul (Const (-1)) (Var n))]

    column e
      | not (defined e) = Nothing
      | finite v = Just v
      | otherwise = Nothing
      where v = predictions ds e
    defined e = case e of
      Log a   -> positive a
      Sqrt a  -> positive a
      Div _ b -> apart b
      Mul a b -> defined a && defined b
      _       -> True
    positive a = foldVec min (1 / 0) (predictions ds a) > 0
    apart b = foldVec (\m u -> min m (abs u)) (1 / 0) (predictions ds b) > 1.0e-6

-- | A power of a variable as products, so that signs are kept.
monomial :: String -> Int -> Expr
monomial n k
  | k < 0 = Div (Const 1) (monomial n (negate k))
  | k <= 4 = foldl Mul (Var n) (replicate (k - 1) (Var n))
  | even k = Pow (Mul (Var n) (Var n)) (Const (fromIntegral (k `div` 2)))
  | otherwise = Mul (Var n) (monomial n (k - 1))

product2 :: Expr -> Expr -> Expr
product2 a b = case (a, b) of
  (Div (Const 1) p, Div (Const 1) q) -> Div (Const 1) (Mul p q)
  (Div (Const 1) p, _)               -> Div b p
  (_, Div (Const 1) q)               -> Div a q
  _                                  -> Mul a b

-- | @a + sum (c * term)@.
weighted :: Double -> [(Double, Expr)] -> Expr
weighted a ts = case ([Const a | a /= 0], map (uncurry times) ts) of
  ([], []) -> Const 0
  (front, back) -> balanced (back ++ front)

-- | @k * exp (sum)@, with the logarithms among the terms written as powers.
exponential :: Double -> [(Double, Expr)] -> Expr
exponential k ts = times k (balancedBy Mul (powers ++ [Exp (weighted 0 others) | not (null others)]))
  where
    powers = [Pow a (Const c) | (c, Log a) <- ts]
    others = [(c, e) | (c, e) <- ts, not (isLog e)]
    isLog e = case e of { Log _ -> True; _ -> False }

times :: Double -> Expr -> Expr
times c e
  | c == 1 = e
  | Div (Const k) d <- e = Div (Const (c * k)) d
  | otherwise = Mul (Const c) e

balanced :: [Expr] -> Expr
balanced = balancedBy Add

balancedBy :: (Expr -> Expr -> Expr) -> [Expr] -> Expr
balancedBy op es = case es of
  []  -> Const 1
  [e] -> e
  _   -> let (a, b) = splitAt (length es `div` 2) es in op (balancedBy op a) (balancedBy op b)

normalised :: Vec -> Vec
normalised w = let top = foldVec max 0 w in mapVec (\u -> max 1.0e-12 (u / top)) w

finite :: Vec -> Bool
finite v = foldVec (\m u -> if usable u then max m (abs u) else 1 / 0) 0 v < 1.0e11

usable :: Double -> Bool
usable v = not (isNaN v || isInfinite v)
