# DhakaNest | Structural retrieval, accessibility and price agreement
## 1. Executive summary
Structural retrieval changed which homes could compete. At K10, 22.83% of the ten highest-scoring exhaustive homes survived, yet the top choice agreed in 33 of 60 scenarios. Increasing K to 100 raised retention to 72.67% and agreement to 55 of 60. The exhaustive implementation was faster. Neither the exhaustive objective nor feature similarity measures human relevance.

## 2. Motivation
Previously, a 97.64% median inventory reduction coexisted with slower warm hybrid execution. A binary indicator of reordering could not distinguish a swap at the bottom from a different first choice. Penalizing discounted offers also raised a construct question: should the score reward proximity to an estimate or avoid premiums?

## 3. Questions
How much of the stated objective is lost at retrieval? How far do homes move after changing priorities? Does reducing rent ever lower utility? How robust is feasibility when snap metadata disappear? Tables S4-01 to S4-14 and the claim matrix link these questions to measurements.

## 4. Evidence
The benchmark_v1_1 synthetic inventory contains 2,500 homes with stored assessments. Historical supervised XGBoost estimates are fixed inputs; the model is neither a judge of relevance nor independent evidence of fair market value. Development uses 20 profiles each from family, hospital_access and strict_commute. The 140 other profiles do not contribute rankings. The 30,000 archived ORS driving-car outcomes link homes to 12 anchors; these are road-model outputs, not observed trips, current traffic or OSRM. The provisional B overlay accepts or caveats 29,764 routes and holds 236 for review. Authority: protocol inputs, ORS acquisition manifest, QC overlays and Stage 2.1 freezes. No provider substitution.

## 5. Design
This exploratory extension was frozen before new outcomes, informed by previous work. It is not independent preregistration. Each profile passes strict ingestion, unchanged hard constraints, quality resolution, time limits and destination normalization. The 20-dimensional type, furnishing, structural and amenity blocks precede brute cosine retrieval. Every K uses the same normalization universe. Priorities are normalized by their sum. Equal systems assign unit raw weights; deletion assigns zero and redistributes proportionally. Soft destination extremes leave all limits active. A fixed seed drives local-order counterbalancing and 100 independent uniform integer priority vectors in [1,5] per profile; these are mathematical scenarios, not a tenant distribution.

## 6. Endpoints
With exhaustive ten W, candidate set C and final ten H, retention = |W intersect C|/|W|. Loss = mean U(W) minus mean U(H), relative loss divides by mean U(W). U is the original five-criterion sum, even for perturbed outputs. Overlap divides the shared prefix count by reference prefix size; Jaccard divides by union. Ordered Top-3 change differs from membership loss. For m common homes, Kendall tau = 1 - 4 inversions/[m(m-1)] and Spearman rho = 1 - 6 sum squared compressed rank gaps/[m(m²-1)]. Unique positions resolve ties before comparison. Both undefined for m<2. Absolute displacement uses original positions for shared items only. No imputed rank for exits. Tables report fractions unless stated. Statistics include denominators, missingness, mean, sample SD, median, range, IQR, p90, p95 and family breakdowns.

## 7. Controls
FILTER uses timestamp/ID; AREA_FIRST prioritizes matching micro then broad area, budget proximity and timestamp; RANDOM_TRIAL0 shuffles sorted IDs with seed 42. These traverse all survivors. KNN-only uses either production distance/input-index order or the separate exact cosine/ID comparator. The latter differed in membership on all 60 profiles: it must not be substituted for the production shortlist. Hybrid uses raw utility, displayed similarity and stable shortlist position. Exhaustive uses raw utility then ID. B rows compare to exhaustive; C, D and priority rows compare to production; E compares within pool to the original symmetric rule. B and C reuse rankings.

## 8. Baseline verification
Five manifests and the four named candidate fingerprints matched. All seven archived methods matched exactly across 60 profiles, including scores where supplied. Stage 2.1 hybrid digests matched. All 28,545 eligible component rows matched the archive. Independent scalar tolerance 1e-9; cosine cutoff tolerance 1e-12, rounded similarity tolerance 0.000100001. Generalized K10 matched production. No reference list was short (minimum 143 survivors). Evidence: timing/, verification/independent.json, S4-02.

