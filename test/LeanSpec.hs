-- | Does the Lean statement say what the claim says? 'evalLean' reads the text
-- of a statement by Lean's rules, above all that subtraction of natural numbers
-- stops at 0 and that division by zero gives 0, and knows nothing of how
-- "TypedGP.Exact.Lean" makes it. Where a claim holds or fails at a point, its
-- Lean statement must do the same.
module LeanSpec (tests, grid, randomClaims) where

import Data.Char (isAlpha, isAlphaNum, isDigit, isSpace)
import Data.List (isInfixOf)
import Data.Maybe (mapMaybe)
import Data.Ratio (denominator, (%))

import AuditSpec (agreed)
import TypedGP.Exact.Decide (holds)
import TypedGP.Exact.Lean (leanStatement, standardAxioms)
import qualified TypedGP.Exact.Registry as G
import TypedGP.Exact.Term
import TypedGP.Random (Seed, mkSeed, nextInt)

-- Reading Lean -----------------------------------------------------------------------

-- | Types from narrow to wide: ℕ, ℤ, ℚ, ℝ. A value goes into a wider type by
-- itself and into a narrower one never.
type Env = [(String, (Domain, Rational))]

-- | The truth of a statement with these values for its variables. 'Nothing' if
-- Lean would refuse the text, or it holds something this reader does not know.
evalLean :: [(String, Rational)] -> String -> Maybe Bool
evalLean point text = do
  (env, body) <- binders (tokens text)
  (v, rest) <- implication env body
  if null rest then Just v else Nothing
  where
    binders ("∀" : ts) = go [] ts
    binders ts = Just ([], ts)
    go env ("(" : v : ":" : t : ")" : ts) = do
      d <- typeNamed t
      x <- lookup (unquoted v) point
      go ((v, (d, x)) : env) ts
    go env ("," : ts) = Just (env, ts)
    go _ _ = Nothing
    unquoted = filter (`notElem` "«»")

typeNamed :: String -> Maybe Domain
typeNamed t = lookup t [("ℕ", Naturals), ("ℤ", Integers), ("ℚ", Rationals), ("ℝ", Reals)]

tokens :: String -> [String]
tokens [] = []
tokens s@(c : cs)
  | isSpace c = tokens cs
  | isDigit c = let (a, b) = span isDigit s in a : tokens b
  | c == '«' = let (a, b) = break (== '»') s in (a ++ "»") : tokens (drop 1 b)
  | c `elem` "ℕℤℚℝ∀∑∏" = [c] : tokens cs
  | isAlpha c = let (a, b) = span (\x -> isAlphaNum x || x `elem` "_.'") s in a : tokens b
  | otherwise = [c] : tokens cs

