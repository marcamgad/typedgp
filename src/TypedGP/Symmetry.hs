-- | What can be changed without changing the law, or while changing it in a
-- simple way: scaling, shifting, turning, exchanging inputs, changing a sign.
--
-- A law that is unchanged by a continuous family of transformations satisfies a
-- linear equation in its derivatives. For scaling it is
-- @w1 x1 df\/dx1 + w2 x2 df\/dx2 + ... = d f@. So the columns @xi df\/dxi@ and @f@
-- are evaluated at the data and every linear relation between them is one
-- symmetry. The derivatives are exact; the relations are checked to six digits at
-- the data and are __not proofs__.
module TypedGP.Symmetry
  ( Symmetry (..)
  , symmetries
  , renderSymmetry
  ) where

import Data.List (intercalate)

import TypedGP.Columns (predictions)
import TypedGP.Data.Dataset
import TypedGP.Differentiate (differentiate)
import TypedGP.Expr (Expr (..), VarName, freeVariables)
import TypedGP.Fitness (undefinedShare)
import TypedGP.LeastSquares (solveSymmetric)
import TypedGP.Pretty (showConstant)
import TypedGP.Vector (Vec, dot, foldVec, mapVec, toList, zipVec)

data Symmetry
  = Scaling [(VarName, Double)] Double
    -- ^ Multiplying each input by @s@ to its power multiplies the law by @s@ to
    -- the last number.
  | Shift [(VarName, Double)]
    -- ^ Adding these multiples of any amount changes nothing.
  | Rotation VarName VarName
  | Exchange VarName VarName
  | Even VarName
  | Odd VarName
  deriving (Eq, Show)

symmetries :: Dataset -> Expr -> [Symmetry]
symmetries ds law
  | null used || flat = []
  | otherwise = continuous ++ exchanges ++ signs
  where
    used = [ v | v <- datasetVariables ds, v `elem` freeVariables law ]
    f = predictions ds law
    large = foldVec (\m v -> max m (abs v)) 0 f
    flat = not (large > 0) || isInfinite large
    column v = predictions ds (Var v)
    continuous = case mapM (\v -> fmap ((,) v . predictions ds) (differentiate v law)) used of
      Nothing -> []
      Just slopes ->
        let scaled = [ (v, zipVec (*) (column v) d) | (v, d) <- slopes ]
            (relations, free) = dependencies scaled
            whole = [ Scaling (tidy ws) d | Just cs <- [combination free f], (ws, d) <- [simplest cs 1] ]
        in whole
           ++ [ Scaling (tidy ws) 0 | (v, cs) <- relations, (ws, _) <- [simplest ((v, 1) : [ (n, negate c) | (n, c) <- cs ]) 0] ]
           ++ [ Shift (tidy ((v, 1) : [ (n, negate c) | (n, c) <- cs ])) | (v, cs) <- fst (dependencies slopes) ]
           ++ [ Rotation a b | (i, (a, da)) <- zip [0 :: Int ..] slopes, (b, db) <- drop (i + 1) slopes
              , let p = zipVec (*) (column a) db
              , let q = zipVec (*) (column b) da
              , small (zipVec (-) p q) [p, q] ]
    tidy = filter ((> 1.0e-6) . abs . snd)
    -- A power law in one input reads better with that input's power as 1.
    simplest cs d = case tidy cs of
      [(v, w)] -> ([(v, 1)], d / w)
      _        -> (cs, d)

    exchanges = [ Exchange a b | (i, a) <- zip [0 :: Int ..] used, b <- drop (i + 1) used
                , unchanged 1 (moved (\p -> [ (n, if n == a then get b p else if n == b then get a p else x) | (n, x) <- p ])) ]
    signs = concat [ [ Even v | unchanged 1 m ] ++ [ Odd v | unchanged (-1) m ]
                   | v <- used, let m = moved (\p -> [ (n, if n == v then negate x else x) | (n, x) <- p ]) ]
    get v p = maybe 0 id (lookup v p)
    moved g = withPoints ds [ p { dpInputs = g (dpInputs p) } | p <- datasetPoints ds ]
    unchanged s other = undefinedShare other law == 0 && small (zipVec (-) f (mapVec (s *) (predictions other law))) [f]

small :: Vec -> [Vec] -> Bool
small r vs = sqrt (dot r r) <= 1.0e-6 * maximum (0 : [ sqrt (dot v v) | v <- vs ]) && all finite (toList r)
  where finite x = not (isNaN x || isInfinite x)

-- | Every column that is a combination of earlier ones, and the ones that are not.
dependencies :: [(VarName, Vec)] -> ([(VarName, [(VarName, Double)])], [(VarName, Vec)])
dependencies = foldl step ([], [])
  where
    step (found, free) (v, c) = case combination free c of
      Just cs | not (null free) -> (found ++ [(v, cs)], free)
      _ -> (found, free ++ [(v, c)])

combination :: [(VarName, Vec)] -> Vec -> Maybe [(VarName, Double)]
combination free c = do
  let lengths = [ max 1.0e-300 (sqrt (dot v v)) | (_, v) <- free ]
      normal = [ [ dot a b / (la * lb) | ((_, b), lb) <- zip free lengths ] | ((_, a), la) <- zip free lengths ]
  answer <- solveSymmetric normal [ dot a c / la | ((_, a), la) <- zip free lengths ]
  let cs = zipWith (/) answer lengths
      rest = foldl (\r (k, (_, v)) -> zipVec (\x y -> x - k * y) r v) c (zip cs free)
  if small rest [c] then Just (zip (map fst free) cs) else Nothing

renderSymmetry :: Symmetry -> String
renderSymmetry s = case s of
  Scaling [(v, _)] d -> "A power law in " ++ v ++ ": doubling it multiplies the result by " ++ showConstant (2 ** d) ++ " (power " ++ neat d ++ ")."
  Scaling ws d -> "Scaling: multiply " ++ intercalate ", " [ v ++ " by s^" ++ neat w | (v, w) <- ws ] ++ " and the result is "
                    ++ (if abs d < 1.0e-6 then "unchanged." else "multiplied by s^" ++ neat d ++ ".")
  Shift ws -> "Shifting: add " ++ intercalate ", " [ neat w ++ "a to " ++ v | (v, w) <- ws ] ++ " and nothing changes."
  Rotation a b -> "Turning the plane of " ++ a ++ " and " ++ b ++ " changes nothing."
  Exchange a b -> a ++ " and " ++ b ++ " can be exchanged."
  Even v -> "The sign of " ++ v ++ " does not matter."
  Odd v -> "Changing the sign of " ++ v ++ " changes the sign of the result."
  where neat x = let r = fromIntegral (round (x * 1.0e4) :: Integer) / 1.0e4 in showConstant (if abs (x - r) < 1.0e-5 then r else x)
