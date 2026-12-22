# Feature Importance Audit

FEATURE_PROVENANCE stores original column names, values and source hashes. Candidate feature_importances_ (tree XGBoost, default gain interpretation) gives Gulshan broad 0.06216 and Baridhara broad 0.05206. Summing normalized columns yields 44.28% broad and 48.00% pooled micro. These sums are neither total split gain nor causal shares. Many correlated location indicators (68 and 197) change the aggregation. CatBoost native importance and RF impurity importance put 47.34% and 57.36% on area. Measures are not commensurate. No SHAP, permutation replay, directional effects or explanation of a specific listing inferred.

model | feature | columns | fraction
--- | --- | --- | ---
xgboost | broad_area | 68 | 0.443
xgboost | model_micro_area | 197 | 0.480
xgboost | area_sqft | 1 | 0.037
xgboost | bedrooms | 1 | 0.004
xgboost | bathrooms | 1 | 0.036
catboost | broad_area | 1 | 0.302
catboost | model_micro_area | 1 | 0.127
catboost | area_sqft | 1 | 0.473
catboost | bedrooms | 1 | 0.048
catboost | bathrooms | 1 | 0.049
random_forest | broad_area | 68 | 0.121
random_forest | model_micro_area | 197 | 0.092
random_forest | area_sqft | 1 | 0.574
random_forest | bedrooms | 1 | 0.066
random_forest | bathrooms | 1 | 0.147
