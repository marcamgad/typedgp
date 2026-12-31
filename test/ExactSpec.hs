-- | The exact layer: claims, normal forms, intervals and verdicts. The
-- acceptance properties of version 4, phase 1, are the ones marked "property".
module ExactSpec (tests) where

import Data.Either (isLeft)
import Data.Ratio (denominator, (%))

import TypedGP.Config (Config (..), defaultConfig)
import TypedGP.Eval (eval)
import TypedGP.Exact.Check
import TypedGP.Exact.Decide (Point (..), judge)
import TypedGP.Exact.Json
import qualified TypedGP.Exact.Lean as L
import TypedGP.Exact.Textbook (textbookFalse, textbookTrue)
import TypedGP.Exact.Classics (binomial)
import qualified TypedGP.Exact.Classics as C
import qualified TypedGP.Exact.Discover as D
import qualified TypedGP.Exact.Recurrence as R
import AuditSpec (agreed)
import qualified TypedGP.Exact.Registry as G
import qualified TypedGP.Exact.ProofSet as PS
import qualified TypedGP.Exact.Prove as P
import qualified TypedGP.Exact.Univariate as U
import TypedGP.Exact.Search
import TypedGP.Exact.Interval
import TypedGP.Exact.Normal
import TypedGP.Exact.Term
import qualified TypedGP.Expr as E
import TypedGP.Gen.Grow (Method (..), genExpr)
import TypedGP.Random (Seed, mkSeed, nextInt)

-- Random terms ---------------------------------------------------------------------

-- | @rich@ allows functions, π and e; otherwise only rational operations.
randomTerm :: Bool -> Int -> Seed -> (Term, Seed)
randomTerm rich depth s0
  | depth <= 0 || k < 3 = leaf s1
  | otherwise = case k of
      3 -> unaryNode Neg
      4 -> binary Add
      5 -> binary Sub
      6 -> binary Mul
      7 -> binary Div
      8 -> let (a, s2) = randomTerm rich (depth - 1) s1; (e, s3) = nextInt 6 s2 in (Pow a (fromIntegral e - 2), s3)
      _ | rich -> let (f, s2) = nextInt 6 s1; (a, s3) = randomTerm rich (depth - 1) s2 in (Fn (toEnum f) a, s3)
        | otherwise -> binary Add
  where
    (k, s1) = nextInt (if rich then 10 else 9) s0
    unaryNode c = let (a, s2) = randomTerm rich (depth - 1) s1 in (c a, s2)
    binary c = let (a, s2) = randomTerm rich (depth - 1) s1; (b, s3) = randomTerm rich (depth - 1) s2 in (c a b, s3)
    leaf s = let (j, s') = nextInt (if rich then 9 else 7) s in (leaves !! j, s')
    leaves = [Var "x", Var "y", Var "x", Num 2, Num (-3), Num (1 % 2), Num 5, Pi, Euler]

