# Rent Policy Evaluation

The benchmark signal is not just the budget ceiling. Mean within-profile Pearson correlations of Budget with symmetric and premium-only scores were 0.1104 and 0.5119; Spearman values were 0.1441 and 0.5186. Premium-only saturates at one for a profile-average 41.92% and at zero for 22.70%. Positive association suggests some repeated price emphasis, not redundancy. The reference price varies by property; Budget uses a household ceiling.

Omitting the benchmark in M9 changed 51/60 M8 winners, retained 24.17% of the ten on average and increased the above-estimate share from 43.50% to 92.67%. M9 averaged BDT 6,662.50 more but reduced average modeled minutes by 0.71 and improved Space by 0.081. The change also redistributes priority mass. This is computational information, not proof that the model estimates are accurate. M8 avoids penalizing discounts, while M7 remains legitimate specifically for prediction proximity.

The table reports means of profile outcomes. Premium and discount are positive parts of signed percentage deviation with zeros included; above/below are shares using stored precision. Median first prices for M1 to M9 in BDT were 19000, 18000, 19000, 19000, 17250, 16500, 19000, 17500 and 24000. Per-profile median_rent refers to the middle of that list, not the pooled median.

### Monthly rents in BDT and premium shares

condition | first_rent | rent | median_rent | usage | above | below | premium | discount
--- | --- | --- | --- | --- | --- | --- | --- | ---
M1 | 18841.6667 | 22234.1667 | 22012.5000 | 0.4850 | 0.6650 | 0.3350 | 12.4089 | 4.1909
M2 | 17516.6667 | 22234.1667 | 22012.5000 | 0.4850 | 0.6650 | 0.3350 | 12.4089 | 4.1909
M3 | 18575.0000 | 21796.6667 | 21445.8333 | 0.4800 | 0.7200 | 0.2800 | 12.0110 | 1.7837
M4 | 17716.6667 | 20649.1667 | 20395.8333 | 0.4539 | 0.5733 | 0.4267 | 9.3956 | 5.0718
M5 | 18850.0000 | 21361.6667 | 20891.6667 | 0.4693 | 0.6983 | 0.3017 | 8.1213 | 1.0530
M6 | 18033.3333 | 20212.5000 | 19566.6667 | 0.4420 | 0.5317 | 0.4683 | 5.7665 | 5.0652
M7 | 19183.3333 | 21342.5000 | 20787.5000 | 0.4683 | 0.6517 | 0.3483 | 4.9048 | 0.6845
M8 | 18225.0000 | 19558.3333 | 18695.8333 | 0.4287 | 0.4350 | 0.5650 | 2.4745 | 5.9533
M9 | 25608.3333 | 26220.8333 | 26566.6667 | 0.5745 | 0.9267 | 0.0733 | 25.8245 | 0.6046

### Incremental ranking contrasts

condition | top1 | overlap5 | overlap10 | tau | rho | minutes | above | rent
--- | --- | --- | --- | --- | --- | --- | --- | ---
8-7 | 0.3000 | 0.7100 | 0.7167 | 0.8101 | 0.8185 | -0.2821 | -0.2167 | -1784.1667
9-8 | 0.8500 | 0.1567 | 0.2417 | 0.3714 | 0.3585 | -0.7104 | 0.4917 | 6662.5000
9-7 | 0.8500 | 0.2067 | 0.3067 | 0.3567 | 0.3055 | -0.9925 | 0.2750 | 4878.3333
