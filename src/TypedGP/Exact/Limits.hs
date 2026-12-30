-- | How much work the exact layer does for one claim.
--
-- A claim of twenty characters can hold a number that fills the memory
-- (@2^10000000000@) or a nest of sums with a billion terms. So the size of a
-- result is estimated before it is computed, and beyond these limits there is no
-- result: a value is then not known, a proof not found, a claim not decided. A
-- limit never turns into a verdict.
--
-- The limits count digits, terms and steps, not seconds, so that the same claim
-- has the same answer on every computer and an audit can make a check again.
-- 'withinWork' is the exception: it stops what the other limits let through, and
-- then there is no answer at all, and nothing to record.
module TypedGP.Exact.Limits
  ( valueBits
  , bitsOf
  , fitsValue
  , powerFits
  , scaleLimit
  , bigLimit
  , indexLimit
  , valueWork
  , searchWork
  , pointLimit
  , budgetLimit
  , polynomialWork
  , degreeLimit
  , rootWork
  , isolationWork
  , certificateWork
  , ballExponent
  , withinWork
  , claimAllocation
  , claimSeconds
  , tooMuch
  ) where

import Control.Concurrent (forkIOWithUnmask, killThread, myThreadId, threadDelay)
import Control.Exception (AllocationLimitExceeded (..), Exception, bracket, evaluate, finally, handleJust, throwTo, try, uninterruptibleMask_)
import Data.Int (Int64)
import Data.Ratio (denominator, numerator)
import GHC.Num (integerLog2)
import Data.Unique (Unique, newUnique)
import System.CPUTime (getCPUTime)
import System.Mem (disableAllocationLimit, enableAllocationLimit, setAllocationCounter)

-- | The most binary digits in the numerator or the denominator of a value that
-- is computed: almost ten thousand decimal digits. A number written out in a
-- claim may be longer.
valueBits :: Int
valueBits = 32768

-- | Binary digits of the longer of numerator and denominator.
bitsOf :: Rational -> Int
bitsOf q = 1 + fromIntegral (integerLog2 (max 1 (max (abs (numerator q)) (denominator q))))

fitsValue :: Rational -> Bool
fitsValue q = bitsOf q <= valueBits

-- | May this power be computed? Decided from the lengths alone; the result has
-- at most twice 'valueBits' digits.
powerFits :: Rational -> Integer -> Bool
powerFits q n = toInteger (bitsOf q - 1) * abs n <= toInteger valueBits

-- | The largest power of ten that @1e9000@ is written out for. Beyond it the
-- number is read as a product with a power of ten.
scaleLimit :: Integer
scaleLimit = 9000

-- | The most terms a sum or product is expanded to when computing a value;
-- beyond it the value is not computed.
bigLimit :: Integer
bigLimit = 200

-- | The most values of an index for which a condition is looked at one by one.
indexLimit :: Integer
indexLimit = 1000

-- | The most operations for one value of a claim's side, all terms of nested
-- sums counted.
valueWork :: Int
valueWork = 500000

-- | The most operations for all points of one search with the default budget;
-- see "TypedGP.Exact.Search".
searchWork :: Int
searchWork = 20000000

-- | The most combinations of values looked at to find some that satisfy the
-- bounds in the assumptions.
pointLimit :: Int
pointLimit = 100000

-- | The most values one search may be asked to try.
budgetLimit :: Int
budgetLimit = 100000

-- | The most products of monomials for one comparison of normal forms, long
-- coefficients counted more than once.
polynomialWork :: Int
polynomialWork = 500000

-- | The highest degree for exact decisions in one variable, and the most work
-- there: see "TypedGP.Exact.Univariate".
degreeLimit, rootWork :: Int
degreeLimit = 200
rootWork = 100000000

-- | The most work to find where the roots of one polynomial are, in
-- multiplications of machine words, about.
isolationWork :: Int
isolationWork = 2000000000

-- | The most cells of the tableau changed in one search for a certificate.
certificateWork :: Int
certificateWork = 3000000

-- | Balls with a larger exponent of two than this are not used. The exponents
-- are machine numbers; one operation at most doubles them, so checked after
-- each operation they never run over.
ballExponent :: Int
ballExponent = 2 ^ (50 :: Int)

-- | Work out a value completely, or give it up when the memory asked for along
-- the way, most of it returned at once, passes this many bytes, or when it has
-- taken this many seconds, both by the clock and of the processor's time. The
-- memory asked for is the same on every computer. The seconds are for work on
-- long numbers, which asks for little memory. Time in which the computer does
-- something else does not count; how fast it is does. (The processor's time
-- alone would not do: it counts every core that collects garbage.) Either way
-- there is no answer, never another one.
withinWork :: Int64 -> Int -> a -> IO (Maybe a)
withinWork bytes seconds x = do
  setAllocationCounter bytes
  enableAllocationLimit
  start <- getCPUTime
  answer <- try (given start) `finally` disableAllocationLimit
  pure (case answer of
    Left AllocationLimitExceeded -> Nothing
    Right v -> v)
  where
    -- A second thread watches, and breaks the work off. As in "System.Timeout",
    -- each call has an exception of its own, and none is left behind.
    given start = do
      me <- myThreadId
      mine <- GivenUp <$> newUnique
      handleJust (\e -> if e == mine then Just () else Nothing) (const (pure Nothing))
        (bracket (forkIOWithUnmask (\open -> open (threadDelay (seconds * 1000000) >> watch start >> throwTo me mine)))
                 (uninterruptibleMask_ . killThread)
                 (const (Just <$> evaluate x)))
    watch start = do
      now <- getCPUTime
      if now - start >= toInteger seconds * 10 ^ (12 :: Int) then pure () else threadDelay 200000 >> watch start

newtype GivenUp = GivenUp Unique deriving Eq

instance Show GivenUp where
  show _ = "given up"

instance Exception GivenUp

-- | For one claim, both of these. 'claimAllocation' takes about 30 seconds on
-- the author's computer, so there, and on one not much slower, nearly every
-- claim that is given up ends at that, at the same place everywhere.
claimAllocation :: Int64
claimAllocation = 40000000000

claimSeconds :: Int
claimSeconds = 50

tooMuch :: String
tooMuch = "it would take more work than TypedGP does for one claim"