many :: (Seed -> (a, Seed)) -> Int -> Seed -> [a]
many _ 0 _ = []
many g n s = let (a, s') = g s in a : many g (n - 1) s'

terms :: Bool -> Int -> Int -> Int -> [Term]
terms rich depth n seed = many (randomTerm rich depth) n (mkSeed (fromIntegral seed))

rationalPoint :: Seed -> ([(String, Rational)], Seed)
rationalPoint s0 =
  let (a, s1) = nextInt 41 s0
      (b, s2) = nextInt 41 s1
      (c, s3) = nextInt 7 s2
  in ([("x", fromIntegral (a - 20) % fromIntegral (c + 1)), ("y", fromIntegral (b - 20) % 3)], s3)

points :: Int -> Int -> [[(String, Rational)]]
points n seed = many rationalPoint n (mkSeed (fromIntegral seed))

intervalsAt :: [(String, Rational)] -> [(String, Interval)]
intervalsAt env = [ (v, exact r) | (v, r) <- env ]

-- Helpers ---------------------------------------------------------------------------

term :: String -> Term
term = either error id . parseTerm

verdict :: String -> Verdict
verdict = either (Undecided . ("parse: " ++)) id . checkText

proved, refuted, undecided :: Verdict -> Bool
proved v = case v of { Proved _ _ -> True; _ -> False }
refuted v = case v of { Refuted _ _ -> True; _ -> False }
undecided v = case v of { Undecided _ -> True; _ -> False }

-- | Equal wherever both are defined, at a few points.
agreeAt :: Term -> Term -> Bool
agreeAt a b = and [ x == y | env <- points 30 77, Just x <- [exactValue env a], Just y <- [exactValue env b] ]

tests :: [(String, Bool)]
tests =
  -- Reading and writing
  [ ("exact decimals", term "0.1" == Num (1 % 10) && term "2.5e-1" == Num (1 % 4) && term "1e3" == Num 1000)
  , ("precedence", term "-x^2" == Neg (Pow (Var "x") 2) && term "2x y" == Mul (Mul (Num 2) (Var "x")) (Var "y")
                    && term "x^-2" == Pow (Var "x") (-2) && term "1/3" == Num (1 % 3))
  , ("property: every term is read back as written", and [ parseTerm (renderTerm t) == Right (tidy t) | t <- terms True 4 2000 1 ])
  , ("every claim is read back as written", and [ fmap renderClaim (parseClaim (renderClaim c)) == Right (renderClaim c) | Right c <- map parseClaim claims ])
  , ("undeclared and doubly declared variables are refused",
      all (isLeft . parseClaim) ["x = 1", "forall x x : real. x = 1", "forall y : real. y x = 1", "forall x : reals. x = 1"])
  , ("only whole powers", isLeft (parseTerm "x^0.5") && isLeft (parseTerm "x^y") && parseTerm "x^(-3)" == Right (Pow (Var "x") (-3)))
  , ("names of functions, pi and e cannot be variables", all (isLeft . parseClaim) ["forall pi : real. pi = 1", "forall e : real. e = 1", "forall sin : real. sin = 1"])

  -- The search language
  , ("property: a found formula keeps its values exactly", and
      [ eval env e == eval env (toExpr t) | e <- randomExprs, Just t <- [fromExpr e], env <- [[("x", 0.7), ("y", -1.3)], [("x", 2.5), ("y", 0.25)]] ])
  , ("what claims cannot say is refused", fromExpr (E.Tanh (E.Var "x")) == Nothing && fromExpr (E.Pow (E.Var "x") (E.Const 0.5)) == Nothing)

  -- Intervals
  , ("property: an interval holds the exact value", let cases = [ (env, t) | t <- terms False 4 3000 2, env <- take 2 (points 2 (length (renderTerm t))) ]
                                                        checked = [ contains iv v | (env, t) <- cases, Just v <- [exactValue env t], Just iv <- [evalInterval (intervalsAt env) t] ]
                                                    in and checked && length checked * 2 > length cases)
  , ("property: intervals respect identities of the functions", and
      [ maybe False (`contains` 1) (evalInterval at (term "sin(x)^2 + cos(x)^2"))
        && maybe False (`contains` x) (evalInterval at (term "log(exp(x))"))
        && (x <= 0 || maybe False (`contains` x) (evalInterval at (term "exp(log(x))")))
        && (x < 0 || maybe False (`contains` x) (evalInterval at (term "sqrt(x)^2")))
      | env <- points 500 3, let at = intervalsAt env, Just x <- [lookup "x" env] ])
  , ("pi is enclosed tightly", case evalInterval [] Pi of
      Just iv -> width iv < 1.0e-15 && not (contains iv (355 % 113)) && not (contains iv (22 % 7)) && contains iv (3141592653589793 % 1000000000000000)
      Nothing -> False)
  , ("a possible division by zero is not evaluated", evalInterval [("x", Interval (-1) 1)] (term "1/x") == Nothing
      && evalInterval [("x", Interval (-1) 1)] (term "sqrt(x)") == Nothing && evalInterval [("x", Interval 0 1)] (term "log(x)") == Nothing)
  , ("sine and cosine see their peaks", case (evalInterval [("x", Interval 1 2)] (term "sin(x)"), evalInterval [("x", Interval 3 3.3)] (term "cos(x)")) of
      (Just (Interval _ hi), Just (Interval lo _)) -> hi == 1 && lo == -1
      _ -> False)
  , ("rounding goes outward", nextUp 1 > 1 && nextDown 1 < 1 && nextUp 0 > 0 && nextDown 0 < 0 && nextUp (-1) > -1)

  -- Normal forms
  , ("property: squares of sums are recognised", and [ compareTerms (Pow (Add a b) 2) (Add (Add (Pow a 2) (Mul (Num 2) (Mul a b))) (Pow b 2)) == Same
                                                     | (a, b) <- pairs (terms False 2 400 4) ])
  , ("property: near-identities are rejected", and [ compareTerms (Pow (Add a b) 2) (Add (Add (Add (Pow a 2) (Mul (Num 2) (Mul a b))) (Pow b 2)) tiny) /= Same
                                                   | (a, b) <- pairs (terms False 2 400 4) ])
  , ("property: and refuted with exact values where the sides are defined", let found = [ check (claim (Pow (Add a b) 2) (Add (Add (Add (Pow a 2) (Mul (Num 2) (Mul a b))) (Pow b 2)) tiny))
                                                                                      | (a, b) <- pairs (terms False 2 200 5) ]
                                                                        in all (not . proved) found && length (filter refuted found) * 10 >= 9 * length found)
  , ("property: whatever is proved equal agrees everywhere", and [ agreeAt a b | (a, b) <- pairs (terms False 3 2000 6), compareTerms a b == Same ])
  , ("property: functions included", and [ compareTerms (Mul a b) (Mul b a) == Same && compareTerms (Div a b) (Mul a (Pow b (-1))) == Same | (a, b) <- pairs (terms True 3 400 7), defined a, defined b, compareTerms b (Num 0) /= Same ])
  , ("property: a constant difference is exact", and [ maybe True (== k) (fmap negate (exactValue env b) >>= \nb -> fmap (+ nb) (exactValue env a))
                                                    | (a, b) <- pairs (terms False 3 2000 8), Differ k <- [compareTerms a b], env <- points 10 9 ])
  , ("atoms that differ are not called equal", compareTerms (term "log(x y)") (term "log(x) + log(y)") == NotShown
                                               && compareTerms (term "sin(x)") (term "sin(y)") == NotShown)
  , ("a too large problem is given up, not guessed", compareTerms (term "(x + y + 1)^60 * (x - y + 2)^60") (term "1") == TooLarge)
  , ("conditions are collected", conditionsOf (term "sqrt(x) / log(y) + 1/(x - 1)") ==
      [NonNegative (Var "x"), Positive (Var "y"), NonZero (Fn Log (Var "y")), NonZero (Sub (Var "x") (Num 1))])
  , ("a power is nonzero when its base is", conditionsOf (term "1/(x - 1)^2 + x^-3") == [NonZero (Sub (Var "x") (Num 1)), NonZero (Var "x")])

  -- Verdicts
  , ("textbook identities are proved", all (proved . verdict)
      [ "forall x : real. (x^2 - 1)/(x - 1) = x + 1", "forall x : real. sin(x)^2 + cos(x)^2 = 1"
      , "forall a b : real. (a + b)^3 = a^3 + 3 a^2 b + 3 a b^2 + b^3", "forall x : real. sin(-x) = -sin(x)"
      , "forall x : real. abs(x)^2 = x^2", "forall x : real. x >= 0 => sqrt(x)^2 = x", "forall a b : real. a/b + 1 = (a + b)/b"
      , "forall n : nat. n (n + 1) / 2 + (n + 1) = (n + 1)(n + 2)/2", "forall x : real. cos(x)^4 - sin(x)^4 = cos(x)^2 - sin(x)^2"
      , "0.1 + 0.2 = 0.3", "pi < 355/113", "exp(pi) > 23", "22/7 > pi", "sqrt(2)^2 = 2" ])
  , ("false ones are refuted", all (refuted . verdict)
      [ "forall x : real. (x + 1)^2 = x^2 + 1", "forall x : real. x^2 >= x", "forall x : real. sqrt(x^2) = x"
      , "forall a b : real. (a + b)^2 = a^2 + 2 a b + b^2 + 10^-30", "pi < 3.1415926", "forall x : real. x > 0 => log(x) < x - 2"
      , "forall n : int. n^2 /= 4", "1/3 = 0.333333333333" ])
  , ("what cannot be decided is said to be undecided", all (undecided . verdict)
      [ "forall n : nat. n^2 >= n", "forall x y : real. x > 0, y > 0 => log(x y) = log(x) + log(y)", "sqrt(8) = 2 sqrt(2)" ])
  , ("conditions that the assumptions give are not listed", verdict "forall x : real. x /= 1 => (x^2 - 1)/(x - 1) = x + 1" == Proved "normal form" []
      && verdict "forall x : real. x > 0 => log(x) / log(x) = 1" == Proved "normal form" [NonZero (Fn Log (Var "x"))]
      && verdict "forall x : real. x > 1 => log(x) / log(x) = 1" == Proved "normal form" [])
  , ("other conditions are", verdict "forall x : real. (x^2 - 1)/(x - 1) = x + 1" == Proved "normal form" [NonZero (Sub (Var "x") (Num 1))])
  , ("a counterexample respects the assumptions and the types", case verdict "forall n : nat. n >= 3 => n^2 < 4 n" of
      Refuted _ [("n", r)] -> r >= 3 && r == fromIntegral (round r :: Integer)
      _ -> False)
  , ("false assumptions prove nothing", case verdict "1 > 2 => pi = 3" of { Undecided why -> "says nothing" `isIn` why; _ -> False })
  , ("verdicts are written", all (not . null . renderVerdict . verdict) claims)

  -- The counterexample search
  , ("a root written nowhere in the claim is found exactly", witness "forall x y : real. (3 x - 7)^2 (1 + y^2) >= 10^-9" == Just [("x", 7 % 3), ("y", 0)])
  , ("a threshold far out is found", fmap (map snd) (witness "forall n : nat. n > 10 => n^2 < 123456789 n") == Just [123456789])
  , ("a counterexample is simplified", witness "forall n : nat. n >= 3 => n^2 < 4 n" == Just [("n", 4)]
                                       && witness "forall x : real. x^2 >= x" == Just [("x", 1 % 2)])
  , ("property: every counterexample satisfies the assumptions and the types", and
      [ judge c env /= Inadmissible && all (\(v, r) -> maybe False (`fitsType` r) (lookup v (claimVariables c))) env
      | Right c <- map parseClaim falseClaims, Just (env, _) <- [reportWitness (search 3000 1 c)] ])
  , ("false claims in the tests are all refuted", all (\t -> either (const False) (\c -> reportWitness (search 3000 1 c) /= Nothing) (parseClaim t)) falseClaims)
  , ("property: true claims are never refuted", and [ reportWitness (search 3000 sd c) == Nothing | Right c <- map parseClaim trueClaims, sd <- [1, 2] ])
  , ("a search depends only on its seed", let c = either error id (parseClaim "forall x y : real. x > 0 => x y <= x^2 + y^2") in search 500 7 c == search 500 7 c && search 500 7 c /= search 500 8 c)
  , ("values tried have the declared type", and [ all (\(v, r) -> maybe False (`fitsType` r) (lookup v vs)) p
      | let c = either error id (parseClaim "forall n : nat, k : int, x : real. n > 2, k < -1 => n + k + x = 7/3"), let vs = claimVariables c
      , (_, p) <- take 3000 (candidates 3 c) ])
  , ("random values are moved inside stated bounds", let c = either error id (parseClaim "forall x y : real. x >= 0, y > 5 => x + y > 5")
                                                         r = search 3000 1 c
                                                     in reportAdmissible r * 10 >= 8 * reportTried r && reportWitness r == Nothing)
  , ("undecided claims say what was tried", case verdict "forall x : real. exp(x) >= 1 + x" of
      Undecided why -> "held at" `isIn` why
      _ -> False)

  -- JSON
  , ("JSON is read back as written", and [ parseJson (renderJson j) == Right j | j <- jsons ])
  , ("bad JSON is refused", all (isLeft . parseJson) ["{", "[1,]", "{\"a\" 1}", "\"open", "[1] x"])

  -- The registry
  , ("a new entry is observed, with every symbol defined", let e = entryFor "forall x : real. x > 0 => log(x) <= x - 1"
                                                           in G.entryStatus e == G.Observed && map fst (G.entrySymbols e) == ["x", "log"])
  , ("investigation sets the status the evidence gives", map (G.entryStatus . investigated)
      [ "forall x : real. sqrt(x^2) = x", "forall x : real. exp(x) >= 1 + x", "forall x : real. (x^2 - 1)/(x - 1) = x + 1"
      , "forall a b : real. (a + b)^2 = a^2 + 2 a b + b^2", "pi < 3", "forall x : real. x > 0, x < 0 => x = 1" ]
      == [G.Refuted, G.Conjectured, G.ConditionallyProved, G.Derived, G.Refuted, G.Observed])
  , ("property: investigated entries pass the audit", all (null . G.audit . investigated) (trueClaims ++ falseClaims))
  , ("a status set by hand fails the audit", and [ not (null (G.audit e { G.entryStatus = st })) | t <- trueClaims, let e = investigated t, st <- [minBound .. maxBound], st /= G.entryStatus e ])
  , ("formally verified cannot be reached yet", all (\t -> not (null (G.audit (investigated t) { G.entryStatus = G.FormallyVerified }))) trueClaims)
  , ("a forged counterexample fails the audit", let e = investigated "forall x : real. exp(x) >= 1 + x"
                                                    forged = e { G.entryStatus = G.Refuted, G.entryHistory = G.entryHistory e ++ [G.Event G.Conjectured G.Refuted (G.Counterexample [("x", 1)] "forged" 0 0 "") ""] }
                                                in not (null (G.audit forged)))
  , ("a proof cannot follow a refutation, nor a refutation a proof",
      isLeft (G.advance G.Refuted (G.Proof "x" [])) && isLeft (G.advance G.Derived (G.Counterexample [] "x" 0 0 ""))
      && G.advance G.Conjectured (G.Searched 1 1 1 1 1) == Right G.Conjectured && G.advance G.Observed (G.Searched 1 1 1 0 0) == Right G.Observed)
  , ("investigating twice keeps the whole history", let c = either error id (parseClaim "forall x : real. exp(x) >= 1 + x")
                                                        e = G.investigate 100 2 c (G.investigate 100 1 c (G.newEntry "C-0001" "test" [] c))
                                                    in length (G.entryHistory e) == 2 && null (G.audit e))
  , ("the registry is read back from its file unchanged", let es = map investigated (trueClaims ++ falseClaims)
                                                          in (parseJson (renderJson (G.registryToJson es)) >>= G.registryFromJson) == Right es)
  , ("identifiers are numbered and must be unique", let e = investigated "pi < 4"
                                                    in G.nextId [e { G.entryId = "C-0007" }] == "C-0008" && G.nextId [] == "C-0001"
                                                       && not (null (G.auditRegistry [e, e])))

  -- Lean: what can be tested without Lean
  , ("a claim becomes a Lean theorem with its conditions as hypotheses",
      L.leanStatement (claimOf "forall x : real. (x^2 - 1)/(x - 1) = x + 1") == "∀ (x : ℝ), (x - (1 : ℝ)) ≠ 0 → (((x ^ 2) - (1 : ℝ)) / (x - (1 : ℝ))) = (x + (1 : ℝ))")
  , ("natural numbers are cast to the reals", L.leanStatement (claimOf "forall n : nat. n - 1 >= 0 - 1") == "∀ (n : ℕ), ((n : ℝ) - (1 : ℝ)) ≥ ((0 : ℝ) - (1 : ℝ))")
  , ("functions, constants and fractions", L.leanStatement (claimOf "forall x : real. x > 0 => log(x) + abs(sin(x)) + sqrt(x) + x^-1 < pi + e + 1/3")
      == "∀ (x : ℝ), x > (0 : ℝ) → 0 < x → 0 ≤ x → x ≠ 0 → ((((Real.log x) + |(Real.sin x)|) + (Real.sqrt x)) + (x ^ (-1 : ℤ))) < ((Real.pi + Real.exp 1) + ((1 : ℝ) / 3))")
  , ("conditions of the assumptions come first", L.leanStatement (claimOf "forall x y : real. 1/x > 0 => y = y") == "∀ (x : ℝ) (y : ℝ), x ≠ 0 → ((1 : ℝ) / x) > (0 : ℝ) → y = y")
  , ("a name Lean reserves is quoted", L.leanStatement (claimOf "forall at : real. at = at") == "∀ («at» : ℝ), «at» = «at»")
  , ("every claim of the acceptance set is translated, with balanced brackets", length textbookTrue == 50 && length textbookFalse == 50
      && and [ balanced (L.leanStatement (claimOf t)) | t <- textbookTrue ++ textbookFalse ])
  , ("property: the acceptance set agrees with TypedGP's own checks", all (not . refutedBySearch) textbookTrue && all refutedBySearch textbookFalse)
  , ("a file has one theorem per claim and tactic, at known lines", let file = L.buildFile [("a", claimOf "forall x : real. x = x"), ("b", claimOf "1 = 1")] L.tactics
                                                                        ls = lines (L.fileText file)
                                                                    in length (L.fileAttempts file) == 2 * length L.tactics
                                                                       && and [ take 8 (ls !! (lo - 1)) == "theorem " && hi >= lo | a <- L.fileAttempts file, let (lo, hi) = L.attemptLines a ]
                                                                       && length (filter ((== "#print axioms") . take 13) ls) == 2 * length L.tactics)
  , ("Lean's messages decide which attempts succeeded", case L.fileAttempts leanFile of
      [a1, a2, a3] ->
        let msg sev line text = "{\"severity\":\"" ++ sev ++ "\",\"pos\":{\"line\":" ++ show (line :: Int) ++ ",\"column\":0},\"data\":\"" ++ text ++ "\"}"
            out = unlines [ msg "error" (fst (L.attemptLines a1) + 1) "linarith failed"
                          , msg "information" 99 ("'" ++ L.attemptTheorem a2 ++ "' depends on axioms: [propext, Classical.choice, Quot.sound]")
                          , msg "information" 99 ("'" ++ L.attemptTheorem a3 ++ "' depends on axioms: [propext, sorryAx]") ]
        in map L.outcomeProved (L.judgeFile leanFile (L.parseMessages out)) == [False, True, False]
      _ -> False)
  , ("a Lean proof is the only way to formally verified", G.advance G.Derived (G.Formal "" "" "" "ring" []) == Right G.FormallyVerified
      && G.advance G.Conjectured (G.Formal "" "" "" "ring" []) == Right G.FormallyVerified && isLeft (G.advance G.Refuted (G.Formal "" "" "" "ring" [])))
  , ("the audit checks a Lean proof's statement, axioms and tactic", let c = claimOf "forall a b : real. (a + b)^2 = a^2 + 2 a b + b^2"
                                                                         e = G.investigate 100 1 c (G.newEntry "C-0001" "test" [] c)
                                                                         withLean ev = e { G.entryStatus = G.FormallyVerified, G.entryFormal = G.formalisationOf (G.entryHistory e ++ [G.Event G.Derived G.FormallyVerified ev ""])
                                                                                         , G.entryHistory = G.entryHistory e ++ [G.Event G.Derived G.FormallyVerified ev ""] }
                                                                     in null (agreed (withLean (G.Formal "Lean" "m" (L.leanStatement c) "ring" L.standardAxioms)))
                                                                        && not (null (agreed (withLean (G.Formal "Lean" "m" "∀ (a : ℝ), a = a" "ring" []))))
                                                                        && not (null (agreed (withLean (G.Formal "Lean" "m" (L.leanStatement c) "ring" ["sorryAx"]))))
                                                                        && not (null (agreed (withLean (G.Formal "Lean" "m" (L.leanStatement c) "omega" [])))))
  , ("a Lean proof survives the registry file", let c = claimOf "1 = 1"
                                                    e0 = G.newEntry "C-0001" "test" [] c
                                                    ev = G.Event G.Observed G.FormallyVerified (G.Formal "Lean 4" "v4" (L.leanStatement c) "norm_num" ["propext"]) "t"
                                                    e = e0 { G.entryStatus = G.FormallyVerified, G.entryHistory = [ev], G.entryFormal = G.formalisationOf [ev] }
                                                in (parseJson (renderJson (G.registryToJson [e])) >>= G.registryFromJson) == Right [e] && null (agreed e))
  -- Phase 4: recurrences, on the development set and hand-made sequences only;
  -- the held-out classics are never run by the tests.
  , ("a constant-coefficient recurrence is found with its closed form",
      case R.guess R.defaultUnknowns (map fromInteger (take 60 linear23)) of
        g -> fmap R.recPolynomials (R.guessFound g) == Just [[-3], [-2], [1]]
               && fmap R.renderClosedForm (R.guessClosed g) == Just "1/2 3^n + 1/2 (-1)^n")
  , ("a first-order recurrence gives a product of rising factorials",
      case R.guess R.defaultUnknowns [ fromInteger (binomial (2 * n + 1) n) | n <- [0 .. 59] ] of
        g -> fmap R.renderRecurrence (R.guessFound g) == Just "(n + 2) a(n+1) - (4n + 6) a(n) = 0"
               && fmap R.renderClosedForm (R.guessClosed g) == Just "4^n (3/2)_n / (2)_n")
  , ("rational terms are allowed", case R.guess R.defaultUnknowns [ 1 % (n + 1) | n <- [0 .. 59] ] of
        g -> fmap R.recOrder (R.guessFound g) == Just 1)
  , ("every development sequence gets the right answer", and
      [ maybe False (\r -> R.holdsOn r xs) found == C.seqHolonomic sq && (found == Nothing) == not (C.seqHolonomic sq)
      | sq <- C.development, let xs = take 100 (C.seqTerms sq), let found = R.guessFound (R.guess R.defaultUnknowns xs) ])
  , ("a found recurrence is checked on equations not used to find it",
      case R.guess R.defaultUnknowns (map fromInteger (take 60 linear23)) of
        g -> R.guessChecked g >= R.checkedAtLeast && R.guessFitted g + R.guessChecked g + 2 == 60)
  , ("one wrong term at the end stops a recurrence", let xs = map fromInteger (take 59 linear23) ++ [1]
                                                    in R.guessFound (R.guess 6 xs) == Nothing)
  , ("too few terms: no shape is tried", R.guessShapes (R.guess R.defaultUnknowns [1, 2, 3, 4, 5]) == 0)
  , ("rational roots with multiplicity", fmap (map fst) (R.rationalRoots [2, -3, 0, 1]) `elem` map Just [[1, -2], [-2, 1]]
                                         && lookup 1 (maybe [] id (R.rationalRoots [2, -3, 0, 1])) == Just 2)
  , ("the closed form is the sequence", and [ R.closedFormValue (R.Exponential [(1, 2, 3)]) n == Just (fromInteger (n * n * 3 ^ n)) | n <- [0 .. 20] ])
  -- Phase 4: the identity and inequality search, at a small size.
  , ("the smallest expressions", head' (D.expressions 3) == [Var "x", Num 0, Num 1, Num 2])
  , ("no value for a constant beyond the range of doubles", all (\q -> D.evalDouble 1 (Num q) == Nothing) [10 ^ (400 :: Int), negate (10 ^ (400 :: Int))] && D.evalDouble 1 (Num (1 % 10 ^ (400 :: Int))) == Just 0)
  , ("no value outside the domain", D.evalDouble (-1) (Fn Log (Var "x")) == Nothing && D.evalDouble 4 (Fn Sqrt (Var "x")) == Just 2)
  , ("every candidate's fate is consistent with the exact layer", and
      [ case D.candFate cand of
          D.FalseClaim _ -> isRefuted (fst (checkWith 300 1 (D.candClaim cand)))
          D.Trivial _ -> isProved (fst (checkWith 300 1 (D.candClaim cand)))
          D.Survivor -> not (isRefuted (fst (checkWith 300 1 (D.candClaim cand))))
          _ -> True
      | cand <- smallDiscovery ])
  , ("survivors are not repeated", let ss = [ D.candClaim c | c <- smallDiscovery, D.candFate c == D.Survivor ] in length ss == length (nubClaims ss))
  , ("not every judged candidate is kept",
      any (\c -> D.candFate c /= D.Survivor && D.candFate c /= D.DomainArtefact) smallDiscovery)
  -- Phase 5: sums and products, the exact decision in one variable, the
  -- certificates and the proof search, on the development claims and
  -- hand-made cases only; the fixed set of 100 is never run by the tests.
  , ("a sum reads, prints and reads back", let t = "forall n : nat. sum(k = 1 .. n, k^2) <= prod(j = 1 .. n, 2 j)"
                                            in fmap (fmap renderClaim . parseClaim . renderClaim) (parseClaim t) == Right (fmap renderClaim (parseClaim t)))
  , ("sums and products have exact values", exactValue [] (sumOf 1 4 (Pow (Var "k") 2)) == Just 30
                                             && exactValue [] (Big ProductOf "k" (Num 1) (Num 0) (Var "k")) == Just 1
                                             && exactValue [] (Big SumOf "k" (Num 3) (Num 1) (Var "k")) == Just 0)
  , ("the index of a sum is bound", termVariables (Big SumOf "k" (Num 1) (Var "n") (Mul (Var "k") (Var "x"))) == ["n", "x"])
  , ("substitution leaves the index alone", substitute [("k", 5)] (sumOf 1 3 (Var "k")) == sumOf 1 3 (Var "k"))
  , ("a sum with symbolic bounds is an atom of the normal form",
      compareTerms (Add (Big SumOf "k" (Num 1) (Var "n") (Var "k")) (Num 1)) (Add (Num 1) (Big SumOf "j" (Num 1) (Var "n") (Var "j"))) == Same)
  , ("one variable, decided exactly", U.decideUnivariate "x" Reals [] (rel Greater "x^2 - x + 1" "0") == U.Holds
                                       && isFails (U.decideUnivariate "x" Reals [] (rel AtLeast "x^2 - 2" "0"))
                                       && isFails (U.decideUnivariate "x" Reals [] (rel Unequal "x^2" "2"))
                                       && U.decideUnivariate "x" Reals [rel AtLeast "x" "0", rel AtMost "x" "1"] (rel AtMost "x (1 - x)" "1/4") == U.Holds
                                       && U.decideUnivariate "n" Naturals [] (rel AtLeast "n^2 - 3 n + 2" "0") == U.Holds
                                       && isFails (U.decideUnivariate "n" Integers [] (rel Greater "n^2 - 3 n + 2" "0")))
  , ("a root between rationals counts", isFails (U.decideUnivariate "x" Reals [] (rel Greater "(x^2 - 2)^2" "0")))
  , ("the simplex method", P.feasible [[1, 1]] [2] && not (P.feasible [[1]] [-1]) && P.feasible [[1, -1], [0, 1]] [0, 3]
                           && not (P.feasible [[1, 1], [1, 1]] [1, 2]))
  , ("a rational closed form is fitted", P.fitRational [ (m, fromInteger (m * (m + 1)) / 2) | m <- [0 .. 20] ] == Just ([0, 1 / 2, 1 / 2], [1])
                                          && P.fitRational [ (m, 1 / fromInteger (m + 1)) | m <- [0 .. 20] ] /= Nothing
                                          && P.fitRational [ (m, 2 ^ m) | m <- [0 .. 20] ] == Nothing)
  , ("every development claim is proved", all (isJustProof . P.derive . claimOf) PS.proofDevelopment)
  , ("no false development claim is proved", not (any (isJustProof . P.derive . claimOf) PS.proofDevelopmentFalse))
  , ("hand-made false claims are not proved", not (any (isJustProof . P.derive . claimOf)
      [ "forall n : nat. sum(k = 1 .. n, k) = n^2", "forall n : nat. prod(k = 1 .. n, 2) >= 2 n", "forall x : real. abs(x) <= x"
      , "forall n : nat. n >= 1 => sum(k = 1 .. n, 1 / k) <= 2", "forall x y : real. x y <= (x^2 + y^2) / 3" ]))
  , ("hand-made true claims are proved", all (isJustProof . P.derive . claimOf)
      [ "forall n : nat. sum(k = 0 .. n, 4 k) = 2 n (n + 1)", "forall x : real. abs(x + 1) <= abs(x) + 1"
      , "forall n : nat. n >= 1 => prod(k = 1 .. n, 3) >= n + 2", "forall x : real. x^2 + 2 > 2 x" ])
  ]
  where
    linear23 :: [Integer]
    linear23 = let go a b = a : go b (2 * b + 3 * a) in go 1 1
    head' (l : _) = l
    head' [] = []
    sumOf a b body = Big SumOf "k" (Num a) (Num b) body
    rel o a b = Relation o (either error id (parseTerm a)) (either error id (parseTerm b))
    isFails d = case d of { U.Fails _ -> True; _ -> False }
    isJustProof = maybe False (const True)
    smallDiscovery = D.discover D.defaultDiscover { D.dcIdentitySize = 3, D.dcInequalitySize = 4, D.dcBudget = 300 }
    isRefuted v = case v of { Refuted _ _ -> True; _ -> False }
    isProved v = case v of { Proved _ _ -> True; _ -> False }
    nubClaims = foldr (\c acc -> if c `elem` acc then acc else c : acc) []
    claimOf t = either error id (parseClaim t)
    leanFile = L.buildFile [("a", claimOf "forall x : real. x = x")] (take 3 L.tactics)
    refutedBySearch t = case fst (checkWith 3000 1 (claimOf t)) of { Refuted _ _ -> True; _ -> False }
    balanced str = go (0 :: Int) str where
      go n [] = n == 0
      go n (ch : rest) | ch == '(' = go (n + 1) rest
                       | ch == ')' = n > 0 && go (n - 1) rest
                       | otherwise = go n rest
    witness t = either (const Nothing) (fmap fst . reportWitness . search 3000 1) (parseClaim t)
    fitsType d r = case d of
      Naturals -> denominator r == 1 && r >= 0
      Integers -> denominator r == 1
      _ -> True
    isIn needle hay = any (\k -> take (length needle) (drop k hay) == needle) [0 .. length hay]
    entryFor t = G.newEntry "C-0001" "test" [] (either error id (parseClaim t))
    investigated t = let c = either error id (parseClaim t) in G.investigate 1000 1 c (G.newEntry "C-0001" "test" [] c)
    falseClaims =
      [ "forall x : real. (x - 1)(x - 1.000001) >= 0", "forall x y : real. x^2 + y^2 >= 2.0000001 x y"
      , "forall x : real. exp(x) >= 1 + x + 0.50001 x^2", "forall x : real. x > 0 => sin(x) <= x - 0.1667 x^3"
      , "forall n : int. n^2 /= 49", "forall a b : rat. a < b => a^2 < b^2", "forall n : nat. n^3 < 1000 n^2 + 5"
      , "forall x : real. x /= 0 => x + 1/x >= 2", "forall x : real. sqrt(x^2) = x", "forall x y : real. x > y => 1/x < 1/y" ]
    trueClaims =
      [ "forall x y : real. x >= 0, y >= 0 => (x + y)/2 >= sqrt(x y)", "forall x : real. exp(x) >= 1 + x"
      , "forall x : real. abs(sin(x)) <= abs(x)", "forall x : real. sin(x)^2 + cos(x)^2 <= 1"
      , "forall x : real. x > 0 => log(x) <= x - 1", "forall x : real. x > 0 => x + 1/x >= 2"
      , "forall n : nat. n^2 >= n", "forall a b : real. a^2 + b^2 >= 2 a b", "forall x : real. cos(x) >= 1 - x^2/2"
      , "forall a b c : real. a <= b, b <= c => a <= c" ]
    jsons = [ JNull, JBool True, JInt (-12345678901234567890), JStr "quote \" slash \\ newline \n tab \t \1 unicode \233"
            , JArr [], JObj [], JArr [JInt 1, JStr "a", JArr [JObj [("k", JNull)]]]
            , JObj [("a", JObj [("b", JArr [JBool False, JInt 0])]), ("c d", JStr "")] ]
    tiny = Num (1 % (10 ^ (30 :: Integer)))
    -- Terms that divide by zero have no value, and nothing is proved about them.
    defined t = compareTerms t t == Same
    pairs (a : b : rest) = (a, b) : pairs rest
    pairs _ = []
    claim a b = Claim [("x", Reals), ("y", Reals)] [] (Relation Equal a b)
    claims = [ "forall x y : real, n : nat. x > 0, n /= 2 => x^n * y = y x^n", "pi < 22/7", "forall x : rat. x = x"
             , "forall a b : int. a <= b, b < a + 1 => abs(a - b) = 0" ]
    randomExprs = many (genExpr defaultConfig { cfgVariables = ["x", "y"] } Grow 5) 400 (mkSeed 11)
