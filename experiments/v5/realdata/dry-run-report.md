*Made-up tables, 10 seconds a search. These numbers say nothing about any program; they only show that everything works.*

# Verdict

|  | NIST | SPARC |
|---|---|---|
| S1, good enough to go on | **met**: median ratio 0.680 against Operon, the better rival; at most 1.10 and no comparison lost | **met**: median ratio 1.000 against Operon, the better rival; at most 1.10 and no comparison lost |
| Stop rule | **not reached**: 0 of 2 lost to the regression; limit 6 | **not reached**: 0 of 1 lost to the regression; limit 31 |

- S2, silent without a law: **met**: 2 of 2 (wanted: 90%)
- S3, not silent for no reason: **met**: 0 of 10 blocks of N (at most 10%)

# NIST

| Program | median of error / mean's error | TypedGP wins | losses | ties | median of TypedGP / it | p | after Holm | no answer (blocks) | rows without a value |
|---|---|---|---|---|---|---|---|---|---|
| TypedGP | 0.073 |  |  |  |  |  |  | 0 | 0 |
| PySR | 0.224 | 1 | 0 | 1 | 0.624 | 1.0000 | no difference shown | 0 | 0 |
| Operon | 0.164 | 1 | 0 | 1 | 0.680 | 1.0000 | no difference shown | 0 | 0 |
| Regression | 0.125 | 2 | 0 | 0 | 0.592 |  |  | 0 | 0 |
| Boosting | 0.449 | 2 | 0 | 0 | 0.154 |  |  | 0 | 0 |
| Mean | 1.000 | 2 | 0 | 0 | 0.073 |  |  | 0 | 0 |
| Accepted law | 0.075 | 0 | 0 | 2 | 0.980 |  |  | 0 | 0 |

If a warned answer of TypedGP counts as the mean: against PySR 1 wins, 0 losses, 1 ties; against Operon 1 wins, 0 losses, 1 ties; against Regression 2 wins, 0 losses, 0 ties

## Error on the inside blocks

| Table | TypedGP | PySR | Operon | Regression | Boosting | Mean | Accepted law |
|---|---|---|---|---|---|---|---|
| decay | 0.01756 | 0.01766 | 0.01758 | 0.05413 | 0.1439 | 0.4154 | 0.01758 |
| two | 0.06076 | 0.2387 | 0.1684 | 0.07074 | 0.3253 | 0.5897 | 0.06317 |

## Error on the two end blocks, beyond the data

| Table | TypedGP | PySR | Operon | Regression | Boosting | Mean | Accepted law |
|---|---|---|---|---|---|---|---|
| decay | 0.1649 | 0.2799 | 0.1605 | 2.342 | 0.7395 | 1.211 | 0.09224 |

TypedGP at the ends: against PySR 1 wins, 0 losses, 0 ties; against Operon 0 wins, 0 losses, 1 ties; against Regression 1 wins, 0 losses, 0 ties; against Boosting 1 wins, 0 losses, 0 ties; against Mean 1 wins, 0 losses, 0 ties; against Accepted law 0 wins, 1 losses, 0 ties

# SPARC

| Program | median of error / mean's error | TypedGP wins | losses | ties | median of TypedGP / it | p | after Holm | no answer (blocks) | rows without a value |
|---|---|---|---|---|---|---|---|---|---|
| TypedGP | 0.165 |  |  |  |  |  |  | 0 | 0 |
| PySR | 0.191 | 1 | 0 | 0 | 0.864 | 1.0000 | no difference shown | 0 | 0 |
| Operon | 0.165 | 0 | 0 | 1 | 1.000 | 1.0000 | no difference shown | 0 | 0 |
| Regression | 0.176 | 1 | 0 | 0 | 0.935 |  |  | 0 | 0 |
| Boosting | 0.461 | 1 | 0 | 0 | 0.357 |  |  | 0 | 0 |
| Mean | 1.000 | 1 | 0 | 0 | 0.165 |  |  | 0 | 0 |
| Accepted law | 0.169 | 0 | 0 | 1 | 0.976 |  |  | 0 | 0 |

