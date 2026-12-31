-- | The language of claims: exact numbers, declared variables, and statements.
--
-- The search language "TypedGP.Expr" works in floating point, which is right for
-- fitting and wrong for saying that something holds. Here numbers are exact
-- rationals, π and e are symbols, every variable has a declared type, and a claim
-- states its assumptions:
--
-- > forall x y : real. x > 0, y > 0 => sqrt(x)^2 * y = x * y
--
-- __Meaning.__ A claim says: for all values of the declared types that satisfy the
-- assumptions, and at which both sides are defined in ordinary real arithmetic,
-- the relation holds. Definedness is part of the meaning, and whoever proves a
-- claim must say where its sides are defined ("TypedGP.Exact.Normal").
module TypedGP.Exact.Term
  ( Term (..)
  , Fun (..)
  , BigOp (..)
  , bigLimit
  , Domain (..)
  , Op (..)
  , Relation (..)
  , Claim (..)
  , funName
  , domainName
  , opSymbol
    -- * Reading and writing
  , parseTerm
  , parseClaim
  , renderTerm
  , renderRelation
  , renderClaim
  , tidy
    -- * Values
  , exactValue
  , rationalRoot
  , workOf
  , costOf
  , substitute
  , replaceVar
  , termVariables
  , claimIsGround
    -- * The search language
  , toExpr
  , fromExpr
  ) where

import Data.Char (isAlpha, isAlphaNum, isDigit, isSpace)
import Data.List (nub)
import Data.Ratio (denominator, numerator, (%))

import qualified TypedGP.Expr as E
import TypedGP.Exact.Ball (isqrt)
import TypedGP.Exact.Limits
import TypedGP.Exact.Zeta (bernoulli)

data Fun = Sin | Cos | Exp | Log | Sqrt | Abs | Zeta
  deriving (Eq, Ord, Show, Enum, Bounded)

-- | Exponents are whole numbers. Roots are written with @sqrt@.
data Term
  = Num Rational
  | Pi
  | Euler
  | Var String
  | Neg Term
  | Add Term Term
  | Sub Term Term
  | Mul Term Term
  | Div Term Term
  | Pow Term Integer
  | Fn Fun Term
  | Big BigOp String Term Term Term
    -- ^ @Big op k lo hi body@: the sum or product of @body@ for the whole
    -- numbers @k@ from @lo@ to @hi@. Empty when @hi < lo@: 0 for a sum, 1 for
    -- a product. The index @k@ is bound inside @body@ only.
  deriving (Eq, Ord, Show)

data BigOp = SumOf | ProductOf
  deriving (Eq, Ord, Show, Enum, Bounded)

-- | The naturals include 0.
data Domain = Naturals | Integers | Rationals | Reals
  deriving (Eq, Ord, Show, Enum, Bounded)

data Op = Equal | Unequal | Less | AtMost | Greater | AtLeast
  deriving (Eq, Ord, Show, Enum, Bounded)

data Relation = Relation Op Term Term
  deriving (Eq, Ord, Show)

data Claim = Claim
  { claimVariables :: ![(String, Domain)]
  , claimAssumptions :: ![Relation]
  , claimConclusion :: !Relation
  } deriving (Eq, Show)

funName :: Fun -> String
funName f = case f of
  Sin -> "sin"
  Cos -> "cos"
  Exp -> "exp"
  Log -> "log"
  Sqrt -> "sqrt"
  Abs -> "abs"
  Zeta -> "zeta"

domainName :: Domain -> String
domainName d = case d of
  Naturals -> "nat"
  Integers -> "int"
  Rationals -> "rat"
  Reals -> "real"

opSymbol :: Op -> String
opSymbol o = case o of
  Equal -> "="
  Unequal -> "/="
  Less -> "<"
  AtMost -> "<="
  Greater -> ">"
  AtLeast -> ">="

reserved :: [String]
reserved = ["pi", "e", "forall", "nat", "int", "rat", "real", "sum", "prod"] ++ map funName [minBound .. maxBound]

