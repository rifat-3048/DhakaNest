# Knn Necessity Analysis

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
