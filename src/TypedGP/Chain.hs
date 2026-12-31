-- | From a formula found in a table to statements that can be proved.
--
-- The formula's constants are decimals with an error. Here they become the
-- simplest fractions the data allow, and statements about the formula on the box
-- of the measured inputs are written down: that it is defined there, between
-- which numbers it lies, and in which inputs it rises or falls.
--
-- The statements are guessed on a grid. That is only how they are chosen: each
-- has still to be proved, by "TypedGP.Exact.Registry" and by Lean. And what is
-- proved is something about the formula. Whether nature obeys the formula, no
-- proof can say.
--
-- Only laws made of @+ - * /@ and whole powers are taken, for the search reads
-- some other functions differently from the exact layer: its @sqrt@ and @log@
-- take the magnitude first.
module TypedGP.Chain
  ( ExactLaw (..)
  , Fraction (..)
  , exactLaw
  , sameNumbers
  , statements
  ) where

import Data.List (nub)

import TypedGP.Columns (predictions)
import TypedGP.Constants (ConstantReport (..), Estimate (..))
import TypedGP.Data.Dataset
import TypedGP.Exact.Term
import TypedGP.Exact.Witness (simplestIn)
import TypedGP.Expr (Expr)
import TypedGP.Fitness (errorOf)
import TypedGP.Config (ErrorMetric (RMSE))
import TypedGP.LocalSearch (constantsOf, withConstants)
import TypedGP.Vector (toList)

-- | A constant, the interval it was sought in, and the fraction taken.
data Fraction = Fraction
  { frFound :: !Double
  , frLow, frHigh :: !Double
  , frTaken :: !Rational
  } deriving (Eq, Show)

data ExactLaw = ExactLaw
  { elTerm :: !Term
  , elFractions :: ![Fraction]
    -- ^ The constants that were not whole numbers already.
  , elErrorBefore, elErrorAfter :: !Double
    -- ^ Root mean square errors on the rows.
  } deriving (Eq, Show)

-- | The law with the simplest fractions the data allow. Together they may cost
-- a twentieth of the error at most; if they cost more, the intervals are made
-- narrower.
exactLaw :: Dataset -> Expr -> Maybe ConstantReport -> Either String ExactLaw
exactLaw ds found report = pick [ attempt (0.25 ^ k) | k <- [0 .. 8 :: Int] ]
  where
    formula = maybe found crFormula report
    before = errorOf RMSE ds formula
    allowed = max (1.05 * before) (1.0e-6 * datasetTargetSpread ds)
    constants = constantsOf formula
    -- One estimate for each constant that is not whole, in the same order.
    paired cs es = case (cs, es) of
      (c : rest, _) | whole c -> (c, Nothing) : paired rest es
      (c : rest, e : more) -> (c, Just (interval c (Just e))) : paired rest more
      (c : rest, []) -> (c, Just (interval c Nothing)) : paired rest []
      ([], _) -> []
    whole c = abs c < 1.0e15 && c == fromIntegral (round c :: Integer)
    interval c e = case e of
      Just Estimate { esError = Just _, esLow = lo, esHigh = hi } | lo < c, c < hi, not (isInfinite lo), not (isInfinite hi) -> (c - lo, hi - c)
      _ -> let w = 1.0e-6 * max 1.0e-300 (abs c) in (w, w)
    slots = paired constants (maybe [] crEstimates report)

    attempt :: Double -> Maybe ExactLaw
    attempt share =
      let fractions = [ (c, fmap (\(down, up) -> let lo = c - share * down; hi = c + share * up in Fraction c lo hi (simplestIn (toRational lo) (toRational hi))) w) | (c, w) <- slots ]
          values = [ maybe (toRational c) frTaken f | (c, f) <- fractions ]
          exact = withConstants (map fromRational values) formula
          after = errorOf RMSE ds exact
      in if after <= allowed
           then fmap (\t -> ExactLaw (withoutZeros t) [ f | (_, Just f) <- fractions ] before after) (fromExpr exact >>= rational . restored values)
           else Nothing
    -- The fractions themselves in place of the decimals nearest to them.
    restored values t = foldr (\q -> replaceNumber (toRational (fromRational q :: Double)) q) t (nub values)

    pick attempts = case [ l | Just l <- attempts ] of
      (l : _) -> Right l
      []
        | Just t <- fromExpr formula, Just _ <- rational t -> Left "no simple fractions near its constants fit the table as well"
        | otherwise -> Left "the formula is not made of + - * / and whole powers alone"

