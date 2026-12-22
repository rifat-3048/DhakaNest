# Stage41 Scientific Findings

The shortlist controls which homes can compete. Under controlled ties K10 retained 22.33% of the exhaustive symmetric Top 10, compared with 72.33% at K100. Direct scoring needed no structural embedding. The matched M7 median was 2.61 ms versus 8.96 ms for M1. More similar homes are a genuine trade-off, not demonstrated user benefit.

A premium-only benchmark is defensible if lower asking rent must not hurt a fixed home's utility. Comparing direct methods, M8 reduced mean Top-10 asking rent by BDT 1,784.17 relative to M7, with 6.33 percentage points less preferred-amenity coverage. Under M8, reversing destination priorities changed 20 of 40 multi-anchor winners. Location responsiveness therefore survives removal of the retrieval gate.

These are paired computational observations under provisional Policy B, not market savings, human relevance, traffic observations or held-out findings. Retain separate research alternatives; do not designate a universal winner. See T41-04, 06, 08, 10 and 14.

### Decision and route counts

scope | n
--- | ---
rejected | 118672
uncertain | 223
feasible | 28545
trials | 65400
primary | 540
violation | 2560
accepted | 27283
caveat | 2481
review | 236

### Controlled methods

method | retrieval | policy
--- | --- | ---
M1 | 10 | sym
M2 | 10 | premium
M3 | 50 | sym
M4 | 50 | premium
M5 | 100 | sym
M6 | 100 | premium
M7 | exhaustive | sym
M8 | exhaustive | premium
M9 | exhaustive | none

## Stage4 Record Reconciliation

Every one of the 60 archived profiles contained 188 keys. For each of the 12 C-prefixed rows the ordered IDs matched the corresponding B row. B compares against direct exhaustive scoring, C against the hybrid. Thus 176 design slots × 60 = 10,560 plus 720 comparison rows = 11,280. These counts are not independent executions. The prior counting note was correct.

The archive and all 394 members, Stage 2.1 fingerprints, ORS manifest and prior protected inventory matched. The primary 540 new records exclude the timing and auxiliary runs. Historical K10 retention 22.83% and the current controlled 22.33% use different tie rules, not different data.

### Stage 4 reuse

category | per_profile | total
--- | --- | ---
design | 176 | 10560
comparison | 12 | 720
combined | 188 | 11280

## Knn Necessity Analysis

Common feasible sets precede all retrieval. Per destination, Location uses 1 minus the feasible min-max time ratio (constant gives one), then importance-weighted averaging and four-decimal rounding. For cosine, structural scaling includes the tenant target. Property type, furnishing, structural and preferred amenities are separately L2-normalized; an empty preference disables the amenity block. Similarity is diagnostic outside exhaustive timings. Bedroom and bathroom mismatches are excess rooms, floor deviation is absolute square feet. No furnishing preference excludes that metric (36 applicable). Type and explicit furnishing mismatches cannot survive filtering.

