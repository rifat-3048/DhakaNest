# Policy B recommendation for supervisor review

DRAFT - NOT APPROVED. All 30,000 original routes remain unchanged.

Proposed classification: 27,283 ACCEPTED, 2,481 ACCEPTED_WITH_CAVEAT, 236 REVIEW_REQUIRED.
The original uncertainty partition is 2,481 missing-only + 209 long-only + 19 overlap + eight zeros.
The 19 overlap cases still have long-snap review after missing-offset resolution; no double counting.

Destination-03 has valid snap coordinates. Independent WGS84 coordinate separation is
0.032524423882 m, not the absent ORS offset. Eleven known destination offsets differ
by at most 0.071410586 m. Independent geodesic ODE checks pass; no provider field is
filled. Policy B retains a separate derived quantity and caveat, with a 1 m guard.

The remaining 236 are 228 pairs from 19 long-snapped origins plus eight road-zero
pairs. Long reported offsets are 152.81-203.07 m, median176.93 m. Synthetic point
access cannot be verified from a snap alone. Zero endpoints share a road snap but
original points differ by16.83-48.23 m; do not invent nonzero travel or assume zero
doorstep travel. Unknown required-route quality stays UNKNOWN, not a commute failure.

| QC scenario | Accepted/caveated routes | Review routes | Dev feasible pairs | Dev uncertain pairs | Dev zero-verified profiles |
|---|---:|---:|---:|---:|---:|
| A_CONSERVATIVE | 27,283 | 2,717 | 23,848 | 4,921 | 10 |
| B_METADATA_AWARE | 29,764 | 236 | 28,545 | 223 | 0 |
| C_RELAXED_200 | 29,968 | 32 | 28,713 | 27 | 0 |
| C_RELAXED_250 | 29,992 | 8 | 28,725 | 15 | 0 |
| C_STRICT_100 | 29,440 | 560 | 28,194 | 615 | 0 |
| Z_MODELED_ZERO | 29,772 | 228 | 28,558 | 208 | 0 |

Policy B has 28,545 verified development candidate pairs, 223 uncertain pairs in44
profiles, median424 verified candidates and no zero-verified profiles. Changing QC
can alter survivor-based Location normalization; scenarios are not effectiveness
results. Relative to B, 100 m changes12 hybrid Top10 outputs; 200/250 m change4;
zero acceptance changes2633 Location scores without changing hybrid Top10 outputs.

Recommend B because the missing-metadata evidence is independently validated while
retaining inherited150 m and zero-review conservatism, NOT because of better ranks.
Approval must cover provider change, caveats, long/zero treatment, uncertainty,
synthetic locations and conditional Location normalization. No held-out policy
outcomes or human relevance were used. Raw/model/production files remain immutable.
