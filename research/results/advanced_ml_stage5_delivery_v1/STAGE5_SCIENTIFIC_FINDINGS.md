# Stage5 Scientific Findings

## Executive Summary

**Keep the historical selection; narrow the claim.** XGBoost minimized validation mean absolute error (MAE), but its BDT 63.93 lead over CatBoost was small, uncertain and concentrated in expensive rentals. CatBoost had lower median error. The three candidates shared 2,289 validation cases; only the selected XGBoost candidate has official test predictions. On 2,291 test cases, 383 predictions missed by more than 20%. These are recorded rents, not verified lease prices.

The production refit has a different model and preprocessor. Its synthetic assessments cannot validate real-market estimates. Treat the predicted rent as a noisy reference, never evidence of landlord conduct. Before deployment claims, commission a dated, property-disjoint sample with preprocessing learned inside training folds. No recommendation evaluation was run here.

split | model | n | MAE | RMSE | R2 | MedAE | MAPE | WAPE | P90 | within10 | within20
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
validation | xgboost | 2289 | 3,571.573 | 8,842.536 | 0.842 | 1,689.225 | 12.681 | 15.552 | 6,454.955 | 51.900 | 81.040
validation | catboost | 2289 | 3,635.503 | 9,238.220 | 0.827 | 1,621.406 | 12.725 | 15.831 | 6,519.848 | 51.289 | 80.865
validation | random_forest | 2289 | 3,721.741 | 9,009.875 | 0.835 | 1,792.660 | 13.600 | 16.206 | 6,854.286 | 47.488 | 78.113
test | xgboost | 2291 | 3,193.693 | 7,667.502 | 0.900 | 1,594.668 | 11.884 | 13.919 | 6,070.578 | 52.903 | 83.282

## Dataset Lineage Report

Notebook 00 and the raw/processed manifests trace ml/data/raw/houserentdhaka.csv (28,800 rows) through removal of the index and 13,541 repeated rows, leaving 15,259. Eleven invalid entries were excluded, not assigned zero rent. The remaining 15,248 records retain expensive observations. Location text was normalized into broad and micro areas; support below 30 was pooled by broad area. Data are historical listing proxies. Source collection dates, sampling frame, building identity, executed leases and contemporary representativeness are not established.

A seed-42 grouped split searched size and distribution balance (100 outer and 10 inner candidates; size, rent-band and broad-area discrepancies weighted 10:2:1). The 10,668 training, 2,289 validation and 2,291 test rows reconstruct the processed dataset exactly by record_id. Their 9,723, 2,083 and 2,084 duplicate groups are disjoint. The separate unseen-location diagnostic is not a fourth partition to add to this total.

Candidate hashes in MODEL_ARTIFACT_LINEAGE match archived files. Selection recorded at 09:37:08 UTC on 31 July 2026 precedes official access at 09:37:47. The official metrics identify native XGBoost df6e3277, not production e63b4c21. The latter used 12,957 train plus validation rows, zero test rows, 468 trees and a new preprocessor. The 2,500 synthetic assessment provenance entries reference the deployed manifest. History is documentary, not a forensic guarantee of every past access.

## Data Leakage Audit

**Confirmed:** micro_area_support_count matches full processed counts before splitting. With training-only support the threshold classification would change for 781 training, 190 validation and 211 test records. This is transductive feature construction, not evidence of using the row's rent as an input. Target-dependent grouping and rent-stratified split search improve balance but constrain evaluation composition. No direct target field among the five predictors. Moving pooling inside each training fold and reserving a fresh property/time block would require a new study.

**Dependence:** normalized area, floor space, rooms and rent define duplicate groups. Neither exact raw-location combinations nor normalized combinations with rent crossed splits. Coarser modeled features match training on 1,458 validation and 1,459 test rows; 79 and 72 also share rent. Same original micro and broad area, rooms and floor space within 5% match 1,731 and 1,755. Common apartment layouts are not proof of repeated property. After excluding exact feature matches XGBoost MAE rises to 4,720.64 (831 validation) and 4,387.12 (832 test). This changes the population, not a causal estimate of leakage. See DUPLICATE_AND_DEPENDENCE_ANALYSIS: overlap counts matches; metrics describe the remainder.

