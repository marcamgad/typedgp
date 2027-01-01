-- | Validation and fingerprinting of training data.
--
-- The validation cases exist because of one defect: a @NaN@ target was
-- accepted, the evaluator's NaN guard turned the aggregated error into 0,
-- and every formula therefore scored as perfect.
module DatasetSpec (tests) where

import Data.List (isInfixOf, isPrefixOf)

import TypedGP.Config (ErrorMetric (..), classicConfig)
import TypedGP.Data.Dataset
  (Dataset, datasetFingerprint, datasetSize, loadTable, mkDataset, parseDataset, sampleDataset)
import TypedGP.Data.Dataset (datasetPoints, datasetVariables, DataPoint (..))
import TypedGP.Data.Table (Format (..), Separator (..), Table (..), Target (..), Wanted (..), asWritten, columnsNamed, decodeWide, parseDouble)
import TypedGP.Expr (Expr (..))
import TypedGP.Fitness (Fitness (..), badFitness, errorOf, evaluateFitness)
import TypedGP.Random (mkSeed)

rejects :: String -> Either String a -> Bool
rejects needle result = case result of
  Left message -> needle `isInfixOf` message
  Right _      -> False

printOf :: [String] -> [([Double], Double)] -> Either String Integer
printOf names rows = fmap (toInteger . datasetFingerprint) (mkDataset names rows)

-- | Built through 'sampleDataset', which does not validate, so the fitness
-- function's own guard is exercised rather than the parser's.
nanTargets :: Dataset
nanTargets = fst (sampleDataset ["x"] (0, 1) 10 (const (0 / 0)) (mkSeed 1))

-- | Names, rows and target, as they came out of a text.
taken :: Wanted -> String -> Either String ([String], [[Double]])
taken want text = fmap (\(ds, _) -> (datasetVariables ds, [ map snd (dpInputs p) ++ [dpTarget p] | p <- datasetPoints ds ])) (loadTable want text)

noted :: Wanted -> String -> [String]
noted want text = either (const []) (tableNotes . snd) (loadTable want text)

mv, own :: Wanted
mv = columnsNamed ["m", "v"]
own = (columnsNamed ["x", "y"]) { wantNamed = False }

commas :: Format
commas = asWritten { formatDecimalComma = Just True }

one :: Wanted
one = columnsNamed ["p"]

said :: String -> Separator -> [String] -> Wanted
said skip sep names = own { wantFormat = asWritten { formatSeparator = Just sep, formatNames = names, formatSkip = length skip } }

mvRows :: Either String ([String], [[Double]])
mvRows = Right (["m", "v"], [[1, 2, 3], [4, 5.5, 6]])

