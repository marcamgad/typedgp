-- Every tactic of TypedGP on every claim of a file, judged as `--lean` judges: Attempts CLAIMS.txt LEAN PROJECT NAME
module Main (main) where
import System.Environment (getArgs)
import System.IO
import TypedGP.Exact.Lean
import TypedGP.Exact.Term
main :: IO ()
main = do
  [file, lean, project, base] <- getArgs
  hSetEncoding stdout utf8
  cs <- lines <$> readFile file
  let f = buildFile [ (show i, c) | (i, Right c) <- zip [1 :: Int ..] (map parseClaim cs) ] (tactics ++ inductionTactics)
  r <- runLean (LeanSetup lean project) base f
  case r of
    Left e -> putStrLn ("NOT RUN: " ++ e)
    Right ms -> do
      let os = judgeFile f ms
          proved i = [ attemptTactic (outcomeAttempt o) | o <- os, attemptClaim (outcomeAttempt o) == show i, outcomeProved o ]
      mapM_ (\(i, c) -> putStrLn ((case proved i of { [] -> "not proved      "; (t : _) -> "PROVED IN LEAN  (" ++ t ++ ") " }) ++ c)) (zip [1 :: Int ..] cs)
      putStrLn (show (length [ () | i <- [1 .. length cs], not (null (proved i)) ]) ++ " of " ++ show (length cs) ++ " proved; " ++ show (length os) ++ " attempts, " ++ show (length ms) ++ " messages")
