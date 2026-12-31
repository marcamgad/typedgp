-- | Can a registry be made to say more than was shown? Each test changes an
-- honest entry the way a forger would. Lean itself is not run here: 'G.Ran'
-- holds the answers a run of Lean would have given.
module AuditSpec (tests, agreed) where

import Data.List (isInfixOf)

import TypedGP.Exact.Json
import TypedGP.Exact.Lean (leanStatement, standardAxioms, tacticName, tactics)
import qualified TypedGP.Exact.Registry as G
import TypedGP.Exact.Term

claimOf :: String -> Claim
claimOf = either error id . parseClaim

investigated :: String -> G.Entry
investigated t = let c = claimOf t in G.investigate 200 1 c (G.newEntry "C-0001" "test" [] c)

-- | The entry with a Lean record added, as 'G.formalise' would add it.
withLean :: G.Evidence -> G.Entry -> G.Entry
withLean ev e = e { G.entryStatus = G.FormallyVerified, G.entryHistory = history, G.entryFormal = G.formalisationOf history }
  where history = G.entryHistory e ++ [G.Event (G.entryStatus e) G.FormallyVerified ev G.toolVersion]

leanRecord :: String -> String -> [String] -> G.Evidence
leanRecord t tactic ax = G.Formal "Lean 4" "v4" (leanStatement (claimOf t)) tactic ax

-- | Problems left if Lean confirms every record just as it stands.
agreed :: G.Entry -> [String]
agreed e = G.auditWith (G.Ran [ (st, t, Right ax) | G.Event _ _ (G.Formal _ _ st t ax) _ <- G.entryHistory e ]) e

onEvidence :: (G.Evidence -> G.Evidence) -> G.Entry -> G.Entry
onEvidence f e = e { G.entryHistory = [ ev { G.eventEvidence = f (G.eventEvidence ev) } | ev <- G.entryHistory e ] }

caught, passes :: G.Entry -> Bool
caught = not . null . G.audit
passes = null . G.audit

-- | Problems with a file, given as JSON.
fileCaught :: Json -> Bool
fileCaught j = case G.registryFromJson j of
  Left _ -> True
  Right es -> not (null (G.auditFile G.NotRun j es))

-- | Change the first entry's fields.
onFields :: ([(String, Json)] -> [(String, Json)]) -> Json -> Json
onFields f j = case j of
  JObj kvs -> JObj [ (k, if k == "entries" then first v else v) | (k, v) <- kvs ]
  _ -> j
  where
    first v = case v of
      JArr (JObj e : rest) -> JArr (JObj (f e) : rest)
      _ -> v

conjecture, square, conditional, falseGround, falseOne :: String
conjecture = "forall x : real. exp(x) >= 1 + x"
square = "forall a b : real. (a + b)^2 = a^2 + 2 a b + b^2"
conditional = "forall x : real. (x^2 - 1)/(x - 1) = x + 1"
falseGround = "pi < 3"
falseOne = "forall x : real. x < 100000"

