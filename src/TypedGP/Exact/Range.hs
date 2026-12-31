-- | Between which numbers does a term lie, for every value its variables may take?
--
-- @sin(u)@ and @cos(u)@ lie between -1 and 1, @exp(u)@ is above 0 and rises, and
-- so on; ends are added and multiplied as in interval arithmetic. The ends are
-- exact fractions, each with a note whether it can be reached, so that
-- @1 - sin(x) >= 0@ and @exp(x) + exp(-x) > 0@ are shown, and
-- @1 - sin(x) > 0@, which fails, is not.
--
-- A range speaks of the values where the term is defined and the assumptions
-- hold. It may be too wide, never too narrow: \"unknown\" is always allowed.
module TypedGP.Exact.Range
  ( Range (..)
  , End (..)
  , rangeOf
  
  , aboveZero
  , notBelowZero
  , neverZeroModulo
  ) where

import Data.List (nub)
import Data.Maybe (mapMaybe)
import Data.Ratio (denominator, numerator)

import TypedGP.Exact.Ball (Ball, lowerQ, upperQ)
import TypedGP.Exact.BallEval (evalBall)
import TypedGP.Exact.Limits (bitsOf)
import TypedGP.Exact.Term
import TypedGP.Exact.Univariate (toRatFun)

-- | An end of a range. 'At' a number, 'True' if the number itself may be taken.
data End = Open | At Rational Bool
  deriving (Eq, Show)

-- | The lower and the upper end; 'Open' is without a limit on that side.
data Range = Range End End
  deriving (Eq, Show)

aboveZero, notBelowZero :: Range -> Bool
aboveZero (Range lo _) = case lo of
  At q closed -> q > 0 || (q == 0 && not closed)
  Open -> False
notBelowZero (Range lo _) = case lo of
  At q _ -> q >= 0
  Open -> False

everything :: Range
everything = Range Open Open

-- | Numbers longer than this are not worked with: the end is left open.
endBits :: Int
endBits = 20000

shortened :: Range -> Range
shortened (Range a b) = Range (short a) (short b)
  where short e = case e of { At q _ | bitsOf q > endBits -> Open; _ -> e }

-- | What both say.
both :: Range -> Range -> Range
both (Range a b) (Range c d) = Range (higher a c) (lower b d)
  where
    higher x y = case (x, y) of
      (Open, _) -> y
      (_, Open) -> x
      (At p i, At q j) -> case compare p q of { GT -> x; LT -> y; EQ -> At p (i && j) }
    lower x y = case (x, y) of
      (Open, _) -> y
      (_, Open) -> x
      (At p i, At q j) -> case compare p q of { LT -> x; GT -> y; EQ -> At p (i && j) }

negated :: Range -> Range
negated (Range a b) = Range (minus b) (minus a)
  where minus e = case e of { At q c -> At (negate q) c; Open -> Open }

plus :: Range -> Range -> Range
plus (Range a b) (Range c d) = shortened (Range (add a c) (add b d))
  where add x y = case (x, y) of { (At p i, At q j) -> At (p + q) (i && j); _ -> Open }

-- | Numbers with both infinities, for products of ends.
data Wide = Low | Number Rational | High
  deriving (Eq, Ord)

