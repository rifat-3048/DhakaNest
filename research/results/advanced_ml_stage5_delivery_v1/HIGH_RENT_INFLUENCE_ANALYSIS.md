# High Rent Influence Analysis

Only 85/2,289 observations above BDT 60,000 contribute BDT 114,767.38 of the net 146,334.65 XGBoost advantage over CatBoost (78.43%). Net shares can exceed 100% when other segments offset gains. Removing the most expensive 1%, 5% and 10% changes the lead to about 32.77, 26.50 and -1.84 BDT. Removing ten largest absolute paired differences instead leaves 14.70. Neither exclusion defines a new primary population. The symmetric trimmed means still prefer XGBoost, 2,306.92 vs 2,329.64. INFLUENTIAL_OBSERVATIONS reports the top 20 by absolute paired contrast, not necessarily the largest rents.

population | model | n | MAE | RMSE | MedAE | P95
--- | --- | --- | --- | --- | --- | ---
all | xgboost | 2289 | 3,571.573 | 8,842.536 | 1,689.225 | 11,708.378
all | catboost | 2289 | 3,635.503 | 9,238.220 | 1,621.406 | 12,043.280
all | random_forest | 2289 | 3,721.741 | 9,009.875 | 1,792.660 | 11,755.030
100000 | xgboost | 2261 | 3,050.524 | 6,211.263 | 1,661.704 | 9,699.665
100000 | catboost | 2261 | 3,084.941 | 6,375.311 | 1,602.610 | 9,881.224
100000 | random_forest | 2261 | 3,196.984 | 6,227.110 | 1,776.655 | 9,713.221
80000 | xgboost | 2242 | 2,848.563 | 5,402.511 | 1,649.200 | 8,466.455
80000 | catboost | 2242 | 2,870.030 | 5,487.842 | 1,595.998 | 8,635.950
80000 | random_forest | 2242 | 3,010.482 | 5,482.135 | 1,758.305 | 9,229.372
60000 | xgboost | 2204 | 2,510.953 | 4,202.030 | 1,610.443 | 7,718.177
60000 | catboost | 2204 | 2,525.276 | 4,233.402 | 1,557.246 | 7,574.507
60000 | random_forest | 2204 | 2,686.899 | 4,360.073 | 1,721.796 | 7,940.334
50000 | xgboost | 2180 | 2,370.718 | 3,726.823 | 1,592.254 | 7,081.268
50000 | catboost | 2180 | 2,397.802 | 3,749.883 | 1,536.077 | 7,175.389
50000 | random_forest | 2180 | 2,553.048 | 3,882.577 | 1,705.090 | 7,430.970
40000 | xgboost | 2121 | 2,214.275 | 3,233.456 | 1,558.970 | 6,529.666
40000 | catboost | 2121 | 2,215.886 | 3,203.885 | 1,491.362 | 6,543.887
40000 | random_forest | 2121 | 2,390.845 | 3,445.028 | 1,673.593 | 6,979.954
30000 | xgboost | 1970 | 2,014.600 | 2,869.598 | 1,479.417 | 5,694.532
30000 | catboost | 1970 | 2,005.259 | 2,783.846 | 1,425.750 | 5,721.847
30000 | random_forest | 1970 | 2,183.015 | 3,085.360 | 1,584.527 | 6,228.409
20000 | xgboost | 1507 | 1,603.964 | 2,167.490 | 1,231.169 | 4,230.746
20000 | catboost | 1507 | 1,612.845 | 2,132.991 | 1,275.433 | 4,268.993
20000 | random_forest | 1507 | 1,760.611 | 2,392.193 | 1,348.888 | 4,684.919
exclude_top_1 | xgboost | 2266 | 3,117.960 | 6,449.234 | 1,667.862 | 10,108.466
exclude_top_1 | catboost | 2266 | 3,150.728 | 6,654.411 | 1,605.642 | 10,087.393
exclude_top_1 | random_forest | 2266 | 3,254.731 | 6,392.569 | 1,777.658 | 10,099.956
exclude_top_5 | xgboost | 2174 | 2,345.144 | 3,663.587 | 1,591.024 | 6,991.209
exclude_top_5 | catboost | 2174 | 2,371.642 | 3,688.887 | 1,533.295 | 7,101.196
exclude_top_5 | random_forest | 2174 | 2,521.513 | 3,803.078 | 1,696.045 | 7,348.415
exclude_top_10 | xgboost | 2060 | 2,137.142 | 3,081.482 | 1,528.459 | 6,207.550
exclude_top_10 | catboost | 2060 | 2,135.298 | 3,034.375 | 1,468.277 | 6,343.110
exclude_top_10 | random_forest | 2060 | 2,322.007 | 3,317.804 | 1,650.478 | 6,723.268

first | second | scenario | n | MAE_gain | median_gain | trimmed_gain
--- | --- | --- | --- | --- | --- | ---
xgboost | catboost | exclude_topAEgain_1 | 2288 | 47.947 | 4.337 | 16.686
xgboost | catboost | exclude_topAEgain_5 | 2284 | 24.742 | 4.002 | 14.769
xgboost | catboost | exclude_topAEgain_10 | 2279 | 14.702 | 4.002 | 13.785
xgboost | catboost | exclude_group_DG-0013534 | 2288 | 47.947 | 4.337 | 16.686
xgboost | random_forest | exclude_topAEgain_1 | 2288 | 135.781 | 101.288 | 159.300
xgboost | random_forest | exclude_topAEgain_5 | 2284 | 158.581 | 101.588 | 160.904
xgboost | random_forest | exclude_topAEgain_10 | 2279 | 168.867 | 101.817 | 161.572
xgboost | random_forest | exclude_group_DG-0002050 | 2288 | 135.781 | 101.288 | 159.300
catboost | random_forest | exclude_topAEgain_1 | 2288 | 107.781 | 66.656 | 129.588
catboost | random_forest | exclude_topAEgain_5 | 2284 | 84.833 | 66.581 | 126.509
catboost | random_forest | exclude_topAEgain_10 | 2279 | 116.184 | 66.656 | 129.958
catboost | random_forest | exclude_group_DG-0004478 | 2288 | 107.781 | 66.656 | 129.588
