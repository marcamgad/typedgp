-- | A registry of claims: what each one says, where it came from, every check
-- made on it, and the status those checks justify.
--
-- The status of an entry is never set directly. It starts as 'Observed' and
-- changes only by 'investigate', which runs a check and appends the evidence
-- together with the change it caused. 'audit' replays the history: it makes
-- every piece of evidence again and compares, and the status must be what the
-- evidence gives. What a file says about itself counts for nothing. Lean's
-- proofs can be made again only by Lean, so an entry with one fails unless the
-- answers of a new run are given ('recheck', 'Ran').
--
-- When the rules of the exact layer change, honest evidence can differ from
-- what the same check gives today. Such an entry is not confirmed either, since
-- nothing in it can show that it is old and not altered. 'outOfDate' tells
-- which entries differ only in ways the rules have changed, and 'refresh' makes
-- the checks again: the status then rests on the new ones alone, and the old
-- history is kept in 'entryEarlier', where it counts for nothing.
--
-- What no audit can see: entries or checks left out, and text that nothing is
-- computed from, namely the origin, related results and version names. A note
-- that Lean failed is checked only if Lean is run, by trying again.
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
--   an entry that rests on conditions or conventions says so ('entryWarnings');
-- * refuted: a counterexample is recorded.
module TypedGP.Exact.Registry
  ( Status (..)
  , statusName
  , Evidence (..)
  , Event (..)
  , Entry (..)
  , newEntry
  , investigate
  , record
  , refreshWarnings
  , advance
  , audit
  , leanNotAsked
  , triedAlready
  , auditWith
  , auditRegistry
  , auditRegistryWith
  , auditFile
  , auditFileGiven
  , outOfDate
  , refresh
  , LeanRun (..)
  , findEntry
  , nextId
  , symbolsOf
  , renderEntry
  , registryToJson
  , entryJson
  , registryFromJson
  , toolVersion
  , rulesNumber
  , formalisationOf
  , formalise
  , recheck
  , recheckToday
  , notesUnchecked
  , proofsRecorded
  ) where

import Control.Monad (foldM)
import Data.Char (GeneralCategory (..), generalCategory)
import Data.List (isInfixOf, isPrefixOf, nub, sort, stripPrefix, tails)
import Data.Ratio (denominator, numerator, (%))
import Data.Word (Word64)

import TypedGP.Exact.Check (checkWith)
import qualified TypedGP.Exact.Check as C
import TypedGP.Exact.Decide (Point (..), judge)
import TypedGP.Exact.Json
import qualified TypedGP.Exact.Lean as L
import TypedGP.Exact.Limits (budgetLimit)
import TypedGP.Exact.Normal (renderCondition)
import TypedGP.Exact.Search
import TypedGP.Exact.Standing (Standing (..), standing)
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
  , entryWarnings :: ![String]
    -- ^ For a proved entry, what the proof rests on: where a side is not
    -- defined, and sums that may have no terms. Written to the file only if
    -- there are any.
  , entryHistory :: ![Event]
  , entryEarlier :: ![Event]
    -- ^ The history before the last 'refresh', oldest first. It was not
    -- confirmed, is not checked, and gives no status. Written to the file only
    -- if there is any.
  } deriving (Eq, Show)

toolVersion :: String
toolVersion = "typedgp 0.4.0.0" ++ rulesMark ++ show rulesNumber

-- | The number of the rules by which claims are checked. It must go up by one
-- whenever the same check can give other evidence than before; a test holds
-- the evidence of many claims to notice that. Evidence made before there were
-- numbers has none.
--
-- The number explains why old evidence differs. It never excuses it.
rulesNumber :: Integer
rulesNumber = 2

rulesMark :: String
rulesMark = ", rules "