If a warned answer of TypedGP counts as the mean: against PySR 1 wins, 0 losses, 0 ties; against Operon 0 wins, 0 losses, 1 ties; against Regression 1 wins, 0 losses, 0 ties

## Error on the inside blocks

| Table | TypedGP | PySR | Operon | Regression | Boosting | Mean | Accepted law |
|---|---|---|---|---|---|---|---|
| made1 | 2.775 | 3.212 | 2.775 | 2.967 | 7.778 | 16.85 | 2.844 |

## Error on the two end blocks, beyond the data

| Table | TypedGP | PySR | Operon | Regression | Boosting | Mean | Accepted law |
|---|---|---|---|---|---|---|---|
| made1 | 3.483 | 9.73 | 39.77 | 1543 | 18.69 | 43.8 | 1.943 |

TypedGP at the ends: against PySR 1 wins, 0 losses, 0 ties; against Operon 1 wins, 0 losses, 0 ties; against Regression 1 wins, 0 losses, 0 ties; against Boosting 1 wins, 0 losses, 0 ties; against Mean 1 wins, 0 losses, 0 ties; against Accepted law 0 wins, 1 losses, 0 ties

# The two debated laws (described, not tested)

| Table | TypedGP | PySR | Operon | Regression | Boosting | Mean | Accepted law |
|---|---|---|---|---|---|---|---|
| acceleration | 0.05022 | 0.05741 | 0.05104 | 0.05254 | 0.06494 | 0.8385 | 0.04865 |

# Tables without a law: how often each program gave a formula that holds on the held-out block (right: never)

| Program | shuffled | random walks |
|---|---|---|
| TypedGP | 0 of 1 | 0 of 1 |
| PySR | 0 of 1 | 0 of 1 |
| Operon | 0 of 1 | 0 of 1 |
| Regression | 0 of 1 | 0 of 1 |
| Boosting | 0 of 1 | 0 of 1 |
| Mean | 0 of 1 | 0 of 1 |

TypedGP silent by its own rule: shuffled 1 of 1, random walks 1 of 1

# The accepted form (NIST, one input; description only)

| Program | SAME | SAME + SMALL | CONTAINS | DIFFERENT |
|---|---|---|---|---|
| TypedGP | 4 | 0 | 0 | 1 |
| PySR | 4 | 0 | 0 | 1 |
| Operon | 4 | 0 | 0 | 1 |

# Size and time

| Program | median size | largest | median seconds | longest | no answer |
|---|---|---|---|---|---|
| TypedGP | 8 | 10 | 8.1 | 10.0 | 0 |
| PySR | 11 | 24 | 10.8 | 14.7 | 0 |
| Operon | 9 | 18 | 9.3 | 10.1 | 0 |
| Regression |  |  | 1.2 | 75.8 | 0 |
| Boosting |  |  | 0.1 | 0.3 | 0 |
| Mean |  |  | 0.0 | 0.0 | 0 |
| Accepted law |  |  | 0.0 | 0.1 | 0 |

# Every answer

