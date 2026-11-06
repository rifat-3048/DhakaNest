# ORS acquisition: final research-readiness review

Acquisition verdict: PASS. Research-protocol acceptance: PENDING.

The separate `ors_commute_acquisition_v2` overlay contains 30,000 successful
provider-supplied driving-car distance/duration pairs. Offline verification in
`ors_commute_verification_v2` reconstructs every exported row from the saved
HTTP-200 response and verifies original key derivations, direction, precision,
file order, logical mappings, source hashes and historical checksums.

## Actual provenance and resource use

- Provider: openrouteservice, not OSRM.
- Endpoint: https://api.heigit.org/openrouteservice/v2/matrix/driving-car.
- Engine: 9.10.0; build: 2026-08-13T11:53:14Z.
- Graph: 2026-09-21T10:31:27Z; provider-reported OSM: 2026-09-13T23:59:59Z.
- Graph fingerprint: 3ac2677a79f88dd0e11ed7d787b908df85251998efb11800123f02eb495f5373.
- 27 HTTP-200 requests: four smoke cells, 120 validation cells, 29,880 bulk cells.
- 30,004 returned cells include four extra smoke probes, not duplicate final rows.
- Last live daily quota: 473 remaining of 500. Minute entitlement was not exposed;
  published 40/minute was not independently verified for this account. Local
  requests were serial with minimum 2.1-second spacing. No billing was enabled.
- A prior sandbox connection failure is preserved in v1. It received no response;
  receipt/quota consumption is unknown. Across v1/v2, 28 attempts were reserved,
  with 27 confirmed successful HTTP responses. Do not present 28 as billed usage.
- Acquisition elapsed: 69.188 seconds, excluding implementation/tests/verification.
- Acquisition peak process working memory: 149,118,976 bytes (142.21 MiB).

## Acceptance issues, not missing measurements

All final measurements are genuine provider outputs; none was imputed. That does
not imply all synthetic property locations are suitable for scientific use.

1. Nineteen of 2,500 origins have provider-reported snap offsets above 150 m,
   affecting 228 pairs. Maximum origin offset is 203.07 m. No reported offset
   exceeds 350 m. The 150 m threshold is a review trigger, not an approved filter.
2. Eleven destination offsets are reported; one is absent. Maximum reported
   destination offset is 20.31 m. The missing offset is UNKNOWN, not zero.
3. Eight pairs have provider-returned distance and duration of zero. A separate
   read-only inspection confirms all eight have identical source/destination
   snapped coordinates [90.423034, 23.765885], although the original coordinates
   differ. Source snap offsets are 16.49-67.61 m; destination offset is 19.2 m.
   These are not fabricated zeros or proof of zero door-to-door travel time.
4. Durations are modeled driving estimates, not observed Dhaka traffic. Snapping
   does not account for door-to-road access. Synthetic rentals remain synthetic;
   acquisition does not establish real rental-market or human-relevance evidence.

Approve a documented snap/zero/unknown-offset policy before ranking. Preserve
these primary measurements regardless of any later research eligibility policy.
No additional live requests were made for the offline review.

## Tests and preservation

Final rerun: 24 acquisition mock tests, 20 research regression tests and 75 backend
recommendation regression tests, all passing (119 total). Saved suite logs and
the final verification report are in `ors_commute_verification_v2`.

Both sealed acquisition manifests verify: v1 has 15 members, v2 has 97 members.
All nine acquisition source files match the hashes frozen before live execution.
All 834 protected historical/source/model/non-commute package files match their
expected hashes. No tracked production file changed. The API key remains ignored
and untracked; credential scans found no key in acquisition source/output evidence.

The first final-verification attempt stopped only because its summary assumed
every snap node had a reported offset. Its passing test logs remain in
`ors_commute_verification_v1`; corrected verification is separately versioned v2.
Neither the acquisition measurements nor their source configuration was modified.

## Exact next stage: approval, then a new research overlay

1. Obtain responsible-human approval for the draft ORS provider amendment and the
   explicit snap/zero/missing-offset policy. Original OSRM claims stay deferred.
2. Implement a NEW ORS-aware fixture/input contract; do not forge OSRM responses,
   mutate the frozen benchmark, or replace the independent non-commute package.
3. Revalidate maximum-commute feasibility, multi-destination priorities/access,
   candidate survival and empty-candidate cases using this fixed provider graph.
4. Compare all methods using the same approved matrix and eligibility policy;
   preserve KNN definitions, five-criterion WSM v4 and stored rent-fairness rules.
   Keep rent-only Budget scoring separate from informational rent-plus-travel spend.
5. Rebuild route-aware annotation pools only after eligibility validation. Use
   independent assessors rather than turning routing/scoring outputs into labels.
6. Reactivate route-dependent hypotheses only through the amended protocol. No
   human assessment, production integration or automatic re-ranking was executed.

Detailed methodology: `research/routing/openrouteservice_cloud/METHODOLOGY_AND_INTEGRATION.md`.
