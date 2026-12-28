module Main (main) where
import System.IO
import TypedGP.Exact.Term
import TypedGP.Exact.Lean (leanStatement)
main :: IO ()
main = do { hSetEncoding stdout utf8; hSetEncoding stdin utf8; hSetNewlineMode stdin universalNewlineMode; interact (unlines . map (either ("ERROR " ++) leanStatement . parseClaim) . lines) }
