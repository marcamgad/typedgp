-- | A registry of claims: what each one says, where it came from, every check
-- made on it, and the status those checks justify.
--
-- The status of an entry is never set directly. It starts as 'Observed' and
-- changes only by 'investigate', which runs a check and appends the evidence
-- together with the change it caused. 'audit' replays the history: the status
-- must be what the evidence gives, every counterexample must still be one, and
-- every proof must still go through. A file edited by hand to promote a claim
-- fails the audit.
--
-- The statuses, from the version 4 directive:
--
-- * observed: recorded, nothing checked yet, or no admissible value tried;
-- * conjectured: no counterexample in a recorded search with at least one
--   admissible value. Evidence, not proof;
-- * conditionally proved: proved where conditions hold that the assumptions do
--   not give;
-- * symbolically derived: proved, with no conditions left over;
-- * formally verified: proved by Lean 4 with Mathlib, from a statement
--   translated mechanically (see "TypedGP.Exact.Lean"), using no axioms beyond
--   Lean's standard three. Whether the translation says what was meant is for a
--   person to read; the Lean statement is stored with the proof for that;
-- * refuted: a counterexample is recorded.
module TypedGP.Exact.Registry
  ( Status (..)
  , statusName
  , Evidence (..)
  , Event (..)
  , Entry (..)
  , newEntry
  , investigate
  , advance
  , audit
  , auditRegistry
  , findEntry
  , nextId
  , symbolsOf
  , renderEntry
  , registryToJson
  , registryFromJson
  , toolVersion
  , formalisationOf
  , formalise
  , recheck
  ) where

import Data.List (nub, sort)
import Data.Ratio (denominator, numerator, (%))
import Data.Word (Word64)

import TypedGP.Exact.Check (checkWith)
import qualified TypedGP.Exact.Check as C
import TypedGP.Exact.Decide (Point (..), judge)
import TypedGP.Exact.Json
import qualified TypedGP.Exact.Lean as L
import TypedGP.Exact.Normal (renderCondition)
import TypedGP.Exact.Search
import TypedGP.Exact.Term

data Status
  = Observed
  | Conjectured
  | ConditionallyProved
  | Derived
  | FormallyVerified
  | Refuted
  deriving (Eq, Ord, Show, Enum, Bounded)

statusName :: Status -> String
statusName s = case s of
  Observed -> "observed"
  Conjectured -> "conjectured"
  ConditionallyProved -> "conditionally proved"
  Derived -> "symbolically derived"
  FormallyVerified -> "formally verified"
  Refuted -> "refuted"

-- | Which rung of the ladder; refuted is off it.
rank :: Status -> Int
rank s = case s of
  Observed -> 0
  Conjectured -> 1
  ConditionallyProved -> 2
  Derived -> 3
  FormallyVerified -> 4
  Refuted -> -1

data Evidence
  = Searched
      { evBudget :: !Int, evSeed :: !Word64, evTried :: !Int, evAdmissible :: !Int, evHeld :: !Int }
    -- ^ A search that found no counterexample.
  | Counterexample
      { evValues :: ![(String, Rational)], evMethod :: !String, evBudget :: !Int, evSeed :: !Word64, evStage :: !String }
    -- ^ Values where the claim fails. No values for a claim without variables.
  | Proof
      { evMethod :: !String, evConditions :: ![String] }
    -- ^ Proved, under the conditions listed.
  | Attempt
      { evMethod :: !String }
    -- ^ A check that settled nothing, and why.
  | Formal
      { evLean :: !String, evMathlib :: !String, evStatement :: !String, evTactic :: !String, evAxioms :: ![String] }
    -- ^ Proved by Lean: its version, Mathlib's, the Lean statement, the
    -- tactic, and the axioms the proof uses.
  deriving (Eq, Show)

data Event = Event
  { eventFrom :: !Status
  , eventTo :: !Status
  , eventEvidence :: !Evidence
  , eventTool :: !String
  } deriving (Eq, Show)

