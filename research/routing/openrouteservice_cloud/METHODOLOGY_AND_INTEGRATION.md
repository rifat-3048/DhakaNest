# ORS cloud acquisition amendment and integration assessment

DRAFT - SUPERVISOR / INSTITUTIONAL APPROVAL PENDING. User authorizes acquisition,
not scientific approval, production changes or automatic hypothesis reactivation.

## Provider change

The registered source was OSRM driving. This overlay is openrouteservice Matrix,
driving-car, over OSM roads. Original driving-profile key derivations and original
coordinates/mappings are retained as identifiers, with provider_profile separately
recorded. They are not rehashed as a different benchmark or reported as OSRM data.
Cloud modeled durations are not experienced traffic observations. Synthetic
coordinates are not verified rental-property addresses.

Official service migration changes the credential destination to
https://api.heigit.org/openrouteservice/v2/matrix/driving-car. The official team
announcement is recorded in official_evidence.json. The legacy URL is deprecated;
there is no legacy-host fallback, credential-in-URL, redirect following or key
rotation. Public plan pages are temporarily inaccessible directly; indexed
official-domain copies publish 500 requests/day, 40/minute and 3500 cells/request.
Those defaults are NOT this account's verified remaining allowance. Live response
quota headers/errors and a stricter serial local allowance govern execution.

## Acquisition semantics

Requests specify longitude/latitude, both metrics, units=m and explicit zero-based
source/destination index lists, never all-to-all. Original destination ordering
and numerical precision are retained. A four-cell smoke precedes a ten-origin x
twelve-destination validation. Those 120 validation cells are part of the final
overlay; their origins are excluded from bulk. The smoke is extra probe evidence,
not four duplicate rows in the final 30000-key overlay. Live numerical equality
is not assumed across calls. Parsing/identity reproduction is deterministic.

Engine metadata and response provenance are retained. A changed engine/graph
fingerprint stops acquisition for review. A graph build timestamp is not claimed
to be an independently verified OSM extract date. Unknown metadata stays unknown.
Null cells are provider no-route candidates, not physical impossibility. Snap
failures, zero metrics and offsets over 150m need research review. Limited 1x1
checks can investigate up to three unresolved cells without silently substituting
them into primary results. No numerical values are invented or imputed.

## What can be reused after approval

Existing structural/budget/amenity hard filters, original destination identities,
destination priorities and existing KNN property features can be reused without
changing their production definitions. A provider-specific research adapter must
translate verified SUCCESS distances/durations, preserving all unknown states.
Do not forge OSRM Table responses to pass the old fixture validator.

Maximum-commute eligibility and destination-access scores must be regenerated in
a NEW provider-bound research overlay from verified complete ORS cells. Unknown,
provider-null and large-offset cases cannot be silently treated as satisfied
commutes. Compare candidate survival and empty results before any KNN shortlist.
Apply the unchanged five-criterion WSM v4 only after that input contract passes.
The original stored rent-fairness rule remains unchanged; model uncertainty and
calibration limitations do not disappear when routes become available. Recheck
rent-plus-travel informational spending separately from rent-only Budget scoring.

Provider speed/access/turn/road selection/snapping rules can change durations,
candidate survival, Location scoring, transport displays and final ranks. Confirm
the Matrix path objective and the distance/duration contract before assuming exact
OSRM equivalence. All route-aware comparisons must use one approved provider/
snapshot and the same candidate policy. No claim that routing from a cloud service
validates observed traffic or that API success proves genuine rental suitability.

## Research protocol and annotation consequences

Original RQ1/H1 full-framework, RQ2/H2 destination contributions and route-aware
component/robustness comparisons need a documented ORS provider amendment and
fresh validation before execution. RQ3/H3 remains a separately approved user-study
design; acquiring matrices does not complete it. Rebuild commute-feasible pools
and independent assessor information only after provider/graph/snap acceptance.
Route-complete status is not a human relevance label.

Keep the original OSRM 30k missing records, all failed routing evidence, and the
separately completed non-commute protocol/prehuman package unchanged. No merging,
historical snapshot rewrite, production configuration change, automatic scoring
run, model retraining or human assessment is authorized by this acquisition code.
Final acquisition counts and actual provider metadata are in acquisition_report.json.