-- Values -----------------------------------------------------------------------

-- | The exact value, where rational arithmetic gives one: no π, no e, no
-- function except @abs@, @sqrt@ of a square, and @zeta@ at 0 and the negative
-- whole numbers. 'Nothing' also where a side is
-- undefined, and where the value or the way to it is beyond the limits of
-- "TypedGP.Exact.Limits".
exactValue :: [(String, Rational)] -> Term -> Maybe Rational
exactValue env t
  | hasSum t && workOf env t > valueWork = Nothing
  | otherwise = plainValue env t

-- | As 'exactValue', for a term whose work is known to be within the limit.
plainValue :: [(String, Rational)] -> Term -> Maybe Rational
plainValue env = go
  where
    small q = if fitsValue q then Just q else Nothing
    go t = case t of
      Num r -> Just r
      Var v -> lookup v env
      Neg a -> negate <$> go a
      Add a b -> do { x <- go a; y <- go b; small (x + y) }
      Sub a b -> do { x <- go a; y <- go b; small (x - y) }
      Mul a b -> do { x <- go a; y <- go b; small (x * y) }
      Div a b -> do { x <- go a; y <- go b; if y == 0 then Nothing else small (x / y) }
      Pow a n -> do { x <- go a; if n < 0 && x == 0 || not (powerFits x n) then Nothing else small (raised x n) }
      Fn Abs a -> abs <$> go a
      Fn Sqrt a -> go a >>= rationalRoot
      Fn Exp a -> go a >>= \x -> if x == 0 then Just 1 else Nothing
      Fn Log a -> go a >>= \x -> if x == 1 then Just 0 else Nothing
      Fn Sin a -> go a >>= \x -> if x == 0 then Just 0 else Nothing
      Fn Cos a -> go a >>= \x -> if x == 0 then Just 1 else Nothing
      -- At 0 and the negative whole numbers: zeta(-n) = -B_(n+1) / (n+1).
      Fn Zeta a -> go a >>= \x -> if x == 0 then Just (-1 / 2)
        else if denominator x == 1 && x < 0 && x >= -400 then Just (zetaAtNegative (negate (numerator x))) else Nothing
      Big op k lo hi body -> do
        (from, to) <- bigRange env lo hi
        let step acc i = do
              v <- plainValue ((k, fromInteger i) : env) body
              let acc' = case op of { SumOf -> acc + v; ProductOf -> acc * v }
              if tooBig acc' then Nothing else Just acc'
        foldl (\acc i -> acc >>= \a -> step a i) (Just (case op of { SumOf -> 0; ProductOf -> 1 })) [from .. to]
      Pi -> Nothing
      Euler -> Nothing

-- | A power whose size is known to be small; the exponent of 0, 1 and -1 may
-- still be of any size.
raised :: Rational -> Integer -> Rational
raised x n
  | x == -1 = if even n then 1 else -1
  | x == 0 || x == 1 = if n == 0 then 1 else x
  | otherwise = x ^^ n

hasSum :: Term -> Bool
hasSum t = case t of
  Neg a -> hasSum a
  Add a b -> hasSum a || hasSum b
  Sub a b -> hasSum a || hasSum b
  Mul a b -> hasSum a || hasSum b
  Div a b -> hasSum a || hasSum b
  Pow a _ -> hasSum a
  Fn _ a -> hasSum a
  Big {} -> True
  _ -> False

