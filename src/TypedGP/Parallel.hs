-- | Parallel evaluation of lists with nothing but "GHC.Conc", which ships
-- with @base@. Results never depend on how many cores took part.
module TypedGP.Parallel
  ( parMapChunked
  , forceSpine
  ) where

import GHC.Conc (par, pseq)

-- | Parallel map over chunks, using only @par@\/@pseq@ from "GHC.Conc"
-- (which ships with @base@, so this costs no dependency).
--
-- Chunking matters: sparking one item per individual would create
-- thousands of sparks whose individual work is a few microseconds, and
-- spark bookkeeping would dominate. 'cfgParallelChunk' is the knob.
--
-- The idiom is @spark the chunk, then demand the rest before consing@:
-- @par@ registers the chunk as available for another capability, and the
-- @pseq@ stops GHC from reordering the demand so that the main thread
-- races ahead into work it just sparked.
--
-- == The spark must be the value the result holds
--
-- __Fixed 2026-09-23; this did not parallelise at all before.__ The
-- earlier version sparked @forceSpine mapped@ — a fresh @()@-valued thunk —
-- and returned @mapped@. Since GHC 7 sparks are /weak/: a spark whose
-- target nothing else references is discarded at the next GC. Nothing
-- referenced that @()@, so almost every spark was collected before a
-- worker reached it, and the main thread then evaluated @mapped@ itself,
-- serially. Measured with @+RTS -s@: 1296 sparks, 182 converted,
-- __1114 GC'd__, and no speedup at all from 1 core to 8.
--
-- Now the sparked closure /is/ the list element the result conses, so it
-- stays reachable, and whichever thread evaluates it first — a worker or
-- the consumer — does the work exactly once.
--
-- Local bindings here are left unannotated on purpose: their types mention
-- the enclosing @a@ and @b@, which a local signature would shadow with
-- fresh variables.
parMapChunked :: Int -> (a -> b) -> [a] -> [b]
parMapChunked chunkSize f xs = concat (go (chunksOf (max 1 chunkSize) xs))
  where
    go [] = []
    go (chunk : rest) =
      let mapped = forced (map f chunk)
          mappedRest = go rest
      in mapped `par` (mappedRest `pseq` (mapped : mappedRest))

    -- A list that reaches weak head normal form only once every element
    -- has. Sparking this, rather than a separate @()@, is the fix.
    forced ys = forceSpine ys `pseq` ys

-- | Force a list's spine and every element to weak head normal form.
--
-- WHNF per element is enough here because 'Individual' has strict fields;
-- see the note on that type. If a future element type is lazy in the work
-- you want done in parallel, this is the function that has to get deeper.
forceSpine :: [a] -> ()
forceSpine []       = ()
forceSpine (x : xs) = x `pseq` forceSpine xs

-- | Split into chunks of at most @n@. A non-positive @n@ yields a single
-- chunk rather than looping forever.
chunksOf :: Int -> [a] -> [[a]]
chunksOf n xs
  | n <= 0    = [xs]
  | otherwise = case splitAt n xs of
      ([], _)       -> []
      (chunk, rest) -> chunk : chunksOf n rest
