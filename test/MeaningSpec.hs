-- | A claim speaks only of values at which its assumptions hold and both sides
-- are defined. So a proof is worth nothing where there are no such values, and
-- must name what it rests on where some values are left out or a convention is
-- used. These tests ask that of all three ways to a proof: @--check@,
-- @--prove@ and @--lean@ (as if Lean had proved every statement put to it,
-- which it may, since its functions have a value everywhere).
module MeaningSpec (tests) where

import Data.List (isInfixOf, isPrefixOf)
import Data.Ratio (denominator, numerator, (%))

import LeanSpec (grid, randomClaims)
import TypedGP.Exact.Check (check, renderVerdict)
import qualified TypedGP.Exact.ProofSet as PS
import qualified TypedGP.Exact.Lean as L
import qualified TypedGP.Exact.Registry as G
import TypedGP.Exact.Standing
import TypedGP.Exact.Decide (conditionHolds, holds)
import TypedGP.Exact.Normal (Condition (..))
import TypedGP.Exact.Term
import TypedGP.Random (mkSeed)

claimOf :: String -> Claim
claimOf t = either (error . ((t ++ ": ") ++)) id (parseClaim t)

checks, proves, leans :: String -> String
checks = unlines . renderVerdict . check . claimOf
proves = unlines . renderAnswer . prove . claimOf
leans = unlines . renderLean True . claimOf

ways :: String -> [String]
ways t = [checks t, proves t, leans t]

-- | Called proved with nothing added.
plain :: String -> Bool
plain said = "Proved" `isPrefixOf` said && not (any (`isInfixOf` said) ["wherever", "warning"])

proved :: String -> Bool
proved = ("Proved" `isPrefixOf`)

-- | No way calls it proved, and Lean's proof is said to show nothing.
nothing :: String -> Bool
nothing t = not (any proved (ways t)) && "says nothing" `isInfixOf` leans t

-- | No way calls it proved without a warning, and the warning says this.
warned :: String -> String -> Bool
warned word t = not (any plain (ways t)) && proved (leans t) && all (\s -> not (proved s) || word `isInfixOf` s) (ways t)

-- | A true claim that rests on nothing: some way here still says so plainly.
unmarked :: String -> Bool
unmarked t = plain (leans t) && any plain [checks t, proves t]

