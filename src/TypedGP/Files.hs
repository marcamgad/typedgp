{-# LANGUAGE CPP #-}
{-# LANGUAGE ForeignFunctionInterface #-}
-- | Reading and replacing files without losing what is in them.
--
-- Two rules. A file that cannot be read is not the same as no file. And a file
-- is never written over: the new version is written beside it, complete, and
-- then takes its name in one step, so a program stopped at any moment leaves
-- the old version or the new one.
--
-- Only @base@ is used, which can neither rename nor delete; those two calls go
-- to the system. Not covered: a power cut, and on Linux and macOS (never tried)
-- a symbolic link, which would be replaced by a file.
module TypedGP.Files
  ( Found (..)
  , readUtf8File
  , replaceFile
  , clearAway
  , whileAlone
  ) where

import Control.Concurrent (threadDelay)
import Control.Exception (IOException, onException, try)
import Control.Monad (void)
import Foreign.C.Types (CInt (..))
import GHC.IO.Handle.Lock (LockMode (..), hTryLock)
import System.IO
import System.IO.Error (isAlreadyInUseError, isDoesNotExistError)
import System.Posix.Internals (withFilePath)
#if defined(mingw32_HOST_OS)
import Data.Word (Word32)
import Foreign.C.String (CWString)

foreign import ccall unsafe "windows.h MoveFileExW" c_move :: CWString -> CWString -> Word32 -> IO CInt
foreign import ccall unsafe "wchar.h _wremove" c_remove :: CWString -> IO CInt
#else
import Foreign.C.String (CString)

foreign import ccall unsafe "stdio.h rename" c_rename :: CString -> CString -> IO CInt
foreign import ccall unsafe "stdio.h remove" c_remove :: CString -> IO CInt
#endif

-- | What is at a path.
data Found
  = Missing
    -- ^ There is no such file. Any other error is 'Unreadable'.
  | Unreadable String
  | Found String
  deriving (Eq, Show)

-- | The whole file, read strictly as UTF-8.
readUtf8File :: FilePath -> IO Found
readUtf8File path = do
  r <- attempt (withFile path ReadMode (\h -> do
    hSetEncoding h utf8
    text <- hGetContents h
    length text `seq` pure text))
  pure (case r of
    Right text -> Found text
    Left e
      | isDoesNotExistError e -> Missing
      | otherwise -> Unreadable (show e))

-- | Put this text in place of the file, or say why not; then the old file is
-- as it was. With @Just found@, only if the file still is what was found there
-- before; otherwise the new version stays beside it, under the name given in
-- the message.
replaceFile :: TextEncoding -> FilePath -> Maybe Found -> String -> IO (Either String ())
replaceFile enc path expected text = do
  opened <- attempt (openTempFileWithDefaultPermissions folder (name ++ ".new"))
  case opened of
    Left e -> pure (Left ("cannot write in its folder: " ++ show e))
    Right (new, h) -> do
      written <- attempt (hSetEncoding h enc >> hPutStr h text >> hClose h) `onException` discard new h
      case written of
        Left e -> discard new h >> pure (Left ("the new version could not be written, the old one is unchanged: " ++ show e))
        Right () -> do
          done <- locked (path ++ ".lock") (do
            same <- maybe (pure True) (\old -> (== old) <$> readUtf8File path) expected
            if same then moveOnto new else pure (Left "another program changed the file in the meantime"))
          pure (either (\why -> Left (why ++ "; the file was left as it is, and the new version is in " ++ new)) Right done)
  where
    (rname, rfolder) = break separator (reverse path)
    name = reverse rname
    folder = if null rfolder then "." else reverse rfolder
    discard new h = void (attempt (hClose h)) >> void (withFilePath new c_remove)
    -- A virus scanner or an editor can hold the file for a moment.
    moveOnto new = patiently (20 :: Int) (do
      ok <- move new path
      pure (if ok then Right () else Left "the file could not be replaced; it may be open in another program or read-only"))

-- | Remove files that another program is about to write, so that what is there
-- afterwards is what it wrote. Or say which file is still there.
clearAway :: [FilePath] -> IO (Either String ())
clearAway [] = pure (Right ())
clearAway (path : rest) = do
  gone <- patiently (20 :: Int) (do
    _ <- withFilePath path c_remove
    now <- readUtf8File path
    pure (if now == Missing then Right () else Left ("the old file " ++ path ++ " could not be removed")))
  either (pure . Left) (const (clearAway rest)) gone

-- | Run this while no other TypedGP does the same for this lock file. The
-- system drops the lock of a program that was stopped.
locked :: FilePath -> IO (Either String a) -> IO (Either String a)
locked path act = patiently (200 :: Int) (do
  r <- attempt (openFile path ReadWriteMode)
  case r of
    Left _ -> pure (Left busy)
    Right h -> do
      mine <- attempt (hTryLock h ExclusiveLock)
      if mine /= Right True then hClose h >> pure (Left busy) else do
        answer <- act `onException` hClose h
#if defined(mingw32_HOST_OS)
        -- Removing fails, harmlessly, if another program has opened it by now.
        hClose h >> void (withFilePath path c_remove)
#else
        void (withFilePath path c_remove) >> hClose h
#endif
        pure (Right answer)) >>= pure . either Left id
  where busy = "another program is writing the file"

-- | The same for work that may take long: wait as long as another TypedGP holds
-- the lock. 'Left' only if the lock file cannot be opened. The file stays: removed,
-- it could be locked by one that waits for the old one and by one that makes a new one.
whileAlone :: FilePath -> IO a -> IO (Either String a)
whileAlone path act = go tries
  where
    tries = 40 :: Int
    go n = do
      r <- attempt (openFile path ReadWriteMode)
      case r of
        Left e
          -- Held by another thread of this program.
          | isAlreadyInUseError e -> again tries
          | n > 1 -> again (n - 1)
          | otherwise -> pure (Left ("cannot open " ++ path ++ ": " ++ show e))
        Right h -> do
          mine <- attempt (hTryLock h ExclusiveLock)
          case mine of
            Right True -> Right <$> ((act `onException` hClose h) >>= \a -> a <$ hClose h)
            Right False -> hClose h >> again tries
            Left e -> hClose h >> if n > 1 then again (n - 1) else pure (Left ("cannot lock " ++ path ++ ": " ++ show e))
    again n = threadDelay 50000 >> go n

-- | Again every 50 ms while the answer is no.
patiently :: Int -> IO (Either e a) -> IO (Either e a)
patiently n act = act >>= \r -> case r of
  Left _ | n > 1 -> threadDelay 50000 >> patiently (n - 1) act
  _ -> pure r

attempt :: IO a -> IO (Either IOException a)
attempt = try

move :: FilePath -> FilePath -> IO Bool
separator :: Char -> Bool
#if defined(mingw32_HOST_OS)
-- 1: replace what is there. 8: return when it is done.
move new path = withFilePath new (\a -> withFilePath path (\b -> (/= 0) <$> c_move a b 9))
separator = (`elem` "/\\:")
#else
move new path = withFilePath new (\a -> withFilePath path (\b -> (== 0) <$> c_rename a b))
separator = (== '/')
#endif
