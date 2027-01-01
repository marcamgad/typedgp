-- | Can a registry file, or any file TypedGP writes over, lose what is in it?
-- And is an old answer of Lean ever taken for a new one? These tests use real
-- files, in the folder for temporary files.
module FilesSpec (tests) where

import Control.Concurrent (forkIO, modifyMVar, modifyMVar_, newEmptyMVar, newMVar, putMVar, readMVar, takeMVar, threadDelay)
import Control.Exception (IOException, bracket, try)
import Control.Monad (forM)
import Data.List (isSuffixOf)
import Foreign.C.String (CString, withCString)
import Foreign.C.Types (CInt (..))
import System.Environment (lookupEnv)
import System.IO
import System.Info (os)

import TypedGP.Exact.Json
import TypedGP.Exact.Lean
import TypedGP.Exact.Registry
import TypedGP.Exact.RegistryFile
import TypedGP.Exact.Term
import TypedGP.Files

foreign import ccall "stdio.h remove" c_remove :: CString -> IO CInt
foreign import ccall "stdlib.h system" c_system :: CString -> IO CInt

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

-- | A Lean project folder with a @work@ folder that holds the answers of an
-- earlier run: a proof of attempt1. Its name is the path of a new temporary
-- file and this ending, as the system's shell must be told it and as it is.
withOldAnswers :: (String, String) -> (LeanSetup -> IO a) -> IO a
withOldAnswers (told, ending) use = withBytes "" (\path -> do
  let project = path ++ ".lean" ++ ending
      quoted = "\"" ++ [ if ch == '/' && windowsHere then '\\' else ch | ch <- path ] ++ ".lean\"" ++ told
      answers = [ (project ++ "/work/claim.json", proofOf "attempt1"), (project ++ "/work/claim.err", ""), (project ++ "/work/version.txt", "Lean (version 9.9.9)") ]
      run c = () <$ withCString c c_system
      emptied = mapM (\f -> withCString f c_remove) ([project ++ "/work/claim.lean", project ++ "/work/version.err", project ++ "/work/typedgp.lock"] ++ map fst answers)
  run ("mkdir " ++ quoted ++ " && mkdir " ++ quoted ++ (if windowsHere then "\\work" else "/work"))
  bracket (mapM (\(f, t) -> writeFile f t) answers) (const (emptied >> elsewhere run path >> run ("rmdir " ++ quoted ++ (if windowsHere then "\\work" else "/work") ++ " && rmdir " ++ quoted)))
    (const (use (LeanSetup "no-such-lean" project))))
  where
    windowsHere = os == "mingw32"
    -- What went into the folder the shell takes the name for.
    elsewhere run path
      | windowsHere && ending /= "" = run ("cd /d \"" ++ path ++ ".lean" ++ ending ++ "\" && del /q work\\* && rmdir work && cd .. && rmdir \"" ++ path ++ ".lean" ++ ending ++ "\"")
      | otherwise = pure ()
    proofOf thm = "{\"severity\":\"information\",\"pos\":{\"line\":9,\"column\":0},\"data\":\"'" ++ thm ++ "' does not depend on any axioms\"}\n"

-- | A folder whose name the shell reads as another one, taking part of it for
-- a variable, so that Lean's answer never reaches the folder; and one with a
-- plain name.
noEntry, plainFolder :: (String, String)
noEntry = if os == "mingw32" then ("%^OS%", "%OS%") else ("", "")
plainFolder = ("", "")

-- | With the file read-only, so that nothing can be written into it. On Linux
-- and macOS a file is removed by writing to its folder, so the folder is made
-- read-only. That does not stop root, as in the containers of CI: there the
-- file is replaced, and the answer must still not be the old one.
readOnly :: FilePath -> IO a -> IO a
readOnly path act = bracket (set "attrib +r " "chmod a-w ") (const (set "attrib -r " "chmod u+w ")) (const act)
  where
    set windowsWay posixWay = withCString (if os == "mingw32" then windowsWay ++ inQuotes [ if ch == '/' then '\\' else ch | ch <- path ] else posixWay ++ inQuotes folder) c_system
    folder = reverse (drop 1 (dropWhile (/= '/') (reverse path)))
    inQuotes s = "\"" ++ s ++ "\""

-- | A false claim put to a Lean that cannot run: is it called proved?
falseClaimProved :: LeanSetup -> IO Bool
falseClaimProved setup = case parseClaim "forall x : real. x > x + 1" of
  Left why -> error why
  Right c -> do
    let file = buildFile [("claim", c)] (take 1 tactics)
    r <- runLean setup "claim" file
    pure (either (const False) (any outcomeProved . judgeFile file) r)

