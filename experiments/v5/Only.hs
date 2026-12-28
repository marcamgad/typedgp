module Main (main) where
import qualified ExactSpec
import qualified ZetaSpec
import System.Exit
import Control.Exception
main :: IO ()
main = do
  r <- mapM (\(n,b) -> (either (\e -> const False (e :: SomeException)) id <$> try (evaluate b)) >>= \ok -> pure (n,ok)) (ExactSpec.tests ++ ZetaSpec.tests)
  let bad = [ n | (n,False) <- r ]
  putStrLn (show (length r) ++ " run, " ++ show (length bad) ++ " failed" ++ concatMap ("; " ++) (take 2 bad))
  if null bad then exitSuccess else exitFailure
