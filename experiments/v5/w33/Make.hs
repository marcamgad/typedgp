-- Make A B: tables of seeds A..B, the default search on each, one line "kind|seed|law found|formula" and the table.
import Control.Monad (forM_)
import Data.List (sortOn)
import System.Environment (getArgs)
import TypedGP.Benchmark
import TypedGP.Problems
import TypedGP.Config
import TypedGP.Data.Dataset
import TypedGP.Evolution
import TypedGP.Random
import TypedGP.Checkpoint (renderExprS)
import TypedGP.Columns (predictions)
import TypedGP.Vector (toList)

gauss :: Seed -> (Double, Seed)
gauss s = let (u, s1) = nextDouble s; (v, s2) = nextDouble s1 in (sqrt (-2 * log (max 1e-300 u)) * cos (2 * pi * v), s2)
many :: Int -> (Seed -> (a, Seed)) -> Seed -> ([a], Seed)
many 0 _ s = ([], s)
many k f s = let (x, s1) = f s; (r, s2) = many (k - 1) f s1 in (x : r, s2)

table :: String -> Int -> Seed -> ([String], [([Double], Double)])
table kind n s = case kind of
  "heavy" -> (["x", "z"], zip pairs [ g / max 0.05 (abs h) | (g, h) <- zip gs hs ])
  "white" -> (["x", "z"], zip pairs gs)
  "walk"  -> (["x"], zip [ [fromIntegral i / 10] | i <- [0 .. n - 1] ] (scanl (+) 0 gs))
  _       -> (["x"], zip (map pure (scanl (+) 0 hs)) (scanl (+) 0 gs))
  where (gs, s1) = many n gauss s; (hs, s2) = many n gauss s1
        (us, s3) = many n (nextRange (-3) 3) s2; (vs, _) = many n (nextRange (-3) 3) s3
        pairs = zipWith (\a b -> [a, b]) us vs

out :: String -> Int -> Bool -> Dataset -> String -> IO ()
out kind seed ok ds e = putStrLn (kind ++ "|" ++ show seed ++ "|" ++ show ok ++ "|" ++ e ++ "|" ++ show (datasetVariables ds) ++ "|" ++ show [ (map snd (dpInputs p), dpTarget p) | p <- datasetPoints ds ])

main :: IO ()
main = do
  (which : a : b : _) <- getArgs
  forM_ [read a .. read b :: Int] (\seed -> do
    let s = mkSeed (fromIntegral seed)
    if which == "none" then forM_ ["heavy", "white", "walk", "two"] (\kind -> do
        let (vars, rows) = table kind 100 s
            Right ds = mkDataset vars rows
        go kind seed ds Nothing)
    else forM_ (take 200 [ (v, p) | v <- [Clean, Noisy, WithOutliers, NoiseLevel 20], (i, p) <- zip [0 :: Int ..] (suite ++ extendedSuite ++ livermoreSuite), i `mod` 8 == seed `mod` 8 ]) (\(v, p) -> do
        let problem = applyVariant v p
            (Right ds, s1) = generateUnder v problem 80 s
            (Right clean, _) = generateClean problem (probDomain problem) 200 s1
        go (variantName v ++ ":" ++ probName p) seed ds (Just clean)
        case probVariables problem of
          [x] | v /= Clean -> go (variantName v ++ "-in-order:" ++ probName p) seed (withPoints ds (sortOn (lookup x . dpInputs) (datasetPoints ds))) (Just clean)
          _ -> pure ()))
  where
    go kind seed ds truth = case evolve defaultConfig { cfgVariables = datasetVariables ds } ds (mkSeed (fromIntegral seed)) of
      Left why -> putStrLn ("error " ++ why)
      Right r -> let e = erBestSimplified r
                     ok = maybe False (\c -> let y = toList (datasetTargets c); p = toList (predictions c e); m = sum y / fromIntegral (length y)
                                             in sum (zipWith (\u v -> (u-v)^(2::Int)) y p) < 0.0025 * sum [ (u-m)^(2::Int) | u <- y ]) truth
                 in out kind seed ok ds (renderExprS e)
