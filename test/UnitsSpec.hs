-- | Dimensional analysis: reading units, checking formulas, reducing problems.
module UnitsSpec (tests) where

import Data.Either (isLeft, isRight)

import TypedGP.Columns (predictions)
import TypedGP.Config (Config (..), defaultConfig)
import TypedGP.Data.Dataset (Dataset, datasetTargets, mkDataset)
import TypedGP.Equivalence (Comparison (..), Equivalence (..), compareLaws)
import TypedGP.Expr (Expr (..))
import TypedGP.Parse (parseFormula)
import TypedGP.Random (mkSeed, nextRange)
import TypedGP.UnitSearch
import TypedGP.Units
import TypedGP.Vector (toList)

unit :: String -> Unit
unit = either error id . parseUnit

dims :: String -> [(String, Dimension)]
dims = map (fmap unitDimension) . either error id . parseUnits

formula :: String -> Expr
formula = either error id . parseFormula ["m", "v", "x", "t", "g"]

checked :: String -> Either String Dimension
checked = dimensionOf (dims "m=kg, v=m/s, x=m, t=s, g=m/s^2") . formula

is :: String -> String -> Bool
is e u = checked e == Right (unitDimension (unit u))

-- | Thirty rows of a law in m and v, each between 1 and 4.
energy :: (Double, Double, Double) -> Dataset
energy (km, kv, ke) = either error id (mkDataset ["m", "v"]
  [ ([m * km, v * kv], 0.5 * m * v * v * ke) | (m, v) <- draws (30 :: Int) (mkSeed 5) ])
  where draws 0 _ = []
        draws k s = let (a, s1) = nextRange 1 4 s; (b, s2) = nextRange 1 4 s1 in (a, b) : draws (k - 1) s2

quick :: Config
quick = defaultConfig { cfgVariables = ["m", "v"], cfgPopulationSize = 60, cfgGenerations = 5 }

search :: [(String, String)] -> String -> Dataset -> Either String UnitResult
search units target ds = searchWithUnits quick [ (n, unitDimension (unit u)) | (n, u) <- units ]
  (unitDimension (unit target)) ds (mkSeed 1)

tests :: [(String, Bool)]
tests =
  [ ("a joule is a newton metre", unit "J" == unit "N m")
  , ("and a watt second, and a volt coulomb", unit "J" == unit "W s" && unit "J" == unit "V C")
  , ("everything after a slash is below it", unit "J / mol K" == unit "J mol^-1 K^-1")
  , ("prefixes and derived units have sizes", unitSize (unit "km") == 1000 && abs (unitSize (unit "km/h") - 1 / 3.6) < 1.0e-12)
  , ("a unit wins over a prefix: min, not milli-inch", unitDimension (unit "min") == unitDimension (unit "s"))
  , ("a misspelt unit is refused, a braced one is new",
      isLeft (parseUnit "metre") && isRight (parseUnit "{dollar} / kg"))
  , ("a missing unit name is refused", isLeft (parseUnits "m") && isLeft (parseUnit "m /"))

  , ("distance plus distance is a distance", "x + 2 x" `is` "m")
  , ("distance plus time is refused", isLeft (checked "x + t"))
  , ("velocity, acceleration, energy", "x / t" `is` "m/s" && "x / t^2" `is` "m/s^2" && "0.5 m v^2" `is` "J")
  , ("roots halve the units", "sqrt(x / g)" `is` "s" && "(x^2)^0.5" `is` "m")
  , ("a function needs a plain number", isLeft (checked "sin(x)") && "sin(v t / x)" `is` "1")
  , ("so does an exponent", isLeft (checked "x^t") && isLeft (checked "x^0.123457"))
  , ("a plain number cannot be added to a length", isLeft (checked "x + 3"))
  , ("what a coefficient has to carry is named",
      map snd (neededUnits (dims "x=m, t=s") (unitDimension (unit "m")) (formula "3 t + 2 x"))
        == [Right (unitDimension (unit "m/s")), Right []]
      || map snd (neededUnits (dims "x=m, t=s") (unitDimension (unit "m")) (formula "3 t + 2 x"))
        == [Right [], Right (unitDimension (unit "m/s"))])

  , ("energy from mass and speed leaves nothing to search",
      fmap (map rdGroups) (reductions (dims "m=kg, v=m/s") (unitDimension (unit "J"))) == Right [[]])
  , ("five quantities in three units leave two groups",
      case reductions (dims "p=Pa, rho=kg/m^3, v=m/s, g=m/s^2, h=m") (unitDimension (unit "Pa")) of
        Right rs@(r : _) -> all ((== 2) . length . rdGroups) rs && not (null (rdScale r))
        _ -> False)
  , ("every group is without units, every scale has the target's", all sound (either (const []) id
      (reductions (dims "p=Pa, rho=kg/m^3, v=m/s, g=m/s^2, h=m") (unitDimension (unit "Pa")))))
  , ("a missing constant is reported", isLeft (reductions (dims "m=kg, r=m") (unitDimension (unit "N"))))
  , ("inputs without units are left alone",
      fmap (map (length . rdGroups)) (reductions (dims "a=1, b=1") []) == Right [2])
  , ("undoing a reduction gives the formula back", undone)

  , ("the law is found with nothing but the units", lawOf' (search [("m", "kg"), ("v", "m/s")] "J" (energy (1, 1, 1))) (formula "0.5 m v^2"))
  , ("grams and kilometres per hour give the same law after conversion", sameInOtherUnits)
  , ("a constant of nature can be supplied",
      fmap (length . toList . datasetTargets) (addConstants [("c", 3)] (energy (1, 1, 1))) == Right 30)
  ]
  where
    sound r = productOf (rdScale r) == unitDimension (unit "Pa") && all (null . productOf . snd) (rdGroups r)
    table = dims "p=Pa, rho=kg/m^3, v=m/s, g=m/s^2, h=m"
    productOf ws = either (const [("?", 1)]) id (dimensionOf table (restore (Reduction ws []) (Const 1)))

    -- Predictions of f on the small table, times the scale, are predictions of
    -- the restored formula on the big one.
    undone = case reductions (dims "m=kg, v=m/s, x=m") (unitDimension (unit "J")) of
      Right (r : _) | Right small <- reduceDataset r big ->
        let f = Add (Const 2) (Sin (foldr Mul (Const 1) (map (Var . fst) (rdGroups r))))
            whole = toList (predictions big (restore r f))
            parts = zipWith (*) (toList (predictions small f)) (toList (predictions big (restore r (Const 1))))
        in and (zipWith (\a b -> abs (a - b) <= 1.0e-12 * abs a) whole parts)
      _ -> False
    big = either error id (mkDataset ["m", "v", "x"] [ ([a, b, a + b], a) | a <- [1, 2, 3], b <- [2, 5] ])

    lawOf' found law = case found of
      Right r -> cmpLevel (compareLaws [energy (1, 1, 1)] law (urLaw r)) <= SameValues
      Left _  -> False

    sameInOtherUnits =
      let units = either error id (parseUnits "m=g, v=km/h")
      in case toBaseUnits units (unit "kJ") (energy (1000, 3.6, 1.0e-3)) of
           Right ds -> lawOf' (search [("m", "kg"), ("v", "m/s")] "J" ds) (formula "0.5 m v^2")
           Left _ -> False