**Unverifiable:** building and time independence. Validation influenced stopping, target choice and candidate selection. Official test access once is documented, not independently enforceable retrospectively. No test predictions for alternative models were synthesized.

## Metric Definitions

Let y be positive recorded monthly BDT, p positive archived BDT, r=p-y (opposite the archived residual), a=|r|. Invalid, nonfinite or misaligned rows block analysis; none were dropped. One vote per row. MAE=mean(a); MSE=mean(r²) in BDT²; RMSE its root; R²=1-sum(r²)/sum((y-mean(y))²), blank for constant targets. MedAE, P75/90/95/99 and maximum summarize a with linear quantiles. Bias and med_bias summarize signed r. trim5 removes floor(0.05n) losses per tail. Under and over are strict percentages.

MAPE and MedAPE summarize 100a/y, sMAPE averages 200a/(p+y), WAPE=100 sum(a)/sum(y); RMSLE uses log(1+p)-log(1+y). Within thresholds inclusive; above and below count signed misses. Low y magnifies percentage error; WAPE emphasizes large rents. Calibration regresses y on p descriptively; gap is absolute bin mean bias. Correlations are Pearson. Pair gains subtract first loss from second, relative to the second; R² uses first minus second. Positive and negative contributions are signed, not shares of gross improvement.

## Dependence Assumptions

The resampling unit is the recorded duplicate group, not a verified dwelling. Each draw samples as many groups as observed with replacement and expands all members, retaining paired model outcomes and variable row totals. This approximates independent groups under the historical mixture only. Nearby units, repeated layouts, omitted features and common training induce residual dependence. XGBoost and CatBoost absolute errors correlate 0.946. Intervals cannot quantify retraining, winner selection, time drift or city-wide sampling. A new spatial/temporal blocked study needs independent property IDs.

## Statistical Uncertainty Report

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

## Rent Segment Comparison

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

## High Rent Influence Analysis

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

## Subgroup Reliability Report

Only 17 of 61 test broad areas have at least 30 listings. For those, MAE ranges from BDT 1,002.88 in Rampura (33) to 5,510.04 in Bashundhara R/A (132). Floor size 501-1,000 sq ft: 1,111 listings, MAE 1,580.45; 2,001-3,000: 136, MAE 13,388.97. Rent mix and unmeasured quality confound comparisons. No locality league table or discrimination inference.

Full CSVs include group counts, relative errors and bias; under 10 observations insufficient, 10-29 exploratory, 30+ descriptive only. Quartiles are within split with ties together. Size bins end at 500/1000/1500/2000/3000/infinity. No reliable furnishing, property type, date or building strata.

dimension | level | n | groups | MAE | WAPE | bias
--- | --- | --- | --- | --- | --- | ---
quartile | 1 | 587 | 485 | 1,310.241 | 11.545 | 862.700
quartile | 2 | 597 | 528 | 1,454.434 | 9.480 | 129.549
quartile | 3 | 544 | 517 | 2,182.293 | 10.811 | -371.954
quartile | 4 | 563 | 554 | 7,978.994 | 17.435 | -2,088.820
sqft | 1 | 83 | 79 | 1,385.467 | 12.969 | 300.764
sqft | 2 | 1111 | 968 | 1,580.445 | 10.829 | -219.736
sqft | 3 | 746 | 694 | 2,488.790 | 11.468 | -176.001
sqft | 4 | 201 | 200 | 5,295.207 | 15.155 | -775.701
sqft | 5 | 136 | 129 | 13,388.973 | 19.783 | -1,871.261
bedrooms | 1 | 74 | 72 | 1,220.415 | 10.943 | 107.335
bedrooms | 2 | 947 | 820 | 1,550.849 | 10.813 | -60.417
bedrooms | 3 | 1155 | 1079 | 3,603.564 | 13.656 | -362.294
bedrooms | 4 | 111 | 109 | 14,008.320 | 20.969 | -2,815.102
bathrooms | 1 | 274 | 258 | 1,391.778 | 11.662 | 2.398
bathrooms | 2 | 1081 | 944 | 1,688.330 | 10.728 | -282.424
bathrooms | 3 | 706 | 654 | 3,841.648 | 13.974 | -379.831
bathrooms | 4 | 202 | 201 | 10,217.174 | 18.555 | -1,123.750

## Residual Diagnostics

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

## Practical Prediction Reliability

