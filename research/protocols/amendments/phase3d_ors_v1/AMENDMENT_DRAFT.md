# ORS provider and conservative quality overlay v1

DRAFT - SUPERVISOR APPROVAL PENDING. Acquisition and engineering authorization
are not institutional, ethics, exclusion-policy or confirmatory approval.

## Reason and scope

Earlier OSRM native/cloud and local-map attempts did not yield the registered
complete routing benchmark within laptop resources. A separate cloud acquisition
now supplies genuine ORS driving-car estimates for the original 30,000 pairs.
Historical OSRM missing records and the non-commute package remain unchanged.
Synthetic rental coordinates and area anchors have not become real properties
or verified institution locations merely because their roads are routable.

## Provider semantics and evidence

ORS Matrix engine 9.10.0 reports graph 2026-09-21T10:31:27Z and OSM date
2026-09-13T23:59:59Z. Those dates are provider assertions, not an independent road
survey. The saved profile is driving-car; distance units are metres and duration
units seconds. Explicit indexed sources precede destination indices; all trips
are listing-to-destination. No reverse commute or round-trip time is measured.

Both services calculate directed road-network estimates, but ORS and OSRM have
different engine implementations, graph builds, speed/access/turn policies and
snapping. Their path objectives, defaults and graph data must not be assumed
identical. No cross-provider equality or actual Dhaka traffic calibration has
been established. Provider defaults were used; no traffic, departure-time,
vehicle-specific restrictions or doorstep access were supplied. Missing those
parameters is not evidence that real-world restrictions or congestion do not
exist. Matrix responses supply no full path geometry for inspection here.

Documentation supporting the transport contract:
- https://giscience.github.io/openrouteservice/api-reference/endpoints/matrix/
- https://github.com/Project-OSRM/osrm-backend/blob/v5.27.1/docs/http.md

The current ORS documentation may describe a newer release than this captured
engine. Saved request/response/version evidence takes precedence for this overlay.
Distance and duration describe provider routes, not independent shortest-distance
and shortest-time observations. No secondary routing provider is queried.

## Prospective draft quality policy

The 150 m threshold was already an acquisition review trigger, before candidate
outcomes were inspected. It is a conservative engineering screen, NOT an
empirically optimized boundary or an approved scientific exclusion. Freeze the
policy and its hash before deriving per-profile feasibility. No threshold search
or selection using held-out outcomes is authorized.

Valid SUCCESS pairs with reported offsets at most 150 m and positive metrics are
ACCEPTED under this draft. Offsets above 150 m, missing offsets, or zero metrics
are REVIEW_REQUIRED. A missing offset with valid snapped coordinates is absent
metadata, not a failed snap. Keep its value unknown; do not invent an offset.
Zero distance/time at coincident provider endpoints may be a legitimate modeled
road zero, but does not establish zero door-to-door travel: retain and review it.
No primary exclusion is approved. No raw value is edited or imputed.

A candidate with any required uncertain route remains uncertain, not feasible
or infeasible. Known violations among its other accepted routes are recorded
separately. A candidate with all routes resolved passes only if every specified
maximum is satisfied, using unrounded seconds. Candidates outside non-route hard
eligibility are separately marked NON_ROUTE_INELIGIBLE, not commute failures.

The resolved-subset engineering run may omit uncertain candidates for computation
but must retain their IDs, reasons and lineage. It is not the full primary sample.
Threshold alternatives and accepting absent-offset metadata need prospective
justification and approval; do not choose them based on preferred rankings.

## Unchanged scoring and explicit consequences

Reuse production non-route hard filters, every-destination commute limits, and
per-destination duration min-max normalization across resolved commute survivors
BEFORE KNN. A constant duration range scores one, as in the existing function.
Average destination scores by the tenant's original importance values. Removing
uncertain candidates changes those ranges: scores are conditional on the draft
quality subset, and must not be advertised as unchanged full-universe scores.

Reuse production property-feature cosine KNN at K=10 and five-criterion WSM v4.
Location, Budget, Space, Amenities and Rent Fairness retain existing semantics.
Budget uses advertised rent only. Stored XGBoost assessments are reused without
inference or recalibration. The existing symmetric fairness formula's treatment
of underpricing and model uncertainty is unchanged and remains a limitation.
Travel spending is advisory, not a sixth criterion or Location adjustment.

The full reference keeps production similarity/stable-input ties; comparator
baselines use ID ties as registered. ORS method names must remain distinct from
NR/non-commute names. Development-only comparator/ablation runs are engineering
checks; random trial 0 is not a substitute for registered 1000-trial evaluation.

## Research and approval gates

RQ1/H1 full-framework and RQ2/H2 destination contributions, route-aware ablations
and robustness comparisons require the provider and quality-policy amendment.
No effectiveness, relevance, significance or method superiority is inferred here.
RQ3/H3 usefulness still requires independent user-study approval and real human
data. Neither route success nor WSM is a relevance label.

Original family partitions are immutable. Development runs may validate algorithms.
Held-out feasibility counts are mechanical readiness evidence only: final held-out
rankings stay locked until methods, metrics and exclusions are frozen and approved.
No held-out tuning or sensitivity search. The original 4,800 provisional annotation
pairs are audited, never relabeled or overwritten. A new draft development-only
blinded export can supplement nominations; no final annotation pool is frozen.

Before confirmatory use obtain: supervisor/provider amendment approval; a justified
snap/zero/unknown policy; accepted candidate coverage/normalization implications;
frozen comparison methods, ties, metrics, exclusions and statistical plan; approved
annotation candidate pooling and workload; ethics/consent/retention approval and
an independent-assessor pilot. Preserve the separate non-commute study unchanged.

Live graph replication is not guaranteed after provider updates. Reproducibility
here means replaying the saved, checksummed snapshot with frozen code and inputs.