data Entry = Entry
  { entryId :: !String
  , entryStatement :: !String
    -- ^ The claim, as 'renderClaim' writes it.
  , entrySymbols :: ![(String, String)]
  , entryOrigin :: !String
  , entryRelated :: ![String]
  , entryStatus :: !Status
  , entryFormal :: !String
  , entryHistory :: ![Event]
  } deriving (Eq, Show)

toolVersion :: String
toolVersion = "typedgp 0.3.0.0, version 4 phase 7"

newEntry :: String -> String -> [String] -> Claim -> Entry
newEntry ident origin related c = Entry
  { entryId = ident
  , entryStatement = standard c
  , entrySymbols = symbolsOf c
  , entryOrigin = origin
  , entryRelated = related
  , entryStatus = Observed
  , entryFormal = formalisationOf []
  , entryHistory = []
  }

-- | The claim as written, read back and written again until it no longer
-- changes: constants such as 5 / 5 are folded by reading.
standard :: Claim -> String
standard = go (10 :: Int) . renderClaim
  where
    go 0 t = t
    go n t = case parseClaim t of
      Right c' | renderClaim c' /= t -> go (n - 1) (renderClaim c')
      _ -> t

-- | What every symbol in a claim means.
symbolsOf :: Claim -> [(String, String)]
symbolsOf c =
  [ (v, "a variable ranging over " ++ domainMeaning d) | (v, d) <- claimVariables c ]
    ++ [ (n, m) | (n, m) <- constants, n `elem` used ]
  where
    domainMeaning d = case d of
      Naturals -> "the natural numbers 0, 1, 2, ..."
      Integers -> "the integers"
      Rationals -> "the rational numbers"
      Reals -> "the real numbers"
    used = nub (concatMap relationSymbols (claimConclusion c : claimAssumptions c))
    relationSymbols (Relation _ a b) = symbols a ++ symbols b
    symbols t = case t of
      Pi -> ["pi"]
      Euler -> ["e"]
      Fn f a -> funName f : symbols a
      Neg a -> symbols a
      Add a b -> symbols a ++ symbols b
      Sub a b -> symbols a ++ symbols b
      Mul a b -> symbols a ++ symbols b
      Div a b -> symbols a ++ symbols b
      Pow a _ -> symbols a
      _ -> []
    constants =
      [ ("pi", "the ratio of a circle's circumference to its diameter")
      , ("e", "Euler's number, exp(1)")
      , ("sin", "sine, argument in radians")
      , ("cos", "cosine, argument in radians")
      , ("exp", "the exponential function")
      , ("log", "the natural logarithm, defined for positive arguments")
      , ("sqrt", "the nonnegative square root, defined for nonnegative arguments")
      , ("abs", "absolute value")
      ]

-- | The status a piece of evidence moves an entry to, or why it cannot.
advance :: Status -> Evidence -> Either String Status
advance from ev = case ev of
  Counterexample {}
    | from == Refuted -> Right Refuted
    | rank from >= rank ConditionallyProved -> Left ("a counterexample contradicts the status " ++ statusName from)
    | otherwise -> Right Refuted
  Proof { evConditions = conds }
    | from == Refuted -> Left "a proof contradicts the recorded counterexample"
    | otherwise -> Right (higher from (if null conds then Derived else ConditionallyProved))
  Searched { evAdmissible = n }
    | from == Observed && n > 0 -> Right Conjectured
    | otherwise -> Right from
  Attempt {} -> Right from
  Formal {}
    | from == Refuted -> Left "a Lean proof contradicts the recorded counterexample"
    | otherwise -> Right FormallyVerified
  where
    higher a b = if rank b > rank a then b else a

-- | Run a check and record it. A contradiction (a proof of a refuted claim, or
-- the reverse) leaves the status as it was and is recorded as an attempt, so
-- that the audit shows it.
investigate :: Int -> Word64 -> Claim -> Entry -> Entry
investigate budget seed c e = record evidence e
  where
    (verdict, report) = checkWith budget seed c
    evidence = case (verdict, report) of
      (C.Proved how conds, _) -> Proof how (map renderCondition conds)
      (C.Refuted how env, Just r) -> Counterexample env how budget seed (maybe "" id (reportFoundBy r))
      (C.Refuted how env, Nothing) -> Counterexample env how 0 seed "no search: the claim has no variables"
      (C.Undecided _, Just r) -> Searched budget seed (reportTried r) (reportAdmissible r) (reportHeld r)
      (C.Undecided why, Nothing) -> Attempt why


-- | Append evidence and the status change it causes. A contradiction leaves
-- the status alone and is recorded as such.
record :: Evidence -> Entry -> Entry
record evidence e = e { entryStatus = to, entryHistory = history, entryFormal = formalisationOf history }
  where
    (to, evidence') = case advance (entryStatus e) evidence of
      Right st -> (st, evidence)
      Left why -> (entryStatus e, Attempt ("contradiction: " ++ why ++ "; this is a fault in TypedGP"))
    history = entryHistory e ++ [Event (entryStatus e) to evidence' toolVersion]

-- | What the history says about formalisation.
formalisationOf :: [Event] -> String
formalisationOf history = case [ ev | Event _ _ ev@Formal {} _ <- history ] of
  (Formal _ m _ _ _ : _) -> "proved in Lean with Mathlib " ++ m
  _ | any leanAttempt history -> "tried in Lean, not proved"
    | otherwise -> "not formalised"
  where
    leanAttempt ev = case eventEvidence ev of
      Attempt m -> take 5 m == "Lean:"
      _ -> False

-- | Try to prove in Lean every entry that is neither refuted nor already
-- formally verified, in one run of Lean, and record the outcome.
formalise :: L.LeanSetup -> [Entry] -> IO (Either String [Entry])
formalise setup es = do
  let open = [ (entryId e, c) | e <- es, entryStatus e `notElem` [Refuted, FormallyVerified], Right c <- [parseClaim (entryStatement e)] ]
      file = L.buildFile open L.tactics
  if null open then pure (Right es) else do
    version <- L.leanVersion setup
    mathlib <- L.mathlibRevision setup
    result <- L.runLean setup "registry" file
    pure (fmap (\msgs -> map (update version mathlib (L.judgeFile file msgs)) es) result)
  where
    update version mathlib outcomes e = case [ o | o <- outcomes, L.attemptClaim (L.outcomeAttempt o) == entryId e ] of
      [] -> e
      os -> case [ o | o <- os, L.outcomeProved o ] of
        (o : _) -> record (Formal version mathlib (L.attemptStatement (L.outcomeAttempt o)) (L.attemptTactic (L.outcomeAttempt o)) (maybe [] id (L.outcomeAxioms o))) e
        [] -> record (Attempt ("Lean: none of the " ++ show (length os) ++ " tactics proved it (" ++ version ++ ", Mathlib " ++ mathlib ++ ")"
                               ++ maybe "" ("; the last error: " ++) (lastError os))) e
    lastError os = case [ err | Just err <- map L.outcomeError os ] of
      [] -> Nothing
      errs -> Just (last errs)

-- | Run Lean again on every recorded Lean proof, with the statement as TypedGP
-- translates it today and the recorded tactic. Problems, by entry.
recheck :: L.LeanSetup -> [Entry] -> IO (Either String [(String, String)])
recheck setup es = do
  let jobs = [ (entryId e, c, t) | e <- es, Right c <- [parseClaim (entryStatement e)]
             , Event _ _ (Formal _ _ _ tactic _) _ <- entryHistory e, t <- L.tactics, L.tacticName t == tactic ]
      unknown = [ (entryId e, "a recorded tactic is not one TypedGP knows: " ++ tactic)
                | e <- es, Event _ _ (Formal _ _ _ tactic _) _ <- entryHistory e, tactic `notElem` map L.tacticName L.tactics ]
      file = L.buildFileWith jobs
  if null jobs then pure (Right unknown) else do
    result <- L.runLean setup "recheck" file
    pure (fmap (\msgs -> unknown ++ [ (L.attemptClaim (L.outcomeAttempt o), "Lean no longer proves it" ++ maybe "" (": " ++) (L.outcomeError o))
                                     | o <- L.judgeFile file msgs, not (L.outcomeProved o) ]) result)

-- | Everything wrong with an entry; empty if it is sound.
audit :: Entry -> [String]
audit e = case parseClaim (entryStatement e) of
  Left why -> ["the statement does not parse: " ++ why]
  Right c -> statementProblems c ++ replayProblems ++ formalProblems ++ concatMap (evidenceProblems c) (entryHistory e)
  where
    formalProblems = [ "the formalisation reads " ++ show (entryFormal e) ++ " but the history gives " ++ show (formalisationOf (entryHistory e)) | entryFormal e /= formalisationOf (entryHistory e) ]
    statementProblems c = [ "the statement is not in standard form; it reads back as: " ++ renderClaim c | renderClaim c /= entryStatement e ]
    replayProblems = replay Observed (entryHistory e)
    replay s [] = [ "the status is " ++ statusName (entryStatus e) ++ " but the evidence gives " ++ statusName s | s /= entryStatus e ]
    replay s (ev : rest)
      | eventFrom ev /= s = ["an event starts from " ++ statusName (eventFrom ev) ++ " but the status was " ++ statusName s]
      | otherwise = case advance s (eventEvidence ev) of
          Left why -> [why]
          Right t
            | t /= eventTo ev -> ["an event moves to " ++ statusName (eventTo ev) ++ " but its evidence gives " ++ statusName t]
            | otherwise -> replay t rest
    evidenceProblems c ev = case eventEvidence ev of
      Counterexample { evValues = env }
        | sort (map fst env) /= sort (map fst (claimVariables c)) -> ["a counterexample does not give every variable a value"]
        | not (all (\(v, r) -> maybe False (`fits` r) (lookup v (claimVariables c))) env) -> ["a counterexample has a value outside its variable's type"]
        | claimIsGround c -> case fst (checkWith 0 0 c) of
            C.Refuted _ _ -> []
            _ -> ["the claim has no variables and is no longer refuted"]
        | otherwise -> case judge c env of
            Fails _ -> []
            _ -> ["a recorded counterexample is not one: " ++ renderValues env]
      Proof { evConditions = conds } -> case fst (checkWith 0 0 c) of
        C.Proved _ conds' | map renderCondition conds' == conds -> []
        _ -> ["a recorded proof does not go through, or has other conditions"]
      Formal { evStatement = st, evTactic = t, evAxioms = ax }
        | st /= L.leanStatement c -> ["a Lean proof is of a different statement from the one TypedGP writes for this claim today: " ++ st]
        | not (all (`elem` L.standardAxioms) ax) -> ["a Lean proof uses axioms beyond the standard three: " ++ joinWith ", " ax]
        | t `notElem` map L.tacticName L.tactics -> ["a Lean proof's tactic is not one TypedGP knows: " ++ t]
        | otherwise -> []
      _ -> []
    fits d r = case d of
      Naturals -> denominator r == 1 && r >= 0
      Integers -> denominator r == 1
      _ -> True

-- | Problems with each entry, and identifiers used twice.
auditRegistry :: [Entry] -> [(String, String)]
auditRegistry es =
  [ (entryId e, p) | e <- es, p <- audit e ]
    ++ [ (i, "this identifier is used more than once") | i <- nub ids, length (filter (== i) ids) > 1 ]
  where ids = map entryId es

findEntry :: String -> [Entry] -> Maybe Entry
findEntry statement es = case [ e | e <- es, entryStatement e == statement ] of
  (e : _) -> Just e
  [] -> Nothing

-- | C-0001, C-0002, ...
nextId :: [Entry] -> String
nextId es = "C-" ++ pad (show (1 + maximum (0 : [ n | e <- es, Just n <- [number (entryId e)] ])))
  where
    number ('C' : '-' : ds) | not (null ds), all (`elem` "0123456789") ds = Just (read ds :: Int)
    number _ = Nothing
    pad s = replicate (4 - length s) '0' ++ s

renderValues :: [(String, Rational)] -> String
renderValues env = joinWith ", " [ v ++ " = " ++ plain r | (v, r) <- env ]

plain :: Rational -> String
plain r = show (numerator r) ++ (if denominator r == 1 then "" else "/" ++ show (denominator r))

joinWith :: String -> [String] -> String
joinWith _ [] = ""
joinWith sep (x : xs) = x ++ concatMap (sep ++) xs

renderEntry :: Entry -> [String]
renderEntry e =
  [ entryId e ++ "  " ++ entryStatement e
  , "  status: " ++ statusName (entryStatus e) ++ "; " ++ entryFormal e
  , "  origin: " ++ entryOrigin e
  ] ++ [ "  related: " ++ joinWith "; " (entryRelated e) | not (null (entryRelated e)) ]
    ++ [ "  " ++ show i ++ ". " ++ describe (eventEvidence ev) ++ arrow ev | (i, ev) <- zip [1 :: Int ..] (entryHistory e) ]
  where
    arrow ev
      | eventFrom ev == eventTo ev = ""
      | otherwise = "  [" ++ statusName (eventFrom ev) ++ " -> " ++ statusName (eventTo ev) ++ "]"
    describe ev = case ev of
      Searched b s t a h -> "searched " ++ show t ++ " values (budget " ++ show b ++ ", seed " ++ show s ++ "): held at " ++ show h ++ " of " ++ show a ++ " admissible"
      Counterexample [] m _ _ _ -> "false, by " ++ m
      Counterexample vs m _ _ st -> "counterexample " ++ renderValues vs ++ " (" ++ m ++ ", found in the " ++ st ++ " stage)"
      Proof m [] -> "proved by " ++ m
      Proof m cs -> "proved by " ++ m ++ " where " ++ joinWith ", " cs
      Attempt m -> "not settled: " ++ m
      Formal v m st t ax -> "proved in Lean by " ++ t ++ " (" ++ v ++ ", Mathlib " ++ m ++ "; axioms: " ++ (if null ax then "none" else joinWith ", " ax) ++ ")\n       theorem : " ++ st

-- JSON -----------------------------------------------------------------------------

registryToJson :: [Entry] -> Json
registryToJson es = JObj
  [ ("description", JStr "Claims checked by TypedGP. Do not edit statuses by hand: typedgp --audit replays the evidence. See docs/CONJECTURE_PROTOCOL.md.")
  , ("entries", JArr (map entryJson es))
  ]

entryJson :: Entry -> Json
entryJson e = JObj
  [ ("id", JStr (entryId e))
  , ("statement", JStr (entryStatement e))
  , ("symbols", JObj [ (k, JStr v) | (k, v) <- entrySymbols e ])
  , ("origin", JStr (entryOrigin e))
  , ("related", JArr (map JStr (entryRelated e)))
  , ("status", JStr (statusName (entryStatus e)))
  , ("formalisation", JStr (entryFormal e))
  , ("history", JArr (map eventJson (entryHistory e)))
  ]

eventJson :: Event -> Json
eventJson ev = JObj ([("from", JStr (statusName (eventFrom ev))), ("to", JStr (statusName (eventTo ev))), ("tool", JStr (eventTool ev))] ++ evidenceFields (eventEvidence ev))
  where
    evidenceFields x = case x of
      Searched b s t a h -> [("kind", JStr "search"), ("budget", int b), ("seed", JInt (fromIntegral s)), ("tried", int t), ("admissible", int a), ("held", int h)]
      Counterexample vs m b s st -> [("kind", JStr "counterexample"), ("values", JObj [ (v, JStr (plain r)) | (v, r) <- vs ]), ("method", JStr m), ("budget", int b), ("seed", JInt (fromIntegral s)), ("stage", JStr st)]
      Proof m cs -> [("kind", JStr "proof"), ("method", JStr m), ("conditions", JArr (map JStr cs))]
      Attempt m -> [("kind", JStr "attempt"), ("method", JStr m)]
      Formal v m st t ax -> [("kind", JStr "lean"), ("lean", JStr v), ("mathlib", JStr m), ("statement", JStr st), ("tactic", JStr t), ("axioms", JArr (map JStr ax))]
    int = JInt . fromIntegral

registryFromJson :: Json -> Either String [Entry]
registryFromJson j = case field "entries" j of
  Just (JArr xs) -> mapM entryFrom xs
  _ -> Left "no list of entries"

entryFrom :: Json -> Either String Entry
entryFrom j = do
  ident <- textField "id" j
  let inEntry r = either (\why -> Left (ident ++ ": " ++ why)) Right r
  statement <- inEntry (textField "statement" j)
  symbols <- inEntry (case field "symbols" j of
    Just (JObj kvs) -> mapM (\(k, v) -> case v of { JStr s -> Right (k, s); _ -> Left "a symbol's meaning is not text" }) kvs
    _ -> Right [])
  origin <- inEntry (textField "origin" j)
  related <- inEntry (case field "related" j of
    Just (JArr xs) -> mapM (\x -> case x of { JStr s -> Right s; _ -> Left "a related result is not text" }) xs
    _ -> Right [])
  status <- inEntry (textField "status" j >>= statusFrom)
  formal <- inEntry (textField "formalisation" j)
  history <- inEntry (case field "history" j of
    Just (JArr xs) -> mapM eventFrom' xs
    _ -> Right [])
  pure (Entry ident statement symbols origin related status formal history)

statusFrom :: String -> Either String Status
statusFrom s = case [ x | x <- [minBound .. maxBound], statusName x == s ] of
  (x : _) -> Right x
  [] -> Left ("unknown status " ++ show s)

eventFrom' :: Json -> Either String Event
eventFrom' j = do
  from <- textField "from" j >>= statusFrom
  to <- textField "to" j >>= statusFrom
  tool <- textField "tool" j
  kind <- textField "kind" j
  let num k = fromIntegral <$> intField k j
  ev <- case kind of
    "search" -> Searched <$> num "budget" <*> num "seed" <*> num "tried" <*> num "admissible" <*> num "held"
    "counterexample" -> do
      vs <- case field "values" j of
        Just (JObj kvs) -> mapM (\(k, v) -> case v of { JStr s -> (,) k <$> rationalFrom s; _ -> Left "a value is not text" }) kvs
        _ -> Left "a counterexample has no values"
      Counterexample vs <$> textField "method" j <*> num "budget" <*> num "seed" <*> textField "stage" j
    "proof" -> do
      cs <- case field "conditions" j of
        Just (JArr xs) -> mapM (\x -> case x of { JStr s -> Right s; _ -> Left "a condition is not text" }) xs
        _ -> Right []
      m <- textField "method" j
      pure (Proof m cs)
    "attempt" -> Attempt <$> textField "method" j
    "lean" -> do
      ax <- case field "axioms" j of
        Just (JArr xs) -> mapM (\x -> case x of { JStr a -> Right a; _ -> Left "an axiom is not text" }) xs
        _ -> Left "a Lean proof has no list of axioms"
      Formal <$> textField "lean" j <*> textField "mathlib" j <*> textField "statement" j <*> textField "tactic" j <*> pure ax
    _ -> Left ("unknown kind of evidence " ++ show kind)
  pure (Event from to ev tool)

rationalFrom :: String -> Either String Rational
rationalFrom s = case break (== '/') s of
  (a, '/' : b) | whole a, natural b, read b /= (0 :: Integer) -> Right (read' a % read b)
  (a, "") | whole a -> Right (fromIntegral (read' a))
  _ -> Left ("not a fraction: " ++ show s)
  where
    natural t = not (null t) && all (`elem` "0123456789") t
    whole ('-' : t) = natural t
    whole t = natural t
    read' :: String -> Integer
    read' ('-' : t) = negate (read t)
    read' t = read t