-- | A term in the class, if it is one. An even power of @abs@ needs no @abs@.
rational :: Term -> Maybe Term
rational t = case t of
  Num _ -> Just t
  Var _ -> Just t
  Neg a -> Neg <$> rational a
  Add a b -> Add <$> rational a <*> rational b
  Sub a b -> Sub <$> rational a <*> rational b
  Mul a b -> Mul <$> rational a <*> rational b
  Div a b -> Div <$> rational a <*> rational b
  Pow (Fn Abs a) n | even n -> (`Pow` n) <$> rational a
  Pow a n | abs n <= 20 -> (`Pow` n) <$> rational a
  _ -> Nothing

-- | Without the terms and factors that became 0 or 1.
withoutZeros :: Term -> Term
withoutZeros t = case t of
  Neg a -> Neg (withoutZeros a)
  Add a b -> case (withoutZeros a, withoutZeros b) of
    (Num 0, v) -> v
    (u, Num 0) -> u
    (u, v) -> Add u v
  Sub a b -> case (withoutZeros a, withoutZeros b) of
    (u, Num 0) -> u
    (u, v) -> Sub u v
  Mul a b -> case (withoutZeros a, withoutZeros b) of
    (Num 1, v) -> v
    (u, Num 1) -> u
    (u, v) -> Mul u v
  Div a b -> Div (withoutZeros a) (withoutZeros b)
  Pow a n -> Pow (withoutZeros a) n
  _ -> t

replaceNumber :: Rational -> Rational -> Term -> Term
replaceNumber old new = go
  where
    go t = case t of
      Num q | q == old -> Num new
      Neg a -> Neg (go a)
      Add a b -> Add (go a) (go b)
      Sub a b -> Sub (go a) (go b)
      Mul a b -> Mul (go a) (go b)
      Div a b -> Div (go a) (go b)
      Pow a n -> Pow (go a) n
      _ -> t

-- | Do two formulas give the same numbers on these rows, up to the error with
-- which the first one fits them?
sameNumbers :: Dataset -> Expr -> Expr -> Bool
sameNumbers ds a b = rms <= max (1.0e-6 * datasetTargetSpread ds) (errorOf RMSE ds a)
  where
    gaps = zipWith (-) (toList (predictions ds a)) (toList (predictions ds b))
    rms = sqrt (sum (map (\g -> g * g) gaps) / fromIntegral (max 1 (length gaps)))

