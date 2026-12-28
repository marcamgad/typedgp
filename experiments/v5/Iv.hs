import TypedGP.Exact.Term; import TypedGP.Exact.Interval; import TypedGP.Exact.BallEval; import TypedGP.Exact.Ball
import System.IO
main = do
  t <- readFile "D:/tmp/typedgp-work/v5/iv/in.txt"
  hSetEncoding stdout utf8
  mapM_ putStrLn (map one (lines t))
one l = case parseClaim (l ++ " = 0") of
  Left e -> "parse " ++ e
  Right c -> let Relation _ a _ = claimConclusion c in
    (case evalInterval [] a of { Just (Interval p q) -> show (toRational p) ++ ";" ++ show (toRational q) ++ ";" ++ show (isInfinite p || isInfinite q); _ -> "none" }) ++ "|" ++
    (case evalBall 128 a of { Just b -> show (lowerQ b) ++ ";" ++ show (upperQ b); _ -> "none" })
