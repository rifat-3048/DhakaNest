# Reference Baseline Methodology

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
