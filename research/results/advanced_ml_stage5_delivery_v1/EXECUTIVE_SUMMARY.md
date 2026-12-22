# Executive Summary

**Keep the historical selection; narrow the claim.** XGBoost minimized validation mean absolute error (MAE), but its BDT 63.93 lead over CatBoost was small, uncertain and concentrated in expensive rentals. CatBoost had lower median error. The three candidates shared 2,289 validation cases; only the selected XGBoost candidate has official test predictions. On 2,291 test cases, 383 predictions missed by more than 20%. These are recorded rents, not verified lease prices.

The production refit has a different model and preprocessor. Its synthetic assessments cannot validate real-market estimates. Treat the predicted rent as a noisy reference, never evidence of landlord conduct. Before deployment claims, commission a dated, property-disjoint sample with preprocessing learned inside training folds. No recommendation evaluation was run here.

split | model | n | MAE | RMSE | R2 | MedAE | MAPE | WAPE | P90 | within10 | within20
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
validation | xgboost | 2289 | 3,571.573 | 8,842.536 | 0.842 | 1,689.225 | 12.681 | 15.552 | 6,454.955 | 51.900 | 81.040
validation | catboost | 2289 | 3,635.503 | 9,238.220 | 0.827 | 1,621.406 | 12.725 | 15.831 | 6,519.848 | 51.289 | 80.865
validation | random_forest | 2289 | 3,721.741 | 9,009.875 | 0.835 | 1,792.660 | 13.600 | 16.206 | 6,854.286 | 47.488 | 78.113
test | xgboost | 2291 | 3,193.693 | 7,667.502 | 0.900 | 1,594.668 | 11.884 | 13.919 | 6,070.578 | 52.903 | 83.282
