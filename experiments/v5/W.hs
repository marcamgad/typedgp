-- wide input intervals: does the enclosure hold the value at random points inside?
module Main (main) where
import TypedGP.Exact.Interval
import TypedGP.Exact.Term
import TypedGP.Random (mkSeed, nextInt, Seed)
import Data.Ratio ((%))
r :: Seed -> (Rational, Seed)
r s = let (a,s1)=nextInt 4001 s; (b,s2)=nextInt 9 s1 in (fromIntegral (a-2000) % (100*fromIntegral (b+1)), s2)
t :: Int -> Seed -> (Term, Seed)
t d s | d<=0 || k<2 = let (j,s')=nextInt 4 s1; (q,s'')=r s' in ([Var "x",Var "y",Var "x",Num q]!!j, s'')
      | k==2 = two Add | k==3 = two Sub | k<6 = two Mul | k==6 = two Div
      | otherwise = let (a,s2)=t (d-1) s1; (e,s3)=nextInt 5 s2 in (Pow a (fromIntegral e), s3)
  where (k,s1)=nextInt 8 s
        two c = let (a,s2)=t (d-1) s1; (b,s3)=t (d-1) s2 in (c a b, s3)
go :: Int -> Seed -> (Int,Int,Int) -> (Int,Int,Int)
go 0 _ acc = acc
go n s (ok,bad,none) =
  let (e,s1)=t 4 s; (a,s2)=r s1; (b,s3)=r s2; (c,s4)=r s3; (d,s5)=r s4; (u,s6)=nextInt 101 s5; (v,s7)=nextInt 101 s6
      box p q = let Interval l _ = exact (min p q); Interval _ h = exact (max p q) in Interval l h
      at p q w = min p q + (max p q - min p q) * (fromIntegral w % 100)
      res = case (evalInterval [("x",box a b),("y",box c d)] e, exactValue [("x",at a b u),("y",at c d v)] e) of
        (Just i, Just q) -> if contains i q then (ok+1,bad,none) else (ok,bad+1,none)
        _ -> (ok,bad,none+1)
      (x,y,z)=res in x `seq` y `seq` z `seq` go (n-1) s7 res
main :: IO ()
main = print (go 300000 (mkSeed 77) (0,0,0))
