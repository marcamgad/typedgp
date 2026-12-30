-- | What today's rules make of a claim, in one text.
module RulesText (ruled) where

import Data.Char (ord)

import TypedGP.Exact.Lean (leanStatement)
import qualified TypedGP.Exact.Registry as G
import TypedGP.Exact.Term

-- | The recorded evidence, the warnings, and a digest of the Lean statement.
ruled :: String -> String
ruled t = case parseClaim t of
  Left why -> why
  Right c -> let e = G.investigate 60 1 c (G.newEntry "C" "t" [] c)
             in concatMap show (map G.eventEvidence (G.entryHistory e)) ++ show (G.entryWarnings e) ++ " " ++ show (digest (leanStatement c))

digest :: String -> Integer
digest = foldl (\h ch -> (h * 257 + toInteger (ord ch)) `mod` 1000000007) 7
