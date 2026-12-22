# Figure And Table Index

Main paper: S5-03, 04, 10, 11 and 20; T5-05, 06, 07, 09 and 10. All others supplementary. Monthly BDT unless noted, percentage fields in points. Historical candidates only. See METRIC_DEFINITIONS for units, sign and denominators.

## Figures

- S5-01: How observations entered the historical comparison | Recorded monthly rents | counts are rows

- S5-02: Average loss and explained variation | Validation | n = 2,289

- S5-03: Recorded and predicted monthly rent | Validation | n = 2,289 per model

- S5-04: Recorded and predicted monthly rent | Historical XGBoost test | n = 2,291

- S5-05: Cumulative share by signed error | Validation | n = 2,289

- S5-06: Residual spread by prediction | Validation | n = 2,289 per model

- S5-07: Cumulative share by absolute error | Validation | n = 2,289

- S5-08: Cumulative share by absolute error | Validation | n = 2,289

- S5-09: Error by recorded rent | Validation | n = 2,289

- S5-10: Cumulative advantage as expensive rents enter | Validation | n = 2,289

- S5-11: Paired reduction in mean absolute error | Validation | n = 2,289

- S5-12: Broad areas with at least 30 test observations | Historical XGBoost test | n = 2,291

- S5-13: Mean calibration by predicted rent decile | Validation | n = 2,289

- S5-14: Grouped feature importance | XGBoost | Historical candidate | training n = 10,668

- S5-15: Archived learning curves | original PNGs, unchanged

- S5-16: Accuracy at fixed monetary tolerances | Validation | n = 2,289

- S5-17: Cumulative share by premium | Validation | n = 2,289

- S5-18: Median inventory characteristics | Train n = 10,668 | synthetic n = 2,500

- S5-19: Candidate and training-only reference errors | Validation | n = 2,289

- S5-20: Share within 20% by recorded rent | Validation | n = 2,289

## Tables

- [T5-01](tables/T5-01.md): Raw to valid records, houserentdhaka.csv

- [T5-02](tables/T5-02.md): Partition and pooling sensitivity

- [T5-03](tables/T5-03.md): Candidate features

- [T5-04](tables/T5-04.md): Historical tuning and selected parameters (HYPERPARAMETER_COMPARISON)

- [T5-05](tables/T5-05.md): Validation candidate performance (MODEL_PERFORMANCE_RECONSTRUCTION)

- [T5-06](tables/T5-06.md): Test candidate performance (MODEL_PERFORMANCE_RECONSTRUCTION)

- [T5-07](tables/T5-07.md): Validation loss reduction, second minus first (PAIRED_MODEL_COMPARISON)

- [T5-08](tables/T5-08.md): Conditional percentile intervals (BOOTSTRAP_INTERVALS)

- [T5-09](tables/T5-09.md): Rent bands from RENT_SEGMENT_COMPARISON, upper endpoints inclusive (RENT_SEGMENT_PERFORMANCE)

- [T5-10](tables/T5-10.md): Net contributions; above60000 overlaps bands 7 and 8 (MODEL_ADVANTAGE_DECOMPOSITION)

- [T5-11](tables/T5-11.md): Geographic Error Analysis (30+ rows; full CSV includes sparse groups)

- [T5-12](tables/T5-12.md): Property Subgroup Analysis (30+ rows; full CSV includes sparse groups)

- [T5-13](tables/T5-13.md): Calibration deciles, prediction minus recorded (REGRESSION_CALIBRATION)

- [T5-14](tables/T5-14.md): Tolerance: BDT (PRACTICAL_ACCURACY_THRESHOLDS)

- [T5-15](tables/T5-15.md): Tolerance: pct (PRACTICAL_ACCURACY_THRESHOLDS)

- [T5-16](tables/T5-16.md): Premium diagnostic, band 0 pools all (PREMIUM_SCORE_DISTRIBUTION)

- [T5-17](tables/T5-17.md): Importance grouped within estimator (FEATURE_EXPLANATION_SUMMARY)

- [T5-18](tables/T5-18.md): Training-only reference methods (REFERENCE_BASELINE_COMPARISON)

- [T5-19](tables/T5-19.md): Category overlap and total variation (TRAINING_BENCHMARK_COVERAGE)

- [T5-20](tables/T5-20.md): Selection and leakage review

- [T5-21](tables/T5-21.md): Claims and evidence