Track A reproduced M1 with production distance/input ties and the rounded-similarity secondary ranking key. Track B sorts cosine rounded to 12 decimals then ID, and orders raw weighted utility then ID. The median M1 first-score regret was zero despite mean 0.02305 and maximum 0.12812: retaining the winner does not imply preserving the ten. For each profile and policy, regret = max feasible U minus U(first), gap = mean U(exhaustive ten) minus mean U(selected ten). Retention at k is the share of the same-policy exhaustive first k inside the pool. Each returned list also has first, average, regret and gap under all three fixed objectives in primary/*.json. Comparing scores across different objectives directly is invalid.

M1 versus M7 gains 0.05064 mean cosine but loses 0.09839 mean utility. Increasing K weakly improves the fixed optimum by set inclusion. The empirical magnitude and cost are not guaranteed. M5 still loses 0.01375. M9 reaches 0.75750 cosine without structural retrieval. A restriction or explicit preference deserves separate testing; no latent preference follows from cosine alone.

Tie audit below: excess equal scores across pools; counts of profiles with changed winner and changed prefix membership. M1 changes despite zero final score ties, implicating retrieval boundaries. M7-M9 have no alternate production retrieval; their identical ID order is not evidence against possible alternative final tie rules.

Method | excess | first | five | ten
---|---:|---:|---:|---:
M1 | 0 | 7 | 38 | 60
M2 | 0 | 4 | 42 | 60
M3 | 2 | 0 | 4 | 15
M4 | 2 | 0 | 3 | 11
M5 | 3 | 2 | 8 | 13
M6 | 3 | 3 | 8 | 15
M7 | 84 | 0 | 0 | 0
M8 | 100 | 0 | 0 | 0
M9 | 103 | 0 | 0 | 0

Operational definition of the Pareto screen: minimize mean monthly rent, minutes, above-estimate fraction and median kernel latency, maximize mean cosine. No synthetic composite. M2 dominates M1 only through latency on otherwise identical portfolios; that timing difference is fragile. M6 dominates M5 on those dimensions; M2, M3, M4, M6, M7, M8 and M9 remain non-dominated. Changing the axes can change this set. diagnostics.json records points, structural differences and profiles gaining cosine at or below median objective loss.

### Same-objective retention and score loss

condition | retain1 | retain3 | retain5 | retain10 | regret | gap | reduction
--- | --- | --- | --- | --- | --- | --- | ---
M1 | 0.5500 | 0.3611 | 0.2867 | 0.2233 | 0.0230 | 0.0984 | 0.9675
M2 | 0.6000 | 0.4222 | 0.3133 | 0.2483 | 0.0145 | 0.0895 | 0.9675
M3 | 0.7167 | 0.5500 | 0.5467 | 0.5183 | 0.0130 | 0.0314 | 0.8376
M4 | 0.7833 | 0.6556 | 0.5667 | 0.5350 | 0.0083 | 0.0268 | 0.8376
M5 | 0.9000 | 0.8056 | 0.7767 | 0.7233 | 0.0038 | 0.0137 | 0.6753
M6 | 0.9167 | 0.8222 | 0.7700 | 0.7167 | 0.0026 | 0.0128 | 0.6753
M7 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000
M8 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000
M9 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000

### Top-10 mean structural deviations

condition | first_cos | five_cos | cos | bed | bath | sqft | furnishing | type | amenities
--- | --- | --- | --- | --- | --- | --- | --- | --- | ---
M1 | 0.8031 | 0.7931 | 0.7871 | 0 | 0 | 317.4833 | 0 | 0 | 0.9239
M2 | 0.7988 | 0.7920 | 0.7871 | 0 | 0 | 317.4833 | 0 | 0 | 0.9239
M3 | 0.7914 | 0.7771 | 0.7728 | 0.0250 | 0.0300 | 303.0167 | 0 | 0 | 0.8803
M4 | 0.7885 | 0.7768 | 0.7723 | 0.0250 | 0.0267 | 309.5583 | 0 | 0 | 0.8206
M5 | 0.7771 | 0.7646 | 0.7596 | 0.0783 | 0.0883 | 300.4917 | 0 | 0 | 0.8300
M6 | 0.7776 | 0.7643 | 0.7601 | 0.0933 | 0.0883 | 302.6333 | 0 | 0 | 0.7756
M7 | 0.7722 | 0.7453 | 0.7365 | 0.1750 | 0.1667 | 286.1167 | 0 | 0 | 0.7639
M8 | 0.7726 | 0.7444 | 0.7360 | 0.2000 | 0.1683 | 295.0083 | 0 | 0 | 0.7006
M9 | 0.7738 | 0.7665 | 0.7575 | 0.0717 | 0.0783 | 215.5917 | 0 | 0 | 0.9539

## Mathematical Monotonicity Analysis

Hold all prediction inputs and non-price terms fixed. For valid positive maximum B, predicted rent p and asking rent r, let b and f denote raw priorities divided by the sum of active priorities. Budget L = max(0,1-r/B). It decreases with slope -1/B below B and is flat above. Optional minimum rent and maximum with flexibility govern eligibility, not the slope. The model feature schema excludes asking rent. Invalid predictions or budgets fail the input contract; no substitution is permitted.

With c=0.30, symmetric agreement is zero outside [p(1-c),p(1+c)], increases linearly to one at p and then decreases linearly. Premium-only replaces the entire lower branch by one. For U=C+bL+fF, the continuous symmetric derivative below p inside the agreement ramp is f/(cp) minus b/B if r<B, otherwise f/(cp). A reversal inside both ramps therefore requires fB>bcp. Above p inside the upper ramp subtract f/(cp) instead. Outside the ramps only Budget changes. At knots use one-sided differences. Zero f removes the reversal; zero b leaves the symmetric lower ramp unopposed. If all active weights are zero normalization is undefined and refused.

Production reads the stored percentage rounded to two decimals. For any feasible l<h, a reversal occurs exactly when f[F(h)-F(l)] > b[L(l)-L(h)]. Quantization creates plateaus and jumps; the derivative describes the unquantized model only. Since rounding and positive-part clipping preserve order, both premium-only terms are nonincreasing with price, so cheaper cannot reduce fixed-input utility. This does not compare different homes or a re-normalized universe. The four-component omission also has this property.

We rounded altered prices to paisa and recomputed both percentages from the fixed stored prediction. The ranking itself uses the frozen percentages. The raw counterfactual endpoint is the direction-inconsistent score change beyond 1e-12, including increases; eligible_sym additionally requires continued eligibility. All decreases stayed eligible; a 10% rise left 27,033. The 1% reduction replicated 10,087/28,545 symmetric reversals and zero premium reversals. S41-06 uses illustrative unquantized functions, not observed prices.

### Counterfactual pair counts

percent | n | eligible | symmetric | premium | eligible_sym
--- | --- | --- | --- | --- | ---
-10 | 28545 | 28545 | 11800 | 0 | 11800
-5 | 28545 | 28545 | 11770 | 0 | 11770
-2 | 28545 | 28545 | 11008 | 0 | 11008
-1 | 28545 | 28545 | 10087 | 0 | 10087
-0.5000 | 28545 | 28545 | 9110 | 0 | 9110
0.5000 | 28545 | 28399 | 7789 | 0 | 7753
1 | 28545 | 28379 | 6741 | 0 | 6711
2 | 28545 | 28191 | 6571 | 0 | 6515
5 | 28545 | 27780 | 9464 | 0 | 9360
10 | 28545 | 27033 | 10328 | 0 | 10169

## Rent Policy Evaluation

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

## Interaction Analysis

Each difference is later minus earlier method within the same profile. Top1 denotes a changed winner. Interaction subtracts the K10 policy effect from each larger-pool effect. At K10 all ten homes are returned, so reordering leaves any unweighted portfolio mean unchanged. First-choice rent nevertheless fell by BDT 1,325 on average, with 17 changed winners. The mean portfolio changes at K50, K100 and direct were -1,147.50, -1,149.17 and -1,784.17 BDT. This does not establish monotonic effects for arbitrary K.

Direct premium versus symmetric lowered mean returned rent in 52 profiles, increased it in three and tied in five. The paired median was -1,100 BDT, IQR 1,875. Modeled minutes improved in 43, worsened in 13 and tied in four. The interaction in first-choice price was +366.67 BDT: first and portfolio effects are different. Preferred amenity coverage fell from 76.39% to 70.06%. Mandatory amenities stayed binding. These are list compositions, not realized savings.

### Paired effects and contrasts relative to K10

condition | top1 | first_rent | rent | usage | minutes | cos | above | amenities | space
--- | --- | --- | --- | --- | --- | --- | --- | --- | ---
2-1 | 0.2833 | -1325.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000
4-3 | 0.3333 | -858.3333 | -1147.5000 | -0.0261 | -0.1617 | -0.0005 | -0.1467 | -0.0597 | -0.0017
6-5 | 0.2833 | -816.6667 | -1149.1667 | -0.0272 | -0.1318 | 0.0005 | -0.1667 | -0.0544 | -0.0018
8-7 | 0.3000 | -958.3333 | -1784.1667 | -0.0395 | -0.2821 | -0.0004 | -0.2167 | -0.0633 | -0.0069
9-8 | 0.8500 | 7383.3333 | 6662.5000 | 0.1457 | -0.7104 | 0.0215 | 0.4917 | 0.2533 | 0.0810
interaction4-3 | 0.0500 | 466.6667 | -1147.5000 | -0.0261 | -0.1617 | -0.0005 | -0.1467 | -0.0597 | -0.0017
interaction6-5 | 0 | 508.3333 | -1149.1667 | -0.0272 | -0.1318 | 0.0005 | -0.1667 | -0.0544 | -0.0018
interaction8-7 | 0.0167 | 366.6667 | -1784.1667 | -0.0395 | -0.2821 | -0.0004 | -0.2167 | -0.0633 | -0.0069

## Destination Accessibility Analysis

All outcomes use archived ORS driving-car seconds divided by 60, with original importance for common outcomes. High denotes the highest-priority anchor, worst the longest modeled trip, limit the largest ratio to an applicable bound and slack the smallest remaining minutes (52 bounded profiles). Unknown routes take precedence over violations. Of 150,000 decisions, 118,672 failed housing predicates, 223 remained unresolved, 2,560 violated commute bounds and 28,545 were feasible. No uncertain or violating item entered the 5,400 primary placements. Geometric metadata recovery is not a measured access leg.

All four soft changes were active for 40 multi-anchor profiles per method. Twenty single-anchor profiles were inactive and excluded. Reverse means 6 minus importance. High and low use a single soft destination while all constraints stay binding. M8 first changes were 9/40 equal, 20/40 reverse, 19/40 high and 32/40 low. Reversal retained 54% of the five and 57% of the ten and increased original weighted mean time by 1.34 minutes. M1 changed 8/40 first choices under reversal but could not change membership. The mechanism remains responsive without retrieval. It does not establish better journeys.

### Original priorities; durations in minutes

condition | first_minutes | five_minutes | minutes | high | worst | limit | slack | location
--- | --- | --- | --- | --- | --- | --- | --- | ---
M1 | 8.5075 | 9.3934 | 11.3522 | 11.3993 | 13.5110 | 0.3929 | 30.6839 | 0.4182
M2 | 7.2581 | 9.2170 | 11.3522 | 11.3993 | 13.5110 | 0.3929 | 30.6839 | 0.4182
M3 | 7.3054 | 7.0011 | 7.5204 | 6.9904 | 10.5671 | 0.2966 | 33.6411 | 0.6225
M4 | 6.0644 | 6.8802 | 7.3587 | 6.8000 | 10.4327 | 0.2938 | 33.8084 | 0.6301
M5 | 6.4385 | 6.6593 | 7.0059 | 6.7332 | 10.0697 | 0.2841 | 34.2209 | 0.6472
M6 | 5.4820 | 6.5552 | 6.8741 | 6.4172 | 10.0128 | 0.2823 | 34.2982 | 0.6532
M7 | 6.2897 | 6.0007 | 6.1799 | 5.8825 | 9.4861 | 0.2661 | 34.8237 | 0.6906
M8 | 5.2782 | 5.5820 | 5.8978 | 5.3033 | 9.3120 | 0.2622 | 35.0447 | 0.7020
M9 | 4.5252 | 4.7834 | 5.1874 | 4.2404 | 8.9013 | 0.2509 | 35.4413 | 0.7388

### Multi-anchor changes (40 per condition)

condition | top1 | overlap5 | overlap10 | mad | minutes | high | first_minutes
--- | --- | --- | --- | --- | --- | --- | ---
M1_equal | 0.1750 | 0.9200 | 1.0000 | 0.6300 | 0.0000 | 0.0000 | 0.3146
M1_reverse | 0.2000 | 0.8450 | 1.0000 | 1.0500 | 0.0000 | 0.0000 | 0.3129
M1_high | 0.4250 | 0.8950 | 1.0000 | 0.9100 | 0.0000 | 0.0000 | -0.3841
M1_low | 0.5500 | 0.7150 | 1.0000 | 1.8450 | 0.0000 | 0.0000 | 0.6429
M2_equal | 0.1500 | 0.9150 | 1.0000 | 0.6350 | 0.0000 | 0.0000 | 0.5306
M2_reverse | 0.2500 | 0.8300 | 1.0000 | 1.0400 | 0.0000 | 0.0000 | 0.9619
M2_high | 0.4000 | 0.8900 | 1.0000 | 0.9900 | 0.0000 | 0.0000 | -0.3130
M2_low | 0.5750 | 0.7150 | 1.0000 | 1.8900 | 0.0000 | 0.0000 | 1.3362
M3_equal | 0.2000 | 0.8500 | 0.8375 | 0.9644 | 0.6145 | 1.5428 | 0.4190
M3_reverse | 0.4250 | 0.7150 | 0.7175 | 1.7120 | 1.0058 | 2.5116 | 0.8152
M3_high | 0.5250 | 0.6650 | 0.7475 | 2.0193 | -0.2374 | -1.8781 | -1.0069
M3_low | 0.7000 | 0.4300 | 0.5125 | 2.9093 | 1.3865 | 3.6905 | 1.0301
M4_equal | 0.1750 | 0.7950 | 0.8375 | 1.3935 | 0.5656 | 1.3627 | 0.6721
M4_reverse | 0.4750 | 0.6600 | 0.6925 | 1.9474 | 1.0579 | 2.7095 | 1.4514
M4_high | 0.4500 | 0.6550 | 0.7775 | 2.0802 | -0.2283 | -1.8048 | -0.7928
M4_low | 0.7500 | 0.4200 | 0.5225 | 2.9819 | 1.4164 | 3.7577 | 1.6810
M5_equal | 0.2250 | 0.8000 | 0.8475 | 1.2744 | 0.5935 | 1.3711 | 0.7848
M5_reverse | 0.4500 | 0.6550 | 0.6975 | 2.1155 | 0.9159 | 2.3677 | 1.2981
M5_high | 0.4750 | 0.6200 | 0.6450 | 2.1329 | -0.7214 | -3.4134 | -0.5991
M5_low | 0.7500 | 0.3150 | 0.4750 | 3.7427 | 1.2751 | 3.6311 | 1.6776
M6_equal | 0.2500 | 0.7650 | 0.8175 | 1.4977 | 0.5809 | 1.5855 | 1.0150
M6_reverse | 0.5250 | 0.5900 | 0.6575 | 2.3047 | 0.9001 | 2.7015 | 1.8273
M6_high | 0.4250 | 0.6300 | 0.6700 | 2.1618 | -0.5847 | -3.0065 | -0.6019
M6_low | 0.8250 | 0.2850 | 0.4300 | 3.6802 | 1.3901 | 4.0937 | 2.0664
M7_equal | 0.2000 | 0.7350 | 0.8075 | 1.5279 | 0.6778 | 1.6087 | 0.8767
M7_reverse | 0.4500 | 0.6200 | 0.6225 | 2.0367 | 1.2968 | 3.1099 | 1.4622
M7_high | 0.5500 | 0.5600 | 0.6025 | 2.2552 | -0.6644 | -3.7759 | -0.9406
M7_low | 0.7250 | 0.2950 | 0.3675 | 3.2344 | 1.6808 | 4.3574 | 1.8654
M8_equal | 0.2250 | 0.6950 | 0.7725 | 1.6720 | 0.7717 | 2.0948 | 1.1713
M8_reverse | 0.5000 | 0.5400 | 0.5700 | 2.0710 | 1.3414 | 3.6307 | 2.0398
M8_high | 0.4750 | 0.6050 | 0.6175 | 2.1849 | -0.7483 | -3.6000 | -0.6521
M8_low | 0.8000 | 0.2500 | 0.3000 | 3.3232 | 1.7139 | 4.9115 | 2.2843
M9_equal | 0.3750 | 0.6700 | 0.6875 | 1.7359 | 1.0957 | 2.6642 | 1.2786
M9_reverse | 0.6000 | 0.4600 | 0.4875 | 2.3019 | 1.8750 | 4.4655 | 1.8954
M9_high | 0.6750 | 0.6150 | 0.6575 | 2.1577 | -0.3274 | -2.8903 | -0.5107
M9_low | 0.8250 | 0.2150 | 0.2375 | 2.5414 | 2.4875 | 6.2306 | 2.8826

## Statistical Analysis

These are 60 related scenarios in three families, not 60 participants. Each profile has equal weight within a family. statistics.json gives pooled summaries, equal-family means, omit-one-family means, medians, ranges, IQR and signed counts (ties within 1e-10). Null metrics are excluded with denominators; a missing family prevents a balanced estimate. Signed counts describe direction, not universal wins. No population tests or confidence claims. All three family means favored lower M8 versus M7 asking rents. Omitting one family gave -1,960 to -1,471.25 BDT. M1 retention was 22.5%, 30.5% and 14% respectively. M8 reversal changed 8/13, 6/13 and 6/14 winners.

Overlap divides shared membership by prefix size; intersection correlations reindex common homes only and require two. Displacement uses original positions. For M8 vs M7 tau was defined on 59 profiles, for M9 vs M8 on 40. Repeated priority outcomes were first averaged within profile. Seeded uniform draws are sensitivity tests, not inferred tastes. Local attempts include clamped settings; active_change excludes no-ops. M9 ignores the fifth priority. Halving, doubling and removing M8 premium weight changed 9, 2 and 51 first choices. Changing clipping to 10, 20, 40 and 50 changed 5, 1, 6 and 7 first choices versus 30; these data do not select a threshold.

### Family effects: M8 minus M7

family | rent | minutes | omit_rent
--- | --- | --- | ---
family | -2410.0000 | -0.1996 | -1471.2500
hospital_access | -1432.5000 | -0.3721 | -1960.0000
strict_commute | -1510.0000 | -0.2746 | -1921.2500

### Clipping sensitivity

condition | top1 | overlap5 | overlap10 | utility | minutes | rent
--- | --- | --- | --- | --- | --- | ---
M1_threshold10 | 0.1167 | 0.8933 | 1.0000 | 0.0000 | 0.0000 | 0.0000
M1_threshold20 | 0.1167 | 0.9200 | 1.0000 | 0.0000 | 0.0000 | 0.0000
M1_threshold30 | 0 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000
M1_threshold40 | 0.1167 | 0.9667 | 1.0000 | 0.0000 | 0.0000 | 0.0000
M1_threshold50 | 0.1833 | 0.9300 | 1.0000 | 0.0000 | 0.0000 | 0.0000
M2_threshold10 | 0.0667 | 0.8967 | 1.0000 | 0.0000 | 0.0000 | 0.0000
M2_threshold20 | 0.0667 | 0.9133 | 1.0000 | 0.0000 | 0.0000 | 0.0000
M2_threshold30 | 0 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000
M2_threshold40 | 0.0833 | 0.9633 | 1.0000 | 0.0000 | 0.0000 | 0.0000
M2_threshold50 | 0.1167 | 0.9367 | 1.0000 | 0.0000 | 0.0000 | 0.0000
M3_threshold10 | 0.1833 | 0.8000 | 0.8283 | -0.0048 | 0.2972 | 545.0000
M3_threshold20 | 0.1167 | 0.8200 | 0.8500 | -0.0038 | 0.2923 | 266.6667
M3_threshold30 | 0 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000
M3_threshold40 | 0.1833 | 0.8833 | 0.9250 | -0.0008 | -0.2490 | 300.0000
M3_threshold50 | 0.1833 | 0.8267 | 0.8900 | -0.0020 | -0.5001 | 856.6667
M4_threshold10 | 0.0833 | 0.8833 | 0.8900 | -0.0027 | 0.3674 | -306.6667
M4_threshold20 | 0.0500 | 0.8900 | 0.8933 | -0.0025 | 0.3992 | -382.5000
M4_threshold30 | 0 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000
M4_threshold40 | 0.0833 | 0.8900 | 0.9300 | -0.0009 | -0.1972 | 470.8333
M4_threshold50 | 0.1333 | 0.8067 | 0.8783 | -0.0027 | -0.4612 | 1060.0000
M5_threshold10 | 0.1667 | 0.8433 | 0.8450 | -0.0036 | 0.3733 | 343.3333
M5_threshold20 | 0.0833 | 0.8633 | 0.8483 | -0.0035 | 0.4369 | 120.0000
M5_threshold30 | 0 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000
M5_threshold40 | 0.1333 | 0.8667 | 0.8917 | -0.0013 | -0.3392 | 475.8333
M5_threshold50 | 0.1500 | 0.7667 | 0.8150 | -0.0037 | -0.7721 | 1259.1667
M6_threshold10 | 0.1000 | 0.9067 | 0.8833 | -0.0023 | 0.3512 | -315.8333
M6_threshold20 | 0.0500 | 0.9267 | 0.8933 | -0.0024 | 0.3953 | -379.1667
M6_threshold30 | 0 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000
M6_threshold40 | 0.0833 | 0.8867 | 0.8917 | -0.0015 | -0.3100 | 595.0000
M6_threshold50 | 0.1000 | 0.7633 | 0.8117 | -0.0041 | -0.6574 | 1387.5000
M7_threshold10 | 0.1333 | 0.8800 | 0.8600 | -0.0030 | 0.2934 | 104.1667
M7_threshold20 | 0.0667 | 0.9067 | 0.8733 | -0.0027 | 0.3328 | 5.0000
M7_threshold30 | 0 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000
M7_threshold40 | 0.1333 | 0.8667 | 0.8750 | -0.0016 | -0.2366 | 335.8333
M7_threshold50 | 0.1500 | 0.7733 | 0.7983 | -0.0042 | -0.4925 | 938.3333
M8_threshold10 | 0.0833 | 0.9200 | 0.8917 | -0.0017 | 0.0784 | -195.0000
M8_threshold20 | 0.0167 | 0.9467 | 0.9200 | -0.0015 | 0.1014 | -253.3333
M8_threshold30 | 0 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000
M8_threshold40 | 0.1000 | 0.9100 | 0.8950 | -0.0015 | -0.1543 | 701.6667
M8_threshold50 | 0.1167 | 0.7900 | 0.7933 | -0.0049 | -0.4355 | 1745.8333

### Weight changes; local includes inactive attempts

condition | top1 | active_change | overlap5 | overlap10 | tau | utility | minutes | rent
--- | --- | --- | --- | --- | --- | --- | --- | ---
M1_random | 0.2413 | 0.2414 | 0.8683 | 1.0000 | 0.7690 | 0.0000 | 0.0000 | 0.0000
M1_local | 0.0633 | 0.0704 | 0.9700 | 1.0000 | 0.9521 | 0.0000 | 0.0000 | 0.0000
M1_weight0 | 0.4500 | 0.4500 | 0.8133 | 1.0000 | 0.6822 | 0.0000 | 0.0000 | 0.0000
M1_weight0.5 | 0.2333 | 0.2333 | 0.9100 | 1.0000 | 0.8689 | 0.0000 | 0.0000 | 0.0000
M1_weight2 | 0.1167 | 0.1167 | 0.9233 | 1.0000 | 0.8622 | 0.0000 | 0.0000 | 0.0000
M2_random | 0.2425 | 0.2425 | 0.8607 | 1.0000 | 0.7587 | 0.0000 | 0.0000 | 0.0000
M2_local | 0.0583 | 0.0648 | 0.9643 | 1.0000 | 0.9473 | 0.0000 | 0.0000 | 0.0000
M2_weight0 | 0.4333 | 0.4333 | 0.8300 | 1.0000 | 0.6674 | 0.0000 | 0.0000 | 0.0000
M2_weight0.5 | 0.1667 | 0.1667 | 0.9200 | 1.0000 | 0.8681 | 0.0000 | 0.0000 | 0.0000
M2_weight2 | 0.0833 | 0.0833 | 0.9167 | 1.0000 | 0.8741 | 0.0000 | 0.0000 | 0.0000
M3_random | 0.3418 | 0.3419 | 0.6835 | 0.7331 | 0.5643 | -0.0137 | 1.3593 | -712.0250
M3_local | 0.0933 | 0.1037 | 0.9200 | 0.9350 | 0.8576 | -0.0008 | 0.0485 | 53.1667
M3_weight0 | 0.7667 | 0.7667 | 0.4067 | 0.5833 | 0.3776 | -0.0278 | -0.9516 | 3540.8333
M3_weight0.5 | 0.2667 | 0.2667 | 0.7233 | 0.8033 | 0.6231 | -0.0062 | -0.7628 | 1477.5000
M3_weight2 | 0.1667 | 0.1667 | 0.7767 | 0.7883 | 0.7778 | -0.0085 | 1.6602 | -1085.0000
M4_random | 0.3470 | 0.3470 | 0.6564 | 0.7138 | 0.5497 | -0.0155 | 1.5215 | -999.4583
M4_local | 0.0850 | 0.0944 | 0.9060 | 0.9295 | 0.8612 | -0.0011 | 0.1442 | -82.8333
M4_weight0 | 0.8167 | 0.8167 | 0.3133 | 0.5117 | 0.2996 | -0.0387 | -0.7899 | 4688.3333
M4_weight0.5 | 0.2000 | 0.2000 | 0.7167 | 0.8017 | 0.6305 | -0.0074 | -0.6828 | 1780.8333
M4_weight2 | 0.0833 | 0.0833 | 0.8100 | 0.7600 | 0.8259 | -0.0105 | 1.8980 | -1839.1667
M5_random | 0.3682 | 0.3682 | 0.6523 | 0.6755 | 0.5659 | -0.0170 | 1.6703 | -604.4583
M5_local | 0.1100 | 0.1222 | 0.9057 | 0.9072 | 0.8418 | -0.0014 | 0.1227 | 99.4167
M5_weight0 | 0.8167 | 0.8167 | 0.2933 | 0.4350 | 0.3271 | -0.0396 | -1.2179 | 4504.1667
M5_weight0.5 | 0.2667 | 0.2667 | 0.6700 | 0.7267 | 0.5380 | -0.0084 | -1.0325 | 1928.3333
M5_weight2 | 0.1333 | 0.1333 | 0.7933 | 0.7100 | 0.8738 | -0.0124 | 2.3830 | -1214.1667
M6_random | 0.3795 | 0.3795 | 0.6411 | 0.6803 | 0.5449 | -0.0167 | 1.2991 | -747.8000
M6_local | 0.1017 | 0.1130 | 0.9080 | 0.9090 | 0.8541 | -0.0015 | 0.0967 | -46.0000
M6_weight0 | 0.8333 | 0.8333 | 0.2200 | 0.3650 | 0.3088 | -0.0490 | -1.0861 | 5653.3333
M6_weight0.5 | 0.1500 | 0.1500 | 0.6667 | 0.7200 | 0.6621 | -0.0096 | -0.9748 | 2195.0000
M6_weight2 | 0.0833 | 0.0833 | 0.8900 | 0.7950 | 0.9332 | -0.0075 | 1.5177 | -1480.8333
M7_random | 0.4008 | 0.4009 | 0.6146 | 0.6302 | 0.5254 | -0.0198 | 1.3570 | -528.4167
M7_local | 0.1300 | 0.1444 | 0.8967 | 0.8945 | 0.8282 | -0.0016 | 0.0835 | 52.4167
M7_weight0 | 0.8500 | 0.8500 | 0.2067 | 0.3067 | 0.3567 | -0.0507 | -0.9925 | 4878.3333
M7_weight0.5 | 0.2500 | 0.2500 | 0.6600 | 0.6917 | 0.5907 | -0.0103 | -0.6882 | 1600.8333
M7_weight2 | 0.1000 | 0.1000 | 0.8667 | 0.7950 | 0.9059 | -0.0067 | 1.1555 | -850.0000
M8_random | 0.4050 | 0.4050 | 0.5986 | 0.6290 | 0.5279 | -0.0206 | 1.0028 | -262.0833
M8_local | 0.1083 | 0.1204 | 0.9013 | 0.8935 | 0.8394 | -0.0017 | 0.0054 | 160.7500
M8_weight0 | 0.8500 | 0.8500 | 0.1567 | 0.2417 | 0.3714 | -0.0599 | -0.7104 | 6662.5000
M8_weight0.5 | 0.1500 | 0.1500 | 0.6700 | 0.6783 | 0.7302 | -0.0116 | -0.5722 | 2412.5000
M8_weight2 | 0.0333 | 0.0333 | 0.9367 | 0.8917 | 0.9619 | -0.0024 | 0.3104 | -757.5000
M9_random | 0.5002 | 0.5013 | 0.6433 | 0.6743 | 0.5162 | -0.0182 | 0.8564 | -1889.6500
M9_local | 0.1117 | 0.1595 | 0.9277 | 0.9320 | 0.8784 | -0.0008 | 0.0710 | -119.0000

## Matched computing cost
One shuffled order per profile rotated over a first pass and five measured passes. The first pass is not a cold-process benchmark. Loading and route integrity took place once outside timing. Stage 2.1 request validation, hard filtering, lookup, feasibility and destination normalization were jointly timed, averaging 364.66 ms per profile. Adding that shared cost to mean ranking time gives 375.49 ms M1 and 368.18 ms M8; these are assembled costs, not observed API timings. Each kernel constructs contributions and serializes the top ten. Controlled KNN uses brute cosine and full stable sorting, not the production sklearn call. Its O(ND) feature work averaged 10.07 ms in M1. Direct scoring bypasses this and sorts N scores. M8 also computes the symmetric scalar before replacing it, so this is not an optimized lower bound. Diagnostics are separately measured. Do not pool these times with Stage 4.

### Warm milliseconds; 300 runs each

method | median | mean | sd | iqr | p90 | p95 | low | high
--- | --- | --- | --- | --- | --- | --- | --- | ---
M1 | 8.9577 | 10.8338 | 7.6969 | 11.3652 | 24.3223 | 26.4079 | 2.8404 | 40.5930
M2 | 8.7004 | 10.9427 | 7.7831 | 11.3998 | 24.0836 | 25.6818 | 2.8386 | 37.2733
M3 | 9.1207 | 10.9867 | 7.4539 | 11.4355 | 23.7781 | 25.6436 | 3.0468 | 37.9722
M4 | 9.1393 | 11.1273 | 7.6527 | 11.6953 | 24.6728 | 26.5297 | 3.0681 | 38.7518
M5 | 9.5699 | 11.4853 | 7.7823 | 11.4739 | 24.6588 | 26.6687 | 3.3188 | 39.0666
M6 | 9.4650 | 11.4520 | 7.6405 | 11.4237 | 24.7420 | 26.9792 | 3.3671 | 38.6057
M7 | 2.6137 | 3.3940 | 3.4861 | 3.4472 | 7.2061 | 7.8517 | 0.8133 | 47.8929
M8 | 2.8450 | 3.5261 | 2.6012 | 3.8609 | 7.5794 | 8.6032 | 0.8429 | 13.6374
M9 | 2.1277 | 2.7522 | 2.0799 | 2.8752 | 6.0914 | 6.8498 | 0.6713 | 10.5313

## Cases and limitations
Frozen input selection yielded four distinct examples. In tenant-03-02, M1 chose BDT 16,500, M7 chose 26,000 and M8 chose 20,500. The M8 winner was sixth under M7: its -18.16% deviation stopped reducing its benchmark contribution. Three other examples retained their winner. See cases.json for IDs, requests, seconds, amounts and contributions. Outcome-selected diagnostics separately identify tenant-08-15 for largest K10 mean loss, tenant-03-14 for largest absolute direct price and time changes, and tenant-08-13 for largest absolute similarity change. Four direct policy comparisons kept membership, none kept the complete order.

### Input-selected first choices

profile | method | eligible | rent | predicted | minutes | utility
--- | --- | --- | --- | --- | --- | ---
tenant-03-01 | M1 | 858 | 16500.0000 | 16365.1000 | 5.5926 | 0.8344
tenant-03-01 | M7 | 858 | 16500.0000 | 16365.1000 | 5.5926 | 0.8344
tenant-03-01 | M8 | 858 | 16500.0000 | 16365.1000 | 5.5926 | 0.8344
tenant-03-02 | M1 | 858 | 16500.0000 | 16365.1000 | 13.6433 | 0.7764
tenant-03-02 | M7 | 858 | 26000.0000 | 25897.9800 | 1.4402 | 0.8266
tenant-03-02 | M8 | 858 | 20500.0000 | 25049.9200 | 0.8788 | 0.8537
tenant-04-01 | M1 | 1159 | 19000.0000 | 18755.5500 | 1.2718 | 0.8741
tenant-04-01 | M7 | 1159 | 19000.0000 | 18755.5500 | 1.2718 | 0.8741
tenant-04-01 | M8 | 1159 | 19000.0000 | 18755.5500 | 1.2718 | 0.8741
tenant-08-01 | M1 | 842 | 10000.0000 | 9948.5700 | 3.8410 | 0.8066
tenant-08-01 | M7 | 842 | 10000.0000 | 9948.5700 | 3.8410 | 0.8066
tenant-08-01 | M8 | 842 | 10000.0000 | 9948.5700 | 3.8410 | 0.8066

This development extension is exploratory. Synthetic rents and model-based benchmarks may be coupled. Predictive uncertainty was not propagated. Neither cosine nor weighted utility measures human preference. Route geometry, stale provider data and clustered synthetic addresses limit interpretation. The held-out gate remains closed. No architecture or protocol has been adopted.