-- | The number at the end of a tool's name: none, or the text after the mark.
rulesOf :: String -> Maybe String
rulesOf tool = case [ drop (length rulesMark) t | t <- tails tool, rulesMark `isPrefixOf` t ] of
  [] -> Nothing
  found -> Just (last' found)
  where
    last' xs = case reverse xs of
      (x : _) -> x
      [] -> ""

newEntry :: String -> String -> [String] -> Claim -> Entry
newEntry ident origin related c = Entry
  { entryId = ident
  , entryStatement = standard c
  , entrySymbols = symbolsOf c
  , entryOrigin = origin
  , entryRelated = related
  , entryStatus = Observed
  , entryFormal = formalisationOf []
  , entryWarnings = []
  , entryHistory = []
  , entryEarlier = []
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
investigate budget seed c = record (evidenceFrom budget seed c)

-- | The evidence a check gives. The same budget and seed give the same
-- evidence, which is what lets the audit make it again.
evidenceFrom :: Int -> Word64 -> Claim -> Evidence
evidenceFrom budget seed c =
    case checkWith budget seed c of
      (C.Proved how conds, _) -> Proof how (map renderCondition conds)
      (C.Refuted how env, Just r) -> Counterexample env how budget seed (maybe "" id (reportFoundBy r))
      (C.Refuted how env, Nothing) -> Counterexample env how 0 seed "no search: the claim has no variables"
      (C.Undecided _, Just r) -> Searched budget seed (reportTried r) (reportAdmissible r) (reportHeld r)
      (C.Undecided why, Nothing) -> Attempt why


-- | Append evidence and the status change it causes. A contradiction leaves
-- the status alone and is recorded as such.
record :: Evidence -> Entry -> Entry
record evidence e = e { entryStatus = to, entryHistory = history, entryFormal = formalisationOf history, entryWarnings = warningsFor (entryStatement e) to }
  where
    (to, evidence') = case advance (entryStatus e) evidence of
      Right st -> (st, evidence)
      Left why -> (entryStatus e, Attempt ("contradiction: " ++ why ++ "; this is a fault in TypedGP"))
    history = entryHistory e ++ [Event (entryStatus e) to evidence' toolVersion]

-- | What a proof of this statement rests on, for an entry with this status.
warningsFor :: String -> Status -> [String]
warningsFor statement status
  | rank status < rank ConditionallyProved = []
  | otherwise = case standing <$> parseClaim statement of
      Right (Under conds) -> map renderCondition conds
      Right (SaysNothing why) -> [why]
      Left _ -> []

-- | The entry with the warnings its statement and status call for: files made
-- before there were warnings have none.
refreshWarnings :: Entry -> Entry
refreshWarnings e = e { entryWarnings = warningsFor (entryStatement e) (entryStatus e) }

-- | How a proof by Lean is recorded that shows nothing: Lean's functions have
-- values where TypedGP's have none, so Lean cannot tell.
leanInVain :: String -> String
leanInVain why = "Lean: the statement is proved, but that shows nothing: " ++ why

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
-- formally verified, in one run of Lean, and record the outcome. Not one that
-- the same Lean and Mathlib have failed to prove with all of today's tactics.
formalise :: L.LeanSetup -> [Entry] -> IO (Either String [Entry])
formalise setup es = do
  let unproved = [ e | e <- es, entryStatus e `notElem` [Refuted, FormallyVerified] ]
  if null unproved then pure (Right es) else do
    version <- L.leanVersion setup
    mathlib <- L.mathlibRevision setup
    let open = [ (entryId e, c) | e <- unproved, not (triedAlready version mathlib e), Right c <- [parseClaim (entryStatement e)] ]
        file = L.buildFile open L.tactics
    if null open then pure (Right es) else do
      result <- L.runLean setup "registry" file
      pure (fmap (\msgs -> map (update version mathlib (L.judgeFile file msgs)) es) result)
  where
    update version mathlib outcomes e = case [ o | o <- outcomes, L.attemptClaim (L.outcomeAttempt o) == entryId e ] of
      [] -> e
      os -> case [ o | o <- os, L.outcomeProved o ] of
        _ : _ | Right (SaysNothing why) <- standing <$> parseClaim (entryStatement e) -> record (Attempt (leanInVain why)) e
        (o : _) -> record (Formal version mathlib (L.attemptStatement (L.outcomeAttempt o)) (L.attemptTactic (L.outcomeAttempt o)) (maybe [] id (L.outcomeAxioms o))) e
        [] -> record (Attempt ("Lean: none of the " ++ show (length os) ++ " tactics proved it (" ++ version ++ ", Mathlib " ++ mathlib ++ ")"
                               ++ maybe "" ("; the last error: " ++) (lastError os))) e
    lastError os = case [ err | Just err <- map L.outcomeError os ] of
      [] -> Nothing
      errs -> Just (last errs)

-- | Does a note say that this Lean with this Mathlib failed with every tactic?
triedAlready :: String -> String -> Entry -> Bool
triedAlready version mathlib e = version /= "unknown" && or
  [ failedNote m == Just (map L.tacticName L.tactics) && (" tactics proved it (" ++ version ++ ", Mathlib " ++ mathlib ++ ")") `isInfixOf` m
  | Event _ _ (Attempt m) _ <- entryHistory e ]

-- | What Lean says today about recorded proofs.
data LeanRun
  = NotRun
  | Ran [(String, String, Either String [String])]
    -- ^ For a Lean statement and a tactic: the axioms its proof uses, or why
    -- there is no proof.
  deriving (Eq, Show)

-- | Run Lean again on every recorded Lean proof, with the statement as TypedGP
-- translates it today and the recorded tactic, and on every note that Lean
-- failed, with the tactics it speaks of. The answers are for
-- 'auditRegistryWith' to compare with the records.
recheck :: L.LeanSetup -> [Entry] -> IO (Either String LeanRun)
recheck setup es = runJobs setup (concat
  [ [ (entryId e, c, t) | t <- L.tactics, L.tacticName t `elem` (proofs ++ notes) ]
  | e <- es, Right c <- [parseClaim (entryStatement e)]
  , let proofs = [ tactic | Event _ _ (Formal _ _ st tactic _) _ <- entryHistory e, st == L.leanStatement c ]
        notes = concat [ ts | Event _ _ (Attempt m) _ <- entryHistory e, Just ts <- [failedNote m] ] ])

-- | The tactics that a note speaks of, if it says that Lean failed to prove a
-- claim and is one that 'formalise' or 'refresh' writes. A number of tactics
-- means the first so many: new ones are added at the end of the list only.
failedNote :: String -> Maybe [String]
failedNote m = do
  (count, afterCount) <- span (`elem` "0123456789") <$> stripPrefix noteStart m
  versions <- stripPrefix " tactics proved it (" afterCount
  let known = map L.tacticName L.tactics
      n = if null count || length count > 4 then 0 else read count :: Int
      ends = [ r | t <- tails versions, Just u <- [stripPrefix ", Mathlib " t], (_, ')' : r) <- [break (== ')') u] ]
  end <- case ends of
    (r : _) -> Just r
    [] -> Nothing
  if n < 1 || n > length known then Nothing else case end of
    _ | n > 1 && (null end || "; the last error: " `isPrefixOf` end) -> Just (take n known)
    ':' : ' ' : t | n == 1 && t `elem` known -> Just [t]
    _ -> Nothing

noteStart :: String
noteStart = "Lean: none of the "

-- | How many notes that Lean failed an entry holds: without Lean they cannot be
-- checked. They give no status.
notesUnchecked :: Entry -> Int
notesUnchecked e = length [ () | Event _ _ (Attempt m) _ <- entryHistory e, noteStart `isPrefixOf` m ]

-- | How many Lean proofs an entry records.
proofsRecorded :: Entry -> Int
proofsRecorded e = length [ () | Event _ _ (Formal {}) _ <- entryHistory e ]

-- | For 'refresh': the same for every entry with a Lean record, also if the
-- recorded statement is not today's translation.
recheckToday :: L.LeanSetup -> [Entry] -> IO (Either String LeanRun)
recheckToday setup es = runJobs setup
  [ (entryId e, c, t) | e <- es, Right c <- [parseClaim (entryStatement e)], t <- leanTactics e ]

-- | The tactics to try again for an entry's Lean records: those recorded, or
-- all if TypedGP knows none of them.
leanTactics :: Entry -> [L.Tactic]
leanTactics e
  | null recorded = []
  | null known = L.tactics
  | otherwise = known
  where
    recorded = [ t | Event _ _ (Formal _ _ _ t _) _ <- entryHistory e ]
    known = [ t | t <- L.tactics, L.tacticName t `elem` recorded ]

runJobs :: L.LeanSetup -> [(String, Claim, L.Tactic)] -> IO (Either String LeanRun)
runJobs setup jobs = do
  let file = L.buildFileWith jobs
      answer o = ( L.attemptStatement (L.outcomeAttempt o), L.attemptTactic (L.outcomeAttempt o)
                 , case L.outcomeAxioms o of
                     Just ax | L.outcomeProved o -> Right ax
                     _ -> Left (maybe "no proof" id (L.outcomeError o)) )
  if null jobs then pure (Right (Ran [])) else
    fmap (Ran . map answer . L.judgeFile file) <$> L.runLean setup "recheck" file

-- | How the problem of a Lean proof begins that would need Lean to be checked.
leanNotAsked :: String
leanNotAsked = "a Lean proof was not checked again, and the record alone shows nothing"

-- | Everything wrong with an entry; empty if it is sound. A recorded Lean proof
-- is a problem here, since Lean was not run.
audit :: Entry -> [String]
audit = auditWith NotRun

auditWith :: LeanRun -> Entry -> [String]
auditWith run e = case parseClaim (entryStatement e) of
  Left why -> ["the statement does not parse: " ++ why]
  Right c -> statementProblems c ++ rulesProblems ++ replayProblems ++ formalProblems ++ warningProblems ++ textProblems ++ concatMap (evidenceProblems c) (entryHistory e)
  where
    -- Text that would print as something else.
    textProblems = [ "its text holds characters that are not shown" | any (any hidden) (strings (entryJson e)) ]
    hidden ch = generalCategory ch `elem` [Control, Format, LineSeparator, ParagraphSeparator, Surrogate, PrivateUse, NotAssigned]
    strings j = case j of
      JStr s -> [s]
      JArr xs -> concatMap strings xs
      JObj kvs -> concat [ k : strings v | (k, v) <- kvs ]
      _ -> []
    rulesProblems = nub [ "its evidence names rules this program does not know: " ++ show n
                        | ev <- entryHistory e, Just n <- [rulesOf (eventTool ev)], n /= show rulesNumber ]
    formalProblems = [ "the formalisation reads " ++ show (entryFormal e) ++ " but the history gives " ++ show (formalisationOf (entryHistory e)) | entryFormal e /= formalisationOf (entryHistory e) ]
    warningProblems = [ "its warnings read " ++ show (entryWarnings e) ++ " but should read " ++ show due ++ " (--refresh writes them)" | let due = warningsFor (entryStatement e) (entryStatus e), entryWarnings e /= due ]
    statementProblems c = [ "the statement is not in standard form; it reads back as: " ++ renderClaim c | renderClaim c /= entryStatement e ]
      ++ [ "the meanings given for its symbols are not those TypedGP gives" | sort (entrySymbols e) /= sort (symbolsOf c) ]
    replayProblems = replay e
    evidenceProblems c ev = case eventEvidence ev of
      Counterexample { evValues = env }
        | sort (map fst env) /= sort (map fst (claimVariables c)) -> ["a counterexample does not give every variable a value"]
        | not (all (\(v, r) -> maybe False (`fits` r) (lookup v (claimVariables c))) env) -> ["a counterexample has a value outside its variable's type"]
        | claimIsGround c -> case fst (checkWith 0 0 c) of
            C.Refuted _ _ -> madeAgain c ev
            _ -> ["the claim has no variables and is no longer refuted"]
        | otherwise -> case judge c env of
            Fails _ -> madeAgain c ev
            _ -> ["a recorded counterexample is not one: " ++ renderValues env]
      Proof { evConditions = conds } -> case fst (checkWith 0 0 c) of
        C.Proved _ conds' | map renderCondition conds' == conds -> madeAgain c ev
        _ -> ["a recorded proof does not go through, or has other conditions"]
      Formal { evStatement = st, evTactic = t, evAxioms = ax }
        | st /= L.leanStatement c -> ["a Lean proof is of a different statement from the one TypedGP writes for this claim today: " ++ st]
        | not (all (`elem` L.standardAxioms) ax) -> ["a Lean proof uses axioms beyond the standard three: " ++ joinWith ", " ax]
        | SaysNothing why <- standing c -> ["a Lean proof of this shows nothing: " ++ why]
        | t `notElem` map L.tacticName L.tactics -> ["a Lean proof's tactic is not one TypedGP knows: " ++ t]
        | otherwise -> leanProblems st t ax
      Attempt m
        | "contradiction: " `isPrefixOf` m -> ["a contradiction is recorded: " ++ m]
        | noteStart `isPrefixOf` m -> noteProblems (L.leanStatement c) m
        | SaysNothing why <- standing c, m == leanInVain why -> []
        | otherwise -> madeAgain c ev
      Searched {} -> madeAgain c ev
    -- The same check today must give the same evidence, to the letter.
    madeAgain c ev
      | budgetOf recorded > budgetLimit = [ "a recorded search tried up to " ++ show (budgetOf recorded) ++ " values, more than the " ++ show budgetLimit ++ " that are tried again" ]
      | otherwise = [ "a recorded check gives something else when it is made again: " ++ describeEvidence again | again /= recorded ]
      where
        recorded = eventEvidence ev
        budgetOf x = case x of
          Searched { evBudget = b } -> b
          Counterexample { evBudget = b } -> b
          _ -> 0
        again = case recorded of
          Searched { evBudget = b, evSeed = s } -> evidenceFrom b s c
          Counterexample { evBudget = b, evSeed = s } -> evidenceFrom b s c
          _ -> evidenceFrom 0 1 c
    -- Without Lean a note is left alone; 'notesUnchecked' counts it.
    noteProblems st m = case failedNote m of
      Nothing -> ["a note about Lean is not one TypedGP writes: " ++ m]
      Just ts -> case run of
        NotRun -> []
        Ran answers -> concat [ case [ a | (st', t', a) <- answers, st' == st, t' == t ] of
          [] -> ["a note that Lean failed was not checked again: Lean gave no answer for " ++ t]
          as -> take 1 [ "a note says that Lean failed, but Lean proves it by " ++ t | Right ax <- as, all (`elem` L.standardAxioms) ax ] | t <- ts ]
    leanProblems st t ax = case run of
      NotRun -> [leanNotAsked ++ "; use --audit --recheck"]
      Ran answers -> case [ a | (st', t', a) <- answers, st' == st, t' == t ] of
        [] -> ["a Lean proof was not checked again: Lean gave no answer for it"]
        as | Left why : _ <- [ a | a@(Left _) <- as ] -> ["Lean does not prove it: " ++ why]
           | or [ sort ax' /= sort ax | Right ax' <- as ] -> ["a Lean proof uses other axioms than the record says"]
           | otherwise -> []
    fits d r = case d of
      Naturals -> denominator r == 1 && r >= 0
      Integers -> denominator r == 1
      _ -> True

-- | Where the statuses do not follow from the recorded evidence as it stands.
replay :: Entry -> [String]
replay e = go Observed (entryHistory e)
  where
    go s [] = [ "the status is " ++ statusName (entryStatus e) ++ " but the evidence gives " ++ statusName s | s /= entryStatus e ]
    go s (ev : rest)
      | eventFrom ev /= s = ["an event starts from " ++ statusName (eventFrom ev) ++ " but the status was " ++ statusName s]
      | otherwise = case advance s (eventEvidence ev) of
          Left why -> [why]
          Right t
            | t /= eventTo ev -> ["an event moves to " ++ statusName (eventTo ev) ++ " but its evidence gives " ++ statusName t]
            | otherwise -> go t rest

-- | For an entry with problems: could they come from a change of the rules
-- alone? Only if its evidence says it is from before today's rules, it differs
-- from today's in no other way than the rules have changed, and today's gives
-- at least the recorded status. An entry like this is __not confirmed__: it may
-- as well be altered. This only chooses the words.
--
-- What rules 2 changed: proofs carry warnings; conditions that cannot fail are
-- no longer listed; tries where a side is not defined are not admissible.
outOfDate :: LeanRun -> Entry -> Bool
outOfDate run e = case parseClaim (entryStatement e) of
  Left _ -> False
  Right c -> null (replay e) && changed && statusHolds && null (auditWith run today)
    where
      today = foldl again e { entryStatus = Observed, entryHistory = [], entryWarnings = [] } (entryHistory e)
      again acc ev = record (updated (eventEvidence ev)) acc
      old = all ((== Nothing) . rulesOf . eventTool) (entryHistory e)
      changed = old && not (null (entryHistory e)) && entryFormal e == formalisationOf (entryHistory e) && entryWarnings e `elem` [[], entryWarnings today]
      statusHolds = entryStatus today == entryStatus e
        || entryStatus e `elem` [Conjectured, ConditionallyProved, Derived] && rank (entryStatus today) > rank (entryStatus e)
      updated ev = case ev of
        Searched b s t a h | b >= 0, b <= budgetLimit, new@(Searched _ _ t' a' h') <- evidenceFrom b s c, t' == t, h' == h, a' <= a -> new
        Proof m _ | new@(Proof m' _) <- evidenceFrom 0 1 c, m' == m -> new
        _ -> ev

-- | Make an entry's checks again and let the status follow from the new ones
-- alone. There is one new check for each old one, with its budget and seed, or
-- with those given if it has none that can be used. The old history goes to
-- 'entryEarlier'. Without a change if the statement is not in standard form, if
-- the new entry would not be confirmed, or if it has a Lean record and Lean was not run ('recheckToday', with Lean's
-- version and Mathlib's).
refresh :: Int -> Word64 -> (String, String) -> LeanRun -> Entry -> Either String Entry
refresh budget seed (version, mathlib) run e = do
  c <- either (Left . ("the statement does not parse: " ++)) Right (parseClaim (entryStatement e))
  let fresh = (newEntry (entryId e) (entryOrigin e) (entryRelated e) c) { entryEarlier = entryEarlier e ++ entryHistory e }
      checks = [ x | ev <- entryHistory e, Just x <- [checkOf (eventEvidence ev)] ]
      checked = foldl (\acc (b, s) -> investigate b s c acc) fresh (if null checks then [(budget, seed)] else checks)
      formal ax t = Formal version mathlib (L.leanStatement c) (L.tacticName t) ax
      vain = case standing c of
        SaysNothing why -> Just (leanInVain why)
        _ -> Nothing
      -- The statement is the user's; to write it anew is not this function's business.
      asWritten
        | entryStatement fresh == entryStatement e = Right ()
        | otherwise = Left ("the statement is not in standard form; it reads back as: " ++ entryStatement fresh ++ ". Record it again in that form")
      withTactic acc t = case run of
        NotRun -> Left "it has a Lean record, and only Lean can make that again; use --refresh --recheck"
        Ran answers -> case [ a | (st, t', a) <- answers, st == L.leanStatement c, t' == L.tacticName t ] of
          [] -> Left "Lean gave no answer for it"
          (Right ax : _)
            | Just why <- vain -> Right (record (Attempt why) acc)
            | all (`elem` L.standardAxioms) ax -> Right (record (formal ax t) acc)
          _ -> Right (record (Attempt ("Lean: none of the 1 tactics proved it (" ++ version ++ ", Mathlib " ++ mathlib ++ "): " ++ L.tacticName t)) acc)
  asWritten
  new <- foldM withTactic checked (leanTactics e)
  case auditWith run new of
    [] -> Right new
    why : _ -> Left ("made again, it is not confirmed either: " ++ why)
  where
    checkOf ev = case ev of
      Searched { evBudget = b, evSeed = s } -> Just (usable b s)
      Counterexample { evBudget = b, evSeed = s } -> Just (usable b s)
      Proof {} -> Just (budget, seed)
      Attempt m | "Lean: " `isPrefixOf` m -> Nothing
                | otherwise -> Just (budget, seed)
      Formal {} -> Nothing
    usable b s = if b >= 1 && b <= budgetLimit then (b, s) else (budget, seed)

-- | Problems with each entry, and identifiers used twice. Recorded Lean proofs
-- are problems here, since Lean was not run.
auditRegistry :: [Entry] -> [(String, String)]
auditRegistry = auditRegistryWith NotRun

auditRegistryWith :: LeanRun -> [Entry] -> [(String, String)]
auditRegistryWith run es = auditGiven (map (auditWith run) es) es

-- | With the problems of each entry already found.
auditGiven :: [[String]] -> [Entry] -> [(String, String)]
auditGiven found es =
  [ (entryId e, p) | (e, ps) <- zip es found, p <- ps ]
    ++ [ (i, "this identifier is used more than once") | i <- nub ids, length (filter (== i) ids) > 1 ]
  where ids = map entryId es

-- | As 'auditRegistryWith', and the file must hold what TypedGP would write for
-- these entries, no more and no less, in any order of fields: a field it does
-- not know, or one given twice, would be read by a person and not by the audit.
auditFile :: LeanRun -> Json -> [Entry] -> [(String, String)]
auditFile run file es = auditFileGiven (map (auditWith run) es) file es

-- | With the problems of each entry already found by 'auditWith', so that each
-- entry can have its own limit on work.
auditFileGiven :: [[String]] -> Json -> [Entry] -> [(String, String)]
auditFileGiven found file es =
  [ ("registry", "the file has fields TypedGP does not write") | fieldNames file /= fieldNames (registryToJson es) ]
    ++ [ (entryId e, "the entry in the file has fields or values TypedGP would not write for it") | (e, j) <- zip es written, not (sameJson j (entryJson e)) ]
    ++ auditGiven found es
  where
    written = case field "entries" file of
      Just (JArr xs) -> xs
      _ -> []
    fieldNames j = case j of
      JObj kvs -> sort (map fst kvs)
      _ -> []

findEntry :: String -> [Entry] -> Maybe Entry
findEntry statement es = case [ e | e <- es, entryStatement e == statement ] of
  (e : _) -> Just e
  [] -> Nothing

-- | C-0001, C-0002, ...
nextId :: [Entry] -> String
nextId es = "C-" ++ pad (show (1 + maximum (0 : [ n | e <- es, Just n <- [number (entryId e)] ])))
  where
    number ('C' : '-' : ds) | not (null ds), all (`elem` "0123456789") ds = Just (read ds :: Integer)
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
  ] ++ [ "  warning, it rests on: " ++ joinWith "; " (entryWarnings e) | not (null (entryWarnings e)) ]
    ++ [ "  origin: " ++ entryOrigin e ]
    ++ [ "  related: " ++ joinWith "; " (entryRelated e) | not (null (entryRelated e)) ]
    ++ [ "  " ++ show i ++ ". " ++ describeEvidence (eventEvidence ev) ++ arrow ev | (i, ev) <- zip [1 :: Int ..] (entryHistory e) ]
    ++ [ "  earlier record, not confirmed: " ++ describeEvidence (eventEvidence ev) | ev <- entryEarlier e ]
  where
    arrow ev
      | eventFrom ev == eventTo ev = ""
      | otherwise = "  [" ++ statusName (eventFrom ev) ++ " -> " ++ statusName (eventTo ev) ++ "]"

-- | A piece of evidence in words.
describeEvidence :: Evidence -> String
describeEvidence ev = case ev of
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
entryJson e = JObj (
  [ ("id", JStr (entryId e))
  , ("statement", JStr (entryStatement e))
  , ("symbols", JObj [ (k, JStr v) | (k, v) <- entrySymbols e ])
  , ("origin", JStr (entryOrigin e))
  , ("related", JArr (map JStr (entryRelated e)))
  , ("status", JStr (statusName (entryStatus e)))
  , ("formalisation", JStr (entryFormal e))
  ] ++ [ ("warnings", JArr (map JStr (entryWarnings e))) | not (null (entryWarnings e)) ]
    ++ [ ("history", JArr (map eventJson (entryHistory e))) ]
    ++ [ ("earlier_not_confirmed", JArr (map eventJson (entryEarlier e))) | not (null (entryEarlier e)) ])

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
  warnings <- inEntry (case field "warnings" j of
    Just (JArr xs) -> mapM (\x -> case x of { JStr s -> Right s; _ -> Left "a warning is not text" }) xs
    Just _ -> Left "the warnings are not a list"
    Nothing -> Right [])
  history <- inEntry (case field "history" j of
    Just (JArr xs) -> mapM eventFrom' xs
    _ -> Right [])
  earlier <- inEntry (case field "earlier_not_confirmed" j of
    Just (JArr xs) -> mapM eventFrom' xs
    Just _ -> Left "the earlier records are not a list"
    Nothing -> Right [])
  pure (Entry ident statement symbols origin related status formal warnings history earlier)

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
