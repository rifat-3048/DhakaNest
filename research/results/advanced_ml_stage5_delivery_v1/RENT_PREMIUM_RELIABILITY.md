# Rent Premium Reliability

Stage 4.1 M8 diagnostic: d=round(100(y-p)/p,2); utility=max(0,1-max(d,0)/30). Negative premiums receive full credit. This is not symmetric production fairness. At y=13,000 and p=10,000, the 30% premium corresponds to 23.08% underprediction relative to y. Near-cutoff rounding can matter. Strict raw exceedances and inclusive rounded counts are separate.

Official historical candidate: 1,130 above prediction, 1,161 below; 561/242/103 exceed 10/20/30%. Full/partial/zero credit: 1,161/1,027/103. Zero occurs for 12/43 at 60-100k versus 7/752 at 10-15k. A systematic low prediction could penalize whole submarkets. No independent fair-price labels exist; these are disagreements, not false-positive estimates.

Stage 4.1 T41-08 contrast 8-7 (60 development profiles) changes 30% of first choices and reduces mean list asking rent by 1,784.17 BDT; 9-8 changes 85%. This is computational sensitivity, not actual savings, preference satisfaction or an isolated estimate of historical ML error. Band 0 pools all rents.

split | model | band | n | above | below | gt10 | gt20 | gt30 | full | partial | zero | mean_utility
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
validation | xgboost | 0 | 2289 | 1114 | 1175 | 552 | 238 | 113 | 1175 | 1001 | 113 | 0.802
validation | xgboost | 1 | 140 | 12 | 128 | 2 | 0 | 0 | 128 | 12 | 0 | 0.989
validation | xgboost | 2 | 771 | 292 | 479 | 84 | 18 | 2 | 479 | 290 | 2 | 0.902
validation | xgboost | 3 | 596 | 331 | 265 | 154 | 51 | 18 | 265 | 313 | 18 | 0.791
validation | xgboost | 4 | 463 | 276 | 187 | 166 | 80 | 32 | 187 | 244 | 32 | 0.715
validation | xgboost | 5 | 151 | 96 | 55 | 55 | 25 | 14 | 55 | 82 | 14 | 0.710
validation | xgboost | 6 | 83 | 54 | 29 | 43 | 24 | 15 | 29 | 39 | 15 | 0.608
validation | xgboost | 7 | 57 | 29 | 28 | 26 | 23 | 17 | 28 | 12 | 17 | 0.576
validation | xgboost | 8 | 28 | 24 | 4 | 22 | 17 | 15 | 4 | 9 | 15 | 0.309
validation | catboost | 0 | 2289 | 1105 | 1184 | 555 | 247 | 116 | 1184 | 989 | 116 | 0.801
validation | catboost | 1 | 140 | 12 | 128 | 1 | 0 | 0 | 128 | 12 | 0 | 0.985
validation | catboost | 2 | 771 | 289 | 482 | 86 | 13 | 1 | 482 | 288 | 1 | 0.902
validation | catboost | 3 | 596 | 326 | 270 | 160 | 60 | 18 | 270 | 308 | 18 | 0.786
validation | catboost | 4 | 463 | 269 | 194 | 165 | 81 | 32 | 194 | 237 | 32 | 0.722
validation | catboost | 5 | 151 | 101 | 50 | 54 | 29 | 16 | 50 | 85 | 16 | 0.700
validation | catboost | 6 | 83 | 57 | 26 | 42 | 24 | 17 | 26 | 40 | 17 | 0.587
validation | catboost | 7 | 57 | 27 | 30 | 25 | 22 | 17 | 30 | 10 | 17 | 0.595
validation | catboost | 8 | 28 | 24 | 4 | 22 | 18 | 15 | 4 | 9 | 15 | 0.290
validation | random_forest | 0 | 2289 | 1112 | 1177 | 606 | 283 | 130 | 1178 | 981 | 130 | 0.785
validation | random_forest | 1 | 140 | 12 | 128 | 4 | 0 | 0 | 128 | 12 | 0 | 0.984
validation | random_forest | 2 | 771 | 268 | 503 | 91 | 21 | 8 | 504 | 259 | 8 | 0.896
validation | random_forest | 3 | 596 | 329 | 267 | 169 | 68 | 21 | 267 | 308 | 21 | 0.775
validation | random_forest | 4 | 463 | 286 | 177 | 182 | 93 | 38 | 177 | 248 | 38 | 0.690
validation | random_forest | 5 | 151 | 103 | 48 | 68 | 35 | 17 | 48 | 86 | 17 | 0.649
validation | random_forest | 6 | 83 | 58 | 25 | 44 | 25 | 14 | 25 | 44 | 14 | 0.589
validation | random_forest | 7 | 57 | 32 | 25 | 25 | 20 | 16 | 25 | 16 | 16 | 0.597
validation | random_forest | 8 | 28 | 24 | 4 | 23 | 21 | 16 | 4 | 8 | 16 | 0.240
test | xgboost | 0 | 2291 | 1130 | 1161 | 561 | 242 | 103 | 1161 | 1027 | 103 | 0.802
test | xgboost | 1 | 165 | 19 | 146 | 1 | 0 | 0 | 146 | 19 | 0 | 0.989
test | xgboost | 2 | 752 | 315 | 437 | 95 | 22 | 7 | 437 | 308 | 7 | 0.888
test | xgboost | 3 | 622 | 333 | 289 | 167 | 62 | 25 | 289 | 308 | 25 | 0.794
test | xgboost | 4 | 443 | 265 | 178 | 156 | 74 | 27 | 178 | 238 | 27 | 0.719
test | xgboost | 5 | 129 | 72 | 57 | 48 | 27 | 13 | 57 | 59 | 13 | 0.705
test | xgboost | 6 | 108 | 76 | 32 | 54 | 28 | 13 | 32 | 63 | 13 | 0.622
test | xgboost | 7 | 43 | 31 | 12 | 26 | 18 | 12 | 12 | 19 | 12 | 0.489
test | xgboost | 8 | 29 | 19 | 10 | 14 | 11 | 6 | 10 | 13 | 6 | 0.558


See PREMIUM_PERCENTAGES.csv for every rate. On test 103/2291 (4.50%) hit zero versus only 38/2291 with underprediction of 30% of recorded rent. No test threshold classifications changed through rounding. In the 60-100k band zero incidence was 27.91%, versus 0.93% for 10-15k.