On 2,291 XGBoost test records, 1,212 are within 10%, 1,908 within 20% and 1,987 within BDT 5,000. A typical miss of about 1,595 does not preclude a P95 of 9,476. Monetary tolerances answer budgeting questions, not an accuracy guarantee.

split | model | unit | threshold | n | within | pct | above | below
--- | --- | --- | --- | --- | --- | --- | --- | ---
validation | xgboost | BDT | 500 | 2289 | 375 | 16.383 | 987 | 927
validation | xgboost | BDT | 1000 | 2289 | 742 | 32.416 | 797 | 750
validation | xgboost | BDT | 2000 | 2289 | 1307 | 57.099 | 480 | 502
validation | xgboost | BDT | 3000 | 2289 | 1638 | 71.560 | 293 | 358
validation | xgboost | BDT | 5000 | 2289 | 1958 | 85.540 | 153 | 178
validation | xgboost | BDT | 10000 | 2289 | 2154 | 94.102 | 53 | 82
validation | xgboost | pct | 5 | 2289 | 628 | 27.436 | 887 | 774
validation | xgboost | pct | 10 | 2289 | 1188 | 51.900 | 601 | 500
validation | xgboost | pct | 15 | 2289 | 1587 | 69.332 | 401 | 301
validation | xgboost | pct | 20 | 2289 | 1855 | 81.040 | 264 | 170
validation | xgboost | pct | 25 | 2289 | 2030 | 88.685 | 170 | 89
validation | xgboost | pct | 30 | 2289 | 2123 | 92.748 | 116 | 50
validation | xgboost | pct | 40 | 2289 | 2217 | 96.855 | 52 | 20
validation | xgboost | pct | 50 | 2289 | 2254 | 98.471 | 26 | 9
validation | catboost | BDT | 500 | 2289 | 360 | 15.727 | 993 | 936
validation | catboost | BDT | 1000 | 2289 | 745 | 32.547 | 800 | 744
validation | catboost | BDT | 2000 | 2289 | 1312 | 57.318 | 490 | 487
validation | catboost | BDT | 3000 | 2289 | 1618 | 70.686 | 310 | 361
validation | catboost | BDT | 5000 | 2289 | 1954 | 85.365 | 156 | 179
validation | catboost | BDT | 10000 | 2289 | 2153 | 94.059 | 54 | 82
validation | catboost | pct | 5 | 2289 | 621 | 27.130 | 879 | 789
validation | catboost | pct | 10 | 2289 | 1174 | 51.289 | 617 | 498
validation | catboost | pct | 15 | 2289 | 1577 | 68.895 | 415 | 297
validation | catboost | pct | 20 | 2289 | 1851 | 80.865 | 276 | 162
validation | catboost | pct | 25 | 2289 | 2025 | 88.467 | 171 | 93
validation | catboost | pct | 30 | 2289 | 2117 | 92.486 | 122 | 50
validation | catboost | pct | 40 | 2289 | 2220 | 96.986 | 54 | 15
validation | catboost | pct | 50 | 2289 | 2255 | 98.515 | 24 | 10
validation | random_forest | BDT | 500 | 2289 | 349 | 15.247 | 989 | 951
validation | random_forest | BDT | 1000 | 2289 | 691 | 30.188 | 823 | 775
validation | random_forest | BDT | 2000 | 2289 | 1238 | 54.085 | 506 | 545
validation | random_forest | BDT | 3000 | 2289 | 1564 | 68.327 | 329 | 396
validation | random_forest | BDT | 5000 | 2289 | 1921 | 83.923 | 168 | 200
validation | random_forest | BDT | 10000 | 2289 | 2153 | 94.059 | 56 | 80
validation | random_forest | pct | 5 | 2289 | 578 | 25.251 | 888 | 823
validation | random_forest | pct | 10 | 2289 | 1087 | 47.488 | 637 | 565
validation | random_forest | pct | 15 | 2289 | 1496 | 65.356 | 445 | 348
validation | random_forest | pct | 20 | 2289 | 1788 | 78.113 | 299 | 202
validation | random_forest | pct | 25 | 2289 | 1992 | 87.025 | 199 | 98
validation | random_forest | pct | 30 | 2289 | 2090 | 91.306 | 143 | 56
validation | random_forest | pct | 40 | 2289 | 2206 | 96.374 | 61 | 22
validation | random_forest | pct | 50 | 2289 | 2249 | 98.253 | 31 | 9
test | xgboost | BDT | 500 | 2291 | 404 | 17.634 | 953 | 934
test | xgboost | BDT | 1000 | 2291 | 777 | 33.915 | 745 | 769
test | xgboost | BDT | 2000 | 2291 | 1352 | 59.014 | 430 | 509
test | xgboost | BDT | 3000 | 2291 | 1669 | 72.850 | 277 | 345
test | xgboost | BDT | 5000 | 2291 | 1987 | 86.731 | 122 | 182
test | xgboost | BDT | 10000 | 2291 | 2183 | 95.286 | 41 | 67
test | xgboost | pct | 5 | 2291 | 660 | 28.808 | 842 | 789
test | xgboost | pct | 10 | 2291 | 1212 | 52.903 | 560 | 519
test | xgboost | pct | 15 | 2291 | 1640 | 71.584 | 358 | 293
test | xgboost | pct | 20 | 2291 | 1908 | 83.282 | 236 | 147
test | xgboost | pct | 25 | 2291 | 2068 | 90.266 | 150 | 73
test | xgboost | pct | 30 | 2291 | 2153 | 93.976 | 100 | 38
test | xgboost | pct | 40 | 2291 | 2238 | 97.687 | 42 | 11
test | xgboost | pct | 50 | 2291 | 2269 | 99.040 | 16 | 6

