# ORS QC resolution supplement v1

DRAFT - SUPERVISOR APPROVAL PENDING. No institutional or scientific approval.

## Evidence and policy alternatives

Preserve all 30,000 ORS results and all historical quality overlays. Reconcile
missing destination metadata, long source snaps and coincident road-zero routes
using exact physical keys, not a sum of overlapping issue counts. No new routing
API requests or local map processing are needed.

Policy A reproduces the prior 150 m conservative draft exactly. Policy B permits
independently calibrated, small coordinate-to-snap separation to resolve absent
offset metadata with an explicit caveat; it does not populate an ORS offset.
The inherited 150 m long-snap screen and zero-route review remain. B is the
recommended PROPOSAL based on metadata evidence, not candidate/ranking gains.

Scenarios C at 100, 200 and 250 m are fixed sensitivity bounds, not a threshold
optimization exercise. The 100/200 m alternatives bracket the inherited threshold
by 50 m; 250 m is an outer permissive boundary. Spatial displacement alone cannot
prove road access. These thresholds are not calibrated property-geocoding accuracy
or approved access distances. No scenario becomes approved by yielding more homes.

Scenario Z accepts a coincident-endpoint zero as a modeled ROAD zero with a caveat,
for development sensitivity only. Original points may differ; no door-to-road
time or distance is measured. B keeps such cases under independent review.
No raw zero is replaced, no extra access time is fabricated, and no route-null or
unknown quality becomes a default feasible or infeasible result.

All scenarios use unchanged commute hard limits, destination preferences,
pre-KNN survivor-based min-max accessibility, property cosine features/K=10 and
five-criterion WSM v4. Rent-only Budget and advisory spending remain unchanged;
stored model assessments are read, not regenerated. Larger survivor sets can
change min-max Location scores for unchanged properties. Descriptive rank/Top-10
overlap is engineering sensitivity, not relevance, prediction accuracy or superiority.
Apply the existing v1.1 ID-tie correction to KNN-only comparisons. Full reference
retains production stable-input/similarity ties. No held-out ranks are generated.

## Annotation scope and budget proposal

Select two profiles per original family using fixed seed-42 SHA256 ordering of
input IDs, before sensitivity outcomes: six development profiles and fourteen
held-out profiles. Do not replace sparse or empty cases with more favorable ones.
For development under proposed B retain the complete union of Top-10 from all
eight current engineering conditions, then add up to four random eligible and
two resolved original hard negatives. Deduplicate the SAME tenant/property pair
across methods, never across distinct tenant contexts. No labels are assigned.

This is a deliberately smaller family-balanced SUBSTUDY, not equivalent to all
200 profiles. The fourteen held-out IDs are an input-only proposal; their ranks
and pools stay sealed. Exact held-out workload is unknown. An upper bound is
86 pairs/profile (8x10+4+2), before deduplication and without extra pilot/repeats.
The eight conditions do not cover every registered ablation. A single random
trial cannot establish the registered 1000-trial inventory-random baseline.
Any lower-budget fixed-random or controlled-pool redesign needs separate approval;
controlled-pool results cannot imply end-to-end whole-inventory equivalence.
For every retained method/profile, preserve all Top-10 nominations or explicitly
defer that method, never silently cap its candidates or label unjudged items zero.

## Supervisor checklist and next stage

- [ ] Accept/reject B's derived-coordinate metadata resolution with caveats.
- [ ] Approve actual primary long-snap and modeled-zero policies, and document why.
- [ ] Approve ORS provider amendment and modeled-time/synthetic-property limits.
- [ ] Accept conditional normalization/candidate uncertainty and sparse strata.
- [ ] Freeze study scope, panel, random-baseline treatment, ties, metrics and
      exclusions without held-out outcome-based policy selection.
- [ ] Approve full versus smaller family-balanced annotation design and workload.
- [ ] Authorize held-out technical preparation explicitly in a NEW frozen version
      after those decisions. No existing held-out ranking lock is removed here.
- [ ] Complete institutional ethics/consent/retention requirements, assessor
      training and independent pilot before finalizing a collection pool.

Remaining authorized QC investigation can be technically complete while overall
pre-human readiness remains PARTIAL. No automated approval, human assessment,
held-out evaluation, significance test or confirmatory conclusion occurs here.
