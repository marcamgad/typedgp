-- | Which functions may appear inside which.
--
-- A rule @sin in sin@ says that no sine may occur anywhere inside the argument
-- of another sine. Rules are for ruling out what makes no sense for the problem
-- at hand; none is applied unless asked for.
module TypedGP.Grammar
  ( Rule
  , parseRules
  , legal
  , repair
  ) where

import Data.Char (isSpace, toLower)

import TypedGP.Expr (Expr (..), childrenOf, mapChildren)

-- | Inner function, outer function.
type Rule = (String, String)

names :: [String]
names = ["sin", "cos", "exp", "log", "sqrt", "tanh", "abs", "gamma", "zeta"]

-- | @"sin in sin, exp in any"@. @any@ stands for every function, and @law@ for the
-- whole formula: @sin in law@ rules out the sine everywhere.
parseRules :: String -> Either String [Rule]
parseRules text = concat <$> mapM rule (filter (not . all isSpace) (pieces text))
  where
    pieces s = case break (== ',') s of
      (a, _ : rest) -> a : pieces rest
      (a, [])       -> [a]
    rule s = case words (map toLower s) of
      [inner, "in", outer] -> (\is os -> [ (i, o) | i <- is, o <- os ]) <$> known inner <*> (if outer == "law" then Right [outer] else known outer)
      _ -> Left ("expected something like \"sin in sin\", got " ++ show s)
    known "any" = Right names
    known n | n `elem` names = Right [n]
            | otherwise = Left ("unknown function " ++ show n ++ "; known are any " ++ unwords names)

named :: Expr -> Maybe (String, Expr)
named e = case e of
  Sin a   -> Just ("sin", a)
  Cos a   -> Just ("cos", a)
  Exp a   -> Just ("exp", a)
  Log a   -> Just ("log", a)
  Sqrt a  -> Just ("sqrt", a)
  Tanh a  -> Just ("tanh", a)
  Abs a   -> Just ("abs", a)
  Gamma a -> Just ("gamma", a)
  Zeta a  -> Just ("zeta", a)
  _       -> Nothing

legal :: [Rule] -> Expr -> Bool
legal rules = go ["law"]
  where
    go outer e = case named e of
      Just (n, a) -> not (any (\o -> (n, o) `elem` rules) outer) && go (n : outer) a
      Nothing     -> all (go outer) (childrenOf e)

-- | Take out every function that is not allowed where it stands, keeping its
-- argument. The result is legal, no larger, and the same if nothing was wrong.
repair :: [Rule] -> Expr -> Expr
repair [] = id
repair rules = go ["law"]
  where
    go outer e = case named e of
      Just (n, a) | any (\o -> (n, o) `elem` rules) outer -> go outer a
                  | otherwise -> mapChildren (go (n : outer)) e
      Nothing -> mapChildren (go outer) e