## Rent Premium Reliability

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

## Target Transformation Audit

Selected candidates use log1p rent and expm1 inversion. XGBoost and CatBoost notebook paths bound negative outputs at zero; RF uses transformed-target inversion. Saved positive BDT values require no second inversion. No documented smearing in the selected pipeline. Squared log loss targets conditional mean log rent; exponentiation need not yield conditional arithmetic mean rent by convexity. A common correction factor assumes comparable conditional noise, contradicted by scale-dependent spread.

Test mean log difference -0.000165 coexists with recorded/predicted mean 1.01278 and median 0.99791. This is consistent with tail-sensitive underestimation, not universal bias or proof of its cause. Validation raw XGBoost RMSE 8,615.81 beats log 8,842.54 but raw MAE 3,683.36 loses. Validation mean exp(-log residual) is diagnostic only; no test-based correction or new prediction.

split | model | n | mean_log | median_log | mean_ratio | median_ratio | smear_diagnostic
--- | --- | --- | --- | --- | --- | --- | ---
validation | xgboost | 2289 | 0.002 | 0.004 | 1.014 | 0.996 | 1.014
validation | catboost | 2289 | 0.002 | 0.005 | 1.014 | 0.995 | 1.014
validation | random_forest | 2289 | 0.001 | 0.005 | 1.017 | 0.995 | 1.017
test | xgboost | 2291 | -0.000 | 0.002 | 1.013 | 0.998 | 

## Feature Importance Audit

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

## Model Training Configuration

Historical Python 3.12.13, sklearn 1.6.1, XGBoost 3.3.0; see FEATURE_PROVENANCE and candidate files. Five grouped folds, seed 42. Randomized search budgets XGB/Cat/RF 18/15/15, not equal compute. Numeric median and categorical mode with sparse indicators for XGB and RF; native categorical treatment for CatBoost. RF: 500 trees, depth 25, split 10, leaf 1, feature fraction .5, bootstrap. CatBoost RMSE objective, MAE monitor, depth 6, rate .06, L2 1, random strength 2, bagging temperature .5, borders 254. Both boosters capped at 3,000 with patience 75; retained XGB 468 and Cat 808. S5-15 shows training continuing to improve as validation flattens, especially on raw scale; not independent test curves. See T5-04 for parameter stages and XGBoost note for objective.

## Model Selection Audit

