-- | The lists the exact layer carries with it: the sequences against values
-- printed in the literature, the known results against each other, and what the
-- search for identities says about its candidates. The held-out sequences are
-- compared with their values only; the guesser is not run on them here.
module GuardTables (tests) where

import Data.List (isInfixOf, nub)
import Data.Ratio ((%))

import TypedGP.Exact.Classics
import TypedGP.Exact.Discover
import qualified TypedGP.Exact.Riemann as R
import TypedGP.Exact.Term
import TypedGP.Exact.Zeta (findZeros)
import TypedGP.Exact.ZetaZeros (publishedAccuracy, publishedZeros)

-- | First terms, typed in from the literature.
printed :: [(String, [Rational])]
printed =
  [ ("Fibonacci", [0, 1, 1, 2, 3, 5, 8, 13, 21]), ("Lucas", [2, 1, 3, 4, 7, 11, 18, 29]), ("Pell", [0, 1, 2, 5, 12, 29, 70, 169]), ("Tribonacci", [0, 0, 1, 1, 2, 4, 7, 13, 24]), ("Padovan", [1, 1, 1, 2, 2, 3, 4, 5, 7, 9])
  , ("Jacobsthal", [0, 1, 1, 3, 5, 11, 21, 43]), ("powers of 2", [1, 2, 4, 8, 16]), ("3^n - 1", [0, 2, 8, 26, 80]), ("squares", [0, 1, 4, 9, 16]), ("triangular numbers", [0, 1, 3, 6, 10, 15]), ("cubes", [0, 1, 8, 27, 64])
  , ("factorials", [1, 1, 2, 6, 24, 120]), ("odd double factorials", [1, 1, 3, 15, 105, 945]), ("Catalan", [1, 1, 2, 5, 14, 42, 132]), ("Motzkin", [1, 1, 2, 4, 9, 21, 51, 127]), ("central binomial", [1, 2, 6, 20, 70, 252]), ("central trinomial", [1, 1, 3, 7, 19, 51, 141])
  , ("large Schroeder", [1, 2, 6, 22, 90, 394]), ("little Schroeder", [1, 1, 3, 11, 45, 197]), ("central Delannoy", [1, 3, 13, 63, 321, 1683]), ("Apery numbers for zeta(3)", [1, 5, 73, 1445, 33001]), ("Apery numbers for zeta(2)", [1, 3, 19, 147, 1251]), ("Franel", [1, 2, 10, 56, 346, 2252])
  , ("derangements", [1, 0, 1, 2, 9, 44, 265]), ("involutions", [1, 1, 2, 4, 10, 26, 76, 232]), ("harmonic numbers", [0, 1, 3 % 2, 11 % 6, 25 % 12, 137 % 60]), ("Fine", [1, 0, 1, 2, 6, 18, 57]), ("Riordan", [1, 0, 1, 1, 3, 6, 15, 36]), ("Baxter", [1, 2, 6, 22, 92, 422])
  , ("hexagonal numbers", [0, 1, 6, 15, 28, 45]), ("pentagonal numbers", [0, 1, 5, 12, 22, 35]), ("square pyramidal numbers", [0, 1, 5, 14, 30, 55]), ("2^n + n", [1, 3, 6, 11, 20]), ("n 2^n", [0, 2, 8, 24, 64]), ("C(3n, n)", [1, 3, 15, 84, 495]), ("ternary trees", [1, 1, 3, 12, 55, 273])
  , ("2^(n^2)", [1, 2, 16, 512, 65536]), ("Bell", [1, 1, 2, 5, 15, 52, 203, 877]), ("partitions", [1, 1, 2, 3, 5, 7, 11, 15, 22, 30, 42]), ("primes", [2, 3, 5, 7, 11, 13, 17, 19, 23]), ("Euler totient", [1, 1, 2, 2, 4, 2, 6, 4, 6, 4]), ("number of divisors", [1, 2, 2, 3, 2, 4, 2, 4, 3, 4])
  , ("Hermite values", [1, 2, 2, -4, -20, -8, 184]), ("Chebyshev values", [1, 2, 7, 26, 97, 362]), ("sum of divisors", [1, 3, 4, 7, 6, 12, 8, 15, 13, 18]), ("Fubini", [1, 1, 3, 13, 75, 541]), ("Euler zigzag", [1, 1, 1, 2, 5, 16, 61, 272]), ("Bernoulli B(2n)", [1, 1 % 6, -1 % 30, 1 % 42, -1 % 30, 5 % 66, -691 % 2730])
  , ("n! + 1", [2, 2, 3, 7, 25, 121]), ("left factorials", [0, 1, 2, 4, 10, 34, 154]) ]

