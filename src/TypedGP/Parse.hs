-- | Reading a formula written the way people write them.
--
-- > parseFormula ["m", "v"] "1/2 m v^2"
--
-- Everything "TypedGP.Pretty" prints can be read back. In addition a product
-- may be written by juxtaposition (@2 x@, @m (u + v)@), @pi@ is a number, and
-- @tan@, @sinh@, @cosh@, @min@ and @max@ are spelled out in terms of the
-- operators the language has.
--
-- __Powers mean what they mean in mathematics.__ The language's own 'Pow'
-- takes the magnitude of its base, so @x^3@ is read as a product, not as
-- @Pow x 3@, which would be @|x|^3@.
module TypedGP.Parse
  ( parseFormula
  ) where

import Data.Char (isAlpha, isAlphaNum, isDigit, isSpace)
import Data.List (intercalate)

import TypedGP.Expr (Expr (..), VarName)
import TypedGP.Simplify (simplify)

data Token
  = Number !Double
  | Name !String
  | Symbol !Char
  | Dots
  deriving (Eq, Show)

-- | Parse a formula over the given variables. 'Left' explains what is wrong.
parseFormula :: [VarName] -> String -> Either String Expr
parseFormula vars text = do
  tokens <- tokenise text
  (expr, rest) <- total vars tokens
  case rest of
    [] -> Right expr
    (t : _) -> Left ("unexpected " ++ describe t)

describe :: Token -> String
describe t = case t of
  Number v -> show v
  Name n   -> show n
  Symbol c -> show c
  Dots     -> "\"..\""

tokenise :: String -> Either String [Token]
tokenise [] = Right []
tokenise text@(c : rest)
  | isSpace c = tokenise rest
  | isDigit c || c == '.' && startsDigit rest =
      let (literal, after) = number text
      in case reads (if c == '.' then '0' : literal else literal) of
           [(v, "")] -> (Number v :) <$> tokenise after
           _         -> Left ("cannot read the number " ++ show literal)
  | isAlpha c || c == '_' =
      let (name, after) = span (\k -> isAlphaNum k || k == '_' || k == '\'') text
      in (Name name :) <$> tokenise after
  | c == '.', ('.' : after) <- rest = (Dots :) <$> tokenise after
  | c `elem` "+-*/^(),=" = (Symbol c :) <$> tokenise rest
  | otherwise = Left ("unexpected character " ++ show c)

startsDigit :: String -> Bool
startsDigit s = any isDigit (take 1 s)

-- | Digits, a fraction if a digit follows the point (so that @1..5@ is a
-- range), and an exponent if digits follow the @e@ (so that @2 e@ is not).
number :: String -> (String, String)
number text =
  let (whole, s1) = span isDigit text
      (fraction, s2) = case s1 of
        ('.' : more) | startsDigit more -> let (ds, r) = span isDigit more in ('.' : ds, r)
        _ -> ("", s1)
      (expo, s3) = case s2 of
        (e : more) | e `elem` "eE" -> case more of
          (s : ds) | s `elem` "+-", startsDigit ds ->
            let (k, r) = span isDigit ds in ('e' : [s | s == '-'] ++ k, r)
          ds | startsDigit ds -> let (k, r) = span isDigit ds in ('e' : k, r)
          _ -> ("", s2)
        _ -> ("", s2)
  in (whole ++ fraction ++ expo, s3)

type Parsed = Either String (Expr, [Token])