The winner manifest orders validation MAE then RMSE then R². Reconstructed values agree at reported precision; no tie-break needed. Training-to-validation MAE gaps about 471/580/802 BDT for XGB/Cat/RF suggest different optimism; reuse of validation for early stopping and selection affects the comparison. Official test is not a second competition. Separate unseen micro-area summaries (1,119 cases, primary unknown handling) report MAE 2,770.13/2,781.09/2,843.30 and R² .671/.651/.658 (ml/evidence/metrics/*_unseen_location_comparison.csv). These are aggregate diagnostics only; no paired inference or pooling.

## Reference Baseline Methodology

Only the original training partition supplies reference statistics: mean, median, median of individual rent/sq ft multiplied by evaluation floor area, and conditional medians by broad area or broad area plus bedrooms. Cells below 10 revert to training median. The strongest reference by validation MAE is the joint median. Reference test comparisons use no validation/test target for construction and do not replace missing competitor predictions. These simple anchors do not rule out stronger hedonic alternatives.

split | reference | n | MAE | RMSE | R2 | MedAE | MAPE
--- | --- | --- | --- | --- | --- | --- | ---
validation | mean | 2289 | 11,125.626 | 22,214.618 | -0.000 | 8,139.011 | 52.387
validation | median | 2289 | 9,648.187 | 23,000.801 | -0.072 | 5,000.000 | 32.734
validation | median_rate | 2289 | 5,813.477 | 16,203.361 | 0.468 | 2,833.333 | 20.159
validation | broad_area | 2289 | 6,821.188 | 15,121.324 | 0.537 | 3,500.000 | 25.600
validation | broad_area_bedrooms | 2289 | 5,525.242 | 13,743.616 | 0.617 | 2,500.000 | 19.635
test | mean | 2291 | 11,339.736 | 24,258.116 | -0.000 | 8,139.011 | 53.103
test | median | 2291 | 9,705.124 | 24,975.325 | -0.060 | 4,500.000 | 32.613
test | median_rate | 2291 | 5,950.575 | 18,224.176 | 0.436 | 2,666.667 | 19.713
test | broad_area | 2291 | 6,859.062 | 15,975.102 | 0.566 | 3,750.000 | 26.101
test | broad_area_bedrooms | 2291 | 5,389.363 | 13,633.066 | 0.684 | 2,000.000 | 19.489

## Model Applicability Report

The synthetic inventory spans 12 of 68 training broad areas and 12 of 197 model micro categories. No unseen labels, but total variation (half L1 on category proportions) is .56447 and .90457. Median area shifts from 1,000 to 1,162.5 sq ft and rent from 17,000 to 22,500 BDT. Marginal range overlap cannot establish joint support. SMD uses difference from training mean divided by root mean sample variance across the two populations.

Production-linked synthetic rent assessments are not external targets. Neither training accuracy nor candidate test metrics validate economic reliability on these listings. Require independent observed prices and deployment-version evaluation before transfer claims.

feature | source | n | minimum | median | maximum | outside | smd
--- | --- | --- | --- | --- | --- | --- | ---
area_sqft | train | 10668 | 200 | 1,000.000 | 6300 | 0 | 0.000
area_sqft | synthetic | 2500 | 350.000 | 1,162.500 | 3,315.000 | 0 | 0.274
bedrooms | train | 10668 | 1 | 3.000 | 6 | 0 | 0.000
bedrooms | synthetic | 2500 | 1 | 2.000 | 6 | 0 | 0.145
bathrooms | train | 10668 | 1 | 2.000 | 8 | 0 | 0.000
bathrooms | synthetic | 2500 | 1 | 2.000 | 5 | 0 | -0.113
base_rent_bdt | train | 10668 | 5000 | 17,000.000 | 650000 | 0 | 0.000
base_rent_bdt | synthetic | 2500 | 6,000.000 | 22,500.000 | 198,000.000 | 0 | 0.259


### Circularity check
research/benchmark/phase3b/inventory.py calls backend/app/services/academic_inventory_service.py:236-244. The generator scales a preliminary estimate by 0.68, 0.82, 1, 1.20 or 1.35, rounds to BDT 500 with a BDT 1,000 floor, then reassesses. 2500/2500 archived asks match at least one such transformation of the stored prediction. Thus even exact apparent agreement would be circular. Missing synthetic fields: {'area_sqft': 0, 'bedrooms': 0, 'bathrooms': 0, 'broad_area': 0, 'model_micro_area': 0, 'asking_rent_bdt': 0}. No compatible historical property type or furnishing labels; synthetic counts alone: {'room': 310, 'apartment': 1490, 'house': 430, 'sublet': 270}; {'unfurnished': 833, 'semi_furnished': 834, 'furnished': 833}.
