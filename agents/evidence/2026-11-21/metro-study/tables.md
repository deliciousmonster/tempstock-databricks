search: {"rows": 3523, "first": "1998-12-22", "last": "2012-12-21", "normal_years": [30, 30], "normal_cutoff": "1991-01-01", "n_null": 200}
lasso n_used: 5
holdout: {"rows": 3489, "first": "2013-01-02", "last": "2026-11-13", "tested": 12}

| Family | Real best | Null median | Null 95th | Null max | Share of null at or above |
|---|---|---|---|---|---|
| screen | 0.0686 | 0.0708 | 0.0949 | 0.1164 | 0.592 |
| size2 | 0.0771 | 0.0794 | 0.1075 | 0.1299 | 0.572 |
| size3 | 0.0777 | 0.0829 | 0.1083 | 0.1341 | 0.662 |
| combo | 0.0777 | 0.0829 | 0.1092 | 0.1341 | 0.667 |
| lasso CV R2 | -0.00015 | -0.00076 | 0.00019 | 0.00212 | 0.100 |

| # | Metro | Best abs corr | Sign | Kind | Lag | Target | xs_spy_1d lag 0 | Null share | Holm |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Chicago | 0.0686 | - | change | 2 | stock_1d | +0.0065 | 0.075 | 1.00 |
| 2 | San Francisco | 0.0670 | - | level | 5 | xs_spy_5d | -0.0278 | 0.060 | 1.00 |
| 3 | San Diego | 0.0653 | - | level | 0 | xs_spy_5d | -0.0152 | 0.075 | 1.00 |
| 4 | Detroit | 0.0625 | - | change | 2 | stock_1d | +0.0178 | 0.104 | 1.00 |
| 5 | Hartford | 0.0609 | - | change | 1 | stock_1d | +0.0109 | 0.119 | 1.00 |
| 6 | Philadelphia | 0.0600 | - | change | 1 | stock_1d | +0.0100 | 0.134 | 1.00 |
| 7 | Cleveland | 0.0589 | - | change | 2 | stock_1d | +0.0113 | 0.169 | 1.00 |
| 8 | Boston | 0.0588 | + | level | 2 | stock_5d | +0.0112 | 0.109 | 1.00 |
| 9 | Phoenix | 0.0584 | - | level | 1 | xs_spy_5d | -0.0154 | 0.224 | 1.00 |
| 10 | New York | 0.0581 | - | change | 1 | stock_1d | +0.0130 | 0.134 | 1.00 |
| 11 | Milwaukee | 0.0567 | - | change | 2 | stock_1d | +0.0101 | 0.169 | 1.00 |
| 12 | Los Angeles | 0.0562 | - | level | 1 | xs_spy_5d | -0.0071 | 0.194 | 1.00 |
| 13 | Riverside | 0.0560 | - | level | 0 | xs_spy_5d | -0.0105 | 0.209 | 1.00 |
| 14 | Columbus | 0.0556 | - | change | 2 | stock_1d | +0.0095 | 0.214 | 1.00 |
| 15 | Grand Rapids | 0.0551 | - | change | 2 | stock_1d | +0.0102 | 0.229 | 1.00 |
| 16 | Baltimore | 0.0551 | + | level | 2 | xs_spy_5d | +0.0124 | 0.209 | 1.00 |
| 17 | Providence | 0.0548 | - | change | 1 | stock_1d | +0.0085 | 0.189 | 1.00 |
| 18 | Tampa | 0.0532 | + | level | 2 | xs_spy_5d | +0.0026 | 0.239 | 1.00 |
| 19 | Miami | 0.0524 | + | level | 2 | stock_5d | +0.0134 | 0.254 | 1.00 |
| 20 | Washington | 0.0521 | - | change | 1 | stock_1d | +0.0078 | 0.279 | 1.00 |
| 21 | Richmond | 0.0517 | + | level | 2 | xs_spy_5d | +0.0065 | 0.249 | 1.00 |
| 22 | Indianapolis (balance) | 0.0510 | - | change | 2 | stock_1d | +0.0116 | 0.284 | 1.00 |
| 23 | Virginia Beach | 0.0506 | + | level | 2 | xs_spy_5d | +0.0109 | 0.269 | 1.00 |
| 24 | Cincinnati | 0.0505 | - | change | 2 | stock_1d | +0.0121 | 0.308 | 1.00 |
| 25 | Pittsburgh | 0.0475 | + | level | 2 | stock_5d | +0.0125 | 0.403 | 1.00 |
| 26 | Atlanta | 0.0468 | + | level | 1 | xs_spy_5d | +0.0126 | 0.383 | 1.00 |
| 27 | Fresno | 0.0449 | - | level | 2 | xs_spy_1d | -0.0234 | 0.488 | 1.00 |
| 28 | Denver | 0.0445 | - | change | 3 | xs_spy_5d | -0.0275 | 0.512 | 1.00 |
| 29 | Orlando | 0.0438 | + | level | 2 | xs_spy_5d | -0.0014 | 0.498 | 1.00 |
| 30 | Louisville/Jefferson County metro government (balance) | 0.0436 | - | change | 2 | stock_1d | +0.0144 | 0.453 | 1.00 |
| 31 | Sacramento | 0.0433 | - | level | 2 | xs_spy_1d | -0.0116 | 0.498 | 1.00 |
| 32 | San Jose | 0.0430 | - | level | 2 | xs_spy_1d | -0.0059 | 0.493 | 1.00 |
| 33 | Charlotte | 0.0405 | + | level | 2 | xs_spy_5d | +0.0065 | 0.617 | 1.00 |
| 34 | Raleigh | 0.0404 | - | change | 1 | stock_1d | +0.0020 | 0.642 | 1.00 |
| 35 | Las Vegas | 0.0404 | - | level | 1 | xs_spy_5d | -0.0130 | 0.652 | 1.00 |
| 36 | Jacksonville | 0.0397 | + | level | 1 | xs_spy_5d | -0.0004 | 0.597 | 1.00 |
| 37 | Nashville-Davidson metropolitan government (balance) | 0.0394 | + | level | 2 | xs_spy_5d | +0.0130 | 0.637 | 1.00 |
| 38 | Salt Lake City | 0.0393 | - | level | 0 | xs_xlp_5d | -0.0160 | 0.682 | 1.00 |
| 39 | Austin | 0.0388 | - | change | 3 | stock_1d | +0.0221 | 0.677 | 1.00 |
| 40 | Kansas City | 0.0387 | - | change | 2 | stock_5d | -0.0023 | 0.751 | 1.00 |
| 41 | Portland | 0.0386 | - | level | 0 | xs_spy_5d | -0.0293 | 0.667 | 1.00 |
| 42 | Dallas | 0.0385 | + | change | 1 | stock_1d | +0.0103 | 0.662 | 1.00 |
| 43 | San Antonio | 0.0371 | + | change | 1 | stock_1d | +0.0240 | 0.716 | 1.00 |
| 44 | St. Louis | 0.0370 | + | level | 3 | xs_spy_5d | +0.0094 | 0.751 | 1.00 |
| 45 | Houston | 0.0359 | + | level | 0 | xs_spy_5d | +0.0221 | 0.731 | 1.00 |
| 46 | Memphis | 0.0339 | + | level | 2 | xs_spy_5d | +0.0133 | 0.856 | 1.00 |
| 47 | Seattle | 0.0337 | - | level | 0 | xs_spy_1d | -0.0337 | 0.866 | 1.00 |
| 48 | Birmingham | 0.0336 | + | change | 4 | xs_spy_1d | +0.0125 | 0.856 | 1.00 |
| 49 | Minneapolis | 0.0295 | + | change | 0 | xs_xlp_5d | -0.0019 | 0.905 | 1.00 |
| 50 | Oklahoma City | 0.0293 | + | change | 5 | xs_spy_5d | +0.0057 | 0.955 | 1.00 |

