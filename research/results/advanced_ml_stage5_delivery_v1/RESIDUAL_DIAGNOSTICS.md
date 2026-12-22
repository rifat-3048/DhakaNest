# Residual Diagnostics

On the official test, mean signed error -346.84 BDT contrasts with median +31.24. Mean misses below and above recorded rents are -3,589.09 and +2,808.85. Skewness -1.099, excess kurtosis 72.03 and the range -101,396 to +103,170 argue against Gaussian error bars. The descriptive line recorded = -82.85 + 1.019 predicted is near identity on average. Residual SD increases from about 1,445 to 22,282 across extreme prediction deciles. A global constant-width tolerance would mask this variation. ERROR_DISTRIBUTION quantile order: 0,1,5,25,50,75,95,99,100 percent. No recalibration fitted for use.

split | model | bin | n | predicted | recorded | bias | sd
--- | --- | --- | --- | --- | --- | --- | ---
validation | xgboost | 1 | 235 | 10,875.283 | 10,880.000 | -4.717 | 1,356.135
validation | xgboost | 2 | 223 | 12,357.815 | 12,252.018 | 105.797 | 1,577.973
validation | xgboost | 3 | 229 | 13,636.347 | 13,754.803 | -118.457 | 2,146.162
validation | xgboost | 4 | 229 | 14,907.757 | 15,010.087 | -102.330 | 2,187.987
validation | xgboost | 5 | 229 | 16,361.526 | 16,537.555 | -176.029 | 2,537.628
validation | xgboost | 6 | 228 | 17,946.522 | 18,401.316 | -454.794 | 2,787.963
validation | xgboost | 7 | 229 | 20,425.404 | 20,906.114 | -480.709 | 4,153.432
validation | xgboost | 8 | 230 | 24,170.948 | 24,808.696 | -637.747 | 5,973.748
validation | xgboost | 9 | 228 | 30,361.366 | 30,793.860 | -432.494 | 8,731.214
validation | xgboost | 10 | 229 | 64,828.433 | 66,344.978 | -1,516.546 | 24,925.641
validation | catboost | 1 | 230 | 10,809.027 | 10,788.261 | 20.766 | 1,211.134
validation | catboost | 2 | 228 | 12,326.079 | 12,339.474 | -13.395 | 1,699.961
validation | catboost | 3 | 229 | 13,653.342 | 13,605.677 | 47.665 | 1,826.325
validation | catboost | 4 | 229 | 14,914.620 | 15,099.389 | -184.769 | 2,362.138
validation | catboost | 5 | 229 | 16,264.292 | 16,565.939 | -301.647 | 2,453.889
validation | catboost | 6 | 228 | 18,018.955 | 18,342.105 | -323.150 | 2,903.505
validation | catboost | 7 | 229 | 20,560.844 | 20,842.795 | -281.951 | 4,070.987
validation | catboost | 8 | 234 | 24,217.735 | 24,818.376 | -600.641 | 6,178.244
validation | catboost | 9 | 224 | 30,138.661 | 31,296.875 | -1,158.214 | 9,190.221
validation | catboost | 10 | 229 | 65,491.870 | 66,076.419 | -584.549 | 26,169.956
validation | random_forest | 1 | 229 | 10,850.551 | 10,955.459 | -104.908 | 1,370.550
validation | random_forest | 2 | 229 | 12,307.575 | 12,422.271 | -114.696 | 1,799.620
validation | random_forest | 3 | 229 | 13,824.992 | 13,820.000 | 4.992 | 2,485.975
validation | random_forest | 4 | 230 | 14,943.142 | 15,029.913 | -86.771 | 2,338.597
validation | random_forest | 5 | 229 | 16,338.240 | 16,403.493 | -65.253 | 2,518.534
validation | random_forest | 6 | 227 | 17,886.093 | 18,615.419 | -729.326 | 4,059.563
validation | random_forest | 7 | 229 | 20,553.850 | 20,637.555 | -83.705 | 4,289.862
validation | random_forest | 8 | 229 | 24,121.350 | 25,028.384 | -907.034 | 5,906.871
validation | random_forest | 9 | 229 | 29,901.875 | 30,759.825 | -857.950 | 9,266.007
validation | random_forest | 10 | 229 | 64,124.299 | 65,971.616 | -1,847.317 | 25,045.163
test | xgboost | 1 | 231 | 10,546.710 | 10,691.342 | -144.632 | 1,444.698
test | xgboost | 2 | 228 | 12,269.157 | 12,176.754 | 92.402 | 1,663.009
test | xgboost | 3 | 229 | 13,633.670 | 13,668.122 | -34.453 | 1,807.930
test | xgboost | 4 | 233 | 14,792.883 | 15,064.378 | -271.494 | 2,000.125
test | xgboost | 5 | 227 | 16,130.637 | 16,342.599 | -211.962 | 2,905.191
test | xgboost | 6 | 227 | 17,796.754 | 18,181.938 | -385.184 | 2,533.186
test | xgboost | 7 | 229 | 20,018.803 | 20,272.926 | -254.123 | 2,861.159
test | xgboost | 8 | 229 | 23,156.638 | 23,549.170 | -392.533 | 4,048.965
test | xgboost | 9 | 229 | 29,913.514 | 30,063.319 | -149.805 | 6,057.417
test | xgboost | 10 | 229 | 67,825.234 | 69,542.140 | -1,716.905 | 22,281.795
