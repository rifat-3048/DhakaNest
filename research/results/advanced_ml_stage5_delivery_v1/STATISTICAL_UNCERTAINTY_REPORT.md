# Statistical Uncertainty Report

Retrospective sensitivity, not confirmatory inference. PCG64 seeds 42/43; 10,000 draws each, group counts 2,083/2,084; empirical 2.5th and 97.5th percentiles. XGBoost versus RF stays positive conditionally. XGBoost versus CatBoost and CatBoost versus RF span zero; neither equivalence nor superiority follows. Neither group exchangeability for a paired randomization test nor independent signed differences for standard rank tests is established. No p-values or Holm adjustments; no familywise coverage asserted. See DEPENDENCE_ASSUMPTIONS and PAIRWISE_STATISTICAL_TESTS.

first | second | wins | ties | losses | MAE | relative_pct | RMSE | MedAE | corr | abs_corr
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
xgboost | catboost | 1154 | 0 | 1135 | 63.930 | 1.758 | 395.684 | -67.819 | 0.931 | 0.946
xgboost | random_forest | 1284 | 0 | 1005 | 150.168 | 4.035 | 167.338 | 103.435 | 0.960 | 0.959
catboost | random_forest | 1224 | 0 | 1065 | 86.238 | 2.317 | -228.346 | 171.254 | 0.937 | 0.939

split | model | metric | lower | upper
--- | --- | --- | --- | ---
validation | xgboost | MAE | 3,249.220 | 3,924.908
validation | xgboost | RMSE | 7,330.690 | 10,399.828
validation | xgboost | MedAE | 1,589.445 | 1,780.502
validation | catboost | MAE | 3,300.958 | 4,016.591
validation | catboost | RMSE | 7,543.997 | 10,972.896
validation | catboost | MedAE | 1,530.622 | 1,728.673
validation | random_forest | MAE | 3,396.995 | 4,078.849
validation | random_forest | RMSE | 7,266.066 | 10,816.300
validation | random_forest | MedAE | 1,692.019 | 1,921.150
validation | xgboost vs catboost | MAE_gain | -51.150 | 177.417
validation | xgboost vs catboost | relative_gain_pct | -1.442 | 4.752
validation | xgboost vs catboost | RMSE_gain | -137.885 | 884.025
validation | xgboost vs random_forest | MAE_gain | 51.424 | 244.790
validation | xgboost vs random_forest | relative_gain_pct | 1.415 | 6.551
validation | xgboost vs random_forest | RMSE_gain | -383.512 | 729.929
validation | catboost vs random_forest | MAE_gain | -35.994 | 205.435
validation | catboost vs random_forest | relative_gain_pct | -0.973 | 5.518
validation | catboost vs random_forest | RMSE_gain | -838.403 | 400.175
test | xgboost | MAE | 2,917.046 | 3,497.519
test | xgboost | RMSE | 6,339.608 | 8,969.642
test | xgboost | MedAE | 1,504.584 | 1,721.415
