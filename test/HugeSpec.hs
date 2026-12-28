-- | Numbers beyond the range of doubles, in the exact layer. The version 5 audit
-- found false claims called "Proved" there. The red-team seeds are in
-- experiments/v5/red.py; these are its nine wrong answers, word for word except
-- that long runs of zeros are written with an exponent.
module HugeSpec (tests) where

import Data.Ratio ((%))

import TypedGP.Exact.Check
import TypedGP.Exact.Decide (Point (..), decide, judge)
import TypedGP.Exact.Interval
import TypedGP.Exact.Search (defaultBudget)
import TypedGP.Exact.Term
import TypedGP.Random (Seed, mkSeed, nextInt)

verdict :: String -> Verdict
verdict = either (Undecided . ("parse: " ++)) id . checkText

proved, refuted, parses :: String -> Bool
proved t = case verdict t of { Proved _ _ -> True; _ -> False }
refuted t = case verdict t of { Refuted _ _ -> True; _ -> False }
parses = either (const False) (const True) . parseClaim

claim :: String -> Claim
claim = either error id . parseClaim

term :: String -> Term
term = either error id . parseTerm

infinity, largest :: Double
infinity = 1 / 0
largest = nextDown infinity

-- | Powers of two around the largest and the smallest double, their neighbours,
-- and numbers far outside, of both signs.
extremes :: [Rational]
extremes = concat [ [r, negate r] | r <- big ++ map recip big ++ small ]
  where
    top = 2 ^ (1024 :: Int) :: Rational
    gap = 2 ^ (970 :: Int) :: Rational
    big = [ top + k * gap | k <- [-3, -2, -1, -1 % 2, -1 % 3, 0, 1 % 2, 1, 5] ]
          ++ [ top - 1, top + 1, 2 * top, top * top, 10 ^ (308 :: Int), 10 ^ (309 :: Int), 10 ^ (400 :: Int), 7 * 10 ^ (3000 :: Int) ]
    small = [ k / 2 ^ (e :: Int) | e <- [1021, 1022, 1023, 1074, 1075, 1076, 2000], k <- [1, 3 % 2, 3] ]

randomHuge :: Int -> Seed -> [Rational]
randomHuge 0 _ = []
randomHuge n s0 =
  let (m, s1) = nextInt 2000001 s0
      (d, s2) = nextInt 997 s1
      (e, s3) = nextInt 4001 s2
      r = fromIntegral (m - 1000000) % fromIntegral (d + 1) * 2 ^^ (e - 2000)
  in r : randomHuge (n - 1) s3

-- | An enclosure's lower end is never plus infinity, nor its upper end minus
-- infinity: no real number lies there.
real :: Interval -> Bool
real (Interval a b) = a <= b && a < infinity && b > negate infinity

holdsAt :: Term -> [(String, Rational)] -> Bool
holdsAt t env = case (exactValue env t, evalInterval [ (v, exact r) | (v, r) <- env ] t) of
  (Just v, Just i) -> real i && contains i v
  (Just _, Nothing) -> True
  _ -> False

tests :: [(String, Bool)]
tests =
  [ ("false claim " ++ show i ++ " of the red team is not proved", parses t && not (proved t)) | (i, t) <- zip [1 :: Int ..] acceptedFalse ]
  ++ [ ("true claim " ++ show i ++ " of the red team is not refuted", parses t && not (refuted t)) | (i, t) <- zip [1 :: Int ..] refutedTrue ]
  ++
  [ ("the example of the audit", not (proved "log(1e400) > 1000") && not (refuted "log(1e400) < 1000"))
  , ("and both are decided", refuted "log(1e400) > 1000" && proved "log(1e400) < 1000")
  , ("an interval holds the number it was made from, at the ends of the range", and [ real (exact r) && contains (exact r) r | r <- extremes ])
  , ("property: and at random numbers up to 2^2000", and [ real (exact r) && contains (exact r) r | r <- randomHuge 4000 (mkSeed 11) ])
  , ("ordinary numbers keep the tightest interval", exact (1 % 2) == point 0.5 && exact (toRational largest) == point largest
      && exact (1 % 10) == Interval (nextDown 0.1) 0.1 && exact 0 == point 0)
  , ("property: arithmetic holds the exact value when parts pass the range", and
      [ holdsAt t [("x", x), ("y", y)] | t <- map term ["x + y", "x - y", "x * y", "x / y", "x^2 - y", "x^3 / y^2", "abs(x) - abs(y)", "(x - y) / (abs(x) + abs(y) + 1)", "1 / x + 1 / y"]
      , (x, y) <- let rs = filter (/= 0) (randomHuge 300 (mkSeed 12) ++ extremes) in zip rs (drop 1 rs) ])
  , ("a sum is not taken at an infinite bound", all ((== Nothing) . (`evalInterval` term "sum(k = x .. x, 1)") . pure . (,) "x")
      [point infinity, point (negate infinity), exact (10 ^ (400 :: Int))])
    -- The other places that ask the intervals.
  , ("a claim with a variable is not refuted by it", not (refuted "forall n : nat. log(1e400) <= 1000 + n"))
  , ("nor is a false one said to hold at a point", judge (claim "forall n : nat. log(1e400) > 1000 + n") [("n", 0)] /= Holds)
  , ("a true assumption is not taken for false", not (proved "log(1e400) < 1000 => pi = 4"))
  , ("a false assumption is not taken for true", not (refuted "log(1e400) > 1000 => pi = 4"))
  , ("a condition that fails is not dropped", case verdict "forall x : real. sqrt(log(1e400) - 1000) + x = x + sqrt(log(1e400) - 1000)" of
      Proved _ [] -> False
      _ -> True)
  , ("a comparison of a number with itself is not decided the wrong way", decide (Relation Less (term "log(1e400)") (term "log(1e401)")) /= Just False
      && decide (Relation Greater (term "sqrt(1e700)") (term "sqrt(1e701)")) /= Just True)
  , ("the search with its default budget agrees", case fst (checkWith defaultBudget 1 (claim "forall x : real. exp(-(x^2)) + 1 <= sqrt(1e700)")) of
      Refuted _ _ -> False
      _ -> True)
  ]