## 9. Is KNN necessary?
S4-03/04: K10, 20, 30, 50, 100 and all retained 22.83%, 29.50%, 40.33%, 51.83%, 72.67% and 100%. Loss fell from 0.0972 to 0.0638, 0.0451, 0.0313, 0.0136 and zero. With nested sets and fixed scores, the previous optimum is always feasible at the next K. No decrease beyond 1e-12 occurred. The substantive result is the magnitude, not the mathematical direction. Mean structural cosine fell from 0.7871 to 0.7365. Structural preference trades off against objective preservation. K10 has no demonstrated optimality and leaves no membership choice to WSM. The all-neighbor hybrid replicated exhaustive utility and orders here, not necessarily under other ties.

## 10. Ranking displacement
Removing Location changed every order and 27 first choices; mean shift 1.88 positions, tau 0.5015. Removing agreement changed 57 orders and 29 first choices but shifted only 1.273 positions on average. Budget, Space and Amenities shifted 0.743, 0.530 and 0.447. The most influential criterion depends on the endpoint. Reranking changed first choice relative to matched cosine in 34/60. K10 vs exhaustive shared-item tau was 1 in 40 defined comparisons, undefined in 20. Agreement on survivors cannot repair exclusion. See S4-05.

## 11. Destination priorities
Twenty single-anchor profiles were inactive. All 40 multiple-anchor profiles had unequal weights, no tied extrema or constant ranges. Equalization and reversal (6 minus importance) changed 29 and 34 orders, including 7 and 8 first choices. Highest-only and lowest-only changed 15 and 20 first choices. Mean shifts were 0.61, 1.13, 0.87 and 1.915 respectively. Top-10 membership, original weighted average minutes, maximum destination time and mean original utility cannot change when all ten are retained. This does not imply unchanged ordering or a shorter first-choice commute.

For tenant-03-01, the first home's time vector in seconds is (714.71,624.78,16.35). The first component is 1-(714.71-0.48)/(1199.73-0.48)=0.40444. Combining all three with weights 1:2:3 gives (0.404436+2×0.254373+3×0.988648)/6, rounded to 0.6465. Then (4×0.6465+3×0.67+5×0.867816+4×1+3×0.972667)/19 = 0.83437. These relative scores depend on pre-shortlist ranges, not absolute minutes alone. See profiles/tenant-03-01.json, example.

## 12. Price and agreement
Let r denote asking rent, p fixed prediction, M maximum, b and f normalized Budget and agreement weights. The budget term is max(0,1-r/M); transport is separate. With threshold t percentage points, symmetric F=max(0,1-|delta|/t), premium F=max(0,1-max(delta,0)/t), using stored two-decimal percentage differences. Within p(1-t/100)<r<p, the unrounded slope is 100f/(tp) minus b/M for r<M, or 100f/(tp) above M where flexibility permits. A positive slope means a price cut lowers utility. Across thresholds or with rounding the exact criterion for lower l and higher h is f[F(h)-F(l)] > b[B(l)-B(h)]. Constant non-price contributions cancel. The ML feature_schema.json excludes asking rent; keeping p fixed is warranted for the price-only simulation.

With p=20,000, M=25,000, equal weights and three other scores of one, BDT 16,000 scores 0.73867 versus 0.84 at BDT 20,000. Premium-only gives 0.872 versus 0.84. Fixtures above the hard limit are marked algebraic. A 1% feasible cut, recalculating both percentages from stored predictions, reduced symmetric utility for 10,087/28,545 pairs; half and double agreement yielded 9,564 and 10,267; premium-only yielded zero. Pair counts repeat homes across profiles. Among K10, 126 cheaper-versus-selected pairs had a strictly higher non-agreement weighted contribution but lower full score; these are not matched causal effects.

Premium-only at 30 changed first choice in 20/60 at K10 and K50 and 18/60 exhaustively. Mean returned rent changes were BDT 0, -1,197.50 and -1,784.17 monthly respectively. Exhaustive premium thresholds 10/20/30/40/50 changed first choice in 23/19/18/21/22 profiles vs symmetric 30; no threshold chosen. Symmetry measures proximity, not fraud, quality or affordability. Premium-only avoids the price-only reversal but can still prefer an expensive home with a different prediction. See S4-07/08 and fixtures.json.

## 13. Weight robustness
Of 600 local attempts, 60 were unchanged at scale bounds. First choice changed in 33/540 active trials versus 1,495/6,000 uniform draws. The corresponding mean taus were 0.9436 and 0.7613. Equal weights changed 10/60 first choices; Location alone changed 40/60. Doubling and halving are mathematical tests, not interface options. tenant-03-01 retained first choice in every random draw; tenant-08-17 changed in 90. Responsiveness need not imply poor quality. S4-09 and audit.json give denominators.