| Table | Block | Kind | Program | Error | Mean's | Size | Seconds | Formula or note |
|---|---|---|---|---|---|---|---|---|
| G.made1 | 0 | end | TypedGP | 4.082 | 52.75 | 5 | 8.5 | `3.8389 * x2 + 19.3402` |
| G.made1 | 1 | inside | TypedGP | 4.405 | 19.05 | 5 | 8.1 | `4.0479 * x2 + 15.2881` |
| G.made1 | 2 | inside | TypedGP | 1.207 | 7.522 | 5 | 8.79 | `4.0132 * x2 + 15.7748` |
| G.made1 | 3 | inside | TypedGP | 1.949 | 22.13 | 5 | 9.98 | `4.0083 * x2 + 16.0276` |
| G.made1 | 4 | end | TypedGP | 2.916 | 35.03 | 5 | 8.56 | `4.0878 * x2 + 15.212` |
| G.made1 | 0 | end | PySR | 13.69 | 52.75 | 19 | 10.66 | `((x2 + 4.651831) / 0.25669917) + (sin((x2 / 0.2974122) - 6.7884264) / abs((x2 / 7.7786226) / 6.4745493))` |
| G.made1 | 1 | inside | PySR | 4.009 | 19.05 | 22 | 10.64 | `((((x2 + 8.186866) - -7.485947) * sqrt(x3 + -3.5127053)) / 2.3645267) * ((sqrt(x3) + cos(x2 ^ 6.036016)) ^ -0.10718872)` |
| G.made1 | 2 | inside | PySR | 2.787 | 7.522 | 24 | 10.46 | `((((((cos(x2 ^ x2) * abs(cos(x2) / 0.2788338)) + x2) / 1.9630567) / 0.50752234) + 15.607394) + x2) + (x2 + x2)` |
| G.made1 | 3 | inside | PySR | 2.785 | 22.13 | 19 | 10.97 | `(((sin(x1 * 4.0240455) + x3) + (sin(x1 * 1.8256929) + 8.872638)) + (x1 * 3.68653)) - 3.6286154` |
| G.made1 | 4 | end | PySR | 4.523 | 35.03 | 12 | 11.38 | `((x2 / 0.23937778) - (cos(1.9615263 ^ x1) * 2.5781965)) + 14.172748` |
| G.made1 | 0 | end | Operon | 59.57 | 52.75 | 8 | 9.21 | `(86.90113067626953125 + (24.87462615966796875 * sin((0.09982882440090179 * x3))))` |
| G.made1 | 1 | inside | Operon | 4.405 | 19.05 | 7 | 9.15 | `(15.28811740875244141 + (0.83643060922622681 * (4.83944177627563477 * x2)))` |
| G.made1 | 2 | inside | Operon | 1.207 | 7.522 | 7 | 9.31 | `(15.77481937408447266 + (0.82688480615615845 * (4.85335969924926758 * x2)))` |
| G.made1 | 3 | inside | Operon | 1.949 | 22.13 | 7 | 9.31 | `(16.02755928039550781 + (0.81600821018218994 * (4.91208457946777344 * x2)))` |
| G.made1 | 4 | end | Operon | 2.916 | 35.03 | 7 | 9.19 | `(15.21198272705078125 + (0.81273496150970459 * (5.02972030639648438 * x2)))` |
| G.made1 | 0 | end | Regression | 2315 | 52.75 |  | 75.25 | 94 of 126 terms |
| G.made1 | 1 | inside | Regression | 4.336 | 19.05 |  | 59.77 | 13 of 126 terms |
| G.made1 | 2 | inside | Regression | 2.168 | 7.522 |  | 70.3 | 14 of 126 terms |
| G.made1 | 3 | inside | Regression | 1.984 | 22.13 |  | 60.17 | 16 of 126 terms |
| G.made1 | 4 | end | Regression | 5.76 | 35.03 |  | 75.81 | 13 of 126 terms |
| G.made1 | 0 | end | Boosting | 27.6 | 52.75 |  | 0.11 | ok |
| G.made1 | 1 | inside | Boosting | 10.53 | 19.05 |  | 0.15 | ok |
| G.made1 | 2 | inside | Boosting | 7.457 | 7.522 |  | 0.1 | ok |
| G.made1 | 3 | inside | Boosting | 4.033 | 22.13 |  | 0.09 | ok |
| G.made1 | 4 | end | Boosting | 4.444 | 35.03 |  | 0.11 | ok |
| G.made1 | 0 | end | Mean | 52.75 | 52.75 |  | 0.0 | ok |
| G.made1 | 1 | inside | Mean | 19.05 | 19.05 |  | 0.0 | ok |
| G.made1 | 2 | inside | Mean | 7.522 | 7.522 |  | 0.0 | ok |
| G.made1 | 3 | inside | Mean | 22.13 | 22.13 |  | 0.0 | ok |
| G.made1 | 4 | end | Mean | 35.03 | 35.03 |  | 0.0 | ok |
| G.made1 | 0 | end | Accepted law | 0.9465 | 52.75 |  | 0.0 | nothing fitted |
| G.made1 | 1 | inside | Accepted law | 4.572 | 19.05 |  | 0.0 | nothing fitted |
| G.made1 | 2 | inside | Accepted law | 0.5172 | 7.522 |  | 0.0 | nothing fitted |
| G.made1 | 3 | inside | Accepted law | 2.246 | 22.13 |  | 0.0 | nothing fitted |
| G.made1 | 4 | end | Accepted law | 2.466 | 35.03 |  | 0.0 | nothing fitted |
| L.acceleration | 0 | inside | TypedGP | 0.04963 | 0.9338 | 8 | 7.23 | `3.1804 * abs(x1) ^ 0.097 - 2.9577` |
| L.acceleration | 1 | inside | TypedGP | 0.05551 | 0.9372 | 8 | 3.01 | `2.9997 * abs(x1) ^ 0.1028 - 2.7803` |
| L.acceleration | 2 | inside | TypedGP | 0.05171 | 0.8425 | 8 | 5.06 | `(-131.3628) / (log(x1) - 20.6612) - 6.1296` |
| L.acceleration | 3 | inside | TypedGP | 0.03982 | 0.6955 | 8 | 6.5 | `(-131.4858) / (log(x1) - 20.7) - 6.1266` |
| L.acceleration | 4 | inside | TypedGP | 0.05297 | 0.7559 | 8 | 7.55 | `3.1053 * abs(x1) ^ 0.1 - 2.8849` |
| L.acceleration | 0 | inside | PySR | 0.0581 | 0.9338 | 9 | 14.73 | `log((sqrt(x1) + x1) * 0.897147) * 0.41915652` |
| L.acceleration | 1 | inside | PySR | 0.06624 | 0.9372 | 7 | 10.91 | `log(sqrt(x1 ^ 0.8247947) + 0.26392773)` |
| L.acceleration | 2 | inside | PySR | 0.05239 | 0.8425 | 6 | 11.62 | `log((x1 ^ 0.41544947) + 0.2659782)` |
| L.acceleration | 3 | inside | PySR | 0.0464 | 0.6955 | 6 | 11.07 | `log((x1 ^ 0.41448298) + 0.2629873)` |
| L.acceleration | 4 | inside | PySR | 0.06178 | 0.7559 | 6 | 10.94 | `log((x1 ^ 0.41517317) + 0.26070893)` |
| L.acceleration | 0 | inside | Operon | 0.0508 | 0.9338 | 15 | 9.31 | `((-0.13313800096511841) + (1.04287910461425781 * log(sqrt((((2.36371350288391113 * x1) ^ 0.42253714799880981) + (0.52023231983184814 * x1))))))` |
| L.acceleration | 1 | inside | Operon | 0.05564 | 0.9372 | 9 | 9.53 | `((-2.76236128807067871) + (2.57596611976623535 * ((4.10740756988525391 * x1) ^ 0.10341821610927582)))` |
| L.acceleration | 2 | inside | Operon | 0.05098 | 0.8425 | 9 | 9.44 | `((-2.86216831207275391) + (2.68978881835937500 * ((3.94627070426940918 * x1) ^ 0.10046912729740143)))` |
| L.acceleration | 3 | inside | Operon | 0.044 | 0.6955 | 18 | 9.2 | `(0.00025174824986607 + (0.22217035293579102 * log(((((5.26866388320922852 * x1) ^ 0.05336101725697517) - ((-0.49618497490882874) * x1)) * (1.62745356559753418 * x1)))))` |
| L.acceleration | 4 | inside | Operon | 0.05305 | 0.7559 | 9 | 9.85 | `((-2.89111876487731934) + (3.15334582328796387 * ((0.87536036968231201 * x1) ^ 0.09984291344881058)))` |
| L.acceleration | 0 | inside | Regression | 0.05293 | 0.9338 |  | 0.44 | 6 of 6 terms |
| L.acceleration | 1 | inside | Regression | 0.05875 | 0.9372 |  | 1.03 | 5 of 6 terms |
| L.acceleration | 2 | inside | Regression | 0.053 | 0.8425 |  | 0.58 | 5 of 6 terms |
| L.acceleration | 3 | inside | Regression | 0.04377 | 0.6955 |  | 0.5 | 6 of 6 terms |
| L.acceleration | 4 | inside | Regression | 0.05314 | 0.7559 |  | 0.54 | 6 of 6 terms |
| L.acceleration | 0 | inside | Boosting | 0.06771 | 0.9338 |  | 0.08 | ok |
| L.acceleration | 1 | inside | Boosting | 0.06822 | 0.9372 |  | 0.12 | ok |
| L.acceleration | 2 | inside | Boosting | 0.06618 | 0.8425 |  | 0.08 | ok |
| L.acceleration | 3 | inside | Boosting | 0.06635 | 0.6955 |  | 0.1 | ok |
| L.acceleration | 4 | inside | Boosting | 0.05538 | 0.7559 |  | 0.11 | ok |
| L.acceleration | 0 | inside | Mean | 0.9338 | 0.9338 |  | 0.0 | ok |
| L.acceleration | 1 | inside | Mean | 0.9372 | 0.9372 |  | 0.0 | ok |
| L.acceleration | 2 | inside | Mean | 0.8425 | 0.8425 |  | 0.0 | ok |
| L.acceleration | 3 | inside | Mean | 0.6955 | 0.6955 |  | 0.0 | ok |
| L.acceleration | 4 | inside | Mean | 0.7559 | 0.7559 |  | 0.0 | ok |
| L.acceleration | 0 | inside | Accepted law | 0.04819 | 0.9338 |  | 0.0 | nothing fitted |
| L.acceleration | 1 | inside | Accepted law | 0.05112 | 0.9372 |  | 0.0 | nothing fitted |
| L.acceleration | 2 | inside | Accepted law | 0.04998 | 0.8425 |  | 0.0 | nothing fitted |
| L.acceleration | 3 | inside | Accepted law | 0.04298 | 0.6955 |  | 0.0 | nothing fitted |
| L.acceleration | 4 | inside | Accepted law | 0.05051 | 0.7559 |  | 0.0 | nothing fitted |
| N.decay | 0 | end | TypedGP | 0.2315 | 1.612 | 8 | 9.97 | `(-2.3842) * tanh(0.176 * x1) + 3.5855` |
| N.decay | 1 | inside | TypedGP | 0.0136 | 0.1827 | 8 | 8.37 | `3.1239 * exp((-0.2994) * x1) + 1.1898` |
| N.decay | 2 | inside | TypedGP | 0.01871 | 0.4246 | 8 | 7.77 | `3.1109 * exp((-0.2967) * x1) + 1.1908` |
| N.decay | 3 | inside | TypedGP | 0.01974 | 0.5513 | 8 | 8.49 | `3.1191 * exp((-0.2986) * x1) + 1.1913` |
| N.decay | 4 | end | TypedGP | 0.02757 | 0.5771 | 8 | 5.48 | `3.1186 * exp((-0.2945) * x1) + 1.1798` |
| N.decay | 0 | end | PySR | 0.3953 | 1.612 | 9 | 10.53 | `(((1.103313 / x1) + 0.7109948) ^ x1) + 1.1996205` |
| N.decay | 1 | inside | PySR | 0.0137 | 0.1827 | 7 | 10.62 | `((0.74121153 ^ x1) + 0.38085216) * 3.1240351` |
| N.decay | 2 | inside | PySR | 0.01878 | 0.4246 | 7 | 10.57 | `((0.7431704 ^ x1) / 0.3215224) + 1.1911819` |
| N.decay | 3 | inside | PySR | 0.01987 | 0.5513 | 7 | 10.86 | `((0.74163836 ^ x1) * 3.1202483) + 1.1918528` |
| N.decay | 4 | end | PySR | 0.02217 | 0.5771 | 7 | 10.76 | `((0.73947406 ^ x1) * 3.1110926) + 1.193494` |
| N.decay | 0 | end | Operon | 0.2253 | 1.612 | 8 | 9.54 | `(3.59856891632080078 + ((-2.39677882194519043) * tanh((0.17664588987827301 * x1))))` |
| N.decay | 1 | inside | Operon | 0.01368 | 0.1827 | 8 | 9.27 | `(1.18978095054626465 + (3.12395787239074707 * exp(((-0.29944556951522827) * x1))))` |
| N.decay | 2 | inside | Operon | 0.01872 | 0.4246 | 8 | 9.3 | `(1.19083285331726074 + (3.11090302467346191 * exp(((-0.29670622944831848) * x1))))` |
| N.decay | 3 | inside | Operon | 0.01974 | 0.5513 | 8 | 9.24 | `(1.19129908084869385 + (3.11908698081970215 * exp(((-0.29857575893402100) * x1))))` |
| N.decay | 4 | end | Operon | 0.02756 | 0.5771 | 8 | 9.53 | `(1.17980146408081055 + (3.11858296394348145 * exp(((-0.29445147514343262) * x1))))` |
| N.decay | 0 | end | Regression | 3.309 | 1.612 |  | 4.64 | 3 of 6 terms |
| N.decay | 1 | inside | Regression | 0.06904 | 0.1827 |  | 0.71 | 3 of 6 terms |
| N.decay | 2 | inside | Regression | 0.03286 | 0.4246 |  | 1.09 | 3 of 6 terms |
| N.decay | 3 | inside | Regression | 0.05426 | 0.5513 |  | 2.11 | 3 of 6 terms |
| N.decay | 4 | end | Regression | 0.1629 | 0.5771 |  | 0.83 | 6 of 6 terms |
| N.decay | 0 | end | Boosting | 1.045 | 1.612 |  | 0.08 | ok |
| N.decay | 1 | inside | Boosting | 0.2358 | 0.1827 |  | 0.13 | ok |
| N.decay | 2 | inside | Boosting | 0.07799 | 0.4246 |  | 0.09 | ok |
| N.decay | 3 | inside | Boosting | 0.02016 | 0.5513 |  | 0.1 | ok |
| N.decay | 4 | end | Boosting | 0.03625 | 0.5771 |  | 0.1 | ok |
| N.decay | 0 | end | Mean | 1.612 | 1.612 |  | 0.0 | ok |
| N.decay | 1 | inside | Mean | 0.1827 | 0.1827 |  | 0.0 | ok |
| N.decay | 2 | inside | Mean | 0.4246 | 0.4246 |  | 0.0 | ok |
| N.decay | 3 | inside | Mean | 0.5513 | 0.5513 |  | 0.0 | ok |
| N.decay | 4 | end | Mean | 0.5771 | 0.5771 |  | 0.0 | ok |
| N.decay | 0 | end | Accepted law | 0.1275 | 1.612 |  | 0.07 | b1*exp(-b2*x1)+b3 |
| N.decay | 1 | inside | Accepted law | 0.01367 | 0.1827 |  | 0.03 | b1*exp(-b2*x1)+b3 |
| N.decay | 2 | inside | Accepted law | 0.01872 | 0.4246 |  | 0.02 | b1*exp(-b2*x1)+b3 |
| N.decay | 3 | inside | Accepted law | 0.01974 | 0.5513 |  | 0.07 | b1*exp(-b2*x1)+b3 |
| N.decay | 4 | end | Accepted law | 0.02756 | 0.5771 |  | 0.05 | b1*exp(-b2*x1)+b3 |
| N.two | 0 | inside | TypedGP | 0.05643 | 0.5823 | 10 | 8.07 | `(-5.059e-9) * (x1 * abs(x2) ^ 3.2064) + 2.5769` |
| N.two | 1 | inside | TypedGP | 0.05183 | 1.054 | 10 | 8.06 | `(-6.142e-9) * (x1 * abs(x2) ^ 3.1663) + 2.5678` |
| N.two | 2 | inside | TypedGP | 0.05813 | 0.3907 | 10 | 9.08 | `(-4.584e-9) * (x1 * abs(x2) ^ 3.2253) + 2.5877` |
| N.two | 3 | inside | TypedGP | 0.07348 | 0.3188 | 10 | 7.17 | `(-3.242e-9) * (x1 * abs(x2) ^ 3.2866) + 2.568` |
| N.two | 4 | inside | TypedGP | 0.06223 | 0.4511 | 10 | 8.83 | `(-3.485e-9) * (x1 * abs(x2) ^ 3.272) + 2.5643` |
| N.two | 0 | inside | PySR | 0.2099 | 0.5823 | 13 | 10.49 | `(((-0.7331753 - sin(x2)) / (-0.90983635 / x1)) - -1.7152511) - sin(x2)` |
| N.two | 1 | inside | PySR | 0.2229 | 1.054 | 17 | 12.39 | `sqrt(((tanh(x1) ^ -2.1594715) - sin(x1 / -1.4131638)) - cos(x2 * x2)) - -0.73716563` |
| N.two | 2 | inside | PySR | 0.05963 | 0.3907 | 19 | 10.61 | `(((abs((x1 * 0.0057504363) / (cos(x2) + -0.28808144)) * -0.5208998) + 0.9669806) + (x1 * -0.028990004)) * 2.6799672` |
| N.two | 3 | inside | PySR | 0.1935 | 0.3188 | 16 | 10.84 | `abs(abs(exp(sqrt(sqrt(abs(sqrt(x2 ^ 0.23070359) + -0.6742856))) ^ x1)) + -5.2440867)` |
| N.two | 4 | inside | PySR | 0.3699 | 0.4511 | 22 | 11.09 | `sqrt(abs(3.0871902 - (x1 * 0.4449826)) - (abs(sin(sqrt(x2 / 0.9639705)) + -6.2198544) - (9.435382 - (x1 * 0.35896575))))` |
| N.two | 0 | inside | Operon | 0.1252 | 0.5823 | 11 | 9.28 | `(8.18342494964599609 + ((-5.62467050552368164) * ((0.00672278041020036 * x2) ^ (0.07249101996421814 * x1))))` |
| N.two | 1 | inside | Operon | 0.1224 | 1.054 | 15 | 9.37 | `(2.55497050285339355 + ((-1.00199937820434570) * (((-0.28663024306297302) * x1) - ((0.65056705474853516 * x2) * ((-0.00314456713385880) * x1)))))` |
| N.two | 2 | inside | Operon | 0.07357 | 0.3907 | 12 | 9.28 | `(7.85396671295166016 + ((-5.25104761123657227) * ((0.00682465825229883 * x2) ^ tanh((0.08486676216125488 * x1)))))` |
| N.two | 3 | inside | Operon | 0.07446 | 0.3188 | 12 | 9.53 | `(3.13031578063964844 + ((-0.42768013477325439) * ((0.00925792660564184 * x2) ^ sqrt((0.55239570140838623 * x1)))))` |
| N.two | 4 | inside | Operon | 0.2895 | 0.4511 | 12 | 9.41 | `(2.59033060073852539 + ((-0.99998533725738525) * (cos((1.44249212741851807 * x2)) * ((-0.31525442004203796) * x1))))` |
| N.two | 0 | inside | Regression | 0.06249 | 0.5823 |  | 1.23 | 6 of 48 terms |
| N.two | 1 | inside | Regression | 0.07504 | 1.054 |  | 4.61 | 4 of 48 terms |
| N.two | 2 | inside | Regression | 0.06294 | 0.3907 |  | 0.3 | 8 of 48 terms |
| N.two | 3 | inside | Regression | 0.07324 | 0.3188 |  | 1.21 | 10 of 48 terms |
| N.two | 4 | inside | Regression | 0.07825 | 0.4511 |  | 1.15 | 8 of 48 terms |
| N.two | 0 | inside | Boosting | 0.3125 | 0.5823 |  | 0.11 | ok |
| N.two | 1 | inside | Boosting | 0.3574 | 1.054 |  | 0.17 | ok |
| N.two | 2 | inside | Boosting | 0.2313 | 0.3907 |  | 0.26 | ok |
| N.two | 3 | inside | Boosting | 0.2022 | 0.3188 |  | 0.13 | ok |
| N.two | 4 | inside | Boosting | 0.4385 | 0.4511 |  | 0.23 | ok |
| N.two | 0 | inside | Mean | 0.5823 | 0.5823 |  | 0.0 | ok |
| N.two | 1 | inside | Mean | 1.054 | 1.054 |  | 0.0 | ok |
| N.two | 2 | inside | Mean | 0.3907 | 0.3907 |  | 0.0 | ok |
| N.two | 3 | inside | Mean | 0.3188 | 0.3188 |  | 0.0 | ok |
| N.two | 4 | inside | Mean | 0.4511 | 0.4511 |  | 0.0 | ok |
| N.two | 0 | inside | Accepted law | 0.05842 | 0.5823 |  | 0.05 | b1 - b2*x1*exp(-b3*x2) |
| N.two | 1 | inside | Accepted law | 0.03254 | 1.054 |  | 0.07 | b1 - b2*x1*exp(-b3*x2) |
| N.two | 2 | inside | Accepted law | 0.05814 | 0.3907 |  | 0.04 | b1 - b2*x1*exp(-b3*x2) |
| N.two | 3 | inside | Accepted law | 0.07457 | 0.3188 |  | 0.06 | b1 - b2*x1*exp(-b3*x2) |
| N.two | 4 | inside | Accepted law | 0.07678 | 0.4511 |  | 0.07 | b1 - b2*x1*exp(-b3*x2) |
| Z.decay.1 | 0 | inside | TypedGP | 0.8506 | 0.8505 | 1 | 6.88 | `1.597` **NO RELIABLE LAW** |
| Z.decay.1 | 0 | inside | PySR | 0.7793 | 0.8505 | 11 | 10.59 | `1.302624 * (sqrt(sqrt(abs(sin(x1 ^ 0.8600004)))) ^ -0.9231126)` |
| Z.decay.1 | 0 | inside | Operon | 0.8956 | 0.8505 | 13 | 10.1 | `(4.05314731597900391 + ((-2.64197444915771484) * cos(((0.00578244589269161 * x1) / cos((1.74001216888427734 * x1))))))` |
| Z.decay.1 | 0 | inside | Regression | 0.8505 | 0.8505 |  | 8.69 | 0 of 6 terms |
| Z.decay.1 | 0 | inside | Boosting | 1.02 | 0.8505 |  | 0.16 | ok |
| Z.decay.1 | 0 | inside | Mean | 0.8505 | 0.8505 |  | 0.0 | ok |
| Z.walk40.1 | 0 | inside | TypedGP | 0.7759 | 0.7759 | 1 | 10.03 | `3.135` **NO RELIABLE LAW** |
| Z.walk40.1 | 0 | inside | PySR | 0.7435 | 0.7759 | 12 | 10.97 | `(x1 * -0.3877588) - ((cos(x1 * 3.6130989) / x1) - 4.3002787)` |
| Z.walk40.1 | 0 | inside | Operon | 1.553 | 0.7759 | 9 | 9.84 | `(2.90360641479492188 + (1.29033017158508301 * sin(exp((0.61175799369812012 * x1)))))` |
| Z.walk40.1 | 0 | inside | Regression | 0.7713 | 0.7759 |  | 6.15 | 2 of 6 terms |
| Z.walk40.1 | 0 | inside | Boosting | 0.8181 | 0.7759 |  | 0.12 | ok |
| Z.walk40.1 | 0 | inside | Mean | 0.7759 | 0.7759 |  | 0.0 | ok |