-- | False, and accepted as proved by version 0.3.0.
acceptedFalse :: [String]
acceptedFalse =
  [ "((63/88) * (((e - 9e390) / sin((-1))) + (((1/2e157) - 8))^3)) <= (830178562435712709088930653996643103757269186996640992774631705769022848207444077915088737632284595718145214900221323266698970313564274647159106210636581800949016121211748767154087180318824568221546668955064830904056085668670128050827594312547913818965716851901583188711544033286791652272656458292354817652900141389574232735504961379532039788571394953700729678219137850744201237916220565410098917779596883710540904204864092438658023424/108420217248550443400745280086994171142578125)"
  , "((((-69/32))^2 + ((-3e616) / 5)) + exp(((1/4e341) / (-7e609)))) >= (-130104260698260532080881325678323179317885660566389560699462890624999999999999999937214851928450412716198395779134801757955954698740478944705150374933575678892839130102579463601243198719948906453782001284634717423777799736697551248040094141094130385546396420020722787169729871646640724430109062808333089975308239300475464355400916843059700189471455977550605889842758121719661772986804702842541057016109188039658451514654862334876460180415468955168245205300870974210092570545345761844133828979290353468174985161937160772133486138108636449098299033428255294865504706350729244414786753278244672075132664410774844747573688628512225820641930053082972118476121964544/21684043449710088680149056017398834228515625)"
  , "(sqrt((3/2)) - 2e438) >= (-11367546903784386813640594482421874999999999999999999999999999999999999999999999999117751122846020824647601206651811031172749157184609900215404799872287955843634102288192489034264300342687061476710709812335096922662484633384122789649257272664889227531245024167033007393281364281717953916404436375624198314856420984816682994357948671223471329672413050335036990171439446460013042802000069159975922454223893970825254351769375985120949134695731249734665276346323984420175872/5684341886080801486968994140625)"
  , "(2e313 - pi) <= (355271367524778725055512040853500366210937500000000000000000000000000000000000000114638594355032641095474140833387854281504253052252477454736986595827758963455115957913209724857283119881875635094045029597237674570682917046172387383410104104911517372447554874423262201113325577190546687660467336549886899589274252698835455502986441297054078875992064/17763568394002504646778106689453125)"
  , "(exp((1/1e149)) + (-7e642)) >= (-11858461261560204746956515009396402856103880374405434849904850125312805175781250000682081365624254283781986887644605282774780233234874003756582352073912845280598898111278733277331264997032118056737521996963536779293442688452216647113236109658455434746908070959321896591836698705294063405813079049298959078013370147013175906982295110615097969740559893864235924689319278987475985494101346510146551582840748388590777790432072059521121644621851817482799442962933021696408963868491662909801814584684845884100598198882982549732116062392903000417665282039051181053216993477252639252282744837987570931561114457826978411583830705146408460263116489311863973347845516108862156190899337290537621769945088/1694065894508600678136645001359283924102783203125)"
  ]

-- | True, and called false by version 0.3.0.
refutedTrue :: [String]
refutedTrue =
  [ "((log(abs((-2e687))))^2 - ((((75/98))^(-1) * exp((254789532/841169))) + (1/3e404))) <= (-6247345443103191208884291298024237610504630886594348278110307180551855285867950464006899508147686730260733592839634763435703662832100545365838241792999416127566381330215408238592/13552527156068805425093160010874271392822265625)"
  , "(((abs((1/1e273)) - exp((1/1e600))) + (((-282622985/361644) + e) - ((-9e328) - 8))))^2 > (28776980510514249544939957559108734130859375000000000000000000000000000000000000034956608090040032292746384022469828327050827961950702518398103535117894688514135292073645499355138442742974938171482197515582303510264647189221732028314834691125296854466416270810248250881054101523873766375546873714097827881578436446478627447955070856380794673465852576883285612007992425114267779723539866350704181577787368908511313481679920977598188906112002713987052594552329518122764489570290911515116387205048702698639065367734515422228087897112334241064950171694094529268745549403505796730271751805075043066266621929256720726984689615567070406823732383010906918234864978616100878263647933629334566534643712/3552713678800500929355621337890625)"
  , "log((((55/13) + ((1/5e491) - (-34/23))) + log(log(5e315)))) < (1254712293422057253441857896923650177875393107739894296053411/5e59)"
  , "(((1/3))^(-2) * log(6e378)) <= (78495203294383162336253151370981525797750874547134541/1e49)"
  ]
