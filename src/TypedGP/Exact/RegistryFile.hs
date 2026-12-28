-- | The conjecture registry as a file. TypedGP may only write over a registry
-- it has read completely: whatever it did not understand would be lost.
module TypedGP.Exact.RegistryFile
  ( RegistryFile (..)
  , openRegistry
  , openForUpdate
  , saveRegistry
  ) where

import Data.List (nub)
import System.IO (utf8)

import TypedGP.Exact.Json
import TypedGP.Exact.Registry
import TypedGP.Files

data RegistryFile = RegistryFile
  { fileFound :: Found
    -- ^ The file as it was read: 'Missing', or its text.
  , fileJson :: Json
  , fileEntries :: [Entry]
  } deriving (Eq, Show)

-- | Read a registry. No file is a registry without entries; a file that cannot
-- be read is an error.
openRegistry :: FilePath -> IO (Either String RegistryFile)
openRegistry path = do
  found <- readUtf8File path
  pure (case found of
    Missing -> Right (RegistryFile found (registryToJson []) [])
    Unreadable why -> Left ("cannot be read: " ++ why)
    Found text -> parseJson text >>= \j -> RegistryFile found j <$> registryFromJson j)

-- | Read a registry that is to be written again. It is refused if writing its
-- entries would not give the same data, or if two entries share an identifier.
openForUpdate :: FilePath -> IO (Either String RegistryFile)
openForUpdate path = (>>= check) <$> openRegistry path
  where
    check file
      | not (null twice) = no ("the identifier " ++ concat (take 1 twice) ++ " is used more than once")
      | not (sameJson (fileJson file) (registryToJson (fileEntries file))) = no (difference file)
      | otherwise = Right file
      where
        ids = map entryId (fileEntries file)
        twice = [ i | (n, i) <- zip [0 :: Int ..] ids, i `elem` take n ids ]
    no why = Left (why ++ ". Saving would lose data, so nothing was done")
    difference file = case nub [ entryId e | (e, j) <- zip (fileEntries file) (written file), not (sameJson j (entryJson e)) ] of
      (i : _) -> "entry " ++ i ++ " has fields or values TypedGP does not write"
      [] -> "beside its entries, the file is not what TypedGP writes"
    written file = case field "entries" (fileJson file) of
      Just (JArr xs) -> xs
      _ -> []

-- | Save these entries, if the file still is as it was opened.
saveRegistry :: FilePath -> RegistryFile -> [Entry] -> IO (Either String ())
saveRegistry path before es = replaceFile utf8 path (Just (fileFound before)) (renderJson (registryToJson es))
