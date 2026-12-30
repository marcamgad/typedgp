-- | Would a mistake in the exact layer be noticed? Step C1.6 of version 5:
-- planted mistakes that no earlier test saw led to these.
module GuardSpec (tests) where

import qualified GuardEdges
import qualified GuardLogic
import qualified GuardNumbers
import qualified GuardTables

tests :: [(String, Bool)]
tests = GuardNumbers.tests ++ GuardLogic.tests ++ GuardTables.tests ++ GuardEdges.tests