-- | What to prove about a law on the box of the table's inputs: a name for each
-- statement, and the statement.
statements :: Dataset -> Term -> [(String, Claim)]
statements ds law = defined ++ (if any ((== Nothing) . snd) signs then [] else bounds ++ slopes)
  where
    names = [ v | v <- datasetVariables ds, v `elem` termVariables law ]
    box = [ (v, outward vs) | v <- names, let vs = [ x | p <- datasetPoints ds, Just x <- [lookup v (dpInputs p)] ], not (null vs) ]
    outward vs = let lo = toRational (minimum vs); hi = toRational (maximum vs); s = stepFor (hi - lo)
                 in (s * fromInteger (floor (lo / s)), s * fromInteger (ceiling (hi / s)))

    inside = [ r | (v, (lo, hi)) <- box, r <- [Relation AtLeast (Var v) (Num lo), Relation AtMost (Var v) (Num hi)] ]
    about rs = Claim [ (v, Reals) | v <- names ] rs

    -- Few inputs, many places on each; many inputs, their corners and middles.
    grid = mapM (\(v, (lo, hi)) -> [ (v, lo + (hi - lo) * fromInteger i / fromInteger places) | i <- [0 .. places] ]) (take 6 box)
    places = case length box of { 0 -> 1; 1 -> 60; 2 -> 16; 3 -> 8; _ -> 2 } :: Integer
    valueAt = exactValue

    signs = [ (d, signOf [ valueAt env d | env <- grid ]) | d <- nub (divisors law) ]
    signOf vs
      | all (maybe False (> 0)) vs = Just Greater
      | all (maybe False (< 0)) vs = Just Less
      | otherwise = Nothing
    defined = [ ("the formula is defined: it never divides by 0", about inside (Relation (maybe Unequal id s) d (Num 0))) | (d, s) <- signs ]

    seen = [ q | env <- grid, Just q <- [valueAt env law] ]
    bounds
      | null seen = []
      | otherwise =
          let lo = minimum seen; hi = maximum seen; s = stepFor (hi - lo)
          in [ ("it is never below", about inside (Relation AtLeast law (Num (s * fromInteger (floor (lo / s) - 1)))))
             , ("it is never above", about inside (Relation AtMost law (Num (s * fromInteger (ceiling (hi / s) + 1))))) ]

    slopes = concat [ slope v (lo, hi) | (v, (lo, hi)) <- box ]
    slope v (lo, hi) =
      let columns = [ [ q | i <- [0 .. places], Just q <- [valueAt ((v, lo + (hi - lo) * fromInteger i / fromInteger places) : others) law] ]
                    | others <- nub (map (filter ((/= v) . fst)) grid) ]
          along op = all (\qs -> and (zipWith op qs (drop 1 qs))) columns
          higher = case [ w | w <- map (: []) ['a' .. 'z'] ++ [ "w" ++ show k | k <- [1 :: Int ..] ], w `notElem` names ] of { (w : _) -> w; [] -> "w" }
          claim op = Claim ([ (n, Reals) | n <- names ] ++ [(higher, Reals)])
            ([ r | (n, (l, _)) <- box, n == v, r <- [Relation AtLeast (Var v) (Num l), Relation AtMost (Var v) (Var higher), Relation AtMost (Var higher) (Num hi)] ]
              ++ [ r | (n, (l, h)) <- box, n /= v, r <- [Relation AtLeast (Var n) (Num l), Relation AtMost (Var n) (Num h)] ])
            (Relation op law (replaceVar v (Var higher) law))
      in [ ("it never falls as " ++ v ++ " rises", claim AtMost) | along (<=) ]
         ++ [ ("it never rises as " ++ v ++ " rises", claim AtLeast) | along (>=), not (along (<=)) ]

-- | Whatever the term divides by.
divisors :: Term -> [Term]
divisors t = case t of
  Neg a -> divisors a
  Add a b -> divisors a ++ divisors b
  Sub a b -> divisors a ++ divisors b
  Mul a b -> divisors a ++ divisors b
  Div a b -> divisors a ++ divisors b ++ [ b | not (number b) ]
  Pow a n -> divisors a ++ [ a | n < 0, not (number a) ]
  _ -> []
  where
    number u = case u of { Num q -> q /= 0; _ -> False }

-- | A round step, about a twentieth of a width.
stepFor :: Rational -> Rational
stepFor width
  | width <= 0 = 1 / 1000
  | otherwise = go (0 :: Int) 1
  where
    aim = width / 20
    go k s
      | k > 400 = s
      | s > aim = go (k + 1) (s / 10)
      | 10 * s <= aim = go (k + 1) (s * 10)
      | 5 * s <= aim = 5 * s
      | 2 * s <= aim = 2 * s
      | otherwise = s