tests :: [(String, Bool)]
tests =
  [ ("each classical sequence begins as it is printed", and [ maybe False (\s -> take (length xs) (seqTerms s) == xs) (named n) | (n, xs) <- printed ])
  , ("and each of the fifty is looked at", map fst printed `sameAs` map seqName classics && length classics == 50 && length (filter seqHolonomic classics) == 40)
  , ("each has a name and a definition of its own", let all' = classics ++ development in length (nub (map seqName all')) == length all' && all (not . null . seqDefinition) all')
  , ("the binomial is 0 outside the triangle", [ binomial n k | (n, k) <- [(4, 2), (4, -1), (4, 5), (0, 0), (-1, 0)] ] == [6, 0, 0, 1, 0] && factorial 5 == 120)
  -- The known results that take long are checked where they are short, too.
  , ("Rosser and Schoenfeld's bounds, and Lagarias's", and [ R.resultPassed r == R.resultCases r && R.resultCases r >= 10000 && R.resultId r == i && not (null (R.resultDetail r)) | i <- ["R17", "R18"], r <- results i ])
  , ("the first zeros: too few of them do not confirm the first hundred, but bound S", [ (R.resultPassed r, R.resultCases r) | i <- ["R14", "R15"], r <- results i ] == [(0, 100), (3, 3)])
  , ("a result that is not known is not checked", let r = R.checkKnown few (R.Known "R99" "" "" [] []) in R.resultPassed r == 0 && R.resultCases r == 1)
  , ("each known result says what it is, what is checked and on what it rests", and [ not (null (R.knownStatement k)) && not (null (R.knownCheck k)) && all (not . null) (R.knownRestsOn k ++ R.knownLean k) | k <- R.knownResults ] && map R.knownId R.knownResults == [ "R" ++ drop 1 (show (100 + i)) | i <- [1 .. 18 :: Int] ]
      && [ R.knownId k | k <- R.knownResults, null (R.knownLean k) ] == ["R13", "R14", "R15", "R17", "R18"])
  , ("claims about zeta are read, and none twice", all (either (const False) (null . claimVariables) . parseClaim) claims && length (nub claims) == length claims)
  , ("the published zeros rise, a hundred of them and one more", length publishedZeros == 101 && and (zipWith (<) publishedZeros (drop 1 publishedZeros)) && publishedAccuracy > 0 && publishedAccuracy < 1 / 10 ^ (6 :: Int))
  -- The search for identities.
  , ("a small search: every claim that failed fails there", and [ failsThere (candClaim c) how | c <- found, FalseClaim how <- [candFate c] ])
  , ("a candidate left over holds at every point tried", and [ maybe True id (holdsAt q (candClaim c)) | c <- found, candFate c == Survivor, q <- [-7 / 3, -1, -1 / 2, 0, 1 / 3, 1, 5 / 2, 10] ])
  , ("sizes, and what was judged", and [ let Relation _ a b = claimConclusion (candClaim c) in candSize c == termSize a + termSize b | c <- found ] && map length [ [ () | c <- found, candKind c == k ] | k <- [Identity, Inequality] ] `allOver` 20)
  , ("counts of expressions", let (a, b, c) = expressionCounts small in a == length (concat (expressions 4)) && b <= a && c <= b && c > 50)
  , ("the fates in words", nub (map (takeWhile (`notElem` ":(") . renderFate . candFate) found) `sameAs'` ["false", "follows by normalisation ", "redundant", "survivor", renderFate DomainArtefact] && renderFate DomainArtefact == "sides defined in different places")
  , ("values of expressions", and [ maybe (w == Nothing) (\v -> maybe False (\u -> abs (u - v) < 1.0e-9) w) (evalDouble 0.7 t) | (t, w) <- values ])
  ]
  where
    named n = case [ s | s <- classics, seqName s == n ] of { (s : _) -> Just s; [] -> Nothing }
    sameAs a b = all (`elem` b) a && all (`elem` a) b
    sameAs' a b = all (`elem` b) a && length a >= 3
    allOver ns k = all (> (k :: Int)) ns
    few = findZeros 60 3 (1 / 1000)
    results i = [ R.checkKnown few k | k <- R.knownResults, R.knownId k == i ]
    claims = R.zetaClaimsTrue ++ R.zetaClaimsFalse
    small = defaultDiscover { dcIdentitySize = 3, dcInequalitySize = 5, dcBudget = 300, dcLimit = 150 }
    found = discover small
    -- "... at x = 1/2" names a point where the claim is false.
    failsThere c how = case drop 1 (dropWhile (/= "=") (words how)) of
      [v] | Right (Num q) <- parseTerm v -> maybe True not (holdsAt q c)
      _ -> not ("at x" `isInfixOf` how)
    holdsAt :: Rational -> Claim -> Maybe Bool
    holdsAt q c = do
      let Relation o a b = claimConclusion c
      u <- evalDouble (fromRational q) a
      v <- evalDouble (fromRational q) b
      let near = abs (u - v) <= 1.0e-9 * (1 + abs u)
      Just (case o of { Equal -> near; AtMost -> near || u <= v; _ -> False })
    x = Var "x"
    values = [ (Pi, Just pi), (Euler, Just (exp 1)), (Neg x, Just (-0.7)), (Add x Pi, Just (0.7 + pi)), (Sub x (Num 2), Just (-1.3)), (Mul x x, Just 0.49), (Div (Num 1) x, Just (1 / 0.7)), (Pow x 3, Just 0.343), (Pow x (-1), Just (1 / 0.7)), (Div x (Num 0), Nothing)
             , (Fn Sin x, Just (sin 0.7)), (Fn Cos x, Just (cos 0.7)), (Fn Exp x, Just (exp 0.7)), (Fn Log x, Just (log 0.7)), (Fn Sqrt x, Just (sqrt 0.7)), (Fn Abs (Neg x), Just 0.7), (Fn Log (Neg x), Nothing), (Fn Sqrt (Neg x), Nothing), (Fn Zeta x, Nothing), (Big SumOf "k" (Num 1) (Num 2) x, Nothing), (Pow (Num 0) (-1), Nothing) ]
