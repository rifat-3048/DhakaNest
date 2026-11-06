# Stage2 compact computational summary (not final supervisor documents)

Verdict: PARTIAL. Independent output consistency: PASS. Tests: 207 passed.
Literal readiness cases: 49/54 pass; 5 failures retained. These concern malformed raw records, not an evaluated public API path.
Frozen valid domain: 60 development profiles; 140 held-out remain locked. B remains provisional.

|QC scenario|Verified candidate pairs|Uncertain pairs|Confirmed violations|Zero verified profiles|
|---|---:|---:|---:|---:|
|A_CONSERVATIVE|23848|4921|2559|10|
|B_METADATA_AWARE|28545|223|2560|0|
|C_RELAXED_200|28713|27|2588|0|
|C_RELAXED_250|28725|15|2588|0|
|C_STRICT_100|28194|615|2519|0|
|Z_MODELED_ZERO|28558|208|2562|0|

KNN median reduction: 97.6415%; shortlist10 for all60. Relevant-property retention is unknown.

|Method|Warm prepared-kernel median ms|p90 ms|Measured runs|
|---|---:|---:|---:|
|AREA_FIRST|0.6477|1.6697|180|
|FILTER|0.3698|1.0663|180|
|HYBRID_V4|11.2619|27.0779|180|
|KNN_ID_TIE|14.2021|36.8710|180|
|KNN_MATCHED_SHORTLIST|10.5684|26.7733|180|
|RANDOM_TRIAL0|0.2074|0.5783|180|
|WSM_ALL_V4|2.9522|7.5972|180|

These are implementation-path timings, not latency/scalability/relevance claims. KNN reduction does not prove faster execution: WSM-all was faster than full hybrid on these warm prepared inputs. See fair_timing_limits in independent_verification.json.

|Controlled removed criterion|Profiles with order change vs tie-matched no-removal control|
|---|---:|
|CONTROLLED_DROP_AMENITIES|34|
|CONTROLLED_DROP_BUDGET|51|
|CONTROLLED_DROP_LOCATION|60|
|CONTROLLED_DROP_RENT_FAIRNESS|57|
|CONTROLLED_DROP_SPACE|50|

Controlled Top10 membership is invariant because the same ten-item shortlist is retained; this is not proof a criterion is irrelevant. Normalized four-criterion score meanings differ from five-criterion scores.

Executed 480 ablation and 1080 robustness records. All operators were frozen; no tuning or human-grounded effectiveness metrics.

Remaining: review raw readiness gaps or explicitly freeze a valid-record preflight contract; freeze methods/ties/QC/analysis and measurement limits; separately authorize held-out computation. Production fixes and final supervisor documents are not authorized by this stage.
