-- | Just enough JSON to keep the conjecture registry in a file people and other
-- programs can read. Numbers are whole numbers only; anything else is written
-- as a string. The reader takes nothing that JSON does not allow, since a text
-- read as something else would be lost when the file is written again.
module TypedGP.Exact.Json
  ( Json (..)
  , renderJson
  , parseJson
  , sameJson
  , field
  , textField
  , intField
  ) where

import Data.Char (chr, isDigit, isHexDigit, ord)
import Data.List (sortOn)
import Numeric (readHex, showHex)

data Json
  = JNull
  | JBool Bool
  | JInt Integer
  | JStr String
  | JArr [Json]
  | JObj [(String, Json)]
  deriving (Eq, Show)

-- | Two spaces of indentation; short arrays of plain values on one line.
renderJson :: Json -> String
renderJson j = go 0 j ++ "\n"
  where
    go :: Int -> Json -> String
    go n v = case v of
      JNull -> "null"
      JBool b -> if b then "true" else "false"
      JInt i -> show i
      JStr s -> quote s
      JArr [] -> "[]"
      JArr xs
        | all plain xs && sum (map (length . go 0) xs) < 70 -> "[" ++ commaSep (map (go 0) xs) ++ "]"
        | otherwise -> "[\n" ++ lines' n (map (go (n + 1)) xs) ++ "\n" ++ pad n ++ "]"
      JObj [] -> "{}"
      JObj kvs -> "{\n" ++ lines' n [ quote k ++ ": " ++ go (n + 1) x | (k, x) <- kvs ] ++ "\n" ++ pad n ++ "}"
    lines' n xs = joinWith ",\n" [ pad (n + 1) ++ x | x <- xs ]
    pad n = replicate (2 * n) ' '
    plain v = case v of
      JArr _ -> False
      JObj _ -> False
      _ -> True
    commaSep = joinWith ", "

joinWith :: String -> [String] -> String
joinWith _ [] = ""
joinWith sep (x : xs) = x ++ concatMap (sep ++) xs

quote :: String -> String
quote s = "\"" ++ concatMap escape s ++ "\""
  where
    escape ch = case ch of
      '"' -> "\\\""
      '\\' -> "\\\\"
      '\n' -> "\\n"
      '\t' -> "\\t"
      '\r' -> "\\r"
      _ | ord ch < 32 -> "\\u" ++ replicate (4 - length (showHex (ord ch) "")) '0' ++ showHex (ord ch) ""
        | otherwise -> [ch]

parseJson :: String -> Either String Json
parseJson s = case value (skip s) of
  Left e -> Left e
  Right (v, rest)
    | null (skip rest) -> Right v
    | otherwise -> Left ("unexpected text after the end: " ++ take 20 rest)

skip :: String -> String
skip = dropWhile (`elem` " \t\r\n")

-- | The same data; the order of fields does not count, giving one twice does.
sameJson :: Json -> Json -> Bool
sameJson a b = ordered a == ordered b
  where
    ordered j = case j of
      JObj kvs -> JObj (sortOn fst [ (k, ordered v) | (k, v) <- kvs ])
      JArr xs -> JArr (map ordered xs)
      _ -> j

value :: String -> Either String (Json, String)
value s = case s of
  'n' : 'u' : 'l' : 'l' : r -> Right (JNull, r)
  't' : 'r' : 'u' : 'e' : r -> Right (JBool True, r)
  'f' : 'a' : 'l' : 's' : 'e' : r -> Right (JBool False, r)
  '"' : r -> fmap (\(t, r') -> (JStr t, r')) (string r)
  '[' : r -> case skip r of
    ']' : r' -> Right (JArr [], r')
    r' -> array r' []
  '{' : r -> case skip r of
    '}' : r' -> Right (JObj [], r')
    r' -> object r' []
  '-' : r | (d@(_ : _), r') <- span isDigit r, whole d -> Right (JInt (negate (read d)), r')
  _ | (d@(_ : _), r') <- span isDigit s, whole d -> Right (JInt (read d), r')
    | otherwise -> Left ("cannot read JSON near: " ++ take 20 s)
  where
    whole d = take 1 d /= "0" || length d == 1
    array r acc = do
      (v, r1) <- value r
      case skip r1 of
        ',' : r2 -> array (skip r2) (v : acc)
        ']' : r2 -> Right (JArr (reverse (v : acc)), r2)
        r2 -> Left ("expected , or ] near: " ++ take 20 r2)
    object ('"' : r) acc = do
      (k, r1) <- string r
      case skip r1 of
        ':' : r2 -> do
          (v, r3) <- value (skip r2)
          case skip r3 of
            ',' : r4 -> object (skip r4) ((k, v) : acc)
            '}' : r4 -> Right (JObj (reverse ((k, v) : acc)), r4)
            r4 -> Left ("expected , or } near: " ++ take 20 r4)
        r2 -> Left ("expected : near: " ++ take 20 r2)
    object r _ = Left ("expected a name near: " ++ take 20 r)

string :: String -> Either String (String, String)
string = go []
  where
    go acc s = case s of
      '"' : r -> Right (reverse acc, r)
      '\\' : c : r -> case c of
        'n' -> go ('\n' : acc) r
        't' -> go ('\t' : acc) r
        'r' -> go ('\r' : acc) r
        'b' -> go ('\b' : acc) r
        'f' -> go ('\f' : acc) r
        'u' -> case unit r of
          -- A character outside the basic plane is written as two halves.
          Just (hi, '\\' : 'u' : r') | half 0xD800 hi, Just (lo, r'') <- unit r', half 0xDC00 lo ->
            go (chr (0x10000 + (hi - 0xD800) * 0x400 + (lo - 0xDC00)) : acc) r''
          Just (n, r') | not (half 0xD800 n), not (half 0xDC00 n) -> go (chr n : acc) r'
          _ -> Left ("not a character: \\u" ++ take 4 r)
        _ | c `elem` "\"\\/" -> go (c : acc) r
          | otherwise -> Left ("unknown escape \\" ++ [c])
      c : r | ord c < 32 -> Left "a line end or control character inside a string"
            | otherwise -> go (c : acc) r
      [] -> Left "a string is not closed"
    unit :: String -> Maybe (Int, String)
    unit r = case splitAt 4 r of
      (h, r') | length h == 4, all isHexDigit h, [(n, "")] <- readHex h -> Just (n, r')
      _ -> Nothing
    half from n = n >= from && n < from + 0x400

field :: String -> Json -> Maybe Json
field k j = case j of
  JObj kvs -> lookup k kvs
  _ -> Nothing

textField :: String -> Json -> Either String String
textField k j = case field k j of
  Just (JStr s) -> Right s
  _ -> Left ("missing text field " ++ show k)

intField :: String -> Json -> Either String Integer
intField k j = case field k j of
  Just (JInt i) -> Right i
  _ -> Left ("missing number field " ++ show k)