setupA :: LeanSetup
setupA = LeanSetup "bin/lean" "C:/my lean"

folders :: [FilePath]
folders = ["p/q", ".lake/build"]

tests :: IO [(String, Bool)]
tests = mapM (\(name, t) -> (,) name . either (const False :: IOException -> Bool) id <$> try t)
  -- How Lean is started (W27).
  [ ("the command for Windows", pure (leanCommand WindowsShell setupA folders ["--json", "work/a.lean"] "work/a.json" (Just "work/a.err")
      == "cd /d \"C:\\my lean\" && set \"LEAN_PATH=p\\q;.lake\\build\" && \"bin\\lean\" --json \"work\\a.lean\" > \"work\\a.json\" 2> \"work\\a.err\""))
  , ("the command for Linux and macOS", pure (leanCommand PosixShell setupA folders ["--json", "work/a.lean"] "work/a.json" (Just "work/a.err")
      == "cd -- 'C:/my lean' && LEAN_PATH='p/q:.lake/build' 'bin/lean' --json 'work/a.lean' > 'work/a.json' 2> 'work/a.err'"))
  , ("errors with the output, where no file is given for them", pure (all (\sh -> " 2>&1" `isSuffixOf` leanCommand sh setupA folders ["--version"] "work/v" Nothing) [WindowsShell, PosixShell]))
  , ("a quote in a folder's name does not end the name", pure (makeFolder PosixShell "it's; rm $x" == "mkdir -p -- 'it'\\''s; rm $x' 2> /dev/null"))
  , ("an update keeps the old entries and adds the new one", withBytes good (\p -> do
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
  , ("every old file is removed, not only the first", withBytes "a" (\p -> withBytes "b" (\q -> withBytes "c" (\r -> withBytes "d" (\s -> do
      done <- clearAway [p, q, r, s]
      after <- mapM readUtf8File [p, q, r, s]
      pure (done == Right () && after == [Missing, Missing, Missing, Missing]))))))
  , ("a missing file among the old ones does not keep the next", withBytes "a" (\p -> withBytes "b" (\q -> do
      done <- clearAway ["no-such-old-file.tmp", p, "no-such-old-file.tmp", q]
      after <- mapM readUtf8File [p, q]
      pure (done == Right () && after == [Missing, Missing]))))
  -- Two runs that use Lean in one project folder (W48).
  , ("work under one lock is done by one at a time, and by all", withBytes "" (\p -> do
      inside <- newMVar (0 :: Int)
      worst <- newMVar (0 :: Int)
      done <- forM [1 .. 6 :: Int] (\i -> do
        end <- newEmptyMVar
        _ <- forkIO (do
          r <- whileAlone (p ++ ".lock") (do
            now <- modifyMVar inside (\n -> pure (n + 1, n + 1))
            modifyMVar_ worst (pure . max now)
            threadDelay 20000
            modifyMVar_ inside (pure . subtract 1)
            pure i)
          putMVar end r)
        pure end)
      rs <- mapM takeMVar done
      most <- readMVar worst
      _ <- clearAway [p ++ ".lock"]
      pure (rs == map Right [1 .. 6] && most == 1)))
  , ("a lock that cannot be made is an error, not a wait for ever", (either (const True) (const False)) <$> whileAlone "no-such-folder/x/y.lock" (pure ()))
  , ("an old answer is not Lean's when the shell reads its folder's name otherwise", withOldAnswers noEntry (fmap not . falseClaimProved))
  , ("an old answer is not Lean's when its file cannot be written", withOldAnswers plainFolder (\s ->
      readOnly (setupProject s ++ "/work/claim.json") (not <$> falseClaimProved s)))
  , ("an old answer is not Lean's when Lean is missing", withOldAnswers plainFolder (fmap not . falseClaimProved))
  , ("an old version is not Lean's when the shell reads its folder's name otherwise", withOldAnswers noEntry (fmap (== "unknown") . leanVersion))
  , ("an old version is not Lean's when its file cannot be written", withOldAnswers plainFolder (\s ->
      readOnly (setupProject s ++ "/work/version.txt") ((== "unknown") <$> leanVersion s)))
  , ("an error is not Lean's version when Lean is missing", withOldAnswers plainFolder (fmap (== "unknown") . leanVersion))
  , ("a new identifier is new, whatever the numbers", pure (nextId [one { entryId = "C-9223372036854775807" }] == "C-9223372036854775808"))
  ]
