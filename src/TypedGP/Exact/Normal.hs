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
  , Outcome (..)
  , compareTerms
  , normalForms
  , sizeLimit
  ) where

import Data.List (nub)
import Data.Ratio (denominator, numerator, (%))

import TypedGP.Exact.Poly
import TypedGP.Exact.Term

-- | What a term needs in order to be defined.
data Condition
  = NonZero Term
  | NonNegative Term
  | Positive Term
  deriving (Eq, Ord, Show)

renderCondition :: Condition -> String
renderCondition c = case c of
  NonZero t -> renderTerm t ++ " /= 0"
  NonNegative t -> renderTerm t ++ " >= 0"
  Positive t -> renderTerm t ++ " > 0"

-- | Where a term is defined, read off its divisions, roots and logarithms.
conditionsOf :: Term -> [Condition]
conditionsOf = nub . map snd . conditionsWithin

-- | The same conditions, each with the limits of the sums and products it comes
-- from inside of: with an empty range nothing inside is evaluated, and the
-- condition is not needed. 'Nothing' if one of those limits uses an index, so
-- that the ranges cannot be named from outside.
conditionsWithin :: Term -> [(Maybe [(Term, Term)], Condition)]
conditionsWithin = go
  where
    plain c = (Just [], c)
    go u = case u of
      Neg a -> go a
      Add a b -> go a ++ go b
      Sub a b -> go a ++ go b
      Mul a b -> go a ++ go b
      Div a b -> go a ++ go b ++ [plain (NonZero (base b))]
      Pow a n -> go a ++ [ plain (NonZero (base a)) | n < 0 ]
      Fn Sqrt a -> go a ++ [plain (NonNegative a)]
      Fn Log a -> go a ++ [plain (Positive a)]
      Fn Zeta a -> go a ++ [plain (NonZero (Sub a (Num 1)))]
      Fn _ a -> go a
      -- Conditions of the body that do not involve the index; those that do
      -- must hold for every index in the range, and are left to the proof.
      Big _ k lo hi body -> go lo ++ go hi ++ [ (((lo, hi) :) <$> (ranges >>= without k), c) | (ranges, c) <- go body, k `notElem` conditionVariables c ]
      _ -> []
    without k ranges = if any (\(a, b) -> k `elem` termVariables a ++ termVariables b) ranges then Nothing else Just ranges
    conditionVariables c = case c of
      NonZero u -> termVariables u
      NonNegative u -> termVariables u
      Positive u -> termVariables u
    -- A power is nonzero exactly when its base is.
    base u = case u of
      Pow a n | n /= 0 -> base a
      _ -> u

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
        let parts = [ substitute [(k, fromInteger i)] body | i <- [a .. b] ]
        in foldl (\acc u -> do { x <- acc; y <- normal u; (case op of { SumOf -> plus; ProductOf -> multiply }) x y })
                 (pure (constant (case op of { SumOf -> 0; ProductOf -> 1 }))) parts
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
