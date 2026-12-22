# Rent Segment Comparison

Bands 1-8 are successive monthly BDT intervals ending at 10k, 15k, 20k, 30k, 40k, 60k, 100k and infinity, upper end included. Validation MAE winners respectively CatBoost, CatBoost, XGBoost, CatBoost, XGBoost, XGBoost, RF and XGBoost. For rents through 30k CatBoost leads by 9.34; through 60k XGBoost leads by 14.32. This is not a rule for switching models: segment membership uses recorded rent, and the last band has only 28 validation cases.

split | model | level | n | MAE | RMSE | MedAE | MAPE | bias | within20 | ae_share | se_share
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
validation | xgboost | 1 | 140 | 1,776.817 | 2,251.734 | 1,554.089 | 18.717 | 1,715.855 | 62.857 | 3.043 | 0.397
validation | xgboost | 2 | 771 | 1,302.576 | 1,728.678 | 1,004.713 | 9.974 | 590.156 | 88.197 | 12.284 | 1.287
validation | xgboost | 3 | 596 | 1,953.243 | 2,611.944 | 1,540.707 | 10.859 | -3.155 | 86.913 | 14.240 | 2.272
validation | xgboost | 4 | 463 | 3,351.162 | 4,443.609 | 2,744.014 | 13.134 | -553.628 | 80.130 | 18.979 | 5.108
validation | xgboost | 5 | 151 | 4,819.308 | 6,279.061 | 3,576.808 | 13.431 | -915.532 | 76.821 | 8.901 | 3.326
validation | xgboost | 6 | 83 | 10,092.329 | 14,201.898 | 6,681.239 | 19.862 | -1,934.464 | 63.855 | 10.246 | 9.353
validation | xgboost | 7 | 57 | 23,913.933 | 29,113.437 | 21,726.451 | 30.163 | 190.893 | 33.333 | 16.673 | 26.994
validation | xgboost | 8 | 28 | 45,646.285 | 57,242.912 | 33,181.078 | 27.432 | -36,565.572 | 35.714 | 15.634 | 51.263
validation | catboost | 1 | 140 | 1,767.979 | 2,231.400 | 1,505.591 | 18.523 | 1,689.212 | 60.000 | 2.974 | 0.357
validation | catboost | 2 | 771 | 1,286.718 | 1,696.444 | 1,005.330 | 9.850 | 575.116 | 88.197 | 11.921 | 1.136
validation | catboost | 3 | 596 | 1,998.291 | 2,571.254 | 1,608.043 | 11.107 | -11.909 | 86.745 | 14.312 | 2.017
validation | catboost | 4 | 463 | 3,282.510 | 4,262.140 | 2,755.468 | 12.833 | -527.354 | 81.210 | 18.263 | 4.305
validation | catboost | 5 | 151 | 4,963.798 | 6,563.345 | 4,272.391 | 13.877 | -926.569 | 76.159 | 9.007 | 3.330
validation | catboost | 6 | 83 | 10,431.499 | 14,614.570 | 7,282.505 | 20.754 | -2,335.949 | 60.241 | 10.404 | 9.075
validation | catboost | 7 | 57 | 24,725.342 | 30,319.351 | 20,281.014 | 31.119 | 2,355.819 | 35.088 | 16.936 | 26.822
validation | catboost | 8 | 28 | 48,093.323 | 60,785.524 | 34,435.889 | 28.124 | -35,713.416 | 32.143 | 16.182 | 52.959
validation | random_forest | 1 | 140 | 1,890.503 | 2,362.655 | 1,618.426 | 19.857 | 1,801.949 | 61.429 | 3.107 | 0.421
validation | random_forest | 2 | 771 | 1,442.298 | 1,927.733 | 1,128.599 | 11.074 | 696.479 | 85.992 | 13.053 | 1.542
validation | random_forest | 3 | 596 | 2,141.877 | 2,889.835 | 1,725.775 | 11.894 | 36.371 | 82.215 | 14.985 | 2.679
validation | random_forest | 4 | 463 | 3,557.881 | 4,677.358 | 3,036.652 | 13.995 | -706.692 | 76.242 | 19.337 | 5.451
validation | random_forest | 5 | 151 | 5,102.272 | 6,520.057 | 4,579.823 | 14.273 | -1,728.015 | 76.821 | 9.044 | 3.455
validation | random_forest | 6 | 83 | 10,252.324 | 14,195.737 | 7,115.655 | 20.187 | -2,452.545 | 60.241 | 9.989 | 9.001
validation | random_forest | 7 | 57 | 22,920.276 | 28,338.805 | 21,930.570 | 28.989 | 160.841 | 38.596 | 15.336 | 24.635
validation | random_forest | 8 | 28 | 46,095.835 | 59,203.496 | 32,567.322 | 27.200 | -40,157.228 | 28.571 | 15.151 | 52.816
test | xgboost | 1 | 165 | 1,483.902 | 1,867.841 | 1,287.536 | 15.988 | 1,423.509 | 71.515 | 3.346 | 0.427
test | xgboost | 2 | 752 | 1,271.785 | 1,714.935 | 996.566 | 9.758 | 457.532 | 88.830 | 13.071 | 1.642
test | xgboost | 3 | 622 | 1,873.669 | 2,455.099 | 1,540.579 | 10.450 | -83.154 | 87.942 | 15.928 | 2.784
test | xgboost | 4 | 443 | 3,125.120 | 4,150.782 | 2,580.518 | 12.408 | -584.431 | 82.844 | 18.921 | 5.667
test | xgboost | 5 | 129 | 5,252.408 | 6,841.333 | 4,388.816 | 14.620 | -686.809 | 74.419 | 9.260 | 4.483
test | xgboost | 6 | 108 | 8,250.046 | 11,195.762 | 5,813.258 | 16.031 | -2,657.809 | 70.370 | 12.178 | 10.051
test | xgboost | 7 | 43 | 18,038.180 | 22,469.206 | 15,458.092 | 22.731 | -6,174.762 | 48.837 | 10.601 | 16.118
test | xgboost | 8 | 29 | 42,119.529 | 52,271.250 | 36,830.235 | 22.671 | -14,543.622 | 51.724 | 16.694 | 58.829


Validation XGBoost MAPE is 18.7% up to 10k versus 10.0% in the next band and 30.2% at 60-100k. Mean signed error goes from +1716 in the lowest band to -36566 in the highest. Conditioning on the outcome can create this pattern mechanically; use predicted bins for calibration.
