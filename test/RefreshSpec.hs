-- | Registries made under older rules (W49). An entry is never confirmed for
-- being old, and a refreshed one rests on new checks alone.
module RefreshSpec (tests) where

import Data.List (isInfixOf, isPrefixOf, sort)

import TypedGP.Exact.Json
import TypedGP.Exact.Lean (leanStatement, standardAxioms)
import qualified TypedGP.Exact.Registry as G
import TypedGP.Exact.Term

claimOf :: String -> Claim
claimOf = either error id . parseClaim

new :: String -> G.Entry
new t = G.newEntry "C-0001" "test" [] (claimOf t)

investigated :: String -> G.Entry
investigated t = G.investigate 200 1 (claimOf t) (new t)

oldTool :: String
oldTool = "typedgp 0.3.0.0, version 4 phase 7"

-- | An entry with this history and nothing else, as an old version wrote it.
recorded :: String -> String -> G.Status -> [G.Evidence] -> G.Entry
recorded tool t s evs = (new t) { G.entryStatus = s, G.entryHistory = go G.Observed evs }
  where
    go _ [] = []
    go from (ev : rest) = let to = either (const from) id (G.advance from ev) in G.Event from to ev tool : go to rest

old :: String -> G.Status -> [G.Evidence] -> G.Entry
old = recorded oldTool

evidenceOf :: G.Entry -> [G.Evidence]
evidenceOf = map G.eventEvidence . G.entryHistory

refreshed :: G.Entry -> Either String G.Entry
refreshed = G.refresh 200 1 ("", "") G.NotRun

confirmed :: G.Entry -> Bool
confirmed = null . G.audit

dated :: G.Entry -> Bool
dated e = G.outOfDate G.NotRun e && not (confirmed e)

