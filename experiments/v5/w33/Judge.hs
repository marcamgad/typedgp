-- Judge < lines: the verdict of TypedGP.Reliable on saved results.
import qualified Data.Map as M
import Data.List (isPrefixOf)
import TypedGP.Checkpoint (parseExprS)
import TypedGP.Data.Dataset
import TypedGP.Reliable
import TypedGP.Pretty
split :: String -> [String]
split s = case break (== '|') s of { (a, _ : r) -> a : split r; (a, []) -> [a] }
main :: IO ()
main = do
  ls <- lines <$> getContents
  let rs = [ (takeWhile (/= ':') k, k, seed, ok == "True", d, pretty e) | l <- ls, [k, seed, ok, ex, vs, rows] <- [split l], Right e <- [parseExprS ex], Right ds <- [mkDataset (read vs) (read rows)], let d = doubts ds e ]
      tally = M.fromListWith (zipWith (+)) [ (g, [1, one (not (null d)), one ok, one (ok && not (null d)), one (any ("The rows" `isPrefixOf`) d), one (any ("A few" `isPrefixOf`) d), one (any ("No formula" `isPrefixOf`) d)]) | (g, _, _, ok, d, _) <- rs ]
      one c = if c then 1 else 0 :: Int
  putStrLn (show (length ls) ++ " lines, " ++ show (length rs) ++ " judged"); putStrLn "kind: tables, doubted, law found, law found and doubted; by dependence, few rows, no input"
  mapM_ (\(g, t) -> putStrLn (g ++ ": " ++ show t)) (M.toList tally)
  mapM_ putStrLn [ "  " ++ (if ok then "LOST " else "missed ") ++ k ++ " " ++ s ++ " " ++ take 110 e ++ " " ++ take 30 (concat d) | (g, k, s, ok, d, e) <- rs, if g `elem` ["heavy", "white", "walk", "two"] then null d else ok && not (null d) ]
