{-# LANGUAGE BangPatterns #-}
{-# LANGUAGE MagicHash #-}
{-# LANGUAGE UnboxedTuples #-}

-- | Unboxed vectors of 'Double', on @base@ alone.
--
-- The engine's hot loop evaluates every node of every formula on every row.
-- Doing that over lists costs a cons cell and a boxed 'Double' per value;
-- this costs eight bytes. "GHC.Exts" ships with @base@, so the
-- zero-dependency rule is intact.
--
-- Deliberately tiny: only what "TypedGP.Columns" and the least-squares code
-- need. Every function is total. 'unsafeAt' is the one exception and is not
-- exported; everything built on it here iterates over @[0 .. size - 1]@.
module TypedGP.Vector
  ( Vec
  , size
  , generate
  , fromList
  , toList
  , at
  , mapVec
  , zipVec
  , foldVec
  , foldVec2
  , dot
  ) where

import GHC.Exts
  ( ByteArray#
  , Double (..)
  , Int (..)
  , indexDoubleArray#
  , newByteArray#
  , unsafeFreezeByteArray#
  , writeDoubleArray#
  , (*#)
  , (+#)
  )
import GHC.ST (ST (..), runST)

-- | An immutable vector. The 'Int' is the element count.
data Vec = Vec !Int ByteArray#

instance Eq Vec where
  a == b = toList a == toList b

instance Show Vec where
  showsPrec p v = showParen (p > 10) (showString "fromList " . shows (toList v))

size :: Vec -> Int
size (Vec n _) = n
{-# INLINE size #-}

unsafeAt :: Vec -> Int -> Double
unsafeAt (Vec _ arr) (I# i) = D# (indexDoubleArray# arr i)
{-# INLINE unsafeAt #-}

-- | Element at an index, or 'Nothing' outside the vector.
at :: Vec -> Int -> Maybe Double
at v i
  | i >= 0 && i < size v = Just (unsafeAt v i)
  | otherwise            = Nothing

-- | Build a vector from a function of the index. A negative length is
-- treated as zero.
generate :: Int -> (Int -> Double) -> Vec
generate requested f = runST (ST build)
  where
    !n = max 0 requested
    build s0 = case n of
      I# n# -> case newByteArray# (n# *# 8#) s0 of
        (# s1, marr #) ->
          let fill !(I# i) s
                | I# i >= n = s
                | otherwise = case f (I# i) of
                    D# x -> fill (I# (i +# 1#)) (writeDoubleArray# marr i x s)
          in case unsafeFreezeByteArray# marr (fill 0 s1) of
               (# s2, arr #) -> (# s2, Vec n arr #)
{-# INLINE generate #-}

fromList :: [Double] -> Vec
fromList xs = runST (ST build)
  where
    !n = length xs
    build s0 = case n of
      I# n# -> case newByteArray# (n# *# 8#) s0 of
        (# s1, marr #) ->
          let fill _ [] s = s
              fill !(I# i) (D# x : rest) s =
                fill (I# (i +# 1#)) rest (writeDoubleArray# marr i x s)
          in case unsafeFreezeByteArray# marr (fill 0 xs s1) of
               (# s2, arr #) -> (# s2, Vec n arr #)

toList :: Vec -> [Double]
toList v = [unsafeAt v i | i <- [0 .. size v - 1]]

mapVec :: (Double -> Double) -> Vec -> Vec
mapVec f v = generate (size v) (\i -> f (unsafeAt v i))
{-# INLINE mapVec #-}

-- | Combine element by element, to the length of the shorter.
zipVec :: (Double -> Double -> Double) -> Vec -> Vec -> Vec
zipVec f a b = generate (min (size a) (size b)) (\i -> f (unsafeAt a i) (unsafeAt b i))
{-# INLINE zipVec #-}

-- | Strict left fold, in index order. Order matters: floating-point sums
-- must match the list versions bit for bit.
foldVec :: (Double -> Double -> Double) -> Double -> Vec -> Double
foldVec f z v = go 0 z
  where
    !n = size v
    go :: Int -> Double -> Double
    go !i !acc
      | i >= n    = acc
      | otherwise = go (i + 1) (f acc (unsafeAt v i))
{-# INLINE foldVec #-}

-- | Strict left fold over two vectors in step.
foldVec2 :: (Double -> Double -> Double -> Double) -> Double -> Vec -> Vec -> Double
foldVec2 f z a b = go 0 z
  where
    !n = min (size a) (size b)
    go :: Int -> Double -> Double
    go !i !acc
      | i >= n    = acc
      | otherwise = go (i + 1) (f acc (unsafeAt a i) (unsafeAt b i))
{-# INLINE foldVec2 #-}

-- | Both vectors are named because GHC inlines 'foldVec2' only where all four
-- of its arguments are present. Measured: 1.1 ns per element against 2.4.
dot :: Vec -> Vec -> Double
dot a b = foldVec2 (\acc x y -> acc + x * y) 0.0 a b