-- | About how many operations a value of this term takes, every term of a sum
-- counted: at most one more than 'searchWork', and found with less work than
-- the value itself.
workOf :: [(String, Rational)] -> Term -> Int
workOf env t = case t of
  Neg a -> 1 <+> go a
  Add a b -> two a b
  Sub a b -> two a b
  Mul a b -> two a b
  Div a b -> two a b
  Pow a n -> 1 + fromInteger (min 500 (abs n `div` 4)) <+> go a
  Fn Zeta a -> 2000 <+> go a
  Fn _ a -> 1 <+> go a
  Big _ k lo hi body -> two lo hi <+> (if two lo hi > valueWork then most else case bigRange env lo hi of
    Just (a, b)
      | hasSum body -> total 0 [ workOf ((k, fromInteger i) : env) body | i <- [a .. b] ]
      | otherwise -> fromInteger (min (toInteger most) (max 0 (b - a + 1) * toInteger (go body)))
    -- No whole limits, or too many terms: it has no value, and none is counted.
    Nothing -> 1)
  _ -> 1
  where
    go = workOf env
    two a b = 1 <+> go a <+> go b
    most = searchWork + 1
    x <+> y = min most (x + y)
    -- Not a term more than needed to see that it is too much.
    total acc ws = case ws of
      (w : rest) | acc < most -> total (acc <+> w) rest
      _ -> acc

