-- Every test of the exact layer, for gate.py. Prints "FAIL suite: name" for each that fails, and "DONE n" at the end.
module Main (main) where
import qualified AuditSpec
import qualified ExactSpec
import qualified FilesSpec
import qualified HugeSpec
import qualified LeanSpec
import qualified LimitSpec
import qualified MeaningSpec
import qualified ZetaSpec
import qualified GuardSpec
import Control.Exception
import Control.Monad (forM)
import System.Exit
import System.IO
main :: IO ()
main = do
  files <- FilesSpec.tests
  hSetEncoding stdout utf8
  bad <- forM [ (s ++ ": " ++ n, b) | (s, ts) <- suites files, (n, b) <- ts ] $ \(n, b) -> do
    ok <- either (\e -> const False (e :: SomeException)) id <$> try (evaluate b)
    if ok then pure 0 else putStrLn ("FAIL " ++ n) >> hFlush stdout >> pure (1 :: Int)
  putStrLn ("DONE " ++ show (length bad))
  if sum bad == 0 then exitSuccess else exitFailure
  where suites files = [("Exact", ExactSpec.tests), ("Huge", HugeSpec.tests), ("Lean", LeanSpec.tests), ("Audit", AuditSpec.tests), ("Files", files)
                 , ("Meaning", MeaningSpec.tests), ("Limit", LimitSpec.tests), ("Zeta", ZetaSpec.tests), ("Guard", GuardSpec.tests)]