tests :: [(String, Bool)]
tests =
  [ ("a NaN target is refused, naming the row",
      rejects "row 2: the target is NaN" (parseDataset ["x"] "1 2\n3 NaN\n"))
  , ("a NaN input is refused, naming the column",
      rejects "x is NaN" (parseDataset ["x"] "NaN 2\n"))
  , ("an infinite target is refused",
      rejects "Infinity" (parseDataset ["x"] "1 Infinity\n"))
  , ("a negative infinite input is refused",
      rejects "Infinity" (parseDataset ["x"] "-Infinity 1\n"))
  , ("a value the evaluator would clamp is refused",
      rejects "rescale" (parseDataset ["x"] "1 2e12\n"))
  , ("the largest representable magnitude is accepted",
      fmap datasetSize (parseDataset ["x"] "1e12 -1e12\n") == Right 1)
  , ("NaN targets score worst, never best, under every metric",
      and [ errorOf m nanTargets (Var "x") == badFitness
          | m <- [RMSE, MSE, MAE, Huber 0.1] ])
  , ("NaN targets cannot produce a good total fitness",
      fitTotal (evaluateFitness classicConfig nanTargets (Var "x")) >= badFitness)
  , ("equal data has equal fingerprints",
      printOf ["x"] [([1], 2)] == printOf ["x"] [([1], 2)])
  , ("one changed value changes the fingerprint",
      printOf ["x"] [([1], 2)] /= printOf ["x"] [([1], 2.0000000000000004)])
  , ("row order changes the fingerprint",
      printOf ["x"] [([1], 2), ([3], 4)] /= printOf ["x"] [([3], 4), ([1], 2)])
  , ("column names are fingerprinted unambiguously",
      printOf ["ab", "c"] [([1, 1], 2)] /= printOf ["a", "bc"] [([1, 1], 2)])
  -- A header line -----------------------------------------------------------
  , ("a header line is read, with commas", taken mv "m,v,E\n1,2,3\n4,5.5,6\n" == mvRows)
  , ("names choose the columns, whatever their order", taken mv "E,v,m\n3,2,1\n6,5.5,4\n" == mvRows)
  , ("the header names the inputs when nobody else does", taken own "m;v;E\n1;2;3\n4;5,5;6\n" == mvRows)
  , ("names with spaces and units", taken (columnsNamed ["Mass", "Speed"]) "Mass (kg)\tSpeed (m/s)\tE\n1\t2\t3\n" == Right (["Mass", "Speed"], [[1, 2, 3]]))
  , ("a header with a name that begins like a number is refused", rejects "no name in it may begin like a number" (taken own "exp,2 pi,y\n1,2,3\n"))
  , ("a column called exp becomes exp_", fmap fst (taken own "exp,exp (s),y\n1,2,3\n") == Right ["exp_", "exp__2"])
  , ("one name twice is refused", rejects "twice" (taken own "exp,exp,y\n1,2,3\n"))
  , ("what was chosen is said", noted mv "E,v,m\n3,2,1\n" == ["Columns: m = \"m\", v = \"v\"; target = \"E\".", "First row, line 2: m = 1.0, v = 2.0; target = 3.0."])
  , ("new names no longer go by place", rejects "no such column: \"m\"" (taken mv "a,b,c\n1,2,3\n"))
  , ("one name of two is no guess", rejects "no such column: \"v\"" (taken mv "m,w,E\n1,2,3\n"))
  , ("capitals are no guess", rejects "capital" (taken mv "V,M,E\n1,2,3\n"))
  , ("two columns left: which is the target?", rejects "--target-column" (taken mv "m,v,a,b\n1,2,3,4\n"))
  , ("a time series: the last state is no target by accident", taken (columnsNamed ["t", "p", "q"]) { wantTarget = LastInput } "q,t,p\n3,1,2\n" == Right (["t", "p"], [[1, 2, 3]]))
  , ("a damaged first row is not a header", rejects "line 1: not a number: 1.0O" (taken mv "1.0O,2,3\n4,5,6\n"))
  , ("a first row of NaN is not a header", rejects "NaN" (taken mv "NaN,NaN,NaN\n4,5,6\n"))
  -- Missing values ----------------------------------------------------------
  , ("an empty cell does not shift its row", rejects "line 2: expected 3 value(s), got 4" (taken mv "1,2,3\n4,5.5,,6\n"))
  , ("a separator after a complete row is one cell too many", rejects "got 4" (taken mv "1,2,3,\n4,5.5,6\n") && rejects "got 4" (taken mv "m,v,E\n1,2,3,\n4,5.5,6\n"))
  , ("a missing value is refused, with its line", rejects "line 3: m is missing" (taken mv "m,v,E\n1,2,3\n,5,6\n"))
  , ("it can be left out", taken mv { wantDropMissing = True } "m,v,E\n1,2,3\n,5,6\n9,NA,9\n9,9,nan\n4,5.5,6\n" == mvRows)
  , ("and is counted", "Left out 1 of 2 rows with a missing value; the first is line 3." `elem` noted mv { wantDropMissing = True } "m,v,E\n1,2,3\n,5,6\n")
  , ("words are not missing values", rejects "not a number: red" (taken mv { wantDropMissing = True } "m,v,E\nred,2,3\n"))
  , ("a gap in an unused column does not matter", taken mv { wantTarget = Column "E" } "m,x,v,E\n1,,2,3\n4,NA,5.5,6\n" == mvRows)
  -- Numbers -----------------------------------------------------------------
  , ("1,234 between semicolons is refused", rejects "decimal comma" (taken mv "m;v;E\n1,234;2,345;3,456\n"))
  , ("0,234 is a decimal", taken mv "m;v;E\n0,234;2,345;3,456\n" == Right (["m", "v"], [[0.234, 2.345, 3.456]]))
  , ("a point and a comma are refused", rejects "1.234,5" (taken mv "m;v;E\n1.234,5;2;3\n"))
  , ("(5) is refused, not read as 5", rejects "not a number: (5)" (taken mv "1,2,(5)\n"))
  , ("1. and 1.e2 are numbers", taken mv "1. 1.e2 -3.\n" == Right (["m", "v"], [[1, 100, -3]]))
  , ("a separator inside quotes, and # as well", taken (columnsNamed ["x_1", "y"]) "\"x, #1\",y,z\n1,2,3\n" == Right (["x_1", "y"], [[1, 2, 3]]))
  -- What the first attack broke -------------------------------------------
  , ("an Excel error in the first column is no comment", rejects "line 3: m is missing" (taken mv "m,v,E\n1,2,3\n#N/A,5,6\n"))
  , ("and it is counted when left out", "Left out 1 of 2 rows with a missing value; the first is line 3." `elem` noted mv { wantDropMissing = True } "m,v,E\n1,2,3\n#DIV/0!,5,6\n")
  , ("1.#QNAN and 1.#INF are not 1", rejects "missing" (taken mv "m,v,E\n1,2,1.#QNAN\n") && rejects "not a number" (taken mv { wantDropMissing = True } "1 2 1.#INF\n4 5 6\n"))
  , ("a comment with the names in another order is refused", rejects "removing the #" (taken mv "# E v m\n1 2 3\n"))
  , ("a comment with the names in this order is not", taken mv "# m v E\n1 2 3\n4 5.5 6\n" == mvRows)
  , ("0,1,2 above decimals: names or a row?", rejects "counts up" (taken mv "0,1,2\n0.51,0.62,0.73\n") && rejects "counts up" (taken mv { wantDropMissing = True } ",0,1\n0,0.51,0.62\n"))
  , ("numbers in quotes above numbers without: names?", rejects "are these names" (taken own "\"2019\",\"2020\"\n0.5,0.6\n"))
  , ("12.500 between semicolons is refused", rejects "thousands separator" (taken own "a;y\n12.500;1\n"))
  , ("and beside a decimal comma", rejects "has a point, but" (taken own "a;y\n12.500;1,5\n"))
  , ("2,5 is not two cells when tabs or spaces separate", rejects "" (taken mv "1\t2,5\n") && rejects "" (taken mv "1 2,5\n") && rejects "" (taken (columnsNamed ["a", "b", "c"]) "1 234,5,6\n"))
  , ("a gap between tabs stays a gap", rejects "line 1: v is missing" (taken mv "1\t\t3\n4\t5\t6\n"))
  , ("a header line is never left out as a gap", rejects "" (taken mv { wantDropMissing = True } ",x,2020\n0,1,2\n"))
  , ("a first row of -nan is not a header", rejects "missing" (taken mv "-nan -nan -nan\n1 2 3\n"))
  , ("text after a closing quote is no digit", rejects "after a closing quote" (taken own "a,y\n\"1\" 5,3\n") && rejects "after a closing quote" (taken own "a,y\n\"5\"6,3\n"))
  , ("--5 is no number", rejects "not a number: --5" (taken own "a,y\n--5,3\n") && parseDouble "--5" == Nothing && parseDouble "-5" == Just (-5))
  , ("a quoted cell over two lines is refused", rejects "a quote is opened" (taken own "a,y,n\n1,2,\"x\n3,4,y\"\n"))
  , ("#1,2,3 may be a row", rejects "write a blank after the #" (taken mv "#1,2,3\n4,5,6\n"))
  , ("comments below the first line are refused", and [ rejects "comments must stand above" (taken mv ("m,v,E\n1,2,3\n" ++ c ++ "\n4,5.5,6\n")) | c <- ["# 7,8,9", "#4,5,6"] ])
  , ("an empty cell in columns that stand under each other", rejects "a cell may be empty" (taken mv "1.0       3.0  4.0\n5.0  6.0       7.0\n"))
  , ("without a header line the places are said", any ("No header line" `isPrefixOf`) (noted mv "1,2,3\n"))
  , ("Excel's sep line, old line ends, Fortran's D", taken mv "sep=;\rm;v;E\r1;2;3\r4;5.5D0;6\r" == mvRows)
  , ("a table without rows is refused", rejects "no rows" (taken mv "") && rejects "no row is left" (taken mv { wantDropMissing = True } "m,v,E\n,,\n"))
  -- The four rules after the second attack ---------------------------------
  , ("every name asked for must stand in the header line", rejects "no such column: \"x1\"" (taken (columnsNamed ["x1", "x2"]) "y,x_1,x_2\n1,2,3\n"))
  , ("a comment before the last one counts as well", rejects "line 1, a comment, speaks of \"m\"" (taken mv "# v m E\n# kg m/s J\n1 2 3\n"))
  , ("so does one with units, a word before it, or capitals", and [ rejects "a comment" (taken mv (c ++ "\n1 2 3\n")) | c <- ["# v [m/s]  m [kg]  E [J]", "#Fields: v m E", "# V M E", "# v_ms m_kg E_J", "# 1:v 2:m 3:E", "# col 2 = m"] ])
  , ("and one below the first row", rejects "comments must stand above" (taken mv "1 2 3\n# v m E\n4 5.5 6\n"))
  , ("a comment with the names in order lets the others be", taken mv "# E = m v^2 / 2\n# m [kg], v [m/s], E [J]\n1 2 3\n4 5.5 6\n" == mvRows)
  , ("all comments are shown", any ("\"by hand\", \"in May\"" `isInfixOf`) (noted mv "# by hand\n# in May\n1 2 3\n"))
  , ("row numbers without a name are not the first column", rejects "a cell may be empty" (taken own "   x  y [m]\n0  1.5  2.5\n1  3.5  4.5\n") && rejects "a cell may be empty" (taken own "   flow rate    y\n0        1.5  2.5\n1        3.5  4.5\n"))
  , ("nor are they with one blank between, and the options to type are shown", rejects "say --skip 1 --names \"flow,rate,y\"" (taken own "flow rate y\n1 1.5 2.5\n2 3.5 4.5\n"))
  , ("an empty cell at the edge of a printed table", rejects "a cell may be empty" (taken mv { wantInputs = ["p"] } "12.1  13.2\n      14.2  15.3\n") && rejects "line 1" (taken mv "1  2  3  \n4  5     6\n"))
  , ("columns to the right, to the left, or one gap", and [ taken (said skip Blanks ["m", "v", "E"]) t == Right (["m", "v"], [[1, 2.5, 3], [10, 12.5, 33]]) | (skip, t) <- zip ["", "", "", "-"] ["   1  2.50   3\n  10 12.50  33\n", "1    2.50  3\n10   12.5  33\n", "1 2.5 3\n10 12.5 33\n", "m v E\n   1  2.50   3\n  10 12.50  33\n"] ])
  , ("numbers of the columns below the names", rejects "counts up" (taken own "a;b;y\n1;2;3\n0,51;0,62;0,73\n"))
  , ("codes with zeros in front, too", rejects "counts up" (taken own "a,b,y\n00010,00060,00065\n0.51,0.62,0.73\n"))
  , ("a second line of names that holds numbers", rejects "twice" (taken own "x,x,y\n0,1,0\n0.51,0.62,0.73\n"))
  , ("the first row is shown with its names", noted mv "7,8,9\n" == ["No header line: the numbers begin in line 1. Columns by place: m = column 1, v = column 2, the target = column 3.", "First row, line 1: m = 7.0, v = 8.0; target = 9.0."])
  , ("an unused column shows what a point means", rejects "thousands separator" (taken mv { wantInputs = ["a"], wantTarget = Column "b" } "a,b,note\n12.500,2,\"1.234,50 EUR\"\n"))
  -- The strict format, after the third attack ------------------------------
  , ("decimal commas between tabs are not cut", rejects "expected 2" (taken (columnsNamed ["a"]) "3,7\t4\t\n") && rejects "missing" (taken (columnsNamed ["a"]) "3,7\t\n\t4,2\n") || rejects "decimal comma" (taken (columnsNamed ["a"]) "3,7\t\n\t4,2\n"))
  , ("they are read when the user says so", taken (columnsNamed ["a"]) { wantFormat = asWritten { formatDecimalComma = Just True } } "3,7\t4,2\n" == Right (["a"], [[3.7, 4.2]]))
  , ("a name with a blank in a comment", rejects "a comment" (taken (columnsNamed ["flow rate"]) "# z,flow rate\n1.5,2.5\n") && taken (columnsNamed ["flow rate"]) "# flow rate,z\n1.5,2.5\n" == Right (["flow rate"], [[1.5, 2.5]]))
  , ("one blank between, and an empty cell in every row", rejects "a cell may be empty" (taken (columnsNamed ["p"]) "1.5 5.0 \n 6.0 0.6\n"))
  , ("the names of all columns say how many there are", rejects "holds 3 column(s), got 2" (taken (said "" Blanks ["a", "b", "c"]) "1.5 5.0 \n 6.0 0.6\n"))
  , ("any run of blanks needs them", rejects "needs --names" (taken (said "" Blanks []) "1  2  3\n"))
  , ("column numbers and a separator at every end", rejects "without a name" (taken own "a,b,y,\n1,2,3,\n0.5,0.6,0.7,\n"))
  , ("a percentage shows what a point means", rejects "thousands separator" (taken own { wantInputs = ["a"], wantNamed = True, wantTarget = Column "y" } "a\ty\tn\n12.500\t2\t3,5 %\n"))
  , ("the last row is shown with the words beside it", any ("Last row, line 3, beside \"Insgesamt\"" `isPrefixOf`) (noted own { wantInputs = ["b"], wantNamed = True, wantTarget = Column "y" } "k;b;y\np;2;3\nInsgesamt;6;8\n"))
  , ("empty lines are passed over and counted", any ("Passed over: 1" `isPrefixOf`) (noted mv "1,2,3\n\n4,5.5,6\n"))
  , ("a comma with a blank and one without", rejects "write all alike" (taken mv "1,5, 2\n3,5, 4\n") && taken mv "1, 2, 3\n4, 5.5, 6\n" == mvRows)
  -- After the fourth attack ----------------------------------------------
  , ("decimal commas between blanks, one cell of two in every row", and [ rejects "blank" (taken w { wantDropMissing = True } "3,7 \n 7,8\n") | w <- [one, one { wantFormat = commas }, said "" (Mark ',') ["p", "q"]] ])
  , ("whole rows of them are read when the user says so", taken one { wantFormat = commas } "3,7 4,2\n7,8 1,5\n" == Right (["p"], [[3.7, 4.2], [7.8, 1.5]]))
  , ("a blank before a comma", rejects "blank before a comma" (taken mv "1,5 ,2\n3,5 ,4\n") && taken mv "1 , 2 , 3\n4 , 5.5 , 6\n" == mvRows)
  , ("--decimal comma is not passed over", and [ rejects "" (taken one { wantFormat = f } "1,5\n3,4\n") | f <- [commas, commas { formatSeparator = Just (Mark ',') }] ])
  , ("decimals in quotes, and commas between", rejects "Say --separator comma" (taken one { wantFormat = commas } "\"1,5\",2\n3,4\n") && taken one { wantFormat = commas { formatSeparator = Just (Mark ',') } } "\"1,5\",2\n3,4\n" == Right (["p"], [[1.5, 2], [3, 4]]))
  , ("a stated separator leaves no other over", rejects "tabs are left over" (taken (said "" (Mark ',') ["p", "q"]) "3,7\t\n\t7,8\n") && rejects "empty cell between tabs" (taken (said "" Blanks ["p", "q"]) "1.5\t5.25\t\n\t6.5\t0.6\n") && rejects "semicolon that is left over" (taken (said "" (Mark ',') ["p", "q"]) "1,2;3\n4,5;6\n"))
  , ("a refusal names the option", and [ rejects o (taken w t) | (o, w, t) <- [("--skip", own, "My data\na,y\n1,2\n"), ("--skip", own, "a,y\nm,s\n1,2\n"), ("--separator \"|\"", own, "a|b\n1|2\n"), ("--decimal comma", one, "1,5 2,5\n")] ])
  , ("words beside a number settle no comma", rejects "" (taken own { wantInputs = ["a"], wantNamed = True, wantTarget = Column "b" } "a;b;note\n1,234;3;1,5 kg?\n"))
  , ("a # among the names", rejects "does a comment begin there" (taken own "x,y,z # t\n1,2,3\n"))
  , ("longer names in a comment, in another order", rejects "stands at another place" (taken (columnsNamed ["x", "z"]) "# ypos xpos zpos\n1 2 3.5\n"))
  , ("a line of totals inside the table", any ("Line 3 says \"Total\"" `isPrefixOf`) (noted own { wantInputs = ["b"], wantNamed = True, wantTarget = Column "y" } "k;b;y\np;2;3\nTotal;2;3\nq;6;8\n"))
  , ("UTF-16, both ways round", decodeWide "\xFF\xFE\&1\0,\0" == Right "1," && decodeWide "\xFE\xFF\0\&1\xD8\x35\xDE\xFC" == Right "1\x1D6FC" && rejects "damaged" (decodeWide "\xFF\xFE\&1"))
  ]
