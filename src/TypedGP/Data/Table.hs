-- | Reading a table of numbers from a text file.
--
-- One rule stands above the others: __nothing is guessed__. By itself this
-- module accepts one small format, and refuses everything else with a hint.
-- What another file means has to be said by the user: which sign separates,
-- which one marks decimals, how many lines come before the table, and what
-- its columns are called. Three attacks on a reader that recognised many
-- styles found a new way to a wrong number each time.
--
-- The format. Commas, semicolons or tabs stand between the values, or, without
-- a header line, exactly one blank. Every line has the same number of cells.
-- The names in a header line are words and all different. Decimals have a
-- point; between semicolons a comma will do. Comments stand above the table.
module TypedGP.Data.Table
  ( Wanted (..)
  , Target (..)
  , columnsNamed
  , Format (..)
  , Separator (..)
  , separatorNamed
  , asWritten
  , Table (..)
  , readTable
  , decodeWide
  , parseDouble
  , splitOn
  ) where

import Data.Char (chr, isAlpha, isAlphaNum, isDigit, ord, toLower, toUpper)
import Data.List (dropWhileEnd, intercalate, isPrefixOf, nub, stripPrefix, (\\))
import Data.Maybe (isJust, isNothing)

-- | What to take from the table.
data Wanted = Wanted
  { wantInputs :: [String]
  , wantNamed :: Bool
    -- ^ The user named the inputs. If not, a header line names them.
  , wantTarget :: Target
  , wantDropMissing :: Bool
    -- ^ Leave out rows with a missing value; they are refused otherwise.
  , wantFormat :: Format
  }

data Target
  = LastOne
    -- ^ The last column, or with a header the only one that is not an input.
  | LastInput
    -- ^ The last of 'wantInputs' (for a time series, where all are states).
  | Column String

-- | What the user says about the file.
data Format = Format
  { formatSeparator :: Maybe Separator
  , formatDecimalComma :: Maybe Bool
  , formatSkip :: Int
    -- ^ Lines before the table, to be left out.
  , formatNames :: [String]
    -- ^ The names of all columns of the file; then no line of it holds names.
  }

data Separator
  = Mark Char
    -- ^ Every such sign ends a cell, so that nothing between two is an empty cell.
  | Blanks
    -- ^ Any run of blanks and tabs. Empty cells cannot be seen then, so the
    -- names of all columns must be given: they say how many there are.
  deriving Eq

-- | Nothing said: the format described above.
asWritten :: Format
asWritten = Format Nothing Nothing 0 []

separatorNamed :: String -> Maybe Separator
separatorNamed name = case name of
  "comma" -> Just (Mark ',')
  "semicolon" -> Just (Mark ';')
  "tab" -> Just (Mark '\t')
  "blank" -> Just (Mark ' ')
  "blanks" -> Just Blanks
  [c] | not (isAlphaNum c), c `notElem` "\"#+-." -> Just (Mark c)
  _ -> Nothing

columnsNamed :: [String] -> Wanted
columnsNamed names = Wanted names True LastOne False asWritten

data Table = Table
  { tableInputs :: [String]
  , tableTarget :: String
  , tableRows :: [([Double], Double)]
  , tableNotes :: [String]
    -- ^ How the table was read, and which rows were left out.
  }

-- | A cell, and whether it stood in quotes.
type Cell = (Bool, String)