| Metros | Lag | Target | Corr |
|---|---|---|---|
| Phoenix + San Diego + San Francisco | 0 | xs_spy_5d | -0.0777 |
| San Diego + San Francisco | 0 | xs_spy_5d | -0.0771 |
| Los Angeles + Phoenix + San Francisco | 0 | xs_spy_5d | -0.0725 |
| Phoenix + San Francisco | 0 | xs_spy_5d | -0.0719 |
| Charlotte + Phoenix + San Diego | 0 | xs_xlp_5d | -0.0716 |
| Boston + Miami | 2 | stock_5d | +0.0712 |
| Phoenix + Riverside + San Francisco | 0 | xs_spy_5d | -0.0711 |
| Hartford + Miami | 2 | stock_5d | +0.0710 |
| Phoenix + Portland + San Francisco | 0 | xs_spy_5d | -0.0701 |
| Boston + Detroit + Miami | 2 | stock_5d | +0.0699 |

| Pick | Family | Metros | Kind, lag | Target | Train | Hit | Always-buy | Random band | Corr | 95% CI | p (shift) | p (Holm) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P01 | screen | Chicago | change, 2 | stock_1d | -0.0686 | 0.502 | 0.526 | 0.482-0.515 | -0.0311 | -0.069 to +0.005 | 0.039 | 0.474 |
| P02 | screen | San Francisco | level, 5 | xs_spy_5d | -0.0670 | 0.497 | 0.492 | 0.489-0.518 | -0.0123 | -0.072 to +0.033 | 0.322 | 1.000 |
| P03 | screen | San Diego | level, 0 | xs_spy_5d | -0.0653 | 0.505 | 0.492 | 0.488-0.518 | -0.0154 | -0.076 to +0.037 | 0.288 | 1.000 |
| P04 | screen | Detroit | change, 2 | stock_1d | -0.0625 | 0.500 | 0.526 | 0.482-0.515 | -0.0260 | -0.066 to +0.011 | 0.063 | 0.698 |
| P05 | screen | Hartford | change, 1 | stock_1d | -0.0609 | 0.498 | 0.526 | 0.482-0.516 | -0.0156 | -0.053 to +0.020 | 0.184 | 1.000 |
| P06 | combo | Phoenix + San Diego + San Francisco | level, 0 | xs_spy_5d | -0.0777 | 0.505 | 0.492 | 0.486-0.518 | -0.0046 | -0.061 to +0.043 | 0.422 | 1.000 |
| P07 | combo | San Diego + San Francisco | level, 0 | xs_spy_5d | -0.0771 | 0.504 | 0.492 | 0.489-0.518 | -0.0066 | -0.069 to +0.042 | 0.379 | 1.000 |
| P08 | combo | Los Angeles + Phoenix + San Francisco | level, 0 | xs_spy_5d | -0.0725 | 0.504 | 0.492 | 0.487-0.518 | -0.0023 | -0.061 to +0.047 | 0.448 | 1.000 |
| P09 | combo | Phoenix + San Francisco | level, 0 | xs_spy_5d | -0.0719 | 0.503 | 0.492 | 0.486-0.517 | +0.0031 | -0.049 to +0.048 | 0.534 | 1.000 |
| P10 | combo | Charlotte + Phoenix + San Diego | level, 0 | xs_xlp_5d | -0.0716 | 0.494 | 0.529 | 0.476-0.509 | -0.0130 | -0.067 to +0.038 | 0.307 | 1.000 |
| P11 | lasso | LASSO |  | xs_spy_1d | -0.0001 | 0.510 | 0.486 | 0.486-0.518 | +0.0070 | -0.028 to +0.043 | 0.321 | 1.000 |
| P12 | owner | New York + Miami + Memphis | level, 2 | xs_spy_5d | +0.0561 | 0.502 | 0.492 | 0.481-0.514 | +0.0135 | -0.049 to +0.071 | 0.308 | 1.000 |