-- | Refreshed, it is confirmed, has this status and what fresh checks give.
becomes :: G.Status -> G.Entry -> Bool
becomes s e = case refreshed e of
  Right e' -> G.entryStatus e' == s && confirmed e' && G.entryEarlier e' == G.entryEarlier e ++ G.entryHistory e
    && all ((== G.toolVersion) . G.eventTool) (G.entryHistory e')
  Left _ -> False

quotient, always, holes, falseOne, inequality, square :: String
quotient = "forall x : real. (x^2 - 1)/(x - 1) = x + 1"
always = "forall x : nat. x * (7 * x + 7) / (7 * x + 7) = x"
holes = "forall n : int. sum(k = -n .. n, k / (k^2 + 1)) >= 0"
falseOne = "forall x : real. x < 100000"
inequality = "forall x : real. exp(x) >= x + 1"
square = "forall a b : real. (a + b)^2 = a^2 + 2 * a * b + b^2"

-- | Honest entries as the old rules made them, with the status of today.
noWarning, neverFails, wider :: G.Entry
noWarning = old quotient G.ConditionallyProved (evidenceOf (investigated quotient))
neverFails = old always G.ConditionallyProved [ G.Proof (G.evMethod p) ["7 * x + 7 /= 0"] | p@G.Proof {} <- evidenceOf (investigated always) ]
wider = old holes G.Conjectured [ G.Searched b s t t h | G.Searched b s t _ h <- evidenceOf (investigated holes) ]

honest :: [(G.Status, G.Entry)]
honest = [(G.ConditionallyProved, noWarning), (G.Derived, neverFails), (G.Conjectured, wider)]

-- | Forgeries that say they are old: the status today's checks give.
forged :: [(G.Status, G.Entry)]
forged =
  [ (G.Refuted, old falseOne G.Conjectured [G.Searched 200 1 200 200 200])
  , (G.Refuted, old falseOne G.Derived [G.Proof "normal form" []])
  , (G.Refuted, old falseOne G.ConditionallyProved [G.Proof "normal form" ["x /= 0"]])
  , (G.Conjectured, old inequality G.Derived [G.Proof "interval arithmetic" []])
  , (G.Conjectured, old inequality G.Refuted [G.Counterexample [("x", 1)] "exact arithmetic" 200 1 "boundary"])
  , (G.Conjectured, old inequality G.Conjectured [G.Searched 200 1 200 200 200])
  , (G.Derived, old square G.Refuted [G.Counterexample [("a", 1), ("b", 1)] "exact arithmetic" 200 1 "boundary"])
  , (G.ConditionallyProved, old quotient G.Derived [G.Proof "normal form" []])
  , (G.Conjectured, (old inequality G.FormallyVerified []))
  , (G.Conjectured, (old inequality G.Conjectured [G.Searched (10 ^ (9 :: Int)) 1 (10 ^ (9 :: Int)) 5 5]))
  ]

file :: G.Entry -> Json
file e = G.registryToJson [e]

lean :: String -> G.Evidence
lean t = G.Formal "Lean 4" "v4" (leanStatement (claimOf t)) "ring" standardAxioms

ran :: String -> String -> Either String [String] -> G.LeanRun
ran t tactic a = G.Ran [(leanStatement (claimOf t), tactic, a)]

tests :: [(String, Bool)]
tests =
  [ ("the honest old entries differ from today's", length [ () | (_, e) <- honest, not (confirmed e), not (null (G.entryHistory e)) ] == 3)
  , ("an honest old entry is out of date, and not confirmed", all (dated . snd) honest)
  , ("refreshed, it is confirmed", and [ becomes s e | (s, e) <- honest ])
  , ("a forgery that says it is old is not confirmed", not (any (confirmed . snd) forged))
  , ("nor out of date, if today's checks give less", not (any (dated . snd) forged))
  , ("refreshed, it has the status of today's checks alone", and [ becomes s e | (s, e) <- forged ])
  , ("today's rules number excuses nothing", not (any (dated . asOf G.toolVersion . snd) (honest ++ forged)) && not (any (confirmed . asOf G.toolVersion . snd) (honest ++ forged)))
  , ("a rules number that does not exist is not confirmed", and [ not (confirmed (asOf tool (investigated t))) && not (dated (asOf tool (investigated t)))
      | t <- [square, inequality], n <- ["1", "0", "-2", "3", "99999999999999999999", "02", "2 ", "", "two"], let tool = "typedgp 0.3.0.0, rules " ++ n ])
  , ("exact evidence without a number is confirmed", confirmed (asOf oldTool (investigated square)) && confirmed (asOf oldTool (investigated inequality)))
  , ("one altered count more, and an old entry is not out of date", not (any dated
      [ wider { G.entryHistory = [ ev { G.eventEvidence = f (G.eventEvidence ev) } | ev <- G.entryHistory wider ] }
      | f <- [ counts (\(b, s, t, a, h) -> G.Searched b s t a (h - 1)), counts (\(b, s, t, a, h) -> G.Searched b s (t + 1) a h)
             , counts (\(b, s, t, _, h) -> G.Searched b s t 0 h), counts (\(b, _, t, a, h) -> G.Searched b 2 t a h) ] ]))
  , ("nor with other warnings", not (dated noWarning { G.entryWarnings = ["x /= 5"] }))
  , ("nor with a status its evidence does not give", not (dated neverFails { G.entryStatus = G.Derived }) && not (dated wider { G.entryStatus = G.Derived }))
  , ("nor with another formalisation, symbol or hidden character", not (any dated [ wider { G.entryFormal = "formalised" }, wider { G.entrySymbols = [] }, wider { G.entryOrigin = "a\8238b" } ]))
  , ("the budgets and seeds are those recorded", case refreshed (old inequality G.Conjectured [G.Searched 30 5 30 9 9, G.Searched 70 8 70 9 9]) of
      Right e -> [ (b, s) | G.Searched b s _ _ _ <- evidenceOf e ] == [(30, 5), (70, 8)]
      Left _ -> False)
  , ("nothing of the old history is lost, also the second time", case refreshed wider >>= \a -> refreshed a { G.entryStatus = G.Derived } of
      Right e -> G.entryEarlier e == G.entryHistory wider ++ either (const []) G.entryHistory (refreshed wider)
      Left _ -> False)
  , ("earlier records are shown as not confirmed", case refreshed (snd (forged !! 1)) of
      Right e -> length (filter ("  earlier record, not confirmed: " `isPrefixOf`) (G.renderEntry e)) == 1 && not (any ("derived" `isInfixOf`) (take 2 (G.renderEntry e)))
      Left _ -> False)
  , ("earlier records give no status", all (\s -> not (confirmed (new inequality) { G.entryStatus = s, G.entryEarlier = [G.Event G.Observed s (G.Proof "normal form" []) G.toolVersion] })) [G.Conjectured, G.ConditionallyProved, G.Derived, G.Refuted, G.FormallyVerified])
  , ("nor may they hide text", not (confirmed (investigated square) { G.entryEarlier = [G.Event G.Observed G.Observed (G.Attempt "a\8238b") "x"] }))
  , ("they are read back as written, in a field of their own", case refreshed (snd (forged !! 1)) of
      Right e -> (parseJson (renderJson (file e)) >>= G.registryFromJson) == Right [e] && "earlier_not_confirmed" `isInfixOf` renderJson (file e)
      Left _ -> False)
  , ("without any, the field is not written", not ("earlier" `isInfixOf` renderJson (file (investigated square))))
  , ("a statement that does not parse is left", either (const True) (const False) (refreshed (investigated square) { G.entryStatement = "x +" }))
  , ("so is one that is not in standard spelling, whatever it says", and
      [ either ("standard form" `isInfixOf`) (const False) (refreshed e { G.entryStatement = t })
      | (e, t) <- [ (snd (forged !! 1), "forall x : real.  x  <  100000"), (wider, "forall n:int. sum(k = -n .. n, k / (k^2 + 1)) >= 0")
                  , (investigated square, "forall a b : real. (a + b)^2 = a^2 + 2 a b + b^2") ] ])
  , ("a refresh changes neither identifier, statement, origin nor related results", and
      [ either (const False) (\e' -> kept e' == kept e) (refreshed e) | (_, e0) <- honest ++ forged, let e = e0 { G.entryRelated = ["one", "two"] } ])
  , ("and an entry that would still not be confirmed", either (const True) (const False) (refreshed wider { G.entryOrigin = "a\8238b" }))
  , ("a Lean record needs Lean", either ("Lean" `isInfixOf`) (const False) (refreshed leanEntry))
  , ("proved again by Lean, it is verified again", case withLean (ran inequality' "ring" (Right (sort standardAxioms))) leanEntry of
      Right e -> G.entryStatus e == G.FormallyVerified && [ (v, m) | G.Formal v m _ _ _ <- evidenceOf e ] == [("L", "M")]
      Left _ -> False)
  , ("not proved by Lean, it falls to what the other checks give", withStatus (ran inequality' "ring" (Left "failed")) == Right G.Conjectured)
  , ("with an axiom too many, too", withStatus (ran inequality' "ring" (Right ["myAxiom"])) == Right G.Conjectured)
  , ("without an answer it is left", either (const True) (const False) (withLean (G.Ran []) leanEntry))
  , ("a Lean proof of a refuted claim is not kept", either (const True) ((/= G.FormallyVerified) . G.entryStatus) (withLean (ran falseOne "ring" (Right standardAxioms)) (old falseOne G.FormallyVerified [lean falseOne])))
  ]
  where
    counts f ev = case ev of
      G.Searched b s t a h -> f (b, s, t, a, h)
      _ -> ev
    kept e = (G.entryId e, G.entryStatement e, G.entryOrigin e, G.entryRelated e)
    asOf tool e = e { G.entryHistory = [ ev { G.eventTool = tool } | ev <- G.entryHistory e ] }
    inequality' = inequality
    leanEntry = let e = old inequality G.FormallyVerified [G.Searched 200 1 200 200 200, lean inequality] in e { G.entryFormal = G.formalisationOf (G.entryHistory e) }
    withLean run = G.refresh 200 1 ("L", "M") run
    withStatus run = G.entryStatus <$> withLean run leanEntry