total :: [VarName] -> [Token] -> Parsed
total vars tokens = product' vars tokens >>= more
  where
    more (a, Symbol '+' : rest) = do { (b, r) <- product' vars rest; more (Add a b, r) }
    more (a, Symbol '-' : rest) = do { (b, r) <- product' vars rest; more (Sub a b, r) }
    more done = Right done

product' :: [VarName] -> [Token] -> Parsed
product' vars tokens = signed vars tokens >>= more
  where
    more (a, Symbol '*' : rest) = do { (b, r) <- signed vars rest; more (Mul a b, r) }
    more (a, Symbol '/' : rest) = do { (b, r) <- signed vars rest; more (Div a b, r) }
    more (a, rest@(t : _)) | starts t = do { (b, r) <- power vars rest; more (Mul a b, r) }
    more done = Right done
    starts t = case t of
      Number _   -> True
      Name _     -> True
      Symbol '(' -> True
      _          -> False

signed :: [VarName] -> [Token] -> Parsed
signed vars tokens = case tokens of
  Symbol '-' : rest -> do
    (e, r) <- signed vars rest
    Right (negated e, r)
  Symbol '+' : rest -> signed vars rest
  _ -> power vars tokens

negated :: Expr -> Expr
negated e = case e of
  Const c -> Const (negate c)
  _       -> Mul (Const (-1)) e

power :: [VarName] -> [Token] -> Parsed
power vars tokens = do
  (base, rest) <- factor vars tokens
  case rest of
    Symbol '^' : more -> do
      (expo, r) <- signed vars more
      Right (raise base expo, r)
    _ -> Right (base, rest)

-- | A whole power as products. Anything else goes through 'Pow'.
raise :: Expr -> Expr -> Expr
raise base expo = case simplify expo of
  Const k
    | abs k < 1000, k == fromIntegral n -> whole n
    where n = round k :: Int
  _ -> Pow base expo
  where
    whole n
      | n < 0  = Div (Const 1) (whole (negate n))
      | n == 0 = Const 1
      | n <= 4 = foldl Mul base (replicate (n - 1) base)
      | even n = Pow (Mul base base) (Const (fromIntegral (n `div` 2)))
      | otherwise = Mul base (whole (n - 1))

factor :: [VarName] -> [Token] -> Parsed
factor vars tokens = case tokens of
  Number v : rest -> Right (Const v, rest)
  Symbol '(' : rest -> do
    (e, r) <- total vars rest
    (,) e <$> expect ')' r
  Name n : rest
    -- A column may be called anything, so the data's names come first.
    | n `elem` vars -> Right (Var n, rest)
    | n == "pi" -> Right (Const pi, rest)
    | n == "sum", Symbol '(' : Name i : Symbol '=' : r0 <- rest -> do
        (lo, r1) <- total vars r0
        r2 <- case r1 of
          Dots : r -> Right r
          _        -> Left "expected \"..\" in the range of a sum"
        (hi, r3) <- total vars r2
        r4 <- expect ',' r3
        (body, r5) <- total (i : vars) r4
        (,) (Sum i lo hi body) <$> expect ')' r5
    | Just build <- lookup n unary, Symbol '(' : r0 <- rest -> do
        (a, r1) <- total vars r0
        (,) (build a) <$> expect ')' r1
    | Just build <- lookup n binary, Symbol '(' : r0 <- rest -> do
        (a, r1) <- total vars r0
        r2 <- expect ',' r1
        (b, r3) <- total vars r2
        (,) (build a b) <$> expect ')' r3
    | n `elem` (map fst unary ++ map fst binary ++ ["sum"]) ->
        Left (n ++ " needs its argument in brackets")
    | otherwise -> Left ("unknown name " ++ show n ++ "; the variables are "
                          ++ intercalate ", " vars)
  t : _ -> Left ("unexpected " ++ describe t)
  [] -> Left "the formula ends too early"

expect :: Char -> [Token] -> Either String [Token]
expect c tokens = case tokens of
  Symbol d : rest | c == d -> Right rest
  t : _ -> Left ("expected " ++ show c ++ " but found " ++ describe t)
  []    -> Left ("expected " ++ show c ++ " before the end")

unary :: [(String, Expr -> Expr)]
unary =
  [ ("sin", Sin), ("cos", Cos), ("exp", Exp), ("log", Log), ("ln", Log), ("sqrt", Sqrt)
  , ("tanh", Tanh), ("abs", Abs), ("gamma", Gamma), ("zeta", Zeta)
  , ("tan", \a -> Div (Sin a) (Cos a))
  , ("sinh", \a -> Mul (Const 0.5) (Sub (Exp a) (Exp (negated a))))
  , ("cosh", \a -> Mul (Const 0.5) (Add (Exp a) (Exp (negated a)))) ]

-- | The larger of two numbers is half their sum plus half their distance.
binary :: [(String, Expr -> Expr -> Expr)]
binary =
  [ ("max", \a b -> Mul (Const 0.5) (Add (Add a b) (Abs (Sub a b))))
  , ("min", \a b -> Mul (Const 0.5) (Sub (Add a b) (Abs (Sub a b)))) ]
