-- For run.py: what TypedGP makes of a proof by Lean, for every claim on the input, as if Lean had proved it.
import System.IO
import TypedGP.Exact.Standing (renderLean)
import TypedGP.Exact.Term (parseClaim)

main :: IO ()
main = do
  mapM_ (`hSetEncoding` utf8) [stdin, stdout]
  text <- getContents
  mapM_ (\l -> putStr (unlines (either (\why -> ["error: " ++ why]) (renderLean True) (parseClaim l)) ++ ".\n")) (lines text)