## 14. Constraint audit
Independent raw predicates agreed on 118,672 rejections and 31,328 passes among 150,000 decisions. Within passes, 28,545 resolved feasible, 2,560 violated and 223 remained uncertain. No incorrect acceptances or rejections against the implemented policy and no outside-set item among 112,800 condition slots including controls. Individual failure counts overlap (audit.json). Two unresolved decisions had another known violation. Violation-first logic would move those two to violating (2,562; unknown 221), without changing returned homes. This is a diagnostic alternative, not a correction to the frozen policy. Results apply after validation, not to malformed records.

## 15. Computing cost
Seeded shuffled timing, three warmups and ten measured repetitions per profile and path, one thread. Operational hybrid/exhaustive medians were 26.436/6.279 ms. Matched kernels with identical contribution explanations and JSON construction took 23.454/7.381 ms (3.18 times). Means and medians differ: mean K10 feature construction alone took 26.002 ms. O(ND) vector construction and brute cosine (D=20) precede all-neighbor selection and explicit O(N log N) stable sorting. Scoring costs O(K) and full sorting O(K log K); exhaustive omits embedding. Shared prepared-input diagnostics separately time filtering, lookups, an independent feasibility oracle and normalization, not complete API latency. Process CPU and cumulative RSS are not per-method allocation peaks. Two worker passes took 344.92 and 38.48 s, peak 399,777,792 bytes. Variability describes measurements only; host and versions are in protocol.

## 16. Metadata uncertainty
WGS84 inverse and independent short-line geodesic solutions agreed within 0.001 m. For 11 reported destination offsets the absolute difference from reconstruction averaged 0.04177 m (median 0.04222; maximum 0.07141). D03 lacks a reference and is excluded from error statistics. Masking each required destination conservatively leaves every affected profile without resolved candidates. Single masks lost 2,963 to 6,421 feasible decisions; D03 lost 4,697 across ten profiles. Thus its effect is not unique. Six adjacent pairs test combined loss. All derived offsets plus one metre passed 150 m, preserving all origin and zero holds. Restored statuses, unchanged times and fixed weights imply exact original rankings by identity; no extra provider observations or independent rerank claimed. This validates geometric consistency only, not address access. See S4-12.

## 17. Geographic cases
The first multi, unequal and D03 cases coincide at tenant-03-01 (865 hard passes, 858 feasible). The single case tenant-03-02 has the same counts. Tightest limit selects tenant-08-01 (1,512 and 842). Equalization changed no first choice in these cases. The multi case shared just one exhaustive Top-10 home. cases.json preserves requirements, states and orders. Coordinate plots show clustered synthetic locations, not paths or administrative coverage.

## 18. Family sensitivity
In family, hospital_access and strict_commute order, K10 retention was 22%, 32.5%, 14%; K100 was 86%, 69%, 63%. Leaving one family out gave K10 means 18% to 27.25%. Location shifts were 1.64, 1.96 and 2.04. Equalized first-choice changes were 2/13, 2/13 and 3/14 among multi-anchor profiles. Equal-family and pooled means coincide for full balanced groups, not necessarily subsets. Three families cannot support reliable cluster inference.

## 19. Negative results
K10 imposed both objective loss and slower execution. Lower prices sometimes reduced utility. Large membership differences coexist with perfect conditional correlations. D03 recovery is not evidence of unique geographic influence.

## 20. Validity
Synthetic rent construction and prediction-based scoring may be coupled. Repeated homes, shared anchors and related requests preclude independent participant inference. No significance testing, preference labels, relevance accuracy, causal market effect or validation of an alternative scoring policy is claimed.

## 21. Reproduction
See REPRODUCIBILITY_INSTRUCTIONS.md. Independent verification uses archived components and separate rank statistics; display checks cover selected values rather than every pixel. Initial backend path error is retained. Historical artifacts remain the source of truth. No scientific parameter was selected from outcomes.

## 22. Paper implications
Lead with the measurable distinction between structural selection and priority-sensitive ordering. Report first-choice and membership effects together. Do not use candidate reduction as a proxy for computational efficiency.

## 23. Decisions for review
Keep the original comparator. Consider a prospectively specified structural target versus objective preservation comparison. Define whether price scoring should measure agreement or affordability before choosing a rule. Policy B and further evaluation need separate approval.

## 24. Evidence still needed
Independent preference evidence is needed for relevance and usefulness. Held-out rankings remain locked. No study of actual traffic, verified housing availability, geometric doorstep access or market fairness follows from these scenarios.