times :: Range -> Range -> Range
times (Range a b) (Range c d) = shortened (Range (end Low (extreme (<))) (end High (extreme (>))))
  where
    wide out e = case e of { Open -> (out, False); At q i -> (Number q, i) }
    corners = [ product' x y | x <- [wide Low a, wide High b], y <- [wide Low c, wide High d] ]
    product' (x, i) (y, j) = (value x y, (i && j) || (x == Number 0 && i) || (y == Number 0 && j))
    -- 0 times an end without limit: near 0 on that side the product may be
    -- anything, and the corner without the 0 gives that.
    value x y
      | x == Number 0 || y == Number 0 = Number 0
      | Number p <- x, Number q <- y = Number (p * q)
      | positive x == positive y = High
      | otherwise = Low
    positive x = x > Number 0
    extreme better = foldr1 (\p q -> if fst p == fst q then (fst p, snd p || snd q) else if fst p `better` fst q then p else q) corners
    end out (x, i) = case x of
      Number q -> At q i
      _ | x == out -> Open
        -- The least of all corners cannot be the upper infinity, nor the
        -- other way round, unless a range is empty.
        | otherwise -> Open

-- | One over the range, where it is not 0.
inverted :: Range -> Range
inverted r@(Range a b)
  | notBelowZero r = Range (over b) (over a)
  | notBelowZero (negated r) = negated (inverted (negated r))
  | otherwise = everything
  where
    -- For ends not below 0. 1/x comes near 0 as x grows, and never reaches it.
    over e = case e of
      Open -> At 0 False
      At q c | q > 0 -> At (1 / q) c
             | otherwise -> Open

raise :: Range -> Integer -> Range
raise r@(Range a b) k
  | k == 0 = Range (At 1 True) (At 1 True)
  | k < 0 = inverted (raise r (negate k))
  | even k = case () of
      _ | notBelowZero r -> onEnds
        | notBelowZero (negated r) -> raise (negated r) k
        | otherwise -> Range (At 0 True) (larger (up (absolute a)) (up b))
  | otherwise = onEnds
  where
    onEnds = shortened (Range (floor0 (up a)) (up b))
    -- Too long a number is left out, but its sign is kept.
    floor0 e = case (e, a) of
      (Open, At q c) | q > 0 -> At 0 False
                     | q == 0 -> At 0 c
      _ -> e
    up e = case e of
      At q c | toInteger (bitsOf q) * k <= toInteger endBits -> At (q ^ k) c
             | q == 0 -> e
      _ -> Open
    absolute e = case e of { At q c -> At (abs q) c; Open -> Open }
    larger x y = case (x, y) of
      (At p i, At q j) -> case compare p q of { GT -> x; LT -> y; EQ -> At p (i || j) }
      _ -> Open

-- | The range of a term under these types and assumptions.
rangeOf :: [(String, Domain)] -> [Relation] -> Term -> Range
rangeOf vars facts = go (2 :: Int)
  where
    go fuel t = foldl both (plain fuel t) (if fuel <= 0 then [] else mapMaybe (said (fuel - 1) t) sides ++ alone t)
    sides = concat [ [(o, a, b), (turned o, b, a)] | Relation o a b <- facts ]
    turned o = case o of { Less -> Greater; Greater -> Less; AtMost -> AtLeast; AtLeast -> AtMost; _ -> o }
    -- An assumption about the term itself, or about the two parts of a difference.
    said fuel t (o, a, b)
      | a == t = Just (whole t (beyond o (go fuel b)))
      | Sub p q <- t, p == a, q == b = Just (whole t (beyond o zero))
      | Pow u k <- a, u == t, even k, k > 0, o `elem` [Less, AtMost, Equal], Range _ (At q c) <- go fuel b, q >= 0 = root (c && o /= Less) k q
      | Fn Abs u <- a, u == t, o `elem` [Less, AtMost, Equal], Range _ (At q c) <- go fuel b = Just (between q (c && o /= Less))
      | otherwise = Nothing
    zero = Range (At 0 True) (At 0 True)
    beyond o (Range lo hi) = case o of
      Equal -> Range lo hi
      Less -> Range Open (strict hi)
      AtMost -> Range Open hi
      Greater -> Range (strict lo) Open
      AtLeast -> Range lo Open
      Unequal -> everything
    strict e = case e of { At q _ -> At q False; Open -> Open }
    between q c = Range (At (negate q) c) (At q c)
    -- |u|^k is at most q: then |u| is at most the root of q, or, more simply,
    -- the larger of 1 and q.
    root c k q
      | k == 2 = case upperOf (Fn Sqrt (Num q)) of
          Just (Exact s) -> Just (between s c)
          Just (Near s) -> Just (between s True)
          Nothing -> Nothing
      | otherwise = Just (between (max 1 q) True)
    -- An assumption with this variable alone, of the first degree in it.
    alone t = case t of
      Var v -> [ whole t (beyond (if s > 0 then o else turned o) (Range (At c True) (At c True)))
               | Relation o a b <- facts, Just ([p0, p1], q) <- [toRatFun v (Sub a b)], [q0] <- [q], q0 /= 0, p1 /= 0
               , let c = negate p0 / p1, let s = p1 / q0 ]
      _ -> []
    -- Whole numbers have whole ends.
    whole t r = case t of
      Var v | lookup v vars `elem` [Just Naturals, Just Integers] -> rounded r
      _ -> r
    rounded (Range a b) = Range (case a of { At q c -> At (if fromInteger (ceiling q) == q && not c then q + 1 else fromInteger (ceiling q)) True; Open -> Open })
                                (case b of { At q c -> At (if fromInteger (floor q) == q && not c then q - 1 else fromInteger (floor q)) True; Open -> Open })
    plain fuel t = case t of
      Num q -> shortened (Range (At q True) (At q True))
      Pi -> number t
      Euler -> number t
      Var v -> skip v (if lookup v vars == Just Naturals then Range (At 0 True) Open else everything)
      Neg a -> negated (go fuel a)
      Add a b -> plus (go fuel a) (go fuel b)
      Sub a b -> plus (go fuel a) (negated (go fuel b))
      Mul a b | a == b -> raise (go fuel a) 2
              | otherwise -> times (go fuel a) (go fuel b)
      Div a b -> times (go fuel a) (inverted (go fuel b))
      Pow a k -> raise (go fuel a) k
      Fn f a -> function f (go fuel a)
      Big {} -> everything
    -- A whole number that is not its least value is at least the next.
    skip v r@(Range lo hi)
      | lookup v vars == Just Naturals, At q True <- lo, Relation Unequal (Var v) (Num q) `elem` facts || Relation Unequal (Num q) (Var v) `elem` facts = Range (At (q + 1) True) hi
      | otherwise = r
    number t = Range (end (lowerOf t)) (end (upperOf t))
    end e = case e of { Just (Exact q) -> At q True; Just (Near q) -> At q True; Nothing -> Open }

data Known = Exact Rational | Near Rational

-- | The value of a term without variables, or a number not above it (not below
-- it), if it can be worked out.
lowerOf, upperOf :: Term -> Maybe Known
lowerOf = valueBy lowerQ
upperOf = valueBy upperQ

valueBy :: (Ball -> Rational) -> Term -> Maybe Known
valueBy side t = case exactValue [] t of
  Just q -> Just (Exact q)
  Nothing -> Near . side <$> evalBall 96 t

function :: Fun -> Range -> Range
function f r@(Range a b) = case f of
  Abs | notBelowZero r -> r
      | notBelowZero (negated r) -> negated r
      | otherwise -> Range (At 0 True) (case (a, b) of
          (At p i, At q j) -> case compare (negate p) q of { GT -> At (negate p) i; LT -> At q j; EQ -> At q (i || j) }
          _ -> Open)
  Sqrt -> let Range lo hi = both r (Range (At 0 True) Open) in both (Range (At 0 True) Open) (Range (down lo) (up hi))
  Exp -> both (Range (At 0 False) Open) (Range (small a) (large b))
  Log -> let Range lo hi = both r (Range (At 0 False) Open)
         in Range (case lo of { At q _ | q > 0 -> down lo; _ -> Open }) (case hi of { At q _ | q > 0 -> up hi; _ -> Open })
  Sin | within (-3 / 2) (3 / 2) -> both unit (Range (down a) (up b))
      | within 0 3 -> both unit (Range (least (down a) (down b)) Open)
      | within (-3) 0 -> negated (function Sin (negated r))
      | otherwise -> unit
  Cos | within 0 3 -> both unit (Range (down b) (up a))
      | within (-3) 0 -> function Cos (negated r)
      | within (-3 / 2) (3 / 2) -> both unit (Range (least (down a) (down b)) Open)
      | otherwise -> unit
  Zeta -> everything
  where
    unit = Range (At (-1) True) (At 1 True)
    within lo hi = case (a, b) of { (At p _, At q _) -> p >= lo && q <= hi; _ -> False }
    -- An exact end keeps its note; a rounded one lies outside already.
    down e = case e of
      At q c -> end c (lowerOf (at q))
      _ -> Open
    up e = case e of
      At q c -> end c (upperOf (at q))
      _ -> Open
    end c v = case v of { Just (Exact q) -> At q c; Just (Near q) -> At q True; Nothing -> Open }
    at q = Fn f (Num q)
    -- exp of a large number is only larger than exp(1000), and of a very
    -- negative one only above 0.
    small e = case e of
      At q c | q > 1000 -> down (At 1000 True)
             | q < -1000 -> At 0 False
             | otherwise -> down (At q c)
      Open -> At 0 False
    large e = case e of
      At q _ | q > 1000 -> Open
             | q < -1000 -> up (At (-1000) True)
      _ -> up e
    least x y = case (x, y) of
      (At p i, At q j) -> case compare p q of { LT -> x; GT -> y; EQ -> At p (i || j) }
      _ -> Open

-- | Is a polynomial in whole numbers never 0, because it is never 0 modulo some
-- small number? @2 n + 4 m + 1@ is odd, and @n^2 - 3 m@ is never 2 modulo 3. All
-- remainders are tried.
neverZeroModulo :: [(String, Domain)] -> Term -> Bool
neverZeroModulo vars t = not (null vs) && length vs <= 3 && all isWhole vs && any never [2 .. 16]
  where
    vs = nub (termVariables t)
    isWhole v = lookup v vars `elem` [Just Naturals, Just Integers]
    never m = all (\env -> case value m env t of { Just r -> r /= 0; Nothing -> False }) (mapM (\v -> [ (v, r) | r <- [0 .. m - 1] ]) vs)
    -- The remainder, for terms made of +, -, * and whole powers, and fractions
    -- whose lower part has no factor in common with m.
    value :: Integer -> [(String, Integer)] -> Term -> Maybe Integer
    value m env u = case u of
      Num q -> (\i -> (numerator q * i) `mod` m) <$> inverse m (denominator q)
      Var v -> lookup v env
      Neg a -> (\x -> negate x `mod` m) <$> value m env a
      Add a b -> two (+) a b
      Sub a b -> two (-) a b
      Mul a b -> two (*) a b
      Div a (Num q) | q /= 0 -> two (*) a (Num (1 / q))
      Pow a k | k >= 0, k <= 1000 -> (\x -> foldr (\_ y -> (x * y) `mod` m) (1 `mod` m) [1 .. k]) <$> value m env a
      _ -> Nothing
      where two op a b = (\x y -> (x `op` y) `mod` m) <$> value m env a <*> value m env b
    inverse m d = case [ i | i <- [1 .. m], (i * d) `mod` m == 1 `mod` m ] of
      (i : _) -> Just i
      [] -> Nothing