tests :: [(String, Bool)]
tests =
  [ ("a forged Lean record of a false claim fails", caught (withLean (leanRecord "forall x : real. x^2 >= 1" "norm_num" ["propext"]) (G.newEntry "C-0001" "forged" [] (claimOf "forall x : real. x^2 >= 1"))))
  , ("no Lean record passes unless Lean was run", caught honestLean && not (null (G.auditRegistry [honestLean])))
  , ("an honest one passes when Lean proves it again", null (G.auditRegistryWith (G.Ran [(statement, "ring", Right standardAxioms)]) [honestLean]))
  , ("and fails when Lean does not", not (null (G.auditWith (G.Ran [(statement, "ring", Left "ring failed")]) honestLean)))
  , ("or was asked with another tactic, or about another claim", not (null (G.auditWith (G.Ran [(statement, "norm_num", Right standardAxioms)]) honestLean))
      && not (null (G.auditWith (G.Ran [(leanStatement (claimOf conditional), "ring", Right standardAxioms)]) honestLean)) && not (null (G.auditWith (G.Ran []) honestLean)))
  , ("the axioms must be those Lean reports", not (null (G.auditWith (G.Ran [(statement, "ring", Right standardAxioms)]) (withLean (leanRecord square "ring" []) (investigated square)))))
  , ("an invented search fails", caught (invented falseOne))
  , ("also with the counts of an honest one", caught (onEvidence more (investigated conjecture)) && caught (onEvidence otherSeed (investigated "forall x : real. x > 0 => log(x) <= x - 1")))
  , ("a counterexample found another way fails", caught (onEvidence elsewhere (investigated "forall x : real. sqrt(x^2) = x")))
  , ("a proof by another method fails", caught (onEvidence renamed (investigated square)))
  , ("an invented attempt fails", caught (appended (G.Attempt "every tactic but one proved it") (investigated conjecture)))
  , ("a recorded contradiction is reported", caught (appended (G.Attempt "contradiction: a proof contradicts the recorded counterexample; this is a fault in TypedGP") (investigated conjecture)))
  , ("the meaning of a symbol cannot be changed", caught ((investigated conjecture) { G.entrySymbols = [("x", "a variable ranging over the natural numbers 0, 1, 2, ...")] }))
  , ("nor can a line of the report be faked", caught ((investigated conjecture) { G.entryId = "C-0001\nC-0002  formally verified" }) && caught ((investigated conjecture) { G.entryOrigin = "a\8238b" }))
  , ("an unknown field fails", fileCaught (onFields (++ [("note", JStr "checked by Lean")]) file))
  , ("a field given twice fails", fileCaught (onFields (++ [("status", JStr "formally verified")]) file))
  , ("a missing field fails", fileCaught (onFields (filter ((/= "symbols") . fst)) file))
  , ("a number that does not fit fails", fileCaught (onFields (map hugeBudget) file))
  , ("a registry without entries has nothing wrong with it", null (G.auditFile G.NotRun (G.registryToJson []) []))
  , ("honest entries pass, in a file too", all (passes . investigated) honest && null (G.auditFile G.NotRun honestFile honestEntries))
  , ("in any order of fields", null (G.auditFile G.NotRun (onFields reverse file) [investigated conjecture]))
  , ("investigating again keeps an entry honest", passes (let c = claimOf conjecture in G.investigate 300 7 c (investigated conjecture)))
  , ("problems name the entry", all (("C-0001" ==) . fst) (G.auditRegistry [honestLean]) && any (("recheck" `isInfixOf`) . snd) (G.auditRegistry [honestLean]))
  -- Notes that Lean failed (W56).
  , ("a note that Lean failed stands if Lean fails again", null (G.auditWith (failing []) (noted (allFailed 8))) && null (G.auditWith (failing []) (noted (oneFailed "ring"))))
  , ("and falls if Lean now proves the claim", all (\t -> not (null (G.auditWith (failing [t]) (noted (allFailed 8))))) (map tacticName tactics)
      && not (null (G.auditWith (failing ["ring"]) (noted (oneFailed "ring")))))
  , ("a proof by a tactic the note does not name leaves it", null (G.auditWith (failing ["norm_num"]) (noted (oneFailed "ring"))))
  , ("a note falls if Lean was run and not asked about it", not (null (G.auditWith (G.Ran []) (noted (allFailed 8)))) && not (null (G.auditWith (G.Ran []) (noted (oneFailed "ring")))))
  , ("without Lean a note is only named as not checked", passes (noted (allFailed 8)) && G.notesUnchecked (noted (allFailed 8)) == 1 && G.notesUnchecked (investigated conjecture) == 0)
  , ("a note that TypedGP would not write fails, Lean or not", and [ caught (noted m) && not (null (G.auditWith (failing []) (noted m))) | m <- notWritten ])
  , ("Lean is not asked again what the same Lean could not prove", G.triedAlready thisLean thisMathlib (noted (allFailed 8)) && not (G.triedAlready thisLean thisMathlib (investigated conjecture)))
  , ("but another Lean, another Mathlib or another tactic is", not (any id [ G.triedAlready "Lean (version 4.38.0, Release)" thisMathlib (noted (allFailed 8)), G.triedAlready thisLean "v4.38.0, commit 58f" (noted (allFailed 8))
      , G.triedAlready thisLean thisMathlib (noted (oneFailed "ring")), G.triedAlready thisLean thisMathlib (noted (allFailed 7)), G.triedAlready "unknown" thisMathlib (noted "Lean: none of the 8 tactics proved it (unknown, Mathlib v4.37.1, commit 58f)") ]))
  , ("a note with Lean's last error is one it writes", null (G.auditWith (failing []) (noted (allFailed 8 ++ "; the last error: linarith failed (at the goal)"))))
  ]
  where
    -- Lean's answers about 'conjecture': these tactics prove it, the others fail.
    failing good = G.Ran [ (leanStatement (claimOf conjecture), t, if t `elem` good then Right standardAxioms else Left "it failed") | t <- map tacticName tactics ]
    noted m = let e = appended (G.Attempt m) (investigated conjecture) in e { G.entryFormal = G.formalisationOf (G.entryHistory e) }
    thisLean = "Lean (version 4.37.1, Release)"
    thisMathlib = "v4.37.1, commit 58f"
    allFailed, notWrittenN :: Int -> String
    allFailed n = "Lean: none of the " ++ show n ++ " tactics proved it (Lean (version 4.37.1, Release), Mathlib v4.37.1, commit 58f)"
    notWrittenN = allFailed
    oneFailed t = allFailed 1 ++ ": " ++ t
    notWritten = [ notWrittenN 0, notWrittenN 9999, oneFailed "three referees", allFailed 8 ++ ": ring", allFailed 8 ++ " and it is true all the same"
                 , "Lean: none of the tactics proved it", "Lean: none of the 8 tactics proved it", "Lean: none of the -8 tactics proved it (Lean, Mathlib v4)", allFailed 1 ]
    statement = leanStatement (claimOf square)
    honestLean = withLean (leanRecord square "ring" standardAxioms) (investigated square)
    honest = [conjecture, square, conditional, falseGround, "pi < 4", "forall x : real. sqrt(x^2) = x", "forall n : nat. sum(k = 1 .. n, k) >= n"]
    honestEntries = [ (investigated t) { G.entryId = "C-000" ++ show i } | (i, t) <- zip [1 :: Int ..] honest ]
    honestFile = G.registryToJson honestEntries
    file = G.registryToJson [investigated conjecture]
    appended ev e = e { G.entryHistory = G.entryHistory e ++ [G.Event (G.entryStatus e) (G.entryStatus e) ev G.toolVersion] }
    invented t = (G.newEntry "C-0001" "forged" [] (claimOf t))
      { G.entryStatus = G.Conjectured, G.entryHistory = [G.Event G.Observed G.Conjectured (G.Searched 3000 1 3000 3000 3000) G.toolVersion] }
    more ev = case ev of
      G.Searched b s t a h -> G.Searched (10 * b) s (10 * t) (10 * a) (10 * h)
      _ -> ev
    otherSeed ev = case ev of
      G.Searched b s t a h -> G.Searched b s t (a + 1) (h + 1)
      _ -> ev
    renamed ev = case ev of
      G.Proof _ conds -> G.Proof "three referees" conds
      _ -> ev
    elsewhere ev = case ev of
      G.Counterexample _ m b s st -> G.Counterexample [("x", -12345)] m b s st
      _ -> ev
    hugeBudget (k, v) = case (k, v) of
      ("history", JArr [JObj h]) -> (k, JArr [JObj [ (k', case v' of { JInt n | k' == "budget" -> JInt (n + 2 ^ (64 :: Int)); _ -> v' }) | (k', v') <- h ]])
      _ -> (k, v)