-- | The same, with each operation counted by the length of its numbers, for the
-- limit on a whole search. The lengths are estimated from those of the parts and
-- not from the values, so this too is less work than the value. An operation on
-- numbers of up to about 250 binary digits counts as one, and the whole as no
-- less than 'workOf': where there is no exact value, enclosures are tried.
costOf :: [(String, Rational)] -> Term -> Int
costOf env0 t0 = let (c, _, _) = go [ (v, size q) | (v, q) <- env0 ] env0 t0 in max c (workOf env0 t0)
  where
    most = searchWork + 1
    size q = (bits (numerator q), if denominator q == 1 then 0 else bits (denominator q))
    bits n = bitsOf (fromInteger n)
    -- What one operation costs with a result of this many digits: about their
    -- square, as for the common factors of fractions.
    step n = let k = min valueBits n `div` 256 in 1 + k * (4 + k)
    small n = min (2 * valueBits) n
    op c n d = (min most (c + step (n + d)), small n, small d)
    go sizes env t = case t of
      Num q -> let (n, d) = size q in (1, n, d)
      Var v -> let (n, d) = maybe (1, 0) id (lookup v sizes) in (1, n, d)
      Neg a -> let (c, n, d) = go sizes env a in (min most (c + 1), n, d)
      Add a b -> sums a b
      Sub a b -> sums a b
      Mul a b -> let ((c, n, d), (c', n', d')) = both a b in op (c + c') (n + n') (d + d')
      Div a b -> let ((c, n, d), (c', n', d')) = both a b in op (c + c') (n + d') (d + n')
      Pow a k ->
        let (c, n, d) = go sizes env a
            times x = fromInteger (min (toInteger (2 * valueBits)) (toInteger x * abs k))
            (n', d') = if k < 0 then (times d + 1, times n) else (times n, times d)
        -- A value too long is not worked out.
        in if n' + d' > 2 * valueBits then (min most (c + workOf env0 (Pow (Num 0) k)), 64, 0) else op (c + workOf env0 (Pow (Num 0) k)) n' d'
      -- Inside a sum it is worked out for every term.
      Fn Zeta a -> let (c, _, _) = go sizes env a in (min most (c + (if length sizes > length env0 then 6000 else 2000)), 64, 64)
      Fn Abs a -> let (c, n, d) = go sizes env a in (min most (c + 1), n, d)
      Fn _ a -> let (c, n, d) = go sizes env a in (min most (c + step (n + d)), n, d)
      Big o k lo hi body ->
        let (c, _, _) = go sizes env lo
            (c', _, _) = go sizes env hi
            limits = min most (c + c' + 1)
        in if workOf env t > valueWork then (min most (limits + workOf env t), 64, 0) else case bigRange env lo hi of
             Nothing -> (min most (limits + 1), 64, 0)
             Just (a, b) -> total o k body env sizes (limits, 1, 0) [a .. b]
      _ -> (1, 64, 0)
      where
        both a b = (go sizes env a, go sizes env b)
        sums a b = let ((c, n, d), (c', n', d')) = both a b in op (c + c') (1 + max (n + d') (n' + d)) (d + d')
    -- Term by term; a sum of more than 'bigBits' digits is not worked out.
    total o k body env sizes acc@(c, n, d) is = case is of
      (i : rest) | c < most, n <= bigBits, d <= bigBits ->
        let q = fromInteger i
            (c', n', d') = go ((k, size q) : sizes) ((k, q) : env) body
            acc' = case o of
              SumOf -> op (c + c') (1 + max (n + min d' d2) (n' + d)) (max d d' + min d d')
                where d2 = d'
              ProductOf -> op (c + c') (n + n') (d + d')
        in total o k body env sizes acc' rest
      _ -> acc

-- | zeta(-n) for a whole n >= 1.
zetaAtNegative :: Integer -> Rational
zetaAtNegative n = negate (bernoulli (fromInteger n + 1)) / fromInteger (n + 1)

-- | Past this many bits in a numerator or denominator, a sum or product is not
-- computed: the counterexample search would otherwise spend minutes on one
-- value.
bigBits :: Int
bigBits = 4096

tooBig :: Rational -> Bool
tooBig q = abs (numerator q) >= bigBound || denominator q >= bigBound

bigBound :: Integer
bigBound = 2 ^ bigBits

-- | The whole-number range of a sum or product, if its bounds have values that
-- are whole numbers and it has at most 'bigLimit' terms.
bigRange :: [(String, Rational)] -> Term -> Term -> Maybe (Integer, Integer)
bigRange env lo hi = do
  a <- plainValue env lo
  b <- plainValue env hi
  if denominator a /= 1 || denominator b /= 1 || numerator b - numerator a + 1 > bigLimit then Nothing else Just (numerator a, numerator b)

-- | The square root of a rational, if it is rational.
rationalRoot :: Rational -> Maybe Rational
rationalRoot r
  | r < 0 = Nothing
  | otherwise = (%) <$> whole (numerator r) <*> whole (denominator r)
  where
    whole n = let s = isqrt n in if s * s == n then Just s else Nothing

substitute :: [(String, Rational)] -> Term -> Term
substitute env = go
  where
    go t = case t of
      Var v -> maybe t Num (lookup v env)
      Neg a -> Neg (go a)
      Add a b -> Add (go a) (go b)
      Sub a b -> Sub (go a) (go b)
      Mul a b -> Mul (go a) (go b)
      Div a b -> Div (go a) (go b)
      Pow a n -> Pow (go a) n
      Fn f a -> Fn f (go a)
      Big op k lo hi body -> Big op k (go lo) (go hi) (substitute [ p | p@(v, _) <- env, v /= k ] body)
      _ -> t

-- | Substitute a term for a variable, keeping bound indices apart.
replaceVar :: String -> Term -> Term -> Term
replaceVar v r = go
  where
    go t = case t of
      Var w | w == v -> r
      Neg a -> Neg (go a)
      Add a b -> Add (go a) (go b)
      Sub a b -> Sub (go a) (go b)
      Mul a b -> Mul (go a) (go b)
      Div a b -> Div (go a) (go b)
      Pow a n -> Pow (go a) n
      Fn f a -> Fn f (go a)
      Big o k lo hi body
        | k == v -> Big o k (go lo) (go hi) body
        | k `elem` termVariables r ->
            let k' = head' [ c | c <- iterate (++ "'") (k ++ "'"), c `notElem` termVariables r, c `notElem` termVariables body ]
            in Big o k' (go lo) (go hi) (go (replaceVar k (Var k') body))
        | otherwise -> Big o k (go lo) (go hi) (go body)
      _ -> t
    head' xs = case xs of
      (x : _) -> x
      [] -> v

termVariables :: Term -> [String]
termVariables t = nub (go t)
  where
    go u = case u of
      Var v -> [v]
      Neg a -> go a
      Add a b -> go a ++ go b
      Sub a b -> go a ++ go b
      Mul a b -> go a ++ go b
      Div a b -> go a ++ go b
      Pow a _ -> go a
      Fn _ a -> go a
      Big _ k lo hi body -> go lo ++ go hi ++ filter (/= k) (go body)
      _ -> []

claimIsGround :: Claim -> Bool
claimIsGround = null . claimVariables

-- | The form a term has after being written and read: a minus sign in front of a
-- number, and a quotient of two numbers, become a number.
tidy :: Term -> Term
tidy t = case t of
  Neg a -> case tidy a of
    Num r -> Num (negate r)
    a' -> Neg a'
  Div a b -> case (tidy a, tidy b) of
    (Num x, Num y) | y /= 0 -> Num (x / y)
    (a', b') -> Div a' b'
  Add a b -> Add (tidy a) (tidy b)
  Sub a b -> Sub (tidy a) (tidy b)
  Mul a b -> Mul (tidy a) (tidy b)
  Pow a n -> Pow (tidy a) n
  Fn f a -> Fn f (tidy a)
  Big op k lo hi body -> Big op k (tidy lo) (tidy hi) (tidy body)
  _ -> t

-- Writing ------------------------------------------------------------------------

renderTerm :: Term -> String
renderTerm = at 0
  where
    -- 1 sums, 2 products, 3 minus signs, 4 powers, 5 atoms
    at :: Int -> Term -> String
    at p t = let (q, s) = shown t in if q < p then "(" ++ s ++ ")" else s
    shown t = case t of
      Num r
        | denominator r /= 1 -> (5, "(" ++ show (numerator r) ++ "/" ++ show (denominator r) ++ ")")
        | r < 0 -> (3, show (numerator r))
        | otherwise -> (5, show (numerator r))
      Pi -> (5, "pi")
      Euler -> (5, "e")
      Var v -> (5, v)
      Neg a -> (3, "-" ++ at 4 a)
      Add a b -> (1, at 1 a ++ " + " ++ at 2 b)
      Sub a b -> (1, at 1 a ++ " - " ++ at 2 b)
      Mul a b -> (2, at 2 a ++ " * " ++ at 3 b)
      Div a b -> (2, at 2 a ++ " / " ++ at 3 b)
      Pow a n -> (4, at 5 a ++ "^" ++ show n)
      Fn f a -> (5, funName f ++ "(" ++ at 0 a ++ ")")
      Big op k lo hi body -> (5, (case op of { SumOf -> "sum"; ProductOf -> "prod" }) ++ "(" ++ k ++ " = " ++ at 0 lo ++ " .. " ++ at 0 hi ++ ", " ++ at 0 body ++ ")")

renderRelation :: Relation -> String
renderRelation (Relation o a b) = renderTerm a ++ " " ++ opSymbol o ++ " " ++ renderTerm b

renderClaim :: Claim -> String
renderClaim c = binders ++ assumptions ++ renderRelation (claimConclusion c)
  where
    binders
      | null (claimVariables c) = ""
      | otherwise = "forall " ++ commaSep [ unwords (map fst g) ++ " : " ++ domainName d | g@((_, d) : _) <- groups (claimVariables c) ] ++ ". "
    assumptions
      | null (claimAssumptions c) = ""
      | otherwise = commaSep (map renderRelation (claimAssumptions c)) ++ " => "
    commaSep = foldr1 (\a b -> a ++ ", " ++ b)
    groups [] = []
    groups (x : xs) = let (same, rest) = span ((== snd x) . snd) xs in (x : same) : groups rest

-- Reading -------------------------------------------------------------------------

data Token = TNum Rational | TScaled Rational Integer | TName String | TSym String
  deriving (Eq, Show)

tokens :: String -> Either String [Token]
tokens s = case s of
  [] -> Right []
  c : rest
    | isSpace c -> tokens rest
    | isDigit c -> let (v, more) = number s in (v :) <$> tokens more
    | isAlpha c -> let (w, more) = span (\x -> isAlphaNum x || x == '_' || x == '\'') s in (TName w :) <$> tokens more
    | Just sym <- symbolAt s -> (TSym sym :) <$> tokens (drop (length sym) s)
    | otherwise -> Left ("unexpected character " ++ show c)
  where
    symbolAt t = case [ x | x <- ["<=", ">=", "/=", "!=", "=>", "+", "-", "*", "/", "^", "(", ")", "=", "<", ">", ",", ".", ":"], take (length x) t == x ] of
      (x : _) -> Just (if x == "!=" then "/=" else x)
      [] -> Nothing

-- | A decimal number, read exactly: @0.1@ is one tenth. With a power of ten
-- beyond 'scaleLimit' the two parts are kept apart.
number :: String -> (Token, String)
number s =
  let (digits, r1) = span isDigit s
      (fraction, r2) = case r1 of
        '.' : d : more | isDigit d -> let (f, m) = span isDigit (d : more) in (f, m)
        _ -> ("", r1)
      (scale, r3) = case r2 of
        e : more | e `elem` "eE", (sign, m) <- signed more, (ds@(_ : _), m') <- span isDigit m -> (sign (read ds :: Integer), m')
        _ -> (0, r2)
      signed ('-' : m) = (negate, m)
      signed ('+' : m) = (id, m)
      signed m = (id, m)
      mantissa = read (digits ++ fraction) % (10 ^ length fraction) :: Rational
  in (if mantissa == 0 then TNum 0 else if abs scale > scaleLimit then TScaled mantissa scale else TNum (mantissa * 10 ^^ scale), r3)

newtype Parser a = Parser { runParser :: [Token] -> Either String (a, [Token]) }

instance Functor Parser where
  fmap f (Parser p) = Parser (\ts -> fmap (\(a, r) -> (f a, r)) (p ts))
instance Applicative Parser where
  pure a = Parser (\ts -> Right (a, ts))
  Parser f <*> Parser p = Parser (\ts -> case f ts of
    Left e -> Left e
    Right (g, r) -> fmap (\(a, r') -> (g a, r')) (p r))
instance Monad Parser where
  Parser p >>= k = Parser (\ts -> case p ts of
    Left e -> Left e
    Right (a, r) -> runParser (k a) r)

peek :: Parser (Maybe Token)
peek = Parser (\ts -> Right (case ts of { (t : _) -> Just t; [] -> Nothing }, ts))

advance :: Parser ()
advance = Parser (\ts -> Right ((), drop 1 ts))

failure :: String -> Parser a
failure e = Parser (\ts -> Left (e ++ case ts of { (t : _) -> " near " ++ describe t; [] -> " at the end" }))
  where describe t = case t of { TNum r -> show (fromRational r :: Double); TScaled _ _ -> "a number with a large power of ten"; TName n -> n; TSym x -> x }

symbol :: String -> Parser ()
symbol x = peek >>= \t -> if t == Just (TSym x) then advance else failure ("expected " ++ show x)

optionalSymbol :: String -> Parser Bool
optionalSymbol x = peek >>= \t -> if t == Just (TSym x) then advance >> pure True else pure False

complete :: Parser a -> String -> Either String a
complete p s = do
  ts <- tokens s
  (a, rest) <- runParser p ts
  case rest of
    [] -> Right a
    (t : _) -> Left ("unexpected " ++ show t)

parseTerm :: String -> Either String Term
parseTerm = complete expr

expr :: Parser Term
expr = term >>= more
  where
    more acc = peek >>= \t -> case t of
      Just (TSym "+") -> advance >> term >>= more . Add acc
      Just (TSym "-") -> advance >> term >>= more . Sub acc
      _ -> pure acc

term :: Parser Term
term = unary >>= more
  where
    more acc = peek >>= \t -> case t of
      Just (TSym "*") -> advance >> unary >>= more . Mul acc
      Just (TSym "/") -> advance >> unary >>= more . divide acc
      Just (TSym "(") -> unary >>= more . Mul acc
      Just (TNum _) -> unary >>= more . Mul acc
      Just (TScaled _ _) -> unary >>= more . Mul acc
      Just (TName n) | n `notElem` ["forall"] -> unary >>= more . Mul acc
      _ -> pure acc
    divide (Num x) (Num y) | y /= 0 = Num (x / y)
    divide a b = Div a b

unary :: Parser Term
unary = peek >>= \t -> case t of
  Just (TSym "-") -> advance >> unary >>= \u -> pure (case u of { Num r -> Num (negate r); _ -> Neg u })
  _ -> power

power :: Parser Term
power = atom >>= \a -> peek >>= \t -> case t of
  Just (TSym "^") -> advance >> exponent' >>= \n -> pure (Pow a n)
  _ -> pure a
  where
    exponent' = do
      bracketed <- optionalSymbol "("
      negative <- optionalSymbol "-"
      t <- peek
      n <- case t of
        Just (TNum r) | denominator r == 1 -> advance >> pure (numerator r)
        _ -> failure "only whole-number powers can be written; use sqrt for a square root"
      if bracketed then symbol ")" else pure ()
      pure (if negative then negate n else n)

atom :: Parser Term
atom = peek >>= \t -> case t of
  Just (TNum r) -> advance >> pure (Num r)
  Just (TScaled r k) -> advance >> pure (Mul (Num r) (Pow (Num 10) k))
  Just (TSym "(") -> advance >> expr >>= \e -> symbol ")" >> pure e
  Just (TName "pi") -> advance >> pure Pi
  Just (TName "e") -> advance >> pure Euler
  Just (TName n) | n `elem` ["sum", "prod"] -> do
    advance
    symbol "("
    k <- peek >>= \t' -> case t' of
      Just (TName i) | i `notElem` reserved -> advance >> pure i
      _ -> failure "expected the index, as in sum(k = 1 .. n, k^2)"
    symbol "="
    lo <- expr
    symbol "."
    symbol "."
    hi <- expr
    symbol ","
    body <- expr
    symbol ")"
    pure (Big (if n == "sum" then SumOf else ProductOf) k lo hi body)
  Just (TName n)
    | (f : _) <- [ f | f <- [minBound .. maxBound], funName f == n ] -> advance >> symbol "(" >> expr >>= \e -> symbol ")" >> pure (Fn f e)
    | n `elem` reserved -> failure ("unexpected " ++ show n)
    | otherwise -> advance >> pure (Var n)
  _ -> failure "expected a number, a variable or a bracket"

relation :: Parser Relation
relation = do
  a <- expr
  t <- peek
  o <- case t of
    Just (TSym s) | (o : _) <- [ o | o <- [minBound .. maxBound], opSymbol o == s ] -> advance >> pure o
    _ -> failure "expected =, /=, <, <=, > or >="
  b <- expr
  pure (Relation o a b)

-- | @forall x y : real, n : nat. assumptions => conclusion@. The binders and the
-- assumptions may be left out. Every variable must be declared.
parseClaim :: String -> Either String Claim
parseClaim s = do
  c <- complete claim s
  let declared = map fst (claimVariables c)
      used = nub (concat [ termVariables a ++ termVariables b | Relation _ a b <- claimConclusion c : claimAssumptions c ])
  case ([ v | v <- used, v `notElem` declared ], [ v | (i, v) <- zip [0 :: Int ..] declared, v `elem` drop (i + 1) declared ]) of
    ((v : _), _) -> Left ("the variable " ++ v ++ " is not declared; begin with \"forall " ++ v ++ " : real.\" or another type")
    (_, (v : _)) -> Left ("the variable " ++ v ++ " is declared twice")
    _ -> Right c
  where
    claim = do
      t <- peek
      vars <- if t == Just (TName "forall") then advance >> binders else pure []
      first <- relations
      arrow <- optionalSymbol "=>"
      if arrow
        then relation >>= \c -> pure (Claim vars first c)
        else case first of
          [c] -> pure (Claim vars [] c)
          _ -> failure "several relations need \"=>\" before the last"
    binders = do
      g <- group
      more <- optionalSymbol ","
      if more then (g ++) <$> binders else symbol "." >> pure g
    group = do
      names <- many1Name
      symbol ":"
      t <- peek
      d <- case t of
        Just (TName n) | (d : _) <- [ d | d <- [minBound .. maxBound], domainName d == n ] -> advance >> pure d
        _ -> failure "expected nat, int, rat or real"
      pure [ (n, d) | n <- names ]
    many1Name = peek >>= \t -> case t of
      Just (TName n) | n `notElem` reserved -> advance >> ((n :) <$> manyName)
      _ -> failure "expected a variable name"
    manyName = peek >>= \t -> case t of
      Just (TName n) | n `notElem` reserved -> advance >> ((n :) <$> manyName)
      _ -> pure []
    relations = do
      r <- relation
      more <- optionalSymbol ","
      if more then (r :) <$> relations else pure [r]

-- The search language ---------------------------------------------------------------

-- | For numerical work. The search language protects its functions: @sqrt@ of a
-- negative number is the root of its magnitude there, so this is only faithful
-- where the term is defined.
toExpr :: Term -> E.Expr
toExpr t = case t of
  Num r -> E.Const (fromRational r)
  Pi -> E.Const pi
  Euler -> E.Const (exp 1)
  Var v -> E.Var v
  Neg a -> E.Mul (E.Const (-1)) (toExpr a)
  Add a b -> E.Add (toExpr a) (toExpr b)
  Sub a b -> E.Sub (toExpr a) (toExpr b)
  Mul a b -> E.Mul (toExpr a) (toExpr b)
  Div a b -> E.Div (toExpr a) (toExpr b)
  Pow a n -> E.Pow (toExpr a) (E.Const (fromIntegral n))
  Fn f a -> (case f of { Sin -> E.Sin; Cos -> E.Cos; Exp -> E.Exp; Log -> E.Log; Sqrt -> E.Sqrt; Abs -> E.Abs; Zeta -> E.Zeta }) (toExpr a)
  Big SumOf k lo hi body -> E.Sum k (toExpr lo) (toExpr hi) (toExpr body)
  -- The search language has no products: exp of a sum of logs, faithful only
  -- where every factor is positive.
  Big ProductOf k lo hi body -> E.Exp (E.Sum k (toExpr lo) (toExpr hi) (E.Log (toExpr body)))

-- | A found formula as a claim term. Its decimal constants become the exact
-- rationals they are in binary. 'Nothing' for what claims cannot say: a power
-- that is not a whole number, @tanh@, @gamma@, @zeta@ and sums.
fromExpr :: E.Expr -> Maybe Term
fromExpr e = case e of
  E.Const c | isNaN c || isInfinite c -> Nothing
            | otherwise -> Just (Num (toRational c))
  E.Var v -> Just (Var v)
  E.Add a b -> Add <$> fromExpr a <*> fromExpr b
  E.Sub a b -> Sub <$> fromExpr a <*> fromExpr b
  E.Mul a b -> Mul <$> fromExpr a <*> fromExpr b
  E.Div a b -> Div <$> fromExpr a <*> fromExpr b
  E.Pow a (E.Const c) | c == fromIntegral (round c :: Integer), abs c < 1.0e6 -> (`Pow` round c) <$> fromExpr a
  E.Sin a -> Fn Sin <$> fromExpr a
  E.Cos a -> Fn Cos <$> fromExpr a
  E.Exp a -> Fn Exp <$> fromExpr a
  E.Log a -> Fn Log <$> fromExpr a
  E.Sqrt a -> Fn Sqrt <$> fromExpr a
  E.Abs a -> Fn Abs <$> fromExpr a
  _ -> Nothing
