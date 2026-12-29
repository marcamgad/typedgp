-- For each honest entry: which problems the audit has without Lean, and what today's checks make of it from nothing.
import TypedGP.Exact.Registry; import TypedGP.Exact.Json; import TypedGP.Exact.Term; import System.IO; import Data.List; import qualified Data.Map.Strict as M; import Data.Word
main = do
  hSetEncoding stdout utf8
  t <- (openFile "honest.json" ReadMode >>= \h -> hSetEncoding h utf8 >> hGetContents h)
  let Right j = parseJson t; Right es = registryFromJson j
      kind p | "its warnings" `isPrefixOf` p = "warnings" | "a recorded check gives" `isPrefixOf` p = "counts" | "a recorded proof does not" `isPrefixOf` p = "conditions" | "a Lean proof was not checked again" `isPrefixOf` p = "" | otherwise = "OTHER " ++ p
      rows = [ (e, ks) | e <- es, let ks = nub (filter (/= "") (map kind (audit e))), not (null ks) ]
      job (e, ks) = let Right c = parseClaim (entryStatement e)
                        redo ev = case eventEvidence ev of { Searched { evBudget = b, evSeed = s } -> investigate b s c; Counterexample { evBudget = b, evSeed = s } -> investigate b s c; Proof {} -> investigate 0 1 c; Formal {} -> \x -> x; Attempt m | "Lean" `isPrefixOf` m -> \x -> x | otherwise -> investigate 0 1 c }
                        fresh = foldl' (flip redo) (newEntry (entryId e) "again" [] c) (entryHistory e)
                        lean = not (null [ () | Event _ _ Formal {} _ <- entryHistory e ])
                    in (ks, show (entryStatus e), show (entryStatus fresh), lean, null (filter ((/= "") . kind) (audit fresh)), null (filter ((/= "") . kind) (audit (refreshWarnings e))))
      out = map job rows
  print (length es, length rows)
  mapM_ print (M.toList (M.fromListWith (+) [ (o, 1 :: Int) | o <- out ]))
  mapM_ (\((e, ks), (_, a, b, l, _, _)) -> if "counts" `elem` ks || "warnings" `elem` ks && length ks > 1 then putStrLn (entryId e ++ " " ++ entryStatement e ++ " | " ++ a ++ " -> " ++ b ++ " | " ++ show (map eventEvidence (entryHistory e)) ++ " NOW " ++ show [ eventEvidence (last (entryHistory (investigate b s c (newEntry "a" "a" [] c)))) | Searched { evBudget = b, evSeed = s } <- map eventEvidence (entryHistory e), Right c <- [parseClaim (entryStatement e)] ]) else pure ()) (zip rows out)
