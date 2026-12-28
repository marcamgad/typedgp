-- Two enclosures of the same number must overlap: intervals of doubles (Interval) and whole-number ball
-- arithmetic (Ball), which share no arithmetic. Random terms without variables, full of extreme numbers.
--   Cross SEED COUNT
-- Terms with exp, sin or cos of more than 10^4 are counted as "skipped": the balls would need huge integers (W30).
module Main (main) where
import Control.Exception (evaluate)
import System.Environment (getArgs)
import System.Timeout (timeout)
import TypedGP.Exact.Ball (lowerQ, upperQ)
import TypedGP.Exact.BallEval (evalBall)
import TypedGP.Exact.Interval
import TypedGP.Exact.Term
import TypedGP.Random (Seed, mkSeed, nextInt)

number :: Seed -> (Term, Seed)
number s = let (m, s1) = nextInt 1999 s; (k, s2) = nextInt 12 s1; (e, s3) = nextInt 2400 s2; (n, s4) = nextInt 9 s3
               base = fromIntegral (m - 999) :: Rational
               at i = base * 2 ^^ (i :: Int)
           in (Num ([base, base / 100, base / 7, at (e - 1200), at (e - 1200), at (1014 + n), at (1014 + n), at (n - 1084), at (n - 1084), at (n - 1030), 2 ^ (1024 :: Int) - at (960 + n), base * 10 ^^ (300 + n)] !! k), s4)

term :: Int -> Seed -> (Term, Seed)
term d s | d <= 0 || k < 2 = if k == 1 && d > 0 then ([Pi, Euler] !! (snd' `mod` 2), s2) else number s1
         | k < 4 = two Add | k < 6 = two Sub | k < 9 = two Mul | k < 11 = two Div
         | k == 11 = let (a, t) = term (d - 1) s1; (e, t') = nextInt 7 t in (Pow a (fromIntegral e - 3), t')
         | otherwise = let (f, t) = nextInt 6 s1; (a, t') = term (d - 1) t in (Fn ([Sin, Cos, Exp, Log, Sqrt, Abs] !! f) a, t')
  where (k, s1) = nextInt 17 s; (snd', s2) = nextInt 2 s1
        two c = let (a, t) = term (d - 1) s1; (b, t') = term (d - 1) t in (c a b, t')

main :: IO ()
main = do
  [seed, count] <- map read <$> getArgs
  let go :: Int -> Seed -> [Int] -> IO [Int]
      go 0 _ acc = pure acc
      go n s acc = do
        let (t, s') = term 4 s
        r <- timeout 200000 (evaluate (classify t))
        case r of
          Just 1 -> putStrLn ("DISJOINT " ++ take 600 (renderTerm t) ++ " " ++ show (evalInterval [] t))
          Just 2 -> putStrLn ("NOT REAL " ++ take 600 (renderTerm t) ++ " " ++ show (evalInterval [] t))
          _ -> pure ()
        let acc' = bump (maybe 6 id r) acc in sum acc' `seq` go (n - 1) s' acc'
      bump i xs = [ if j == i then x + 1 else x | (j, x) <- zip [0 ..] xs ]
      classify t | tooBig t = 8
      classify t = case (evalInterval [] t, evalBall 256 t) of
        (Nothing, Nothing) -> 3
        (Nothing, Just _) -> 4
        (Just i, b) | bad i -> 2
                    | otherwise -> case b of
          Nothing -> 5
          Just x | above i (lowerQ x) && below i (upperQ x) -> if wide i then 7 else 0
                 | otherwise -> 1
      tooBig t = case t of
        Fn f a | f `elem` [Exp, Sin, Cos], maybe True far (evalInterval [] a) -> True
               | otherwise -> tooBig a
        Neg a -> tooBig a
        Pow a _ -> tooBig a
        Add a b -> tooBig a || tooBig b
        Sub a b -> tooBig a || tooBig b
        Mul a b -> tooBig a || tooBig b
        Div a b -> tooBig a || tooBig b
        _ -> False
      far (Interval a b) = a < -1.0e4 || b > 1.0e4
      bad (Interval a b) = not (a <= b) || a == 1 / 0 || b == -1 / 0
      wide (Interval a b) = isInfinite a || isInfinite b
      above (Interval _ b) q = isInfinite b || toRational b >= q
      below (Interval a _) q = isInfinite a || toRational a <= q
  r <- go count (mkSeed (fromIntegral (seed :: Int))) (replicate 9 0)
  putStrLn (unwords [ n ++ " " ++ show x | (n, x) <- zip ["overlap(finite)", "DISJOINT", "NOT-REAL", "neither", "ball-only", "interval-only", "slow", "overlap(infinite end)", "skipped"] r ])
