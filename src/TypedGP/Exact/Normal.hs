-- | Is one term equal to another wherever both are defined? Decided exactly for
-- rational functions, and soundly but incompletely beyond them.
--
-- Each side becomes a quotient of polynomials with rational coefficients. The
-- indeterminates are the variables and, for every other part, an /atom/: one for
-- each function applied to a normalised argument, and one for π. Atoms are
-- treated as unknowns, so equality of the polynomials proves equality of the
-- terms for all values of the atoms, hence for the actual ones. A few rules that
-- hold everywhere are applied to atoms:
--
-- * @sqrt(u)^2 = u@ where the root is defined, which the term already requires;
-- * @abs(u)^2 = u^2@;
-- * @cos(u)^2 = 1 - sin(u)^2@;
-- * @sin(-u) = -sin(u)@, @cos(-u) = cos(u)@, @abs(-u) = abs(u)@;
-- * the functions at 0, @log(1) = 0@, and the root of a rational square.
--
-- Unequal polynomials prove nothing when atoms are involved: @log(x y)@ and
-- @log(x) + log(y)@ come out different here although they agree for positive x
-- and y. Then the answer is "not shown".
--
-- Every division and root and logarithm leaves a 'Condition'. The result holds
-- wherever all of them hold.
module TypedGP.Exact.Normal
  ( Condition (..)
  , renderCondition
  , conditionsOf
  , conditionsWithin
  , conditionVariables
  , substituteCondition
  , replaceInCondition
  , emptyRanges
  , Outcome (..)
  , compareTerms
  , normalForms
  , sizeLimit
  ) where

import Data.List (nub)
import Data.Ratio (denominator, numerator, (%))

import TypedGP.Exact.Poly
import TypedGP.Exact.Term

-- | What a term needs in order to be defined; and, last, what its value takes
-- for granted.
data Condition
  = NonZero Term
  | NonNegative Term
  | Positive Term
  | Whole Term
    -- ^ A limit of a sum or product is a whole number.
  | Within String Term Term Condition
    -- ^ The condition holds for every whole number from the first term to the
    -- second, put for the name.
  | MayBeEmpty BigOp Term Term
    -- ^ Not a need: a sum or product with these limits may have no terms, and
    -- then counts as 0 or 1.
  deriving (Eq, Ord, Show)

renderCondition :: Condition -> String
renderCondition c = case c of
  NonZero t -> renderTerm t ++ " /= 0"
  NonNegative t -> renderTerm t ++ " >= 0"
  Positive t -> renderTerm t ++ " > 0"
  Whole t -> renderTerm t ++ " is a whole number"
  Within k lo hi c' -> renderCondition c' ++ " for every " ++ k ++ " from " ++ renderTerm lo ++ " to " ++ renderTerm hi
  MayBeEmpty op lo hi -> (case op of { SumOf -> "a sum"; ProductOf -> "a product" }) ++ " from " ++ renderTerm lo ++ " to " ++ renderTerm hi
    ++ " can have no term, and then counts as " ++ (case op of { SumOf -> "0"; ProductOf -> "1" })

-- | The variables of a condition, without bound indices.
conditionVariables :: Condition -> [String]
conditionVariables c = nub (case c of
  NonZero t -> termVariables t
  NonNegative t -> termVariables t
  Positive t -> termVariables t
  Whole t -> termVariables t
  Within k lo hi c' -> termVariables lo ++ termVariables hi ++ filter (/= k) (conditionVariables c')
  MayBeEmpty _ lo hi -> termVariables lo ++ termVariables hi)

substituteCondition :: [(String, Rational)] -> Condition -> Condition
substituteCondition env c = foldr (\(v, r) -> replaceInCondition v (Num r)) c env

