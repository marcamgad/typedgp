-- | Differential equations and conserved quantities from time series.
module DynamicsSpec (tests) where

import Data.Either (isLeft)

import TypedGP.Canonical (Term (..), terms)
import TypedGP.Dynamics
import TypedGP.Eval (eval)
import TypedGP.Fields
import TypedGP.Expr (Expr (..))
import TypedGP.Parse (parseFormula)
import TypedGP.Systems

system :: String -> System
system name = case [ s | s <- developmentSystems ++ testSystems, syName s == name ] of
  (s : _) -> s
  []      -> error ("no system " ++ name)

found :: String -> Double -> (Dynamics, [Equation], Series)
found name noise = case sampleSystem noise 101 (system name) of
  Right (series, laws) -> (either error id (discoverDynamics series), laws, series)
  Left problem -> error problem

-- | The same terms, with coefficients within a tolerance.
right :: Double -> (Dynamics, [Equation], a) -> Bool
right tolerance (d, laws, _) = and (zipWith agree (dyEquations d) laws)
  where
    agree a b = let { p = terms (eqRate a); q = terms (eqRate b) } in length p == length q && all (`isIn` p) q
    isIn t = any (\u -> termFactors u == termFactors t && abs (termCoefficient u - termCoefficient t) <= tolerance)

kept :: String -> Double -> Maybe Invariant
kept name noise = let (d, _, series) = found name noise in discoverInvariant (dyEquations d) series

tests :: [(String, Bool)]
tests =
  [ ("an oscillator is solved to fourth order", abs (last' (simulate harmonic [0, 0.1 .. 3] [1, 0]) - cos 3) < 1.0e-6)
  , ("a path that explodes is stopped", all (all (\x -> abs x < 1.0e10)) (simulate blowUp [0, 0.5 .. 20] [1]))
  , ("times must increase", isLeft (mkSeries ["t", "x"] [ [0, 1] | _ <- [1 .. 30 :: Int] ]))
  , ("a handful of rows is not enough", isLeft (mkSeries ["t", "x"] [ [t, 1] | t <- [1 .. 5] ]))
  , ("smoothing leaves a clean cubic alone", clean)
  , ("predator and prey, exactly", right 1.0e-3 (found "predator-prey" 0))
  , ("and with 5% noise", right 0.05 (found "predator-prey" 0.05))
  , ("the oscillator with noise is not taken for a sine", right 0.05 (found "oscillator" 0.05))
  , ("a pendulum is", right 1.0e-3 (found "pendulum" 0))
  , ("the forecast beats no change", let (d, _, _) = found "predator-prey" 0.01
                                     in and (zipWith (\a b -> snd a < 0.2 * snd b) (dyForecast d) (dyBaseline d)))
  , ("energy of the oscillator", conserves "oscillator" 0 1.0e-6)
  , ("the invariant of predator and prey, with a logarithm", conserves "predator-prey" 0.01 0.01)
  , ("nothing is conserved with friction", maybe True (const False) (kept "van-der-pol" 0))
  , ("one state has no invariant to find", maybe True (const False) (kept "logistic" 0))
  , ("a grid with a hole is refused", isLeft (mkField (drop 1 (gridded (sampleField 0 1 heat)))))
  , ("an uneven grid is refused", isLeft (mkField [ [t * t, x, 0] | t <- [0 .. 20], x <- [0 .. 20] ]))
  , ("the order of the rows does not matter", let f = sampleField 0 1 heat in mkField (reverse (gridded f)) == Right f)
  , ("a field at rest has no terms", fmap flTerms (discoverField (sampleField 0 1 heat) { fdValues = [ [1 | _ <- fieldPlaces] | _ <- fieldTimes ] }) == Right [])
  , ("the heat equation, with 5% noise", fieldRight 0.05 heat)
  , ("the wave that steepens and spreads, with 5% noise", all (fieldRight 0.05) (take 1 testFields))
  , ("a term outside the library is noticed", and [ either (const False) ((> 0.2) . flUnseen) (discoverField (sampleField 0 1 c)) | c <- testFields, fcName c == "forced" ])
  , ("an equation it cannot write forecasts badly or says so in its terms", not (right 0.1 (found "saturation" 0)))
  ]
  where
    heat = case developmentFields of { (c : _) -> c; [] -> error "no fields" }
    gridded f = [ [t, x, u] | (t, us) <- zip (fdTimes f) (fdValues f), (x, u) <- zip (fdPlaces f) us ]
    fieldRight noise c = case discoverField (sampleField noise 1 c) of
      Right l -> length (flTerms l) == length (fcLaw c)
        && and [ any (\(a, _, t') -> t == t' && abs (a - b) < 0.1 * abs b) (flTerms l) | (b, t) <- fcLaw c ]
      Left _ -> False
    rate text = either error id (parseFormula ["x", "v"] text)
    harmonic = [Equation "x" (rate "v") [], Equation "v" (rate "-x") []]
    blowUp = [Equation "x" (Mul (Var "x") (Var "x")) []]
    last' path = case reverse path of { ((x : _) : _) -> x; _ -> 0 }
    clean = case mkSeries ["t", "x"] [ [t, t * t * t - t] | t <- [0, 0.1 .. 3] ] of
      Right s -> and (zipWith (\a b -> abs (a - b) < 1.0e-9) (concatMap snd (srStates (smoothed s))) (concatMap snd (srStates s)))
      Left _ -> False
    -- Constant along a path from a start the search never saw.
    conserves name noise tolerance = case (kept name noise, sampleSystem 0 3 (system name)) of
      (Just q, Right (series, laws)) ->
        let names = map fst (srStates series)
            values = [ eval (zip names row) (inQuantity q) | row <- simulate laws (srTimes series) [1.4, 0.6] ]
        in maximum values - minimum values <= tolerance * maximum (map abs values)
      _ -> False
