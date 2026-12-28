-- | Can a registry file, or any file TypedGP writes over, lose what is in it?
-- These tests use real files, in the folder for temporary files.
module FilesSpec (tests) where

import Control.Exception (IOException, bracket, try)
import Foreign.C.String (CString, withCString)
import Foreign.C.Types (CInt (..))
import System.Environment (lookupEnv)
import System.IO

import TypedGP.Exact.Json
import TypedGP.Exact.Registry
import TypedGP.Exact.RegistryFile
import TypedGP.Exact.Term
import TypedGP.Files

foreign import ccall "stdio.h remove" c_remove :: CString -> IO CInt

-- | A file holding these bytes, given as characters up to 255.
withBytes :: String -> (FilePath -> IO a) -> IO a
withBytes bytes use = bracket create (\p -> withCString p c_remove) use
  where
    create = do
      dir <- maybe "." id <$> lookupEnv "TEMP"
      (path, h) <- openBinaryTempFile dir "typedgp.json"
      hSetBinaryMode h True
      hPutStr h bytes
      hClose h
      pure path

bytesOf :: FilePath -> IO String
bytesOf path = withBinaryFile path ReadMode (\h -> do { t <- hGetContents h; length t `seq` pure t })

entry :: String -> String -> Entry
entry i t = case parseClaim t of
  Right c -> investigate 20 1 c (newEntry i "test" [] c)
  Left why -> error why

one, two :: Entry
one = entry "C-0001" "forall x : real. x + 1 > x"
two = entry "C-0002" "forall x : real. x * 2 = x + x"

good :: String
good = renderJson (registryToJson [one])

-- | Open for an update and save with one more entry, as the program does.
update :: FilePath -> IO (Either String ())
update path = do
  opened <- openForUpdate path
  case opened of
    Left why -> pure (Left why)
    Right file -> saveRegistry path file (fileEntries file ++ [two])

-- | The update is refused and not a byte changes.
untouched :: String -> IO Bool
untouched bytes = withBytes bytes (\path -> do
  r <- try (update path) :: IO (Either IOException (Either String ()))
  after <- bytesOf path
  pure (after == bytes && either (const False) (either (const True) (const False)) r))

-- | What a refused save has kept in a new file, whose name ends the message.
-- The new file is then removed.
keptBeside :: Either String () -> IO String
keptBeside r = case r of
  Left why | (path : _) <- [ drop (length mark) t | t <- iterate (drop 1) why `upTo` length why, take (length mark) t == mark ] -> do
    text <- filter (/= '\r') <$> bytesOf path
    _ <- withCString path c_remove
    pure text
  _ -> pure "nothing"
  where
    mark = "the new version is in "
    upTo xs n = take n xs

replace :: String -> String -> String -> String
replace a b s = go s
  where
    go t | take (length a) t == a = b ++ drop (length a) t
    go (c : t) = c : go t
    go [] = []

-- | The one entry's object, as text inside the file.
withField :: String -> String
withField f = replace "\"id\":" (f ++ ", \"id\":") good

tests :: IO [(String, Bool)]
tests = mapM (\(name, t) -> (,) name . either (const False :: IOException -> Bool) id <$> try t)
  [ ("an update keeps the old entries and adds the new one", withBytes good (\p -> do
      r <- update p
      after <- openRegistry p
      pure (r == Right () && fmap fileEntries after == Right [one, two])))
  , ("another layout of the same data can be updated", withBytes (filter (/= '\n') good) (fmap (== Right ()) . update))
  , ("a missing file is an empty registry to add to", (\r -> fmap fileEntries r == Right []) <$> openForUpdate "no-such-registry.json")
  , ("a byte that is not UTF-8 is not an empty registry", withBytes (replace "test" "te\xffst" good) (\p -> either (const True) (const False) <$> openRegistry p))
  , ("a file with a byte that is not UTF-8 stays as it is", untouched (replace "test" "te\xffst" good))
  , ("an empty file stays as it is", untouched "")
  , ("half a file stays as it is", untouched (take (length good `div` 2) good))
  , ("a file in UTF-16 stays as it is", untouched ("\xff\xfe" ++ concatMap (\c -> [c, '\0']) good))
  , ("an unknown field in the file is not dropped", untouched (replace "\"entries\":" "\"notes\": \"mine\", \"entries\":" good))
  , ("an unknown field in an entry is not dropped", untouched (withField "\"notes\": \"mine\""))
  , ("a changed description is not dropped", untouched (replace "Claims checked by TypedGP" "My claims" good))
  , ("a field given twice is not dropped", untouched (withField "\"origin\": \"first\""))
  , ("two entries with one identifier are not made one", untouched (renderJson (registryToJson [one, two { entryId = "C-0001" }])))
  , ("half a character does not destroy the file", untouched (replace "test" "te\\ud800st" good))
  , ("an unknown escape is not read as something else", untouched (replace "test" "te\\qst" good))
  , ("both halves of a character are read as one", pure (parseJson "\"\\ud83d\\ude00\"" == Right (JStr "\x1f600")))
  , ("what someone else wrote in the meantime is kept", withBytes good (\p -> do
      opened <- openForUpdate p
      _ <- update p
      now <- bytesOf p
      r <- either (pure . Left) (\file -> saveRegistry p file (fileEntries file)) opened
      after <- bytesOf p
      kept <- keptBeside r
      pure (after == now && kept == renderJson (registryToJson [one]))))
  , ("a file made in the meantime is kept", withBytes good (\p -> do
      r <- replaceFile utf8 p (Just Missing) "new"
      after <- bytesOf p
      kept <- keptBeside r
      pure (kept == "new" && after == good)))
  , ("text that cannot be written leaves the old file", withBytes "old" (\p -> do
      r <- try (replaceFile utf8 p Nothing (replicate 100000 'a' ++ "\xd800")) :: IO (Either IOException (Either String ()))
      after <- bytesOf p
      pure (after == "old" && either (const False) (/= Right ()) r)))
  , ("a file is replaced", withBytes "old" (\p -> do
      r <- replaceFile utf8 p Nothing "n\x2264w"
      after <- readUtf8File p
      pure (r == Right () && after == Found "n\x2264w")))
  , ("a new identifier is new, whatever the numbers", pure (nextId [one { entryId = "C-9223372036854775807" }] == "C-9223372036854775808"))
  ]
