-- | The benchmark truths as formulas, so that structure can be compared and
-- not only values.
--
-- Read from the text each problem already displays. The test suite checks
-- every one against the function that generates the data.
module TypedGP.Laws
  ( lawOf
  ) where

import TypedGP.Benchmark (Problem (..))
import TypedGP.Expr (Expr)
import TypedGP.Parse (parseFormula)

-- | 'Nothing' for a truth this language cannot express: a jump, an arcsine.
lawOf :: Problem -> Maybe Expr
lawOf p = either (const Nothing) Just (parseFormula (probVariables p) (probFormula p))
