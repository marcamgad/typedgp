-- | The fixed set for the acceptance test of the Lean translation: 50 textbook
-- identities and inequalities, and for each one a false variant. Chosen before
-- the tactics were run, and not changed to suit them.
module TypedGP.Exact.Textbook
  ( textbookTrue
  , textbookFalse
  ) where

-- | True under TypedGP's reading: wherever the assumptions hold and both sides
-- are defined.
textbookTrue :: [String]
textbookTrue =
  -- Polynomial identities
  [ "forall a b : real. (a + b)^2 = a^2 + 2 a b + b^2"
  , "forall a b : real. (a - b)^2 = a^2 - 2 a b + b^2"
  , "forall a b : real. (a + b)(a - b) = a^2 - b^2"
  , "forall a b : real. (a + b)^3 = a^3 + 3 a^2 b + 3 a b^2 + b^3"
  , "forall a b : real. a^3 - b^3 = (a - b)(a^2 + a b + b^2)"
  , "forall a b : real. a^3 + b^3 = (a + b)(a^2 - a b + b^2)"
  , "forall x : real. x^4 - 1 = (x - 1)(x + 1)(x^2 + 1)"
  , "forall a b c d : real. (a^2 + b^2)(c^2 + d^2) = (a c - b d)^2 + (a d + b c)^2"
  , "forall n : int. (n + 1)^2 - n^2 = 2 n + 1"
  , "forall n : nat. n (n + 1) / 2 + (n + 1) = (n + 1)(n + 2) / 2"
  -- Rational functions
  , "forall x : real. (x^2 - 1)/(x - 1) = x + 1"
  , "forall a b : real. 1/a + 1/b = (a + b)/(a b)"
  , "forall a b c d : real. a/b + c/d = (a d + b c)/(b d)"
  , "forall a b c d : real. (a/b)/(c/d) = (a d)/(b c)"
  , "forall x : real. x^-2 * x^2 = 1"
  , "forall x : real. 1/(x - 1) - 1/(x + 1) = 2/(x^2 - 1)"
  -- Numbers
  , "0.1 + 0.2 = 0.3"
  , "1/3 + 1/6 = 1/2"
  , "2^10 = 1024"
  , "(3/4)^-2 = 16/9"
  -- Functions
  , "forall x : real. sin(x)^2 + cos(x)^2 = 1"
  , "forall x : real. sin(-x) = -sin(x)"
  , "forall x : real. cos(-x) = cos(x)"
  , "forall x : real. x >= 0 => sqrt(x)^2 = x"
  , "forall x : real. abs(x)^2 = x^2"
  , "forall x y : real. abs(x y) = abs(x) abs(y)"
  , "exp(0) = 1"
  , "log(1) = 0"
  , "forall x : real. log(exp(x)) = x"
  , "forall x : real. x > 0 => exp(log(x)) = x"
  , "forall x y : real. x > 0, y > 0 => log(x y) = log(x) + log(y)"
  -- Inequalities
  , "forall x : real. x^2 >= 0"
  , "forall a b : real. a^2 + b^2 >= 2 a b"
  , "forall a b c : real. a^2 + b^2 + c^2 >= a b + b c + c a"
  , "forall x y : real. x^4 + y^4 >= 2 x^2 y^2"
  , "forall x : real. x > 0 => x + 1/x >= 2"
  , "forall a b : real. a > 0, b > 0 => a/b + b/a >= 2"
  , "forall a b : real. a > 0, b > 0 => (a + b)(1/a + 1/b) >= 4"
  , "forall x y : real. x >= 0, y >= 0 => (x + y)/2 >= sqrt(x y)"
  , "forall a b c : real. a < b, b < c => a < c"
  , "forall x : real. x >= 1 => x^2 >= x"
  , "forall x : real. x >= 0, x <= 1 => x^2 <= x"
  , "forall n : nat. n^2 >= n"
  , "forall x y : real. abs(x + y) <= abs(x) + abs(y)"
  , "forall x : real. exp(x) >= 1 + x"
  , "forall x : real. exp(x) > 0"
  , "forall x : real. x > 0 => log(x) <= x - 1"
  , "forall x : real. sin(x) <= 1"
  , "forall x : real. cos(x) >= -1"
  , "pi > 3"
  ]