-- Right to left: h → (h' → c).
implication :: Env -> [String] -> Maybe (Bool, [String])
implication env ts = do
  (a, rest) <- proposition env ts
  case rest of
    "→" : more -> do { (b, r) <- implication env more; Just (not a || b, r) }
    _ -> Just (a, rest)

-- A bracket opens an implication or a term: a term if it reads as a relation.
proposition :: Env -> [String] -> Maybe (Bool, [String])
proposition env ts = case relation env ts of
  Just r -> Just r
  Nothing -> case ts of
    "(" : more -> do { (v, rest) <- implication env more; case rest of { ")" : r -> Just (v, r); _ -> Nothing } }
    _ -> Nothing

relation :: Env -> [String] -> Maybe (Bool, [String])
relation env ts = do
  (_, rest) <- expression env Naturals True ts
  case rest of
    o : more | Just op <- lookup o [("=", Equal), ("≠", Unequal), ("<", Less), ("≤", AtMost), (">", Greater), ("≥", AtLeast)] -> do
      -- Both sides are read in the wider of their two types.
      let ta = typeOf env ts; tb = typeOf env more
          t = max ta tb
      (a, _) <- expression env t False ts
      (b, after) <- expression env t False more
      Just (holds op (compare a b), after)
    _ -> Nothing

-- | The type of the first term in the text: that of its first ascription or
-- variable; a bare number has the type of its surroundings, ℕ at the least.
typeOf :: Env -> [String] -> Domain
typeOf env ts = case ts of
  "(" : more -> case closing more of
    Just (inside, _) | t : ":" : _ <- reverse inside, Just d <- typeNamed t -> d
                     | otherwise -> maximum (Naturals : typesIn inside)
    Nothing -> Naturals
  "|" : more -> typeOf env more
  v : _ | Just (d, _) <- lookup v env -> d
  _ -> Naturals
  where
    typesIn inside = case inside of
      ("∑" : _) -> bodyType inside
      ("∏" : _) -> bodyType inside
      ("(" : more) | Just (_, rest) <- closing more -> typeOf env inside : typesIn (drop 1 rest)
      (v : rest) | Just (d, _) <- lookup v env -> d : typesIn (drop 1 rest)
                 | "Real" == take 4 v -> [Reals]
                 | v == "|" || v == "-" -> typesIn rest
      _ -> []
    -- Everything after the comma of a sum.
    bodyType inside = [typeOf env (drop 1 (skip (0 :: Int) inside))]
    skip n ("(" : r) = skip (n + 1) r
    skip n (")" : r) = skip (n - 1) r
    skip 0 r@("," : _) = r
    skip n (_ : r) = skip n r
    skip _ [] = []

closing :: [String] -> Maybe ([String], [String])
closing = go (0 :: Int) []
  where
    go n acc ts = case ts of
      ")" : r | n == 0 -> Just (reverse acc, r)
              | otherwise -> go (n - 1) (")" : acc) r
      "(" : r -> go (n + 1) ("(" : acc) r
      t : r -> go n (t : acc) r
      [] -> Nothing

-- | A term read at a type. With @skipping@ only its extent is wanted.
expression :: Env -> Domain -> Bool -> [String] -> Maybe (Rational, [String])
expression env t skipping ts = case ts of
  "(" : more
    | skipping -> closing more >>= \(_, rest) -> Just (0, rest)
    | otherwise -> do
        (inside, rest) <- closing more
        v <- bracket inside
        Just (v, rest)
  "|" : more -> do
    (v, rest) <- expression env t skipping more
    case rest of { "|" : r -> Just (abs v, r); _ -> Nothing }
  w : rest
    | all isDigit w -> Just (fromInteger (read w), rest)
    | Just (d, v) <- lookup w env -> if skipping || d <= t then Just (v, rest) else Nothing
  _ -> Nothing
  where
    complete r = case r of { Just (v, []) -> Just v; _ -> Nothing }
    bracket inside
      | d : ":" : before <- reverse inside, Just t' <- typeNamed d =
          if t' <= t then complete (operation t' (reverse before)) else Nothing
      | otherwise = complete (operation t inside)
    operation ty s = case s of
      "-" : more | ty >= Integers -> do { (v, r) <- expression env ty False more; Just (negate v, r) }
                 | otherwise -> Nothing
      big : k : "∈" : "Finset.Icc" : more | big `elem` ["∑", "∏"] -> do
        let d = max (typeOf env more) (maybe Naturals (typeOf env . snd) (expression env Reals True more))
        (lo, r1) <- expression env d False more
        (hi, r2) <- expression env d False r1
        body <- case r2 of { "," : b -> Just b; _ -> Nothing }
        if denominator lo /= 1 || denominator hi /= 1 || hi - lo > 5000 || d > Integers then Nothing else do
          vs <- mapM (\i -> fst <$> expression ((k, (d, i)) : env) ty False body) [lo .. hi]
          rest <- snd <$> expression ((k, (d, 0)) : env) ty True body
          Just (if big == "∑" then sum vs else product vs, rest)
      _ -> do
        (a, r) <- expression env ty False s
        case r of
          "^" : more -> do
            (n, r') <- case more of
              "(" : _ -> expression env Integers False more
              _ -> expression env Naturals False more
            Just (if n < 0 && a == 0 then 0 else a ^^ (truncate n :: Integer), r')
          o : more | o `elem` ["+", "-", "*", "/"] -> do
            (b, r') <- expression env ty False more
            v <- case o of
              "+" -> Just (a + b)
              "-" -> Just (if ty == Naturals then max 0 (a - b) else a - b)
              "*" -> Just (a * b)
              _ | ty < Rationals -> Nothing
                | otherwise -> Just (if b == 0 then 0 else a / b)
            Just (v, r')
          _ -> Just (a, r)

-- Claims to compare --------------------------------------------------------------------

claimOf :: String -> Claim
claimOf = either error id . parseClaim

-- | What the claim says at a point: 'Nothing' where an assumption fails or
-- something is undefined.
says :: Claim -> [(String, Rational)] -> Maybe Bool
says c env = do
  held <- mapM side (claimAssumptions c)
  if and held then side (claimConclusion c) else Nothing
  where side (Relation o a b) = (\x y -> holds o (compare x y)) <$> exactValue env a <*> exactValue env b

agrees :: Claim -> [(String, Rational)] -> Bool
agrees c env = case says c env of
  Nothing -> True
  told -> evalLean env (leanStatement c) == told

-- | Random claims with sums and products, their limits of many shapes.
randomClaim :: Seed -> (Claim, Seed)
randomClaim s0 =
  let (a, s1) = term 2 ["n", "m"] s0
      (b, s2) = term 1 ["n", "m"] s1
      (o, s3) = nextInt 6 s2
      (h, s4) = nextInt 3 s3
      assume = [ Relation AtLeast (Var "n") (Num 1) | h == 0 ]
  in (Claim [("n", Naturals), ("m", Integers), ("x", Reals)] assume (Relation (toEnum o) a b), s4)
  where
    pick xs s = let (i, s') = nextInt (length xs) s in (xs !! i, s')
    term :: Int -> [String] -> Seed -> (Term, Seed)
    term d whole s
      | d <= 0 = pick (map Var whole ++ [Var "x", Num 1, Num 2, Num (-1), Num (1 % 3)]) s
      | otherwise =
          let (k, s1) = nextInt 9 s
              two f = let (a, s2) = term (d - 1) whole s1; (b, s3) = term (d - 1) whole s2 in (f a b, s3)
          in case k of
               0 -> two Add
               1 -> two Sub
               2 -> two Div
               3 -> let (a, s2) = term (d - 1) whole s1; (e, s3) = nextInt 5 s2 in (Pow a (fromIntegral e - 2), s3)
               _ -> let (lo, s2) = limit whole s1
                        (hi, s3) = limit whole s2
                        (i, s4) = pick ["k", "j", "n"] s3
                        (body, s5) = term (d - 1) (i : filter (/= i) whole) s4
                        (op, s6) = pick [SumOf, SumOf, ProductOf] s5
                    in (Big op i lo hi body, s6)
    limit whole s =
      let (v, s1) = pick (map Var whole) s
          (w, s2) = pick (map Var whole) s1
      in pick [Num 0, Num 1, Num 3, Num (-2), v, w, Add v (Num 1), Sub v (Num 1), Sub v (Num 3), Sub v w, Sub (Num 2) v, Neg v, Mul (Num 2) v, Sub (Add v (Num 1)) (Num 2), Pow v 2] s2

randomClaims :: Int -> Seed -> [Claim]
randomClaims 0 _ = []
randomClaims n s = let (c, s') = randomClaim s in c : randomClaims (n - 1) s'

grid :: [[(String, Rational)]]
grid = [ [("n", n), ("m", m), ("x", x)] | n <- [0, 1, 4], m <- [-3, 0, 2], x <- [0, 1, -1 % 2] ]

tests :: [(String, Bool)]
tests =
  [ ("the reader knows Lean's natural subtraction", evalLean [("n", 0)] "∀ (n : ℕ), (∑ k ∈ Finset.Icc (0 : ℕ) ((n : ℕ) - (1 : ℕ)), (1 : ℝ)) ≥ (1 : ℝ)" == Just True
      && evalLean [("n", 0)] "∀ (n : ℕ), (∑ k ∈ Finset.Icc (0 : ℤ) ((n : ℤ) - (1 : ℤ)), (1 : ℝ)) ≥ (1 : ℝ)" == Just False
      && evalLean [("n", 0)] "∀ (n : ℕ), ((n : ℝ) - (1 : ℝ)) ≥ (0 : ℝ)" == Just False)
  , ("and its types", evalLean [("m", 1)] "∀ (m : ℤ), (∑ k ∈ Finset.Icc (0 : ℕ) (m : ℕ), (1 : ℝ)) = (2 : ℝ)" == Nothing
      && evalLean [("x", 0)] "∀ (x : ℝ), x ≠ 0 → ((1 : ℝ) / x) = (5 : ℝ)" == Just True
      && evalLean [("x", 0)] "∀ (x : ℝ), ((1 : ℝ) / x) = (0 : ℝ)" == Just True)
  , ("a sum up to n - 1 is empty at n = 0 in Lean, too", fails "forall n : nat. sum(k = 0 .. n - 1, 1) >= 1" [("n", 0)])
  , ("also in a lower limit", fails "forall n : nat. sum(k = n - 3 .. n, 1) <= 3" [("n", 1)] && fails "forall n : nat. prod(k = n - 2 .. n, k) = 0" [("n", 3)])
  , ("and with a limit that uses an outer index", fails "forall n : nat. sum(i = 0 .. n, sum(j = 0 .. i - 1, 1)) >= 1" [("n", 0)])
  , ("and in an assumption", fails "forall n : nat. sum(k = 0 .. n - 1, 1) < 1 => n > 0" [("n", 0)])
  , ("negative limits can be written", fails "forall n : nat. sum(k = -2 .. n, k) >= 0" [("n", 0)] && holdsAt "forall n : nat. sum(k = -n .. n, k) = 0" [("n", 3)])
  , ("and whole-number variables of both signs", fails "forall m : int. sum(k = 0 .. m, 1) = m + 1" [("m", -2)] && holdsAt "forall m : int. m >= 0 => sum(k = 0 .. m, 1) = m + 1" [("m", 4)])
  , ("a condition inside an empty sum is not assumed", fails "forall x : real. sum(k = 1 .. 0, 1/x) + x^2 > 0" [("x", 0)]
      && fails "forall n : nat, x : real. sum(k = 1 .. n, 1/x) + x^2 > 0" [("n", 0), ("x", 0)])
  , ("but is where the sum has terms", holdsAt "forall x : real. sum(k = 1 .. 3, x/x) = 3" [("x", 0)] && "x ≠ 0" `isInfixOf` leanStatement (claimOf "forall x : real. sum(k = 1 .. 3, x/x) = 3"))
  , ("a limit that may be no whole number is not translated", "sorry" `isInfixOf` leanStatement (claimOf "forall q : rat. sum(k = 0 .. q, 1) >= 0")
      && "sorry" `isInfixOf` leanStatement (claimOf "forall n : nat. sum(k = 0 .. n / 2, 1) >= 0"))
  , ("an absolute value inside another can be read by Lean", leanStatement (claimOf "forall x : real. abs(abs(x)) = abs(x)") == "∀ (x : ℝ), |(|x|)| = |x|"
      && not ("||" `isInfixOf` leanStatement (claimOf "forall x : real. abs(abs(abs(x) - 1)) >= abs(sum(k = 1 .. 3, abs(abs(k))))")))
  , ("and e as an argument", leanStatement (claimOf "log(e) = 1") == "0 < Real.exp 1 → (Real.log (Real.exp 1)) = (1 : ℝ)")
  , ("limits without subtraction stay as they were", leanStatement (claimOf "forall n : nat. sum(k = 1 .. n + 1, k) >= 1")
      == "∀ (n : ℕ), (∑ k ∈ Finset.Icc (1 : ℕ) ((n : ℕ) + (1 : ℕ)), (k : ℝ)) ≥ (1 : ℝ)")
  , ("property: a claim and its Lean statement agree at every point", and [ agrees c env | c <- random, env <- grid ])
  , ("and the property is not empty", length told > 10000 && length (filter id told) > 1000 && length (filter not told) > 1000)
  , ("a Lean proof of the old, wrong statement fails the audit", not (null (agreed oldRecord)))
  ]
  where
    random = randomClaims 1500 (mkSeed 41)
    told = mapMaybe (uncurry says) [ (c, env) | c <- random, env <- grid ]
    fails t env = says (claimOf t) env == Just False && evalLean env (leanStatement (claimOf t)) == Just False
    -- Holds in Lean; where the claim says nothing, a hypothesis must fail.
    holdsAt t env = says (claimOf t) env /= Just False && evalLean env (leanStatement (claimOf t)) == Just True
    oldRecord =
      let c = claimOf "forall n : nat. sum(k = 0 .. n - 1, 1) >= 1"
          old = "∀ (n : ℕ), (∑ k ∈ Finset.Icc (0 : ℕ) ((n : ℕ) - (1 : ℕ)), (1 : ℝ)) ≥ (1 : ℝ)"
          ev = G.Event G.Observed G.FormallyVerified (G.Formal "Lean 4" "v4" old "norm_num" standardAxioms) "t"
      in (G.newEntry "C-0001" "test" [] c) { G.entryStatus = G.FormallyVerified, G.entryHistory = [ev], G.entryFormal = G.formalisationOf [ev] }