-- | Put a term for a variable, keeping bound indices apart.
replaceInCondition :: String -> Term -> Condition -> Condition
replaceInCondition v t c = case c of
  NonZero u -> NonZero (put u)
  NonNegative u -> NonNegative (put u)
  Positive u -> Positive (put u)
  Whole u -> Whole (put u)
  MayBeEmpty op lo hi -> MayBeEmpty op (put lo) (put hi)
  Within k lo hi c'
    | k == v -> Within k (put lo) (put hi) c'
    | k `elem` termVariables t ->
        let k' = k ++ replicate (1 + maximum (0 : map length (v : termVariables t ++ conditionVariables c'))) '\''
        in Within k' (put lo) (put hi) (replaceInCondition v t (replaceInCondition k (Var k') c'))
    | otherwise -> Within k (put lo) (put hi) (replaceInCondition v t c')
  where put = replaceVar v t

-- | Everything a term needs in order to be defined, read off its divisions,
-- roots, logarithms and limits, also inside sums and products. What is needed
-- inside is needed only if there is a term, also where it does not depend on
-- the index: @sum(k = 1 .. n, 1/x)@ is 0 at n = 0, whatever x is.
conditionsOf :: Term -> [Condition]
conditionsOf = nub . go
  where
    go u = case u of
      Big _ k lo hi body -> go lo ++ go hi ++ limits [lo, hi] ++ (case (lo, hi) of
        (Num a, Num b) | a > b -> []
                       | otherwise -> [ if k `elem` conditionVariables c then Within k lo hi c else c | c <- go body ]
        _ -> map (Within k lo hi) (go body))
      _ -> concatMap go (parts u) ++ ownConditions u
    limits ts = [ Whole t | t <- ts, not (wholeNumber t) ]
    wholeNumber t = case t of
      Num r -> denominator r == 1
      _ -> False

-- | The sums and products in a term that may have no terms, as conditions
-- ('MayBeEmpty'); those inside another for every index of that one.
emptyRanges :: Term -> [Condition]
emptyRanges = nub . go
  where
    go u = case u of
      Big op k lo hi body -> go lo ++ go hi ++ [MayBeEmpty op lo hi] ++ [ if k `elem` conditionVariables c then Within k lo hi c else c | c <- go body ]
      _ -> concatMap go (parts u)

-- | The terms a term is made of; for a sum, its limits only.
parts :: Term -> [Term]
parts t = case t of
  Neg a -> [a]
  Add a b -> [a, b]
  Sub a b -> [a, b]
  Mul a b -> [a, b]
  Div a b -> [a, b]
  Pow a _ -> [a]
  Fn _ a -> [a]
  Big _ _ lo hi _ -> [lo, hi]
  _ -> []

-- | What the outermost operation needs.
ownConditions :: Term -> [Condition]
ownConditions t = case t of
  Div _ b -> [NonZero (base b)]
  Pow a n | n < 0 -> [NonZero (base a)]
  Fn Sqrt a -> [NonNegative a]
  Fn Log a -> [Positive a]
  Fn Zeta a -> [NonZero (Sub a (Num 1))]
  _ -> []
  where
    -- A power is nonzero exactly when its base is.
    base u = case u of
      Pow a n | n /= 0 -> base a
      _ -> u

-- | For the translation to Lean, where a condition on an index is left out (the
-- theorem then says more): the conditions that use no index, each with the limits of the sums and products it comes
-- from inside of: with an empty range nothing inside is evaluated, and the
-- condition is not needed. 'Nothing' if one of those limits uses an index, so
-- that the ranges cannot be named from outside.
conditionsWithin :: Term -> [(Maybe [(Term, Term)], Condition)]
conditionsWithin = go
  where
    go u = case u of
      Big _ k lo hi body -> go lo ++ go hi ++ [ (((lo, hi) :) <$> (ranges >>= without k), c) | (ranges, c) <- go body, k `notElem` conditionVariables c ]
      _ -> concatMap go (parts u) ++ [ (Just [], c) | c <- ownConditions u ]
    without k ranges = if any (\(a, b) -> k `elem` termVariables a ++ termVariables b) ranges then Nothing else Just ranges

data Outcome
  = Same
    -- ^ Equal wherever both are defined. A proof.
  | Differ Rational
    -- ^ Both are rational functions without atoms, and they differ by this
    -- constant everywhere. A proof that they are not equal.
  | NotShown
    -- ^ Different as polynomials, but atoms are involved, or the difference
    -- is not constant: no conclusion.
  | TooLarge
  deriving (Eq, Show)

-- | Polynomials larger than this are not pursued.
sizeLimit :: Int
sizeLimit = 4000

type Fraction = (Poly, Poly)

data Key = KeyPi | KeyFun Fun Fraction | KeyBig BigOp Fraction Fraction Term
  deriving (Eq, Show)

data Atom = Atom
  { atomKey :: Key
  , atomIndex :: Int
  , atomRule :: Maybe Fraction
    -- ^ What the square of the atom equals.
  }

data Env = Env
  { envVariables :: [(String, Int)]
  , envAtoms :: [Atom]
  , envNext :: Int
  }

newtype N a = N { runN :: Env -> Either String (a, Env) }

instance Functor N where
  fmap f (N g) = N (\e -> fmap (\(a, e') -> (f a, e')) (g e))
instance Applicative N where
  pure a = N (\e -> Right (a, e))
  N f <*> N g = N (\e -> case f e of
    Left s -> Left s
    Right (h, e1) -> fmap (\(a, e2) -> (h a, e2)) (g e1))
instance Monad N where
  N g >>= k = N (\e -> case g e of
    Left s -> Left s
    Right (a, e1) -> runN (k a) e1)

state :: (Env -> (a, Env)) -> N a
state f = N (Right . f)

giveUp :: String -> N a
giveUp s = N (const (Left s))

checked :: Fraction -> N Fraction
checked f@(n, d)
  | termCount n > sizeLimit || termCount d > sizeLimit = giveUp "too large"
  | otherwise = pure (settle f)

-- | A constant denominator is moved into the numerator, so that equal
-- fractions of this simple kind look the same.
settle :: Fraction -> Fraction
settle (n, d)
  | isZeroP n = (zeroP, constP 1)
  | n == d = (constP 1, constP 1)
  | Just c <- constantOf d, c /= 0 = (scaleP (1 / c) n, constP 1)
  | otherwise = (n, d)

constant :: Rational -> Fraction
constant c = (constP c, constP 1)

plus, minus, multiply :: Fraction -> Fraction -> N Fraction
plus (a, b) (c, d)
  | b == d = checked (addP a c, b)
  | otherwise = checked (addP (mulP a d) (mulP c b), mulP b d)
minus x (c, d) = plus x (negP c, d)
multiply (a, b) (c, d) = checked (mulP a c, mulP b d)

invert :: Fraction -> N Fraction
invert (n, d)
  | isZeroP n = giveUp "division by zero"
  | otherwise = checked (d, n)

raise :: Fraction -> Integer -> N Fraction
raise f k
  | abs k > 64 = giveUp "too large"
  | k >= 0 = let (n, d) = f in checked (powP n (fromIntegral k), powP d (fromIntegral k))
  | otherwise = raise f (negate k) >>= invert

variable :: String -> N Fraction
variable v = state (\e -> case lookup v (envVariables e) of
  Just i -> (asFraction i, e)
  Nothing -> (asFraction (envNext e), e { envVariables = (v, envNext e) : envVariables e, envNext = envNext e + 1 }))

asFraction :: Int -> Fraction
asFraction i = (varP i, constP 1)

atom :: Key -> Maybe Fraction -> N Fraction
atom key rule = state (\e -> case [ a | a <- envAtoms e, atomKey a == key ] of
  (a : _) -> (asFraction (atomIndex a), e)
  [] -> (asFraction (envNext e), e { envAtoms = Atom key (envNext e) rule : envAtoms e, envNext = envNext e + 1 }))

normal :: Term -> N Fraction
normal t = case t of
  Num r -> pure (constant r)
  Pi -> atom KeyPi Nothing
  Euler -> normal (Fn Exp (Num 1))
  Var v -> variable v
  Neg a -> normal a >>= \(n, d) -> pure (negP n, d)
  Add a b -> bin plus a b
  Sub a b -> bin minus a b
  Mul a b -> bin multiply a b
  Div a b -> do { x <- normal a; y <- normal b >>= invert; multiply x y }
  Pow a k -> normal a >>= \x -> raise x k
  Fn f a -> normal a >>= function f
  Big op k lo hi body -> do
    l <- normal lo
    h <- normal hi
    case (wholeOf l, wholeOf h) of
      -- Bounds that are numbers: written out, if short.
      (Just a, Just b) | b - a < 64 ->
        let written = [ substitute [(k, fromInteger i)] body | i <- [a .. b] ]
        in foldl (\acc u -> do { x <- acc; y <- normal u; (case op of { SumOf -> plus; ProductOf -> multiply }) x y })
                 (pure (constant (case op of { SumOf -> 0; ProductOf -> 1 }))) written
      -- Otherwise an atom, the index renamed so that the letter does not matter.
      _ -> atom (KeyBig op l h (substitute' k body)) Nothing
  where bin op a b = do { x <- normal a; y <- normal b; op x y }

-- | The whole number a fraction is, if it is one.
wholeOf :: Fraction -> Maybe Integer
wholeOf (n, d) = case (constantOf n, constantOf d) of
  (Just c, Just k) | k /= 0, denominator (c / k) == 1 -> Just (numerator (c / k))
  _ -> Nothing

-- | The body of a sum with its index renamed to a name no claim can use.
substitute' :: String -> Term -> Term
substitute' k body = rename body
  where
    canonical = "#index"
    rename t = case t of
      Var v | v == k -> Var canonical
      Neg a -> Neg (rename a)
      Add a b -> Add (rename a) (rename b)
      Sub a b -> Sub (rename a) (rename b)
      Mul a b -> Mul (rename a) (rename b)
      Div a b -> Div (rename a) (rename b)
      Pow a n -> Pow (rename a) n
      Fn f a -> Fn f (rename a)
      Big op i lo hi b | i == k -> Big op i (rename lo) (rename hi) b
                       | otherwise -> Big op i (rename lo) (rename hi) (rename b)
      _ -> t

function :: Fun -> Fraction -> N Fraction
function f u@(n, d) = case (f, value) of
  (Abs, Just c) -> pure (constant (abs c))
  (Sqrt, Just c) | Just r <- root c -> pure (constant r)
  (Exp, Just 0) -> pure (constant 1)
  (Sin, Just 0) -> pure (constant 0)
  (Cos, Just 0) -> pure (constant 1)
  (Log, Just 1) -> pure (constant 0)
  (Zeta, Just c) | Just v <- exactValue [] (Fn Zeta (Num c)) -> pure (constant v)
  _ | odd' && negative -> function f (negP n, d) >>= \(p, q) -> pure (negP p, q)
    | even' && negative -> function f (negP n, d)
    | otherwise -> case f of
        Sqrt -> atom (KeyFun f u) (Just u)
        Abs -> multiply u u >>= atom (KeyFun f u) . Just
        Cos -> do
          s <- atom (KeyFun Sin u) Nothing
          square <- multiply s s
          atom (KeyFun f u) (Just (subP (constP 1) (fst square), constP 1))
        _ -> atom (KeyFun f u) Nothing
  where
    negative = leadingCoefficient n < 0
    odd' = f == Sin
    even' = f `elem` [Cos, Abs]
    value = case (constantOf n, constantOf d) of
      (Just c, Just k) | k /= 0 -> Just (c / k)
      _ -> Nothing
    root c
      | c < 0 = Nothing
      | otherwise = (%) <$> whole (numerator c) <*> whole (denominator c)
    whole k = let s = isqrt k in if s * s == k then Just s else Nothing
    isqrt :: Integer -> Integer
    isqrt 0 = 0
    isqrt k = go k where go x = let y = (x + k `div` x) `div` 2 in if y >= x then x else go y

-- | Each term as a quotient of polynomials in the variables, which are
-- numbered in the list that comes with them; 'Nothing' if any other atom, a
-- function or π, arises, or the terms are too large.
normalForms :: [Term] -> Maybe ([(Poly, Poly)], [String])
normalForms ts = case runN (mapM normal ts) (Env [] [] 0) of
  Right (fs, env) | null (envAtoms env) ->
    Just (fs, [ v | i <- [0 .. envNext env - 1], (v, j) <- envVariables env, j == i ])
  _ -> Nothing

-- | Normalise both, subtract, and apply the rules for squares of atoms, the
-- latest atoms first: a rule only brings in atoms made before it.
compareTerms :: Term -> Term -> Outcome
compareTerms a b = case runN difference (Env [] [] 0) of
  Left "too large" -> TooLarge
  Left _ -> NotShown
  Right ((n, d), env)
    | isZeroP reduced -> Same
    | null (envAtoms env), Just c <- constantOf n, Just k <- constantOf d, k /= 0 -> Differ (c / k)
    | otherwise -> NotShown
    where
      reduced = foldl apply n [ (atomIndex x, r) | x <- envAtoms env, Just r <- [atomRule x] ]
      apply p (i, r) = fst (substituteSquare i r p)
  where
    difference = do { x <- normal a; y <- normal b; minus x y }
