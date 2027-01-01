{-# LANGUAGE ForeignFunctionInterface #-}
-- | Claims as Lean 4 theorems, and a way to have Lean check them.
--
-- The translation is mechanical and written out in
-- docs/FORMAL_VERIFICATION_PROTOCOL.md. Every term is read in the real numbers:
-- a variable of type @nat@, @int@ or @rat@ is a Lean variable of type ℕ, ℤ or ℚ
-- cast to ℝ, so that subtraction and division mean what they mean in TypedGP
-- and never truncate. A claim is about the points where both sides are defined,
-- and Lean's division by zero gives 0, its square root of a negative number 0
-- and its logarithm of 0 gives 0, so the conditions for being defined become
-- hypotheses of the theorem:
--
-- > forall x : real. (x^2 - 1)/(x - 1) = x + 1
--
-- becomes
--
-- > theorem C0006 : ∀ (x : ℝ), (x - 1) ≠ 0 → (x ^ 2 - 1) / (x - 1) = x + 1
--
-- Lean is a separate program. TypedGP writes a file, runs @lean --json@ on it
-- through the C library's @system@, with the search path @lake env@ would set,
-- and reads the messages back.
-- Nothing here is needed to build or run the rest of TypedGP.
module TypedGP.Exact.Lean
  ( leanTerm
  , leanStatement
  , Tactic (..)
  , inductionTactics
  , zetaTactics
  , tactics
  , theoremText
  , Attempt (..)
  , LeanFile (..)
  , buildFile
  , buildFileWith
  , buildTimedFile
  , attemptTimes
  , Message (..)
  , parseMessages
  , Outcome (..)
  , judgeFile
  , standardAxioms
  , LeanSetup (..)
  , runLean
  , Shell (..)
  , leanCommand
  , makeFolder
  , leanVersion
  , mathlibRevision
  ) where

import Data.Char (isAlphaNum)
import Data.List (intercalate, isInfixOf, isPrefixOf, nub)
import Data.Ratio (denominator, numerator)
import Foreign.C.String (CString, withCString)
import Foreign.C.Types (CInt (..))
import Control.Exception (IOException, try)
import System.Info (os)
import System.IO (IOMode (..), hGetContents, hPutStr, hSetEncoding, utf8, withFile)

import TypedGP.Exact.Json
import TypedGP.Exact.Normal (Condition (..), conditionsWithin)
import TypedGP.Exact.Term
import TypedGP.Files (clearAway, whileAlone)

-- Translation ------------------------------------------------------------------------

-- | A term as a Lean expression of type ℝ, fully bracketed.
leanTerm :: [(String, Domain)] -> Term -> String
leanTerm vars = go
  where
    go t = case t of
      Num r -> number r
      Pi -> "Real.pi"
      Euler -> "Real.exp 1"
      Var v -> case lookup v vars of
        Just Reals -> name v
        _ -> "(" ++ name v ++ " : ℝ)"
      Neg a -> "(-" ++ go a ++ ")"
      Add a b -> bin "+" a b
      Sub a b -> bin "-" a b
      Mul a b -> bin "*" a b
      Div a b -> bin "/" a b
      Pow a n
        | n >= 0 -> "(" ++ go a ++ " ^ " ++ show n ++ ")"
        | otherwise -> "(" ++ go a ++ " ^ (" ++ show n ++ " : ℤ))"
      Fn f a -> case f of
        -- Lean reads || as "or".
        Abs -> "|" ++ (case a of { Fn Abs _ -> "(" ++ go a ++ ")"; _ -> go a }) ++ "|"
        -- Mathlib's zeta is a function on the complex numbers; on the reals
        -- it is real wherever it is defined, and the claim speaks of that value.
        Zeta -> "(riemannZeta ((" ++ go a ++ " : ℝ) : ℂ)).re"
        _ -> "(Real." ++ funName f ++ " " ++ leanArgument vars a ++ ")"
      -- Over the whole numbers from lo to hi; the index is cast to ℝ in the
      -- body like any variable of its type.
      Big op k lo hi body ->
        let (d, from, to) = leanRange vars lo hi
        in "(" ++ (case op of { SumOf -> "∑"; ProductOf -> "∏" }) ++ " " ++ name k ++ " ∈ Finset.Icc " ++ from ++ " " ++ to
             ++ ", " ++ leanTerm ((k, d) : filter ((/= k) . fst) vars) body ++ ")"
    bin op a b = "(" ++ go a ++ " " ++ op ++ " " ++ go b ++ ")"

-- | A term where Lean expects an argument. Every term is written in brackets,
-- in bars or as one name, except e, which is a function applied to 1.
leanArgument :: [(String, Domain)] -> Term -> String
leanArgument vars a = case a of
  Euler -> "(" ++ leanTerm vars a ++ ")"
  _ -> leanTerm vars a

-- | The limits of a sum or product, and the type they are written in, which is
-- also the type of the index. In ℕ, 0 - 1 is 0, so ℕ is used only where nothing
-- can fall below 0; every other whole-number limit is written in ℤ, where
-- arithmetic is ordinary and a range that ends before it starts is empty, as in
-- TypedGP. A limit that may not be a whole number becomes @sorry@, which no
-- accepted proof may contain.
leanRange :: [(String, Domain)] -> Term -> Term -> (Domain, String, String)
leanRange vars lo hi = case [ (d, a, b) | d <- [Naturals, Integers], Just a <- [whole d lo], Just b <- [whole d hi] ] of
  (r : _) -> r
  [] -> (Naturals, "(sorry : ℕ)", "(sorry : ℕ)")
  where
    whole d t = case t of
      Num r | denominator r == 1, r >= 0 || d == Integers -> Just (at d (show (numerator r)))
      Var v | Just d' <- lookup v vars, d' <= d -> Just (at d (name v))
      Add a b -> bin "+" <$> whole d a <*> whole d b
      Mul a b -> bin "*" <$> whole d a <*> whole d b
      Pow a n | n >= 0 -> (\x -> "(" ++ x ++ " ^ " ++ show n ++ ")") <$> whole d a
      Sub a b | d == Integers -> bin "-" <$> whole d a <*> whole d b
      Neg a | d == Integers -> (\x -> "(-" ++ x ++ ")") <$> whole d a
      _ -> Nothing
    at d x = "(" ++ x ++ " : " ++ leanType d ++ ")"
    bin op x y = "(" ++ x ++ " " ++ op ++ " " ++ y ++ ")"

number :: Rational -> String
number r
  | denominator r == 1 = "(" ++ show (numerator r) ++ " : ℝ)"
  | otherwise = "((" ++ show (numerator r) ++ " : ℝ) / " ++ show (denominator r) ++ ")"

-- | A variable's name in Lean, in «» if Lean would read it as a keyword.
name :: String -> String
name v
  | v `elem` keywords || not (all (\c -> isAlphaNum c || c == '_') v) = "«" ++ v ++ "»"
  | otherwise = v
  where
    keywords =
      [ "fun", "at", "by", "have", "show", "from", "in", "do", "then", "else", "if", "let", "open", "end"
      , "section", "with", "match", "theorem", "lemma", "def", "example", "where", "deriving", "instance"
      , "structure", "class", "namespace", "variable", "universe", "import", "mutual", "calc", "suffices"
      , "obtain", "intro", "exact", "using", "sorry", "Type", "Prop", "Sort", "this", "rfl", "true", "false" ]

leanType :: Domain -> String
leanType d = case d of
  Naturals -> "ℕ"
  Integers -> "ℤ"
  Rationals -> "ℚ"
  Reals -> "ℝ"

leanRelation :: [(String, Domain)] -> Relation -> String
leanRelation vars (Relation o a b) = leanTerm vars a ++ " " ++ op ++ " " ++ leanTerm vars b
  where
    op = case o of
      Equal -> "="
      Unequal -> "≠"
      Less -> "<"
      AtMost -> "≤"
      Greater -> ">"
      AtLeast -> "≥"

-- | The hypotheses, in order: where the assumptions are defined, the
-- assumptions, and where the two sides of the conclusion are defined.
hypotheses :: Claim -> [String]
hypotheses c = nub (conditions (concatMap sides (claimAssumptions c)) ++ map (leanRelation vars) (claimAssumptions c)
                    ++ conditions (sides (claimConclusion c)))
  where
    vars = claimVariables c
    sides (Relation _ a b) = conditionsWithin a ++ conditionsWithin b
    -- A condition from inside a sum is assumed only where the sum has terms.
    -- One that cannot be stated so is left out: the theorem then says more.
    conditions cs = [ foldr given text unsettled | (Just ranges, k) <- cs, Just text <- [condition k], Just unsettled <- [open ranges] ]
    given (lo, hi) text = let (_, a, b) = leanRange vars lo hi in "(" ++ a ++ " ≤ " ++ b ++ " → " ++ text ++ ")"
    -- The ranges that may be empty; Nothing if one is.
    open ranges = concat <$> mapM settle ranges
    settle (lo, hi) = case (,) <$> exactValue [] lo <*> exactValue [] hi of
      Just (a, b) | a <= b -> Just []
                  | otherwise -> Nothing
      Nothing -> Just [(lo, hi)]
    condition k = case k of
      NonZero t -> Just (leanTerm vars t ++ " ≠ 0")
      NonNegative t -> Just ("0 ≤ " ++ leanTerm vars t)
      Positive t -> Just ("0 < " ++ leanTerm vars t)
      -- Not among those of 'conditionsWithin'; left out like the others.
      _ -> Nothing

-- | The statement of the theorem, after the colon.
leanStatement :: Claim -> String
leanStatement c = binders ++ concatMap (++ " → ") (hypotheses c) ++ leanRelation vars (claimConclusion c)
  where
    vars = claimVariables c
    binders
      | null vars = ""
      | otherwise = "∀ " ++ unwords [ "(" ++ name v ++ " : " ++ leanType d ++ ")" | (v, d) <- vars ] ++ ", "

-- Tactics ------------------------------------------------------------------------------

-- | A way of trying to prove a statement. The list is fixed and the same for
-- every claim; hints are made from the claim's own parts, never chosen for one
-- claim by hand.
data Tactic = Tactic
  { tacticName :: String
  , tacticScript :: Claim -> [String]
    -- ^ The lines after the variables and hypotheses are introduced.
  }

-- New ones go at the end: old records say "none of the first so many".
tactics :: [Tactic]
tactics =
  [ Tactic "norm_num" (const ["norm_num"])
  , Tactic "ring" (const ["ring"])
  , Tactic "field_simp, ring" (const ["field_simp", "ring"])
  , Tactic "positivity" (\c -> towardZero c ++ ["positivity"])
  , Tactic "nlinarith with squares" (\c -> ["nlinarith [" ++ intercalate ", " (squareHints c) ++ "]"])
  , Tactic "simp with known facts" (\c -> ["try simp only [" ++ intercalate ", " simpFacts ++ "] at *", "try field_simp", "try ring_nf", "try nlinarith [" ++ intercalate ", " (squareHints c ++ factHints c) ++ "]"])
  , Tactic "nlinarith with known facts" (\c -> ["nlinarith [" ++ intercalate ", " (squareHints c ++ factHints c) ++ "]"])
  , Tactic "facts from the hypotheses" (\c ->
      [ "try have f" ++ show i ++ " := " ++ h | (i, h) <- zip [1 :: Int ..] (conditionalFacts c) ]
        ++ ["first", "  | linarith", "  | nlinarith [" ++ intercalate ", " (squareHints c ++ factHints c) ++ "]"
           , "  | (norm_cast at *; nlinarith [" ++ intercalate ", " (integerHints c) ++ "])"
           , "  | (field_simp; ring)", "  | (simp_all; done)"])
  ]
  where
    -- a ≥ b to 0 ≤ b - a and so on, which is the shape positivity proves.
    towardZero c = case claimConclusion c of
      Relation AtLeast _ _ -> ["rw [ge_iff_le, ← sub_nonneg]", "ring_nf"]
      Relation AtMost _ _ -> ["rw [← sub_nonneg]", "ring_nf"]
      Relation Greater _ _ -> ["rw [gt_iff_lt, ← sub_pos]", "ring_nf"]
      Relation Less _ _ -> ["rw [← sub_pos]", "ring_nf"]
      _ -> []
    simpFacts =
      [ "Real.sin_sq_add_cos_sq", "Real.cos_sq_add_sin_sq", "Real.sin_neg", "Real.cos_neg", "Real.exp_zero", "Real.log_one"
      , "Real.sin_zero", "Real.cos_zero", "sq_abs", "abs_mul", "abs_neg", "Real.log_exp" ]

-- | For claims with sums and products: induction on the natural variable in
-- their bounds, the last term taken off each sum and product in the step, the
-- hypothesis used, and then the arithmetic. Fixed, like 'tactics'; a claim
-- with assumptions on that variable gets an implication for its hypothesis,
-- which these scripts use only through nlinarith.
inductionTactics :: [Tactic]
inductionTactics =
  [ Tactic "induction, last terms off" (\c -> script c ["first", "  | ring", "  | (field_simp; ring)"])
  , Tactic "induction, then nlinarith" (\c -> script c ["first", "  | nlinarith [ih, sq_nonneg (m : ℝ), sq_nonneg ((m : ℝ) + 1)]", "  | (field_simp; nlinarith [ih, sq_nonneg (m : ℝ)])"])
  ]
  where
    script c finish = case [ v | (v, Naturals) <- claimVariables c, any (inBounds v) (subtermsOf c) ] of
      (n : _) ->
        [ "induction " ++ name n ++ " with"
        , "| zero => first | simp | norm_num"
        , "| succ m ih =>"
        , "  try rw [Finset.sum_Icc_succ_top (by omega)]"
        , "  try rw [Finset.prod_Icc_succ_top (by omega)]"
        , "  try rw [ih]"
        , "  push_cast"
        ] ++ map ("  " ++) finish
      [] -> ["fail"]
    subtermsOf c = concat [ [a, b] | Relation _ a b <- claimConclusion c : claimAssumptions c ]
    inBounds v t = case t of
      Big _ _ lo hi body -> v `elem` termVariables lo || v `elem` termVariables hi || inBounds v body
      Neg a -> inBounds v a
      Add a b -> inBounds v a || inBounds v b
      Sub a b -> inBounds v a || inBounds v b
      Mul a b -> inBounds v a || inBounds v b
      Div a b -> inBounds v a || inBounds v b
      Pow a _ -> inBounds v a
      Fn _ a -> inBounds v a
      _ -> False


-- | For claims about zeta at numbers: Mathlib's values of zeta at 2, 4, 0, -1,
-- -3, -5 and the even negative whole numbers, and its positivity beyond 1,
-- each turned into a fact about the real part, then linear arithmetic. Fixed
-- before the run, like 'tactics'.
zetaTactics :: [Tactic]
zetaTactics =
  [ Tactic "zeta values from Mathlib" (\c -> zetaFacts c ++ finish c) ]
  where
    finish c =
      [ "first"
      , "  | linarith"
      , "  | nlinarith [Real.pi_gt_three, Real.pi_pos, Real.pi_gt_d2, Real.pi_lt_d2, sq_nonneg Real.pi" ++ concatMap (", " ++) (squareHints c) ++ "]"
      , "  | (simp_all; done)"
      , "  | (norm_num at *; linarith)" ]

-- | @try have@ lines for each zeta applied to a number in the claim.
zetaFacts :: Claim -> [String]
zetaFacts c = concat (zipWith facts [1 :: Int ..] (nub [ (u, v) | u <- zetaArgs, Just v <- [exactValue [] u] ]))
  where
    vars = claimVariables c
    zetaArgs = [ u | Fn Zeta u <- subterms (claimConclusion c : claimAssumptions c) ]
    facts k (u, v) =
      let z = leanTerm vars (Fn Zeta u)
          arg = "((" ++ leanTerm vars u ++ " : ℝ) : ℂ)"
          ident p = p ++ show k
          close = "first | (push_cast; done) | (push_cast; ring) | (push_cast; norm_num) | norm_num [bernoulli'_two, bernoulli'_four] | simp"
          known lemma target value =
            -- One line each: a proof block on the next line would have to be
            -- indented past the @have@, not just past @try@.
            [ "try have " ++ ident "zc" ++ " : riemannZeta " ++ arg ++ " = ((" ++ value ++ " : ℝ) : ℂ) := by rw [show "
                ++ arg ++ " = " ++ target ++ " by (first | norm_num | (push_cast; ring) | simp), " ++ lemma ++ "]; (" ++ close ++ ")"
            , "try have " ++ ident "zr" ++ " : " ++ z ++ " = " ++ value ++ " := by rw [" ++ ident "zc" ++ "]; exact Complex.ofReal_re _" ]
          positive =
            [ "try have " ++ ident "zp" ++ " : 0 < " ++ z ++ " := (Complex.pos_iff.mp (riemannZeta_pos_of_one_lt (by norm_num : (1 : ℝ) < " ++ leanTerm vars u ++ "))).1" ]
       in case () of
            _ | v == 2 -> known "riemannZeta_two" "(2 : ℂ)" "Real.pi ^ 2 / 6" ++ positive
              | v == 4 -> known "riemannZeta_four" "(4 : ℂ)" "Real.pi ^ 4 / 90" ++ positive
              | v == 0 -> known "riemannZeta_zero" "(0 : ℂ)" "(-1 / 2)"
              | v == -1 -> known "riemannZeta_neg_nat_eq_bernoulli' 1" "-((1 : ℕ) : ℂ)" "(-1 / 12)"
              | v == -3 -> known "riemannZeta_neg_three" "(-3 : ℂ)" "(1 / 120)"
              | v == -5 -> known "riemannZeta_neg_five" "(-5 : ℂ)" "(-1 / 252)"
              | v < 0, denominator v == 1, even (numerator v) ->
                  let m = negate (numerator v) `div` 2
                   in known ("riemannZeta_neg_two_mul_nat_add_one " ++ show (m - 1)) ("(-2 * (((" ++ show (m - 1) ++ " : ℕ) : ℂ) + 1))") "0"
              | v > 1 -> positive
              | otherwise -> []
-- | Squares of the variables, of their sums and differences, and of the terms
-- of the conclusion: what nlinarith multiplies to find a proof.
squareHints :: Claim -> [String]
squareHints c = take 24 (nub ([ "sq_nonneg " ++ v | v <- vs ] ++ [ "sq_nonneg (" ++ v ++ " - 1)" | v <- vs ] ++ [ "sq_nonneg (" ++ v ++ " + 1)" | v <- vs ] ++ [ "sq_nonneg (" ++ a ++ " - " ++ b ++ ")" | (a, b) <- pairs ]
                               ++ [ "sq_nonneg (" ++ a ++ " + " ++ b ++ ")" | (a, b) <- pairs ]
                               ++ [ "mul_pos " ++ h ++ " " ++ k | (h, k) <- positivePairs ]))
  where
    vars = claimVariables c
    vs = [ leanTerm vars (Var v) | (v, _) <- vars ]
    pairs = [ (a, b) | (i, a) <- zip [0 :: Int ..] vs, (j, b) <- zip [0 ..] vs, i < j ]
    -- Products of hypotheses that say something is positive.
    hs = [ "h" ++ show i | (i, hyp) <- zip [1 :: Int ..] (hypotheses c), "0 < " `isPrefixOf` hyp || " > 0" `isInfixOf` hyp ]
    positivePairs = [ (a, b) | (i, a) <- zip [0 :: Int ..] hs, (j, b) <- zip [0 ..] hs, i <= j ]

-- | Facts that hold only under a condition, each with the condition taken
-- from the theorem's hypotheses by @assumption@: logarithms of positive
-- numbers, cancelling a nonzero divisor, π, and natural numbers. Used under
-- @try@, so a fact whose condition is not among the hypotheses is skipped.
conditionalFacts :: Claim -> [String]
conditionalFacts c = take 30 (nub (concatMap fact (subterms (claimConclusion c : claimAssumptions c)) ++ piFacts ++ naturals))
  where
    vars = claimVariables c
    term = leanTerm vars
    positive u = "(show (0 : ℝ) < " ++ term u ++ " by assumption)"
    nonzero u = "(show " ++ term u ++ " ≠ 0 by assumption)"
    fact t = case t of
      Fn Log u -> ["Real.log_le_sub_one_of_pos " ++ positive u, "Real.exp_log " ++ positive u]
                    ++ case u of
                         Mul a b -> ["Real.log_mul (ne_of_gt " ++ positive a ++ ") (ne_of_gt " ++ positive b ++ ")"]
                         Div a b -> ["Real.log_div (ne_of_gt " ++ positive a ++ ") (ne_of_gt " ++ positive b ++ ")"]
                         _ -> []
      Div a b -> ["div_mul_cancel₀ " ++ leanArgument vars a ++ " " ++ nonzero b]
      _ -> []
    piFacts = if any isPi (subterms (claimConclusion c : claimAssumptions c)) then ["Real.pi_gt_three", "Real.pi_pos"] else []
    isPi t = t == Pi
    naturals = [ "Nat.cast_nonneg (α := ℝ) " ++ name v | (v, Naturals) <- vars ]

-- | Hints for a goal moved into the naturals or integers by norm_cast, where
-- linarith knows that a strict inequality between whole numbers leaves a gap
-- of one.
integerHints :: Claim -> [String]
integerHints c = take 12 (concat [ ["sq_nonneg (2 * (" ++ name v ++ " : ℤ) - 1)", "sq_nonneg ((" ++ name v ++ " : ℤ) - 1)"] | (v, d) <- claimVariables c, d `elem` [Naturals, Integers] ]
                  ++ ["sq_nonneg (0 : ℤ)"])

-- | Every subterm of the claim's relations.
subterms :: [Relation] -> [Term]
subterms rs = concatMap (\(Relation _ a b) -> go a ++ go b) rs
  where
    go t = t : case t of
      Neg a -> go a
      Add a b -> go a ++ go b
      Sub a b -> go a ++ go b
      Mul a b -> go a ++ go b
      Div a b -> go a ++ go b
      Pow a _ -> go a
      Fn _ a -> go a
      _ -> []

-- | Facts about each function applied in the claim, at its argument.
factHints :: Claim -> [String]
factHints c = take 24 (nub (concatMap facts (atoms (claimConclusion c : claimAssumptions c))))
  where
    vars = claimVariables c
    facts (f, u) = let a = leanArgument vars u in case f of
      Exp -> ["Real.add_one_le_exp " ++ a, "Real.exp_pos " ++ a]
      Sin -> ["Real.sin_sq_add_cos_sq " ++ a, "Real.sin_le_one " ++ a, "Real.neg_one_le_sin " ++ a, "Real.abs_sin_le_one " ++ a]
      Cos -> ["Real.sin_sq_add_cos_sq " ++ a, "Real.cos_le_one " ++ a, "Real.neg_one_le_cos " ++ a, "Real.abs_cos_le_one " ++ a]
      Sqrt -> ["Real.sqrt_nonneg " ++ a, "Real.sq_sqrt (by positivity : (0 : ℝ) ≤ " ++ a ++ ")"]
      Abs -> ["abs_nonneg " ++ a, "sq_abs " ++ a, "le_abs_self " ++ a, "neg_abs_le " ++ a]
      Log -> []
      Zeta -> []
    atoms rs = nub (concatMap relationAtoms rs)
    relationAtoms (Relation _ a b) = termAtoms a ++ termAtoms b
    termAtoms t = case t of
      Fn f a -> (f, a) : termAtoms a
      Neg a -> termAtoms a
      Add a b -> termAtoms a ++ termAtoms b
      Sub a b -> termAtoms a ++ termAtoms b
      Mul a b -> termAtoms a ++ termAtoms b
      Div a b -> termAtoms a ++ termAtoms b
      Pow a _ -> termAtoms a
      Euler -> [(Exp, Num 1)]
      _ -> []

-- | A theorem with a name, the claim's statement, and one tactic.
theoremText :: String -> Claim -> Tactic -> [String]
theoremText thm c t =
  [ "theorem " ++ thm ++ " : " ++ leanStatement c ++ " := by" ]
    ++ [ "  intro " ++ unwords intros | not (null intros) ]
    ++ [ "  " ++ line | line <- tacticScript t c ]
  where
    intros = [ name v | (v, _) <- claimVariables c ] ++ [ "h" ++ show i | (i, _) <- zip [1 :: Int ..] (hypotheses c) ]

-- Files ----------------------------------------------------------------------------------

data Attempt = Attempt
  { attemptClaim :: String
    -- ^ An identifier for the claim, such as C-0006.
  , attemptTheorem :: String
  , attemptTactic :: String
  , attemptStatement :: String
  , attemptLines :: (Int, Int)
    -- ^ First and last line of the theorem in the file, counted from 1.
  } deriving (Eq, Show)

data LeanFile = LeanFile
  { fileText :: String
  , fileAttempts :: [Attempt]
  } deriving (Eq, Show)

-- | Every claim with every tactic, each as its own theorem, followed by a
-- request to list the axioms each one uses. A theorem that fails does not stop
-- Lean from checking the others.
buildFile :: [(String, Claim)] -> [Tactic] -> LeanFile
buildFile claims ts = buildFileWith [ (ident, c, t) | (ident, c) <- claims, t <- ts ]

-- | Each claim with the tactic given for it.
buildFileWith :: [(String, Claim, Tactic)] -> LeanFile
buildFileWith jobs = LeanFile (unlines (header ++ concat bodies ++ footer)) attempts
  where
    header = ["import Mathlib", "", "set_option maxHeartbeats 400000", "set_option linter.unusedTactic false", "set_option linter.unusedSimpArgs false", ""]
    blocks = [ (ident, c, t, thm, theoremText thm c t)
             | (k, (ident, c, t)) <- zip [1 :: Int ..] jobs
             , let thm = "attempt" ++ show k ]
    (bodies, attempts) = unzip (place (length header + 1) blocks)
    place _ [] = []
    place start ((ident, c, t, thm, ls) : rest) =
      (ls ++ [""], Attempt ident thm (tacticName t) (leanStatement c) (start, start + length ls - 1))
        : place (start + length ls + 1) rest
    footer = [ "#print axioms " ++ attemptTheorem a | a <- attempts ]

-- | As 'buildFile', with Lean's clock read before every theorem and after the
-- last, and proofs checked one after another, so that 'attemptTimes' can tell
-- how long each took. Loading Mathlib is not counted.
buildTimedFile :: [(String, Claim)] -> [Tactic] -> LeanFile
buildTimedFile claims ts = LeanFile (unlines (header ++ concat bodies ++ ["#eval IO.monoMsNow", ""] ++ footer)) attempts
  where
    header = ["import Mathlib", "", "set_option maxHeartbeats 400000", "set_option linter.unusedTactic false", "set_option linter.unusedSimpArgs false", "set_option Elab.async false", ""]
    blocks = [ (ident, c, t, "attempt" ++ show k) | (k, (ident, c, t)) <- zip [1 :: Int ..] [ (i, c, t) | (i, c) <- claims, t <- ts ] ]
    (bodies, attempts) = unzip (place (length header + 1) blocks)
    place _ [] = []
    place start ((ident, c, t, thm) : rest) =
      let ls = theoremText thm c t
      in (["#eval IO.monoMsNow"] ++ ls ++ [""], Attempt ident thm (tacticName t) (leanStatement c) (start + 1, start + length ls))
           : place (start + length ls + 2) rest
    footer = [ "#print axioms " ++ attemptTheorem a | a <- attempts ]

-- | Milliseconds for each attempt of a 'buildTimedFile', from the clock
-- readings before it and after it.
attemptTimes :: LeanFile -> [Message] -> [(Attempt, Maybe Integer)]
attemptTimes f msgs = [ (a, (-) <$> after a <*> before a) | a <- fileAttempts f ]
  where
    clock = [ (messageLine m, n) | m <- msgs, messageSeverity m == "information", [(n, "")] <- [reads (trim (messageText m)) :: [(Integer, String)]] ]
    before a = lookup (fst (attemptLines a) - 1) clock
    after a = case [ n | (l, n) <- clock, l > snd (attemptLines a) ] of
      (n : _) -> Just n
      [] -> Nothing
    trim = reverse . dropWhile (`elem` " \n\t") . reverse . dropWhile (`elem` " \n\t")

-- Messages --------------------------------------------------------------------------------

data Message = Message
  { messageSeverity :: String
  , messageLine :: Int
  , messageText :: String
  } deriving (Eq, Show)

-- | @lean --json@ writes one JSON object per line.
parseMessages :: String -> [Message]
parseMessages out = [ m | l <- lines out, Right j <- [parseJson l], Just m <- [message j] ]
  where
    message j = do
      JStr sev <- field "severity" j
      JStr text <- field "data" j
      line <- case field "pos" j >>= field "line" of
        Just (JInt n) -> Just (fromIntegral n)
        _ -> Just 0
      pure (Message sev line text)

-- | The axioms a proof may use: those of Lean's ordinary mathematics.
standardAxioms :: [String]
standardAxioms = ["propext", "Classical.choice", "Quot.sound"]

data Outcome = Outcome
  { outcomeAttempt :: Attempt
  , outcomeProved :: Bool
    -- ^ No error in the theorem, no use of sorry, and only standard axioms.
  , outcomeAxioms :: Maybe [String]
  , outcomeError :: Maybe String
  } deriving (Eq, Show)

judgeFile :: LeanFile -> [Message] -> [Outcome]
judgeFile f msgs = map judge (fileAttempts f)
  where
    judge a =
      let (lo, hi) = attemptLines a
          inside m = messageLine m >= lo && messageLine m <= hi
          errors = [ m | m <- msgs, inside m, messageSeverity m == "error" ]
          sorry = any (\m -> inside m && "sorry" `isInfixOf` messageText m) msgs
          axioms = axiomsOf (attemptTheorem a)
          clean = maybe False (all (`elem` standardAxioms)) axioms
      in Outcome a (null errors && not sorry && clean) axioms (case errors of { (m : _) -> Just (firstLine (messageText m)); [] -> Nothing })
    axiomsOf thm = case [ messageText m | m <- msgs, ("'" ++ thm ++ "'") `isPrefixOf` messageText m ] of
      (t : _)
        | "does not depend on any axioms" `isInfixOf` t -> Just []
        | otherwise -> Just (splitAxioms (takeWhile (/= ']') (drop 1 (dropWhile (/= '[') t))))
      [] -> Nothing
    splitAxioms s = [ trim w | w <- splitOn ',' s, not (null (trim w)) ]
    splitOn ch s = case break (== ch) s of
      (a, _ : rest) -> a : splitOn ch rest
      (a, []) -> [a]
    trim = reverse . dropWhile (`elem` " \n\t") . reverse . dropWhile (`elem` " \n\t")
    firstLine = takeWhile (/= '\n')

-- Running Lean ------------------------------------------------------------------------------

foreign import ccall safe "stdlib.h system" c_system :: CString -> IO CInt

data LeanSetup = LeanSetup
  { setupLean :: FilePath
    -- ^ The lean program of the project's toolchain, such as @lean@ if it is
    -- on the path. Lake is not used: TypedGP sets Lean's search path itself,
    -- from the packages in lake-manifest.json, which saves loading Lake.
  , setupProject :: FilePath
    -- ^ The Lean project with Mathlib, the @lean@ folder of the repository.
  } deriving (Eq, Show)

-- | Write the file into the project's @work@ folder, run Lean on it, and
-- return its messages, or why it could not be run. Files are UTF-8, as Lean's
-- are.
runLean :: LeanSetup -> String -> LeanFile -> IO (Either String [Message])
runLean setup base f = do
  let work = setupProject setup ++ "/work"
      answers = [work ++ "/" ++ base ++ ".json", work ++ "/" ++ base ++ ".err"]
  _ <- shell (makeFolder hostShell work)
  -- Two programs that use one project take turns: they write the same files.
  fmap (either (\why -> Left ("Lean was not run: " ++ why)) id) $ whileAlone (work ++ "/typedgp.lock") $ do
   writeUtf8 (work ++ "/" ++ base ++ ".lean") (fileText f)
   -- Nothing may be left of an earlier run: when the shell cannot enter the
   -- folder or write the file, an old answer would be read as this one's.
   cleared <- clearAway answers
   case cleared of
     Left why -> pure (Left ("Lean was not run: " ++ why))
     Right () -> askLean setup base

-- | Run Lean on the file of this name in @work@, where no answer is yet.
askLean :: LeanSetup -> String -> IO (Either String [Message])
askLean setup base = do
  let work = setupProject setup ++ "/work"
  -- Inside the project, so the paths after cd are relative to it. Lean stops
  -- after 100 errors unless told otherwise, and every failed attempt is one.
  _ <- inProject setup ["-DmaxErrors=1000000", "--json", "work/" ++ base ++ ".lean"] ("work/" ++ base ++ ".json") (Just ("work/" ++ base ++ ".err"))
  out <- readUtf8 (work ++ "/" ++ base ++ ".json")
  err <- readUtf8 (work ++ "/" ++ base ++ ".err")
  case out of
    Nothing -> pure (Left "Lean wrote nothing; is lean on the path, or given with --lean-bin?")
    Just text
      -- Every file asks for the axioms of its theorems, so an answer without
      -- any message is no answer.
      | null (parseMessages text) -> pure (Left ("Lean did not run: " ++ take 400 (maybe "" id err)))
      | otherwise -> pure (Right (parseMessages text))

-- | Lean's version, as @lean --version@ prints it; @unknown@ if it failed or
-- said nothing. Its errors go to a file of their own: the shell's "not found"
-- is no version.
leanVersion :: LeanSetup -> IO String
leanVersion setup = do
  _ <- shell (makeFolder hostShell (setupProject setup ++ "/work"))
  text <- fmap (either (const Nothing) id) $ whileAlone (setupProject setup ++ "/work/typedgp.lock") $ do
    cleared <- clearAway [path, setupProject setup ++ "/work/version.err"]
    if cleared /= Right () then pure Nothing else do
      code <- inProject setup ["--version"] "work/version.txt" (Just "work/version.err")
      if code == 0 then readUtf8 path else pure Nothing
  pure (case takeWhile (`notElem` "\r\n") <$> text of
    Just line | not (null line) -> line
    _ -> "unknown")
  where path = setupProject setup ++ "/work/version.txt"

-- | Run lean with these arguments inside the project, with the search path
-- lake would give it: the build folder of every package, then the project's.
inProject :: LeanSetup -> [String] -> FilePath -> Maybe FilePath -> IO Int
inProject setup args out err = do
  manifest <- readUtf8 (setupProject setup ++ "/lake-manifest.json")
  let packages = case manifest >>= either (const Nothing) Just . parseJson of
        Just j | Just (JArr ps) <- field "packages" j -> [ n | p <- ps, Just (JStr n) <- [field "name" p] ]
        _ -> []
      dir = case manifest >>= either (const Nothing) Just . parseJson >>= field "packagesDir" of
        Just (JStr d) -> d
        _ -> ".lake/packages"
      folders = [ dir ++ "/" ++ n ++ "/.lake/build/lib/lean" | n <- packages ] ++ [".lake/build/lib/lean"]
  shell (leanCommand hostShell setup folders args out err)

-- | The two kinds of command line: that of Windows, and that of Linux and macOS.
data Shell = WindowsShell | PosixShell
  deriving (Eq, Show)

hostShell :: Shell
hostShell = if os == "mingw32" then WindowsShell else PosixShell

-- | The command that runs lean inside the project: the folders to search, the
-- arguments, and the files for its output and errors, all relative to the
-- project. Without a file for errors they go with the output.
leanCommand :: Shell -> LeanSetup -> [FilePath] -> [String] -> FilePath -> Maybe FilePath -> String
leanCommand sh setup folders args out err = case sh of
  WindowsShell -> "cd /d " ++ path (setupProject setup) ++ " && set " ++ quoted sh ("LEAN_PATH=" ++ windows (intercalate ";" folders)) ++ " && " ++ run
  PosixShell -> "cd -- " ++ path (setupProject setup) ++ " && LEAN_PATH=" ++ quoted sh (intercalate ":" folders) ++ " " ++ run
  where
    path = shellPath sh
    run = unwords (path (setupLean setup) : map argument args) ++ " > " ++ path out ++ maybe " 2>&1" (\e -> " 2> " ++ path e) err
    argument a = if take 1 a == "-" then a else path a

-- | Make a folder, quietly if it is there.
makeFolder :: Shell -> FilePath -> String
makeFolder sh folder = case sh of
  WindowsShell -> "mkdir " ++ shellPath sh folder ++ " 2> nul"
  PosixShell -> "mkdir -p -- " ++ shellPath sh folder ++ " 2> /dev/null"

shellPath :: Shell -> FilePath -> String
shellPath sh p = quoted sh (if sh == WindowsShell then windows p else p)

-- | In quotes. On Linux and macOS nothing inside is then read by the shell; on
-- Windows a name in percent signs still is, see 'clearAway'.
quoted :: Shell -> String -> String
quoted sh s = case sh of
  WindowsShell -> "\"" ++ s ++ "\""
  PosixShell -> "'" ++ concatMap (\ch -> if ch == '\'' then "'\\''" else [ch]) s ++ "'"

writeUtf8 :: FilePath -> String -> IO ()
writeUtf8 path text = withFile path WriteMode (\h -> hSetEncoding h utf8 >> hPutStr h text)

-- | The whole file, read strictly, or Nothing if it cannot be read.
readUtf8 :: FilePath -> IO (Maybe String)
readUtf8 path = do
  r <- try (withFile path ReadMode (\h -> do
         hSetEncoding h utf8
         t <- hGetContents h
         length t `seq` pure t)) :: IO (Either IOException String)
  pure (either (const Nothing) Just r)

-- | Mathlib's revision, from the project's lake-manifest.json.
mathlibRevision :: LeanSetup -> IO String
mathlibRevision setup = do
  text <- readUtf8 (setupProject setup ++ "/lake-manifest.json")
  pure (case text of
    Just t | Right j <- parseJson t, Just (JArr ps) <- field "packages" j ->
      case [ (r, i) | p <- ps, Just (JStr "mathlib") <- [field "name" p], Just (JStr r) <- [field "rev" p]
                    , let i = case field "inputRev" p of { Just (JStr s) -> s; _ -> "" } ] of
        ((r, i) : _) -> (if null i then "" else i ++ ", ") ++ "commit " ++ r
        [] -> "unknown"
    _ -> "unknown")

shell :: String -> IO Int
shell command = fromIntegral <$> withCString command c_system

windows :: String -> String
windows = map (\ch -> if ch == '/' then '\\' else ch)
