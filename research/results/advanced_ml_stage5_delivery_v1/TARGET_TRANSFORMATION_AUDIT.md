# Target Transformation Audit

Selected candidates use log1p rent and expm1 inversion. XGBoost and CatBoost notebook paths bound negative outputs at zero; RF uses transformed-target inversion. Saved positive BDT values require no second inversion. No documented smearing in the selected pipeline. Squared log loss targets conditional mean log rent; exponentiation need not yield conditional arithmetic mean rent by convexity. A common correction factor assumes comparable conditional noise, contradicted by scale-dependent spread.

Test mean log difference -0.000165 coexists with recorded/predicted mean 1.01278 and median 0.99791. This is consistent with tail-sensitive underestimation, not universal bias or proof of its cause. Validation raw XGBoost RMSE 8,615.81 beats log 8,842.54 but raw MAE 3,683.36 loses. Validation mean exp(-log residual) is diagnostic only; no test-based correction or new prediction.

split | model | n | mean_log | median_log | mean_ratio | median_ratio | smear_diagnostic
--- | --- | --- | --- | --- | --- | --- | ---
validation | xgboost | 2289 | 0.002 | 0.004 | 1.014 | 0.996 | 1.014
validation | catboost | 2289 | 0.002 | 0.005 | 1.014 | 0.995 | 1.014
validation | random_forest | 2289 | 0.001 | 0.005 | 1.017 | 0.995 | 1.017
test | xgboost | 2291 | -0.000 | 0.002 | 1.013 | 0.998 |