-- | Each false under TypedGP's reading: there are values where the assumptions
-- hold, both sides are defined, and the relation fails. The n-th is a variant
-- of the n-th true one.
textbookFalse :: [String]
textbookFalse =
  [ "forall a b : real. (a + b)^2 = a^2 + a b + b^2"
  , "forall a b : real. (a - b)^2 = a^2 - b^2"
  , "forall a b : real. (a + b)(a - b) = a^2 + b^2"
  , "forall a b : real. (a + b)^3 = a^3 + 3 a^2 b + 3 a b^2 + b^3 + 1/1000000"
  , "forall a b : real. a^3 - b^3 = (a - b)(a^2 - a b + b^2)"
  , "forall a b : real. a^3 + b^3 = (a + b)^3"
  , "forall x : real. x^4 - 1 = (x - 1)(x + 1)(x^2 - 1)"
  , "forall a b c d : real. (a^2 + b^2)(c^2 + d^2) = (a c + b d)^2 + (a d + b c)^2"
  , "forall n : int. (n + 1)^2 - n^2 = 2 n"
  , "forall n : nat. n (n + 1) / 2 + (n + 1) = (n + 1)(n + 2) / 2 + 1/2"
  , "forall x : real. (x^2 - 1)/(x - 1) = x - 1"
  , "forall a b : real. 1/a + 1/b = 2/(a + b)"
  , "forall a b c d : real. a/b + c/d = (a + c)/(b + d)"
  , "forall a b c d : real. (a/b)/(c/d) = (a c)/(b d)"
  , "forall x : real. x^-2 * x^2 = x"
  , "forall x : real. 1/(x - 1) - 1/(x + 1) = 2/(x^2 + 1)"
  , "0.1 + 0.2 = 0.30000000000000004"
  , "1/3 + 1/6 = 0.5000001"
  , "2^10 = 1000"
  , "(3/4)^-2 = 9/16"
  , "forall x : real. sin(x)^2 + cos(x)^2 = 1.000001"
  , "forall x : real. sin(-x) = sin(x)"
  , "forall x : real. cos(-x) = -cos(x)"
  , "forall x : real. sqrt(x^2) = x"
  , "forall x : real. abs(x)^2 = x^3"
  , "forall x y : real. abs(x + y) = abs(x) + abs(y)"
  , "exp(0) = 0"
  , "log(1) = 1"
  , "forall x : real. log(exp(x)) = x + 1/1000000"
  , "forall x : real. x > 0 => exp(log(x)) = x^2"
  , "forall x y : real. x > 0, y > 0 => log(x + y) = log(x) + log(y)"
  , "forall x : real. x^3 >= 0"
  , "forall a b : real. a^2 + b^2 >= 2.001 a b"
  , "forall a b c : real. a^2 + b^2 + c^2 >= 2 a b + b c + c a"
  , "forall x y : real. x^4 + y^4 >= 3 x^2 y^2"
  , "forall x : real. x /= 0 => x + 1/x >= 2"
  , "forall a b : real. a /= 0, b /= 0 => a/b + b/a >= 2"
  , "forall a b : real. a > 0, b > 0 => (a + b)(1/a + 1/b) >= 4.0001"
  , "forall x y : real. x >= 0, y >= 0 => (x + y)/2 <= sqrt(x y)"
  , "forall a b c : real. a < b, c < b => a < c"
  , "forall x : real. x >= 0 => x^2 >= x"
  , "forall x : real. x >= 0, x <= 2 => x^2 <= x"
  , "forall n : int. n^3 >= n"
  , "forall x y : real. abs(x - y) <= abs(x) - abs(y)"
  , "forall x : real. exp(x) >= 1 + x + x^2/2"
  , "forall x : real. exp(x) > 1"
  , "forall x : real. x > 0 => log(x) <= x - 1.001"
  , "forall x : real. sin(x) <= 0.999"
  , "forall x : real. cos(x) >= -0.999"
  , "pi > 3.1416"
  ]