tests :: [(String, Bool)]
tests =
  -- Lean's functions have values where TypedGP's have none. One test for each.
  [ ("Lean's 1/0 = 0", nothing "forall x : real. x = 0 => 1/x = 0")
  , ("Lean's 0^-1 = 0", nothing "forall x : real. x = 0 => x^-1 = 0")
  , ("Lean's log(0) = 0", nothing "forall x : real. x = 0 => log(x) = 0")
  , ("Lean's log(-x) = log(x)", nothing "forall x : real. x < 0 => log(x) = log(-x)")
  , ("Lean's sqrt(-x) = 0", nothing "forall x : real. x < 0 => sqrt(x) = 0")
  , ("Lean's zeta(1)", nothing "forall x : real. x = 1 => zeta(x) = zeta(x)")
  , ("Lean's 1/0 inside a sum", nothing "forall n : nat. sum(k = 0 .. n, 1/k) = sum(k = 1 .. n, 1/k)")
  , ("Lean's 1/0 inside a product", nothing "forall n : nat. prod(k = 0 .. n, 1/k) = 0")
  , ("Lean's 0^-1 inside a sum", nothing "forall n : nat. sum(k = 0 .. n, k^-1) = sum(k = 1 .. n, k^-1)")
  , ("Lean's log(0) inside a sum", nothing "forall n : nat. sum(k = 0 .. n, log(k)) = sum(k = 1 .. n, log(k))")
  , ("Lean's sqrt(-x) inside a sum", nothing "forall n : nat. sum(k = -1 .. n, sqrt(k)) = sum(k = 0 .. n, sqrt(k))")
  , ("Lean's zeta(1) inside a sum", nothing "forall n : nat. sum(k = 1 .. n + 1, zeta(k)) = sum(k = 1 .. n + 1, zeta(k))")
  , ("Lean's natural 0 - 1 = 0", "False" `isPrefixOf` checks "forall n : nat. n < 1 => n - 1 = 0")
  , ("Lean's natural 1 / 2 = 0", "False" `isPrefixOf` checks "forall n : nat. n = 1 => n / 2 = 0")
  , ("a limit that is no whole number", nothing "forall x : real. x = 1/2 => sum(k = 0 .. x, 1) = sum(k = 0 .. x, 1)")
  -- The same where some values remain.
  , ("a divisor that can be 0 is named", warned "x /= 0" "forall x : real. x * (1/x) = x/x")
  , ("a power's base", warned "x /= 0" "forall x : real. 2 x^-1 = x^-1 + x^-1")
  , ("a logarithm's argument", warned "x > 0" "forall x : real. 2 log(x) = log(x) + log(x)")
  , ("a root's argument", warned "x >= 0" "forall x : real. sqrt(x)^2 = x")
  , ("zeta's argument", warned "x - 1 /= 0" "forall x : real. 2 zeta(x) = zeta(x) + zeta(x)")
  , ("a divisor inside a sum", warned "for every k" "forall n : nat, m : int. 2 sum(k = m .. n, 1/k) = sum(k = m .. n, 1/k) + sum(k = m .. n, 1/k)")
  , ("and inside two", warned "for every k" "forall n : nat, m : int. 2 sum(k = m .. n, sum(j = 1 .. 2, 1/(k j))) = sum(k = m .. n, sum(j = 1 .. 2, 2/(k j)))")
  , ("a real limit", warned "whole number" "forall x : real. sum(k = 0 .. x, 2 k) = sum(k = 0 .. x, 2 k)")
  -- Sums that are never defined.
  , ("an identity of sums that are never defined (F4)", nothing "forall n : nat. 2 * sum(k = 0 .. n, 1/k) = sum(k = 0 .. n, 1/k) + sum(k = 0 .. n, 1/k)")
  , ("also without variables", nothing "sum(k = 0 .. 3, 1/k) = sum(k = 0 .. 3, 1/k)")
  , ("also a long one", nothing "sum(k = 0 .. 1000000, 1/k) = sum(k = 0 .. 1000000, 1/k)")
  , ("also when multiplied by 0", nothing "forall n : nat. 0 * sum(k = 0 .. n, 1/k) = 0")
  , ("also in an assumption", nothing "forall n : nat. sum(k = 0 .. n, 1/k) > 0 => n + 1 > n")
  , ("sides defined at different values", nothing "forall x : real. log(x) - log(x) = log(-x) - log(-x)")
  -- Sums without terms: 0 by convention, 1 for a product.
  , ("an empty sum is named", warned "no term" "sum(k = 3 .. 1, k) = 0")
  , ("an empty product", warned "no term" "prod(k = 3 .. 1, k) = 1")
  , ("a sum that may be empty", warned "no term" "forall n : nat. sum(k = 1 .. n, k) = n (n + 1) / 2")
  , ("a sum that is empty at n = 0 only", warned "no term" "forall n : nat. sum(k = 0 .. n - 1, 1) = n")
  , ("one inside another", warned "no term" "forall n : nat. sum(i = 0 .. n, sum(j = 1 .. i, 0)) = 0")
  , ("one in an assumption", warned "no term" "forall n : nat. sum(k = 1 .. n, 1) >= 0 => n + 1 > n")
  -- Assumptions that can never be true.
  , ("impossible: two bounds (F4)", nothing "forall x : real. x > 1, x < 0 => x^2 < 0")
  , ("impossible: a negative natural", nothing "forall n : nat. n < 0 => n = n")
  , ("impossible: no whole number between", nothing "forall n : int. n > 0, n < 1 => n = n")
  , ("impossible: a square below 0", nothing "forall x y : real. x^2 + y^2 < 0 => x = x")
  , ("impossible: no rational root", nothing "forall x : rat. x^2 = 2 => x = x")
  , ("impossible: outside the domain", nothing "forall x : real. x < 0, log(x) > 0 => x = x")
  , ("impossible: false without variables", nothing "1 = 2 => 1 = 1" && nothing "forall x : real. 1 = 2 => x = x")
  , ("impossible: the domain and the assumptions together", nothing "forall x : real. x < 0 => sqrt(x) = sqrt(x)")
  -- What rests on nothing stays proved: refusing everything would pass the above.
  , ("a plain identity stays plain", unmarked "forall x y : real. (x + y)^2 = x^2 + 2 x y + y^2")
  , ("a sum that always has terms", unmarked "forall n : nat. sum(k = 0 .. n, k) = n (n + 1) / 2")
  , ("a divisor in a sum that is never 0", unmarked "forall n : nat. n >= 1 => sum(k = 1 .. n, 1/(k (k + 1))) = n/(n + 1)")
  , ("a divisor with two variables", unmarked "forall m n : nat. sum(k = 0 .. n, 1/(k + m + 1)) = sum(k = 0 .. n, 1/(k + m + 1))")
  , ("an index with the name of a variable", unmarked "forall k : nat. sum(k = 0 .. k, 1/(k + 1)) = sum(j = 0 .. k, 1/(j + 1))")
  , ("assumptions met only at an irrational number", unmarked "forall x : real. x^2 = 2 => x^4 >= 4")
  , ("assumptions that give a value", unmarked "forall x y : real. x = pi, y = 3 x => (x + y)^2 = x^2 + 2 x y + y^2")
  , ("assumptions far from 0", unmarked "forall n : nat. n > 10^30 => n + 1 > n")
  -- Nothing inside a sum without terms is evaluated, so nothing there need be defined.
  , ("1/0 inside a sum without terms", speaks' "forall y : nat. sum(k = 10 .. 5, 17 / 0) = 0")
  , ("the same without variables", speaks' "sum(k = 10 .. 5, 17 / 0) = 0")
  , ("a divisor that is 0, inside a sum with terms only for n > 0", speaks' "forall x : real, n : nat. x = 0 => sum(k = 1 .. n, 1/x) = 0")
  , ("the same with a term for every n", nothing "forall x : real, n : nat. x = 0 => sum(k = 1 .. n + 1, 1/x) = 0")
  , ("a claim that is false only where such a sum has no terms", "False" `isPrefixOf` checks "forall n : nat. sum(k = 1 .. n, 1/0) = 1")
  , ("a condition that does not use the index of a long range", conditionHolds (Within "k" (Num 1) (Num 5000) (NonZero (Num 2))) == Just True)
  -- Random claims with sums and products, against trying the values.
  , ("property: what rests on nothing is defined, with terms in every sum, wherever its assumptions hold",
      and [ all (solid c) (wide c) | (c, Under []) <- judged ])
  , ("property: a claim that says nothing says nothing at any value tried", and [ all (not . speaks c) (wide c) | (c, SaysNothing _) <- judged ])
  , ("and the properties are not empty", length [ () | (_, Under []) <- judged ] > 100 && length [ () | (_, SaysNothing _) <- judged ] > 20 && length [ () | (_, Under (_ : _)) <- judged ] > 500)
  -- The proof search itself.
  , ("induction needs the inside of a sum to be defined (F5)", proves "forall n : nat. sum(k = 0 .. n, (k - 3)/(k - 3)) = n + 1" == unlines (renderAnswer NotShown))
  , ("every development claim keeps its proof", all (isProof . prove . claimOf) PS.proofDevelopment)
  -- The registry.
  , ("a proof that rests on a convention is conditional", status "forall n : nat. sum(k = 1 .. n, k) = sum(j = 1 .. n, j)" == G.ConditionallyProved)
  , ("an identity of undefined sums is not proved in the registry", status "forall n : nat. 2 * sum(k = 0 .. n, 1/k) = sum(k = 0 .. n, 1/k) + sum(k = 0 .. n, 1/k)" == G.Observed)
  , ("nor a claim with impossible assumptions", status "forall x : real. x > 1, x < 0 => x = x" == G.Observed && status "1 = 2 => 1 = 1" == G.Observed)
  , ("an entry proved by Lean carries its warnings", let e = byLean "forall x : real. 2 log(x) = log(x) + log(x)" in G.entryWarnings e == ["x > 0"] && null (complaints e))
  , ("and fails the audit without them", not (null (complaints (byLean "forall x : real. 2 log(x) = log(x) + log(x)") { G.entryWarnings = [] })))
  , ("they are kept in the file", let e = byLean "forall x : real. 2 log(x) = log(x) + log(x)" in G.registryFromJson (G.registryToJson [e]) == Right [e])
  , ("an entry that rests on nothing has none", null (G.entryWarnings (byLean "forall x : real. x + x = 2 x")))
  , ("a Lean proof of a claim that says nothing fails the audit", not (null (complaints (byLean "forall x : real. x = 0 => 1/x = 0"))))
  ]
  where
    speaks' t = warned "can have no term" t && not (any ("claim says nothing" `isInfixOf`) (ways t))
    judged = [ (c, standing c) | c <- randomClaims 2000 (mkSeed 77) ]
    wide _ = grid ++ [ [("n", n), ("m", m), ("x", x)] | n <- [2, 3, 7], m <- [-5, -1, 1, 3, 6], x <- [2, 1 % 3] ]
    -- Where the assumptions hold, the conclusion has a value and every range a term.
    solid c env = case claimAssumptions c of
      as | any (\r -> holdsAt env r == Just False) as -> True
         | otherwise -> speaks c env && not (any (emptyAt env) (concatMap sides (claimConclusion c : as)))
    sides (Relation _ a b) = [a, b]
    holdsAt env (Relation o a b) = (\p q -> holds o (compare p q)) <$> value env a <*> value env b
    -- At this value the assumptions hold and both sides have a value.
    speaks c env = all ((== Just True) . holdsAt env) (claimAssumptions c) && holdsAt env (claimConclusion c) /= Nothing
    -- The value by the meaning of claims, written for this test: 'exactValue'
    -- gives none for long sums. Without functions, which random claims lack.
    value :: [(String, Rational)] -> Term -> Maybe Rational
    value env t = case t of
      Num r -> Just r
      Var v -> lookup v env
      Neg a -> negate <$> value env a
      Add a b -> (+) <$> value env a <*> value env b
      Sub a b -> (-) <$> value env a <*> value env b
      Mul a b -> (*) <$> value env a <*> value env b
      Div a b -> do { p <- value env a; q <- value env b; if q == 0 then Nothing else Just (p / q) }
      Pow a n -> do { p <- value env a; if p == 0 && n < 0 then Nothing else Just (p ^^ n) }
      Big o k lo hi body -> do
        a <- value env lo
        b <- value env hi
        if denominator a /= 1 || denominator b /= 1 then Nothing else
          (case o of { SumOf -> sum; ProductOf -> product }) <$> mapM (\i -> value ((k, i) : env) body) [ fromInteger i | i <- [numerator a .. numerator b] ]
      _ -> Nothing
    emptyAt env t = case t of
      Neg a -> emptyAt env a
      Add a b -> emptyAt env a || emptyAt env b
      Sub a b -> emptyAt env a || emptyAt env b
      Mul a b -> emptyAt env a || emptyAt env b
      Div a b -> emptyAt env a || emptyAt env b
      Pow a _ -> emptyAt env a
      Fn _ a -> emptyAt env a
      Big _ k lo hi body -> case (value env lo, value env hi) of
        (Just a, Just b) -> b < a || or [ emptyAt ((k, fromInteger i) : env) body | i <- [ceiling a .. floor b] ]
        _ -> True
      _ -> False
    byLean t = let c = claimOf t in G.record (G.Formal "Lean 4" "v4" (L.leanStatement c) "norm_num" L.standardAxioms) (G.newEntry "C-0001" "test" [] c)
    -- What the audit says when Lean proves it again.
    complaints e = G.auditWith (G.Ran [ (s, t, Right ax) | G.Event _ _ (G.Formal _ _ s t ax) _ <- G.entryHistory e ]) e
    status t = let c = claimOf t in G.entryStatus (G.investigate 200 1 c (G.newEntry "C-0001" "test" [] c))