readTable :: Wanted -> String -> Either String Table
readTable want text
  | '\0' `elem` text = Left "the file holds zero bytes, so it is no text table; save a spreadsheet as CSV first"
  | otherwise = do
      (sep, table) <- case map snd body of
        [] -> Left "the table has no rows"
        ls -> do
          sep <- maybe (chosen ls) Right (maybe (formatSeparator format) Just declared)
          if sep == Blanks && null given
            then Left "--separator blanks needs --names with the names of all columns, because an empty cell cannot be seen between blanks"
            else Right ()
          leftOver sep
          mapM_ (lineAllowed sep) body
          rows <- mapM (\(n, l) -> either (Left . at n) (Right . (,) n) (cells sep l)) [ x | x@(_, l) <- body, everyCell sep || not (all isSpaceChar l) ]
          unusedDecimals sep rows
          -- A line of names has no decimals.
          let named = null given && maybe False (isHeader . snd) (safeHead rows)
          if sep == Mark ',' then evenCommas (drop (if named then 1 else 0) body) else Right ()
          Right (sep, rows)
      case table of
        [] -> Left "the table has no rows"
        (n, first) : rest
          | not (null given) -> withNames sep given table
          | isHeader first -> do
              header sep n first
              if null rest then Left "the file has a header line but no rows" else Right ()
              -- One number beside an empty cell is a row with a gap.
              if length (filter (not . null . snd) (concatMap snd (take 1 rest))) > 1
                then firstRow (sayThese (maybe n fst (safeHead rest)) (map snd first)) rest else Right ()
              withNames sep (map snd first) rest
          | Just c <- safeHead (filter isWord (map snd first)) ->
              Left (at n ("not a number: " ++ c ++ ". If this is a header line, no name in it may begin like a number and none may be empty" ++ sayNames))
          | Column _ <- wantTarget want -> Left ("--target-column needs a header line, and line " ++ show n ++ " is not one" ++ sayNames)
          | otherwise -> do
              if all fst first && not (all (all fst . snd) rest)
                then Left (at n ("quotes around every value, and not in the lines below; are these names?" ++ sayNames)) else Right ()
              firstRow sayNames table
              let k = length names
                  names = case wantTarget want of
                    LastInput -> wantInputs want
                    _         -> wantInputs want ++ ["the target"]
              mapM_ (width ("expected " ++ show k ++ " value(s)") k) table
              mapM_ (maybeRow k sep) comments
              namesInComments k
              (found, said) <- numbers want sep names table table
              Right (Table (take (k - 1) names) (maybe "" id (safeLast names)) found
                ([ "No header line: the numbers begin in line " ++ show n ++ ". Columns by place: " ++ intercalate ", " [ v ++ " = column " ++ show i | (v, i) <- zip names [1 :: Int ..] ] ++ "." ] ++ before ++ said))
  where
    format = wantFormat want
    given = formatNames format
    at n why = "line " ++ show n ++ ": " ++ why
    show' n = "\"" ++ n ++ "\""
    sayNames = "; to name the columns yourself, use --names, and --skip for lines above the numbers"

    -- The options to type, if the names are what they seem to be.
    sayThese n names = "; or, if every column has one of these names, say --skip " ++ show n ++ " --names \"" ++ intercalate "," (distinct
      [ if null c then "c" ++ show i else filter (`notElem` ",\"") c | (i, c) <- zip [1 :: Int ..] names ]) ++ "\""

    allLines = zip [1 ..] (physicalLines text)
    -- Excel's own first line, "sep=;".
    (declared, content) = case drop (formatSkip format) allLines of
      (_, l) : rest | Just [ch] <- stripPrefix "sep=" (map toLower (dropWhileEnd (== ' ') l)), ch `elem` ";,\t|" -> (Just (Mark ch), rest)
      ls -> (Nothing, ls)
    (top, body0) = span (\(_, l) -> all isSpaceChar l || isComment l) content
    comments = [ (n, l) | (n, l) <- top, not (all isSpaceChar l) ]
    body = filter (not . null . snd) body0
    gaps = [ n | (n, []) <- body0, n < maybe 0 fst (safeLast body) ]

    before = [ "Left out as asked: the first " ++ show (formatSkip format) ++ " line(s)." | formatSkip format > 0 ]
      ++ [ "The comments say: " ++ intercalate ", " (map show' (take 5 cs)) ++ (if length cs > 5 then " and " ++ show (length cs - 5) ++ " more." else ".")
         | let cs = filter (any isAlphaNum) (map (commentText . snd) comments), not (null cs) ]
      ++ [ "Passed over: " ++ show (length gaps) ++ " empty line(s) inside the table; the first is line " ++ show n ++ "." | n : _ <- [gaps] ]

    withNames sep names rows = do
      mapM_ (width ((if null given then "the header line names " else "--names holds ") ++ show (length names) ++ " column(s)") (length names)) rows
      (ins, out, notes) <- choose want names
      (found, said) <- numbers want sep (map fst ins ++ [fst out]) rows [ (n, pickAll (map snd ins ++ [snd out]) r) | (n, r) <- rows ]
      Right (Table (map fst ins) (fst out) found (notes ++ before ++ said))

    width what k (n, r) | length r == k = Right ()
                        | otherwise = Left (at n (what ++ ", got " ++ show (length r) ++ hint))
      where hint | k < length r, any (any isSpaceChar . snd) r = "; if commas mark decimals, say --decimal comma"
                 | null given = "; leave out lines above the table with --skip"
                 | otherwise = ""

    -- The sign and the number of cells are said, so every sign ends a cell.
    everyCell sep = isJust (formatSeparator format) && not (null given) && sep `elem` [Mark '\t', Mark ' ']

    lineAllowed sep (n, l)
      | isComment l = Left (at n "a # at the start of a line below the first one; comments must stand above the table, and a row must not begin with a #")
      | everyCell sep = Right ()
      | all isSpaceChar l, sep `elem` [Mark '\t', Mark ' ', Blanks] = Left (at n "only blanks; is this a row of empty cells? Remove the line")
      | sep == Mark ' ', uneven (unquoted l) =
          Left (at n "blanks at an end of the line, or more than one between two values, so a cell may be empty. Put exactly one between all values, or use --separator blanks with --names, and --skip for lines above the numbers")
      | otherwise = Right ()
    uneven l = take 1 l == " " || or (zipWith (\a b -> a == ' ' && b == ' ') l (drop 1 l ++ " "))

    -- Where commas separate, blanks tell nothing only if every comma has some after it. Otherwise 1,5, 2 or
    -- 3,7 and a blank may hold decimal commas.
    evenCommas rows
      | null after || and after = Right ()
      | or after = refuse (\u -> any snd (commasOf u)) "a blank after some commas and not after others"
      | otherwise = refuse loose "a blank before a comma or at an end of the line, and none after the commas"
      where
        texts = [ (n, unquoted l) | (n, l) <- rows ]
        after = map snd (concatMap (commasOf . snd) texts)
        commasOf u = [ ((), blank) | (',', blank) <- zip u (map isSpaceChar (drop 1 u) ++ [False]) ]
        loose u = maybe False isSpaceChar (safeHead u) || maybe False isSpaceChar (safeLast u) || or (zipWith (\x y -> isSpaceChar x && y == ',') u (drop 1 u))
        refuse bad why = case filter (bad . snd) texts of
          (n, _) : _ -> Left (at n (why ++ "; is a comma a decimal comma, or a cell empty? If commas mark decimals, say --decimal comma and --separator; if they separate, write all alike"))
          [] -> Right ()

    -- Signs that a stated separator leaves over.
    leftOver sep
      | sep == Blanks, (n, _) : _ <- filter (any (all isSpaceChar) . splitOn '\t' . snd) [ x | x@(_, l) <- texts, '\t' `elem` l ] =
          Left (at n "an empty cell between tabs, which --separator blanks cannot see; say --separator tab")
      | Mark c <- sep, c /= '\t', (n, _) : _ <- filter (elem '\t' . snd) texts = Left (at n "tabs are left over; does --separator tab fit better?")
      | Mark c <- sep, c /= ';', not (null texts), all (elem ';' . snd) texts = Left "every line holds a semicolon that is left over; does --separator semicolon fit better?"
      | otherwise = Right ()
      where texts = [ (n, unquoted l) | (n, l) <- body ]

    -- The separator, if the user says nothing about it. With --decimal comma a comma between digits separates nothing.
    chosen ls = do
      sep <- separator ls
      if sep /= Mark ',' || formatDecimalComma format /= Just True || not between then Right sep
        else if others then Left "commas between digits, and others; which ones separate? Say --separator comma if all do that stand outside quotes"
        else Right (Mark ' ')
      where (between, others) = commasIn ls

    -- Both said, and no cell with a decimal comma: then every comma stands where the user says that it marks decimals.
    unusedDecimals sep rows
      | sep == Mark ',', formatDecimalComma format == Just True, fst (commasIn (map snd body)), not (any (any (decimalComma . snd) . snd) rows) =
          Left "--decimal comma was said, but every comma separates here. Leave it out if the commas separate, or say another --separator"
      | otherwise = Right ()

    commasIn ls = (or marks, not (and marks))
      where marks = [ isDigit x && isDigit z | l <- ls, let u = unquoted l, (x, ',', z) <- zip3 (' ' : u) u (drop 1 u ++ " ") ]

    -- The first row of numbers, where names in numbers could stand.
    firstRow hint ((n, r) : below)
      | countsUp r (map snd below) = Left ("line " ++ show n ++ " counts up in whole numbers, or holds codes with a zero in front. Are these names, or a row?" ++ hint)
    firstRow _ _ = Right ()

    header sep n cs
      | any null (drop 1 names) = Left (at n ("a column without a name" ++ sayThese n names))
      | c : _ <- names \\ nub names = Left (at n ("the header line has " ++ show' c ++ " twice; every column needs a name of its own" ++ sayThese n names))
      | c : _ <- [ c | (False, c) <- cs, '#' `elem` c ] = Left (at n ("a # in " ++ show' c ++ "; does a comment begin there? Put the name in quotes" ++ sayThese n names))
      | sep == Mark ' ', not (all fst cs) = Left (at n ("names with blanks between them, and a name may hold a blank. Put every name in quotes" ++ sayThese n names))
      | otherwise = Right ()
      where names = map snd cs

    -- A comment that could be a row whose first cell begins with a #.
    maybeRow k sep (n, l)
      | '#' : c : _ <- t, c `elem` ",;\t" = unclear
      | '#' : c : _ <- t, not (isSpaceChar c), Right (_ : others) <- cells sep t, length others + 1 == k
      , all (\(_, o) -> missing o || take 1 o == "#" || isJust (cellNumber True o)) others = unclear
      | otherwise = Right ()
      where t = dropWhile isSpaceChar l
            unclear = Left (at n "this may be a comment, or a line of the table that begins with a #; write a blank after the # of a comment, or remove the #")

    -- Comments never choose the columns. But where they use a word of a name
    -- in use, one must list the names in the order of the columns.
    namesInComments k
      | (n, v) : _ <- spoken, not (any inOrder lists) || any elsewhere lists = Left ("line " ++ show n ++ ", a comment, speaks of " ++ show' v ++ ", and the comments do not list the names in the order used here: "
          ++ intercalate ", " asked ++ ". Give the names of all columns with --names, or make that line the header line by removing the #")
      | (l, v) : _ <- [ (l, v) | l <- lists, all (\v -> any (begins v) l) asked, (v, t) <- zip asked l, not (begins v t) ] =
          Left ("a comment has the names " ++ intercalate ", " (map show' l) ++ ", and " ++ show' v ++ " stands at another place in the order used here: "
            ++ intercalate ", " asked ++ ". Give the names of all columns with --names, or make that line the header line by removing the #")
      | otherwise = Right ()
      where
        asked = wantInputs want
        begins v t = not (null v) && map toLower v `isPrefixOf` map toLower t
        said = map (\(n, l) -> (n, commentText l)) comments
        lists = concatMap (listsOf k . snd) said
        spoken = [ (n, v) | (n, c) <- said, v <- asked, speaksOf k v c ]
        used = nub (map snd spoken)
        inOrder l = and [ called v t | (v, t) <- zip asked l, v `elem` used ]
        elsewhere l = or [ called v t | (i, v) <- zip [0 :: Int ..] asked, v `elem` used, (j, t) <- zip [0 ..] l, i /= j ]

commentText :: String -> String
commentText = trim . dropWhile (`elem` "# ") . dropWhile isSpaceChar

-- | A line that begins with @#@. The error signs of Excel, such as @#N/A@,
-- are values.
isComment :: String -> Bool
isComment l = take 1 t == "#" && not (excelError t)
  where t = dropWhile isSpaceChar l

-- | The text of a UTF-16 file from its bytes, the byte order mark included.
decodeWide :: String -> Either String String
decodeWide bytes = case map ord bytes of
  0xFF : 0xFE : r -> units (\a b -> a + 256 * b) r >>= text
  0xFE : 0xFF : r -> units (\a b -> 256 * a + b) r >>= text
  _ -> Left "no UTF-16 file"
  where
    units join (a : b : r) = (join a b :) <$> units join r
    units _ [] = Right []
    units _ _ = broken
    text (a : b : r) | a >= 0xD800, a < 0xDC00, b >= 0xDC00, b < 0xE000 = (chr (0x10000 + (a - 0xD800) * 0x400 + b - 0xDC00) :) <$> text r
    text (a : r) | a >= 0xD800, a < 0xE000 = broken
                 | otherwise = (chr a :) <$> text r
    text [] = Right []
    broken = Left "the file is written in UTF-16 and damaged"

-- | Lines, whichever way they end. A final Ctrl-Z is the end mark of DOS.
physicalLines :: String -> [String]
physicalLines = lines . ends . dropByteOrderMark
  where
    ends ('\r' : '\n' : r) = '\n' : ends r
    ends ('\r' : r) = '\n' : ends r
    ends "\x1a" = []
    ends (c : r) = c : ends r
    ends [] = []

excelError :: String -> Bool
excelError t = any (`isPrefixOf` map toUpper t) ["#N/A", "#DIV/0!", "#REF!", "#VALUE!", "#NUM!", "#NAME?", "#NULL!", "#SPILL!", "#CALC!", "####"]

-- | The sign between the cells, from all lines of the table together.
separator :: [String] -> Either String Separator
separator ls
  | has ';', has '\t' = Left "the table holds semicolons and tabs; say which one separates, with --separator semicolon or --separator tab"
  | has ';' = Right (Mark ';')
  | has '\t' = Right (Mark '\t')
  | has ',' = Right (Mark ',')
  | not (null ls), all (elem '|') bare = Left "every line holds a |; if it separates, say --separator \"|\""
  | otherwise = Right (Mark ' ')
  where bare = map unquoted ls
        has c = any (elem c) bare

-- | The text outside quotes, with a letter for each quote sign.
unquoted :: String -> String
unquoted l | '"' `elem` l = go False l
           | otherwise = l
  where
    go _ [] = []
    go q (c : cs) | c == '"' = 'q' : go (not q) cs
                  | q = go q cs
                  | otherwise = c : go q cs

-- | The cells of a line. Quotes must stand around a whole cell.
cells :: Separator -> String -> Either String [Cell]
cells sep l
  | '"' `notElem` l = Right (case sep of
      Blanks -> [ (False, w) | w <- words' l ]
      Mark s -> [ (False, trim c) | c <- splitOn s l ])
  | otherwise = go (ahead l)
  where
    ends c = case sep of { Blanks -> isSpaceChar c; Mark s -> c == s }
    ahead = dropWhile (\c -> isSpaceChar c && (sep == Blanks || not (ends c)))
    go ('"' : r) = do
      (c, after) <- quoted r
      case ahead' after of
        [] -> Right [(True, trim c)]
        x : more | ends x -> ((True, trim c) :) <$> next more
        _ -> Left "text after a closing quote"
    go r = let (c, rest) = break ends r in
      if '"' `elem` c then Left "a quote sign inside a cell; quotes must stand around the whole cell"
        else ((False, trim c) :) <$> (case rest of { [] -> Right []; _ : more -> next more })
    ahead' = if sep == Blanks then id else ahead
    next more | sep == Blanks, all isSpaceChar more = Right []
              | otherwise = go (ahead more)
    words' t = case dropWhile isSpaceChar t of
      [] -> []
      u  -> let (w, r) = break isSpaceChar u in w : words' r

-- | The text up to the closing quote. Two quotes together stand for one.
quoted :: String -> Either String (String, String)
quoted s = case break (== '"') s of
  (a, '"' : '"' : r) -> (\(b, after) -> (a ++ '"' : b, after)) <$> quoted r
  (a, '"' : r)       -> Right (a, r)
  _                  -> Left "a quote is opened and not closed on the same line"

-- | A header line holds words, and nothing that begins like a number.
isHeader :: [Cell] -> Bool
isHeader cs = any (\c -> isWord c && not (missing c)) named && all isWord named
  where named = filter (not . null) (map snd cs)

isWord :: String -> Bool
isWord c = any isAlpha c && not (missingNumber c) && case dropWhile (`elem` "+-.,") c of
  k : _ -> not (isDigit k)
  []    -> False

-- | A plain whole number of up to nine digits.
wholeNumber :: String -> Maybe Int
wholeNumber c | not (null c), length c < 10, all isDigit c = Just (foldl (\t d -> 10 * t + fromEnum d - fromEnum '0') 0 c)
              | otherwise = Nothing

-- | Whole numbers that go up by one, or codes with zeros in front, above numbers of which half or more are
-- not whole, or all of one column: numbers of columns, or a row by chance?
countsUp :: [Cell] -> [[Cell]] -> Bool
countsUp cs rest
  | Just (a : more) <- mapM (wholeNumber . (\c -> case c of { '+' : d -> d; _ -> c })) (filter (not . null) texts) =
      (length (filter null texts) == 0 || length (filter null texts) == 1 && take 1 texts == [""])
        && (and (zipWith (==) more [a + 1 ..]) || any code texts) && (not (null more) || any null texts)
        && (2 * count broken >= count (not . missing . snd) && count broken > 0 || any allBroken (columns rest))
  | otherwise = False
  where
    texts = map snd cs
    -- 00010 is a code and no quantity.
    code c = take 1 c == "0" && length c > 1
    -- A column of which all values below, two or more, are no whole numbers.
    allBroken c = let there = filter (not . missing . snd) c in length (take 2 there) == 2 && all broken there
    columns rows = [ concatMap (take 1 . drop i) rows | i <- [0 .. length cs - 1] ]
    count f = length (filter f (concat rest))
    broken (_, c) = not (missing c) && wholeNumber (dropWhile (== '-') c) == Nothing && isJust (cellNumber True c)

-- | The names a comment may list, if it lists @k@ of them: all of it or the
-- part after a colon, cut at commas or at blanks, without units in brackets.
listsOf :: Int -> String -> [[String]]
listsOf k c = [ l | part <- parts (outside c), cutter <- [atSigns, words . map (\x -> if x `elem` ",;|" then ' ' else x)], let l = map unnumbered (cutter part), length l == k ]
  where
    parts t = t : [ drop 1 rest | (i, ':') <- zip [0 ..] t, let rest = drop i t ]
    atSigns = map trim . foldr (\x acc -> if x `elem` ",;|\t" then "" : acc else case acc of { w : ws -> (x : w) : ws; [] -> [[x]] }) [""]
    outside = go (0 :: Int)
      where
        go _ [] = []
        go d (x : xs) | x `elem` "([{" = go (d + 1) xs
                      | x `elem` ")]}" = ' ' : go (max 0 (d - 1)) xs
                      | d > 0 = go d xs
                      | otherwise = x : go d xs
    unnumbered t = case span isDigit t of
      (_ : _, x : r) | x `elem` ":=)", not (null r) -> trim r
      _ -> t

called :: String -> String -> Bool
called v t = t == v || plainName t == v || plainName t == plainName v

-- | Does a comment use a word of this name? Words are letters only, so that
-- @x_m@ and @x1@ speak of @x@. The article "a" in a sentence is no name.
speaksOf :: Int -> String -> String -> Bool
speaksOf k v c = or [ w `elem` own && not (article w next) | (w, next) <- zip ws (drop 1 ws ++ [""]) ]
  where
    ws = wordsOf c
    own = wordsOf v
    wordsOf = words . map (\x -> if isAlpha x then toLower x else ' ')
    article w next = w == "a" && length ws > k + 1 && length next > 2

-- | A number with a comma for its point: digits, one comma, digits.
decimalComma :: String -> Bool
decimalComma c = case break (== ',') (dropWhile (`elem` "+-") c) of
  (a, ',' : b) -> all isDigit a && (case span isDigit b of
    (f, r) -> not (null f) && (null r || (take 1 r `elem` ["e", "E"] && all (\k -> isDigit k || k `elem` "+-") (drop 1 r))))
  _ -> False

-- | Digits in groups of three, as thousands are written: 1,234 or 12,345.6
groups :: Char -> String -> Bool
groups mark c = case splitOn mark whole of
  g : gs@(_ : _) -> length g `elem` [1 .. 3] && all isDigit g && take 1 g /= "0" && all (\x -> length x == 3 && all isDigit x) gs
  _ -> False
  where whole = takeWhile (\k -> isDigit k || k == mark) (dropWhile (`elem` "+-") c)

-- | How programs write that there is no value.
missing :: String -> Bool
missing c = null c || length c < 16 && (missingNumber c || map toLower c `elem` ["na", "n/a", "<na>", "null", "none", "nil", "nat", "missing", "void", "\\n", "(null)", "?", "-", "--", "."] || excelError c)

-- | "Not a number", in its many spellings, and infinity.
missingNumber :: String -> Bool
missingNumber c = low == "nan" || any (`isPrefixOf` low) ["nan(", "1.#qnan", "1.#snan", "1.#ind"] || endless c
  where low = dropWhile (`elem` "+-") (map toLower c)

-- | Infinity is a value that cannot be used, and not a missing one.
endless :: String -> Bool
endless c = low `elem` ["inf", "infinity"] || "1.#inf" `isPrefixOf` low
  where low = dropWhile (`elem` "+-") (map toLower c)

-- | The inputs and the target: name and place of each.
choose :: Wanted -> [String] -> Either String ([(String, Int)], (String, Int), [String])
choose want raws = do
  target <- case wantTarget want of
    Column n -> Just <$> one "--target-column" n
    _        -> Right Nothing
  let free = [ i | i <- usable, Just i /= target ]
  ins <- if not (wantNamed want) then Right (own free target) else mapM (\n -> (,) n <$> one "--vars" n) asked
  case () of
    _ | Just t <- target, t `elem` map snd ins -> Left ("--target-column: " ++ title t ++ " is also an input")
      | length (nub (map snd ins)) /= length ins -> Left "--vars names the same column twice"
      | otherwise -> Right ()
  (inputs, out) <- case (target, wantTarget want) of
    (Just t, _) -> Right (ins, (title t, t))
    (_, LastInput) | Just t <- safeLast ins -> Right (take (length ins - 1) ins, t)
    _ | not (wantNamed want), Just t <- safeLast usable -> Right (ins, (title t, t))
    _ -> case usable \\ map snd ins of
      [t] -> Right (ins, (title t, t))
      []  -> Left "no column is left for the target"
      ts  -> Left ("which column is the target? Add --target-column with one of: " ++ listed ts)
  if null inputs then Left ("no column is left for an input; the header line has: " ++ listed usable) else Right ()
  let unused = usable \\ (snd out : map snd inputs)
      nameless = [ i | (i, r) <- zip [0 :: Int ..] raws, null r ]
  Right ( inputs, out
        , [ "Columns: " ++ intercalate ", " [ n ++ " = " ++ show' (title i) | (n, i) <- inputs ] ++ "; target = " ++ show' (fst out) ++ "." ]
          ++ [ "Not used: " ++ listed unused ++ "." | not (null unused) ]
          ++ [ "Not used, because it has no name: column " ++ show (i + 1) ++ "." | i <- nameless ] )
  where
    asked = wantInputs want
    usable = [ i | (i, r) <- zip [0 ..] raws, not (null r) ]
    title i = concat (take 1 (drop i raws))
    listed is = intercalate ", " (map (show' . title) is)
    show' n = "\"" ++ n ++ "\""
    places n = case [ i | i <- usable, title i == n ] of
      [] -> [ i | i <- usable, plainName (title i) == n ]
      is -> is
    nearly n = [ i | i <- usable, map toLower (plainName (title i)) == map toLower (plainName n) ]
    one flag n = case places n of
      [i] -> Right i
      []  -> Left (flag ++ ": no such column: " ++ show' n ++ ". The header line has: " ++ listed usable
                    ++ (if null (nearly n) then "" else ". Small and capital letters count"))
      _   -> Left (flag ++ ": the header line has " ++ show' n ++ " twice")
    own free target =
      let is = if isNothing target then take (length free - 1) free else free
          is' = case wantTarget want of { LastInput -> free; _ -> is }
      in zip (distinct [ let p = plainName (title i) in if null p then "c" ++ show (i + 1) else p | i <- is' ]) is'

-- | A name that a formula can hold: without the unit in brackets, and with
-- @_@ for every other sign.
plainName :: String -> String
plainName raw = if safe `elem` taken then safe ++ "_" else safe
  where
    short = trim (takeWhile (`notElem` "([{") raw)
    base = if null short then raw else short
    squeezed = foldr (\c acc -> if c == '_' && take 1 acc == "_" then acc else c : acc) ""
                 [ if isAlphaNum c then c else '_' | c <- base ]
    inner = dropWhile (== '_') (dropWhileEnd (== '_') squeezed)
    safe = case inner of
      c : _ | not (isAlpha c) -> "c" ++ inner
      _ -> inner
    taken = words "sin cos exp log ln sqrt tanh abs gamma zeta tan sinh cosh max min sum pi"

distinct :: [String] -> [String]
distinct = go []
  where
    go _ [] = []
    go seen (n : ns) = let m = fresh (1 :: Int) in m : go (m : seen) ns
      where fresh k = let c = if k == 1 then n else n ++ "_" ++ show k in if c `elem` seen then fresh (k + 1) else c

-- | The chosen cells as numbers; the last one of a row is the target.
-- @table@ is the whole of it: how any column writes its numbers says
-- something about the others.
numbers :: Wanted -> Separator -> [String] -> [(Int, [Cell])] -> [(Int, [Cell])] -> Either String ([([Double], Double)], [String])
numbers want sep names table rows = do
  case formatDecimalComma (wantFormat want) of
    Just True -> refuseAny (\c -> '.' `elem` c) "has a point, but decimals have a comma here"
    Just False -> Right ()
    Nothing
      | commas, not (null withComma) -> do
          refuseAny (\c -> '.' `elem` c && isJust (cellNumber False c)) "has a point, but other cells have a comma; say --decimal point or --decimal comma"
          -- Words beside a number, as in 1,5 kg, settle nothing.
          if all (groups ',') (filter decimalComma withComma) || thousands ',' '.' then refuseAny (groups ',') (either' "comma") else Right ()
      | commas -> if all (groups '.') withPoint then refuseAny (groups '.') (either' "point") else Right ()
      | otherwise -> do
          refuseAny (\c -> ',' `elem` c) "has a comma; if it marks decimals, say --decimal comma"
          if thousands '.' ',' || any commaInside everything then refuseAny (groups '.') (either' "point") else Right ()
  -- A row with a gap is left out only if the rest of it is a row of numbers.
  sequence_ [ value n x | (n, cs) <- gone, x@(_, c) <- zip names cs, not (gap c) ]
  found <- mapM row full
  if null found then Left "no row is left; every one has a missing value" else Right ()
  Right (found, shown "First" (take 1 (zip full found)) ++ (if length found > 1 then shown "Last" (drop (length found - 1) (zip full found)) else [])
             ++ take 1 [ "Line " ++ show n ++ " says " ++ show' c ++ "; it was read as a row like the others." | (n, r) <- table, (_, c) <- r, map toLower (filter (`notElem` ":.") c) `elem` totals ]
             ++ [ "Left out " ++ show (length gone) ++ " of " ++ show (length rows) ++ " rows with a missing value; the first is line " ++ show n ++ "." | (n, _) : _ <- [gone] ]
             ++ [ "The commas inside numbers were read as decimal commas." | commas, any (any (elem ',' . snd) . snd) full ])
  where
    commas = maybe (sep == Mark ';') id (formatDecimalComma (wantFormat want))
    everything = [ c | (_, r) <- table, (_, c) <- r ]
    withComma = filter commaInside everything
    withPoint = [ c | c <- everything, '.' `elem` c, isJust (cellNumber False c) ]
    commaInside c = ',' `elem` c && or (zipWith3 (\a b d -> b == ',' && isDigit d && (isDigit a || a `elem` " +-")) (' ' : c) c (drop 1 c))
    either' sign = "could have a thousands separator or a decimal " ++ sign ++ "; say --decimal point or --decimal comma"
    refuseAny bad why = case [ (n, c) | (n, r) <- rows, (_, c) <- r, not (missing c), bad c ] of
      (n, c) : _ -> Left ("line " ++ show n ++ ": " ++ c ++ " " ++ why)
      [] -> Right ()
    shown which picked = [ which ++ " row, line " ++ show n ++ beside which n ++ ": " ++ intercalate ", " [ v ++ " = " ++ show x | (v, x) <- zip names xs ] ++ "; target = " ++ show y ++ "."
                         | ((n, _), (xs, y)) <- picked ]
    totals = ["total", "totals", "grand total", "subtotal", "sum", "mean", "average", "avg", "median", "min", "max", "std", "sd", "count", "gesamt", "insgesamt", "summe", "mittelwert", "somme", "moyenne"]
    -- Words beside the last row, in columns not used: is it a line of totals?
    beside which n = case [ c | which == "Last", (m, r) <- table, m == n, (_, c) <- r, isNothing (cellNumber True c), not (missing c) ] of
      [] -> ""
      cs -> ", beside " ++ intercalate ", " (map show' (take 3 cs))
    show' c = "\"" ++ c ++ "\""
    -- What any column says about thousands: 1,234,567 or 1.234,50.
    thousands mark other = or [ groups mark t && (length (filter (== mark) whole) > 1 || take 1 after == [other])
                              | c <- everything, mark `elem` c, w <- words c
                              , let { t = dropWhileEnd (not . isDigit) (dropWhile (not . isDigit) w); (whole, after) = span (\k -> isDigit k || k == mark) t } ]
    (gone, full) | wantDropMissing want = (filter (any gap . snd) rows, filter (not . any gap . snd) rows)
                 | otherwise = ([], rows)
    gap (_, c) = missing c && not (endless c)
    row (n, r) = do
      vs <- mapM (value n) (zip names r)
      case splitAt (length vs - 1) vs of
        (xs, [y]) -> Right (xs, y)
        _         -> Left ("line " ++ show n ++ ": malformed row")
    value n (name, (_, c)) = case cellNumber commas c of
      Just v -> Right v
      Nothing
        | gap (False, c) -> Left ("line " ++ show n ++ ": " ++ name ++ " is missing; repair the row, or leave such rows out with --drop-missing")
        | otherwise -> Left ("line " ++ show n ++ ": not a number: " ++ c ++ (if any ((== n) . fst) (take 1 table) then "; a line of units or titles can be left out with --skip, and --names names the columns" else ""))

-- | A sign, digits with at most one point, and an exponent; nothing else is a
-- number. 'reads' alone would take @(5)@, which bookkeepers use for -5, and
-- a second sign. @NaN@ and @Infinity@ pass, so that they are refused by name.
cellNumber :: Bool -> String -> Maybe Double
cellNumber commas c
  | c `elem` ["NaN", "Infinity", "-Infinity"] = parseDouble c
  | commas && decimalComma c = plain (map (\k -> if k == ',' then '.' else k) c)
  | otherwise = plain c
  where
    plain t =
      let (sign, u) = span (`elem` "+-") t
          (whole, r1) = span isDigit u
          (fraction, r2) = case r1 of { '.' : r -> let (f, r') = span isDigit r in (f, r'); _ -> ("", r1) }
          -- Fortran writes 1.5D+02.
          power = case r2 of
            [] -> Just ""
            e : r | e `elem` "eEdD", (s, ds) <- span (`elem` "+-") r, length s < 2, not (null ds), all isDigit ds -> Just ('e' : filter (/= '+') s ++ ds)
            _ -> Nothing
      in case power of
           Just e | length sign < 2, not (null whole && null fraction) ->
             parseDouble (sign ++ (if null whole then "0" else whole) ++ "." ++ (if null fraction then "0" else fraction) ++ e)
           _ -> Nothing

pickAll :: [Int] -> [a] -> [a]
pickAll is xs = concat [ take 1 (drop i xs) | i <- is ]

safeHead, safeLast :: [a] -> Maybe a
safeHead xs = case xs of { x : _ -> Just x; [] -> Nothing }
safeLast = foldl (\_ x -> Just x) Nothing

trim :: String -> String
trim = dropWhile isSpaceChar . dropWhileEnd isSpaceChar

-- | Parse a decimal number, a little more permissively than 'reads'.
--
-- Accepts a leading @+@ and a bare leading @.@ (as in @.5@), neither of
-- which is a valid Haskell literal, because both are common in
-- hand-written data files. Everything else defers to 'reads', which
-- already handles exponents. A second sign or a bracket is refused.
parseDouble :: String -> Maybe Double
parseDouble raw =
  let text = dropWhile isSpaceChar (dropWhileEnd isSpaceChar raw)
      (sign, unsigned) = case text of
        ('-' : rest) -> (-1.0, rest)
        ('+' : rest) -> (1.0, rest)
        _            -> (1.0, text)
      normalised = case unsigned of
        ('.' : _) -> '0' : unsigned
        _         -> unsigned
      -- 'reads' takes a second sign, brackets and hexadecimal as well.
      begins = any (\c -> isDigit c || c `elem` ".NI") (take 1 unsigned)
  in case if begins then reads normalised else [] :: [(Double, String)] of
       [(value, "")] -> Just (sign * value)
       _             -> Nothing

-- | Split on a delimiter, keeping empty fields. @splitOn ',' "a,,b"@ is
-- @["a", "", "b"]@.
splitOn :: Char -> String -> [String]
splitOn delimiter text = case break (== delimiter) text of
  (field, [])           -> [field]
  (field, _ : leftover) -> field : splitOn delimiter leftover

-- | Drop a leading UTF-8 byte order mark, if present.
--
-- Not a nicety. Excel's CSV export, Windows Notepad, and PowerShell's
-- @Set-Content -Encoding utf8@ all prepend U+FEFF, so a large fraction of
-- real data files start with one. GHC decodes it as a single character
-- rather than as bytes, and without this it lands on the first line and is
-- read as a data value — producing "line 1: expected 2 value(s), got 1",
-- which is a genuinely baffling message for a file that looks correct in
-- every editor.
--
-- Only stripped from the very start of the input; a U+FEFF anywhere else
-- is real content and stays.
dropByteOrderMark :: String -> String
dropByteOrderMark ('\xFEFF' : rest) = rest
dropByteOrderMark text              = text

-- | ASCII whitespace test. Avoids importing "Data.Char" for one predicate
-- and keeps the accepted grammar explicit: these are exactly the
-- characters the text format treats as separators.
isSpaceChar :: Char -> Bool
isSpaceChar c = c `elem` " \t\r\n\f\v"
