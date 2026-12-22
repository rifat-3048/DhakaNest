# Methodological Decision Report

1. K10 is not necessary for this objective. Restricted retrieval excluded 77.67% of M7 Top-10 placements. [statistics.json: M1.retain10]

2. Larger pools preserve more of this benchmark. At K100, symmetric retention reached 72.33%. [statistics.json: M5.retain10]

3. Structural similarity improves on average. M7 lost 0.05064 cosine relative to M1. [statistics.json: 7-1.cos]

4. Direct scoring is practical here. M7 median was 2.614 ms; not a web latency. [statistics.json: M7.warm]

5. Symmetry conflicts with affordability. 10,087 reversals across 28,545 pairs. [statistics.json: price-1.sym]

6. Premium-only is weakly monotone for fixed feasible inputs. Zero reversals at a 1% cut. [statistics.json: price-1.premium]

7. A trade-off remains. M8 lost 6.33 percentage points of preferred-amenity coverage. [statistics.json: 8-7.amenities]

8. Benchmark removal changes outcomes beyond Budget. 51/60 first choices changed. [statistics.json: 9-8.top1]

9. The system is location-responsive. 9/40 winners changed after equalization. [statistics.json: M8_equal.top1]

10. Retrieval is not necessary for destination effects. 20/40 winners changed on reversal. [statistics.json: M8_reverse.top1]

11. Direction is consistent for mean rent, not every profile. All three family means fell, 52/60 individual means fell. [statistics.json: 8-7.rent]

12. Objective optimality is guaranteed, not preference quality. Exhaustive self-gap is zero by definition. [statistics.json: M7.gap]

13. Tie rules matter. Seven first choices changed; membership changed for all 60. [statistics.json: M1.tie_top1]

14. Under a premium-avoidance objective evaluate direct M8. 43.5% of M8 placements were above prediction. [statistics.json: M8.above]

15. Narrow efficiency and quality claims. M1 median 8.958 ms is slower than M7. [statistics.json: M1.warm]

## Alternatives, not deployment instructions
A. Preserve M1 as the production reference. Strongest structural restriction, but only 22.33% retention and no demonstrated latency benefit.
B. M5 preserves 72.33% with 0.760 cosine; still a gate and still symmetric.
C. M6 keeps a moderate structural constraint and monotonic price term; mean BDT 20,212.50 versus 19,558.33 direct. K is not optimized.
D. M7 is the direct comparator if proximity to a prediction is the intended construct. It retains the price reversal.
E. M8 is the leading candidate if discounts should not hurt and premiums matter. It loses amenity coverage versus M7 and can repeat part of Budget's price emphasis.
F. M9 avoids reliance on predictions. It is fastest here and has the shortest mean modeled durations, but 92.67% of placements exceed predictions.
G. Retain differentiated alternatives for the paper. High confidence in fixed-input arithmetic, moderate confidence in these sample-specific trade-offs and no inference about user welfare. Independently assess preference constructs and estimate uncertainty before any authorized generalization test.
