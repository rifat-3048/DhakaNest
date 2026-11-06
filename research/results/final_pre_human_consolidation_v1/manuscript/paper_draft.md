# DhakaNest: A Reproducible ORS-Backed Rental Recommendation Benchmark and Pre-Human Evaluation Protocol

**Pre-human working manuscript v1. Supervisor/ethics approval pending.**
**Human relevance, agreement, effectiveness, significance and final scientific conclusions: PENDING.**

## Abstract

DhakaNest combines mandatory rental eligibility, destination-aware road estimates,
property-feature cosine KNN and five-criterion WSM v4. We prepare a reproducible
evaluation using 2,500 academic synthetic dwellings, 200 synthetic tenant scenarios
and 12 destination anchors. A separately versioned openrouteservice driving-car
acquisition produced 30,000 verified physical/logical route pairs in 27 successful
requests. A conservative quality screen marked 2,717 pairs for review. Independent
WGS84 coordinate analysis supports proposed caveated acceptance of 2,481 missing-
offset-only pairs; 236 long-snap/zero cases remain under proposed Policy B. Six
development-only QC alternatives characterize algorithm sensitivity without human
relevance evidence. We propose independent ordinal judgments and family-aware
comparisons, while preserving all original partitions and historical artifacts.
This is computational preparation, not proof of recommendation superiority.

## 1. Motivation and contribution

Rental suitability combines hard requirements and subjective trade-offs. The
technical contribution here is a traceable benchmark and evaluation contract,
not a claim that combining established algorithms is novel or automatically
useful. XGBoost is an established boosting system [P14]; frozen predictions do not
establish current Dhaka market calibration. Candidate-set design can affect
evaluation [P25], and structured observations require attention to dependence
[P27]. Those principles motivate separate engineering, provider and human-evidence
layers. No human relevance labels are inferred from WSM, KNN or rent predictions.

## 2. Questions and prospective hypotheses

ORS_RQ1 proposes comparing independent judged-pool NDCG@10 of the full hybrid with
area-first, filter, ID-tie KNN-only and WSM-only controls. Each null is a non-positive
family-weighted mean paired difference; no contrast is presumed to succeed.
ORS_RQ2 concerns original versus equal destination importance, not the entire
original destination-awareness hypothesis. ORS_RQ3 concerns removal of stored
Rent Fairness on a common shortlist. ORS_RQ4 characterizes development QC
sensitivity descriptively. All relevance hypotheses remain untested.

The original workflow user study, full no-destination/no-commute contrasts,
remaining component ablations and broad real-market claims are deferred. The
prospective JSON specification names the exact mapping to original questions,
including proposed changes requiring approval. Existing NR hypotheses remain
part of a separate four-criterion non-commute experiment.

## 3. Data, lineage and partitions

The fixed inventory contains synthetic reconstructed demonstration listings, not
verified live market properties. Tenant profiles are synthetic coverage scenarios;
destination anchors are not verified private addresses or institution entrances.
Original coordinates, destination ordering and physical/logical key derivations
are preserved. Stored rent assessments remain frozen; no training, inference,
production database access or synthetic entity regeneration is performed here.

Sixty profiles in three original families are development; 140 profiles in seven
different families are held out. Property inventory is shared across splits, so
the design evaluates unseen scenario families, not unseen properties. No final
ORS held-out ranking has been generated. Earlier authorized NR held-out preparation
exists separately and cannot unlock this ORS study or supply interchangeable labels.

## 4. Routing acquisition and provenance

The registered routing source was OSRM. Resource-limited earlier attempts remain
historically incomplete; the new source is ORS, not OSRM-equivalent evidence.
The verified endpoint is api.heigit.org/openrouteservice/v2/matrix/driving-car.
Saved provider metadata identifies engine 9.10.0, build 2026-08-13T11:53:14Z,
graph 2026-09-21T10:31:27Z and provider-reported OSM date 2026-09-13T23:59:59Z.
Cloud snapshots may later change; reproducibility uses saved checksummed responses.

Requests used longitude/latitude arrays, explicit source/destination indices,
metres and seconds [ORS]. Four smoke cells preceded 120 validation cells and
29,880 bulk cells. The final 30,000-row overlay excludes extra smoke duplicates.
There were 27 successful HTTP requests and 30,004 returned cells including probes.
Live acquisition took 69.188 seconds and peaked at 142.21 MiB in its recorded
process; this is environment-specific engineering evidence, not an algorithm-speed
claim. A previous network-blocked attempt is preserved, with receipt unknown.
No additional routing calls occurred during QC or consolidation.

Independent scalar replay verifies all physical/logical identities, direction,
units, finite nonnegative metrics and saved-response/export consistency. These are
modeled car-route estimates, not observed traffic, reverse trips or door-to-road
travel. ORS and OSRM may differ in graph, speed/access rules, paths and snapping.

## 5. Quality-control investigation

The 2,717 uncertain pairs partition exactly into 2,481 missing-offset-only,
209 long-snap-only, 19 overlapping missing-offset/long-snap pairs and eight
provider-confirmed zero routes. No disjointness is assumed when counting issues.
Nineteen origin offsets exceed 150 m (228 pairs); reported offsets range
152.81-203.07 m, median 176.93 m. Their synthetic source-point access is uncertain,
not a demonstrated provider calculation failure.

Destination-03 retains valid snapped coordinates but lacks the ORS offset field.
An independent WGS84 inverse calculation gives 0.0325244 m coordinate separation.
All 11 known destination offsets agree within 0.071411 m; an independent local
ellipsoid-geodesic ODE check also passes. Vincenty's inverse method [VINCENTY]
and its independent validation do not fabricate the absent provider offset or
measure a route. The proposed metadata-aware policy records a separate derived
quantity, a 1 m rounding guard and explicit caveat. It is not automatically approved.

The eight returned road-zero pairs have coincident snapped endpoints but distinct
original endpoints separated by 16.83-48.23 m. Raw zeros remain unchanged. They may
be legitimate modeled road zeros without establishing zero doorstep travel. Policy
B keeps them under review. Its 29,764 accepted-or-caveated pairs comprise 27,283
accepted plus 2,481 caveated; 228 long-snap and eight zero pairs remain unresolved.

## 6. Unchanged recommendation architecture

Non-route eligibility uses approved/available state, budget flexibility, canonical
dwelling needs, move-in date and must-have amenities. Any required uncertain route
makes commute feasibility unknown, not automatically infeasible or feasible. For
resolved candidates every supplied maximum is applied to unrounded seconds.

Location uses per-destination duration min-max normalization over resolved commute
survivors before KNN; equal min/max scores one. Original destination importance
weights combine the normalized scores. QC changes can alter this normalization
universe even when a particular property's route is unchanged.

Production property features/scales and cosine KNN at K=10 are reused read-only.
Five-criterion WSM combines Location, Budget, Space, Amenities and Rent Fairness
with original normalized priorities. Budget is clamp(1-rent/max_budget,0,1), using
rent only; flexibility changes eligibility. Travel spending is advisory. Frozen
Rent Fairness remains clamp(1-abs(difference_percent)/30,0,1); its symmetric
underpricing treatment and lack of uncertainty calibration remain limitations.

Full-reference ties retain production score/similarity/stable-input rules. The
KNN-only comparator uses exact distance then ID; the sealed v1.1 correction is
authoritative. Its shortlist boundary can differ from the full reference. Thus
an end-to-end comparison must not be called a pure WSM-reranking experiment; that
requires a separately approved matched-shortlist control.

## 7. Completed development-only computational findings

| QC scenario | Accepted/caveated routes | Review routes | Dev feasible pairs | Dev uncertain pairs | Dev zero-verified profiles |
|---|---:|---:|---:|---:|---:|
| A_CONSERVATIVE | 27,283 | 2,717 | 23,848 | 4,921 | 10 |
| B_METADATA_AWARE | 29,764 | 236 | 28,545 | 223 | 0 |
| C_RELAXED_200 | 29,968 | 32 | 28,713 | 27 | 0 |
| C_RELAXED_250 | 29,992 | 8 | 28,725 | 15 | 0 |
| C_STRICT_100 | 29,440 | 560 | 28,194 | 615 | 0 |
| Z_MODELED_ZERO | 29,772 | 228 | 28,558 | 208 | 0 |

Counts describe accepted-or-caveated route inputs and development profile/listing
pairs, not independent human observations. Policy B raises median verified
candidates from 277 to 424 and resolves ten previously all-uncertain development
profiles to nonempty verified subsets. It still has 223 uncertain candidate pairs
across 44 development profiles. No held-out sensitivity outcomes were computed.

Relative to B, the 100 m scenario changes full-hybrid Top-10 outputs for 12 profiles;
200/250 m change four. Accepting modeled zeros changes 2,633 common Location scores
but not those full-hybrid Top-10 outputs. These are descriptive input/output
sensitivities, not NDCG, utility, quality improvement or significance evidence.
The QC investigation recorded 243 passing technical tests, 363.859 seconds and
375.48 MiB peak process memory. Consolidation has its own recorded test/runtime
evidence; no computational result is substituted for assessor ground truth.

## 8. Proposed independent annotation and scope

| Option | Profiles Dev/Held-out | Exact dev pairs / initial judgments | Held-out pairs | Total initial judgments |
|---|---:|---:|---|---|
| A_FULL_200_CURRENT_PANEL | 60/140 | 3,220 / 9,660 | H unknown, at most 12,040 | 9660 + 3*H; at most 45,780 |
| B_BALANCED_20_CURRENT_PANEL | 6/14 | 318 / 954 | H unknown, at most 1,204 | 954 + 3*H; at most 4,566 |
| C_PILOT_10_CURRENT_PANEL | 3/7 | 161 / 483 | H unknown, at most 602 | 483 + 3*H; at most 2,289 |

Option B is recommended for a smaller explicitly named substudy, not because its
results are favorable. Input-only hash sampling chooses two profiles per family
(six development, fourteen held-out) before policy outcomes. All Top-10 nominations
for its declared panel are retained and deduplicated within tenant/property,
followed by up to four eligible random and two resolved hard-negative items.
Different tenant contexts are never merged to save labels. Exact held-out pool
sizes are unknown while ranking is locked; quoted bounds are not constructed pools.

Three independent assessors would judge holistic suitability on 0-3 with rationales.
Methods, ranks, KNN similarity, WSM components and final scores are hidden. Training,
consent, timing, repeats and exclusion rules require approval and a development
pilot. Planning overhead is 5% repeats and 10% pairs needing one extra adjudicator;
these are unmeasured budgeting assumptions. Ordinal Krippendorff alpha precedes
adjudication; median/approved blinded review retains original judgments. No labels,
agreement values or human timing observations exist in this package.

The eight current engineering conditions do not cover all original ablations or
1000 inventory-random trials. A controlled-judged-pool random comparison would be
a separately approved estimand, not equivalent to whole-inventory evaluation.
Original NR annotation proposals (12,818 pairs, 38,454 initial judgments) remain
separate, preserved and unapproved, not combined with these ORS counts.

## 9. Prospective metrics and family-aware analysis

Primary NDCG@10 uses gains 2^label-1 and log2(rank+1) discount, with ideal ranking
over the complete judged common pool. Secondary NDCG@5, fixed-K precision, judged-
pool recall/MAP, coverage, empty-result and commute-satisfaction measures are
prespecified. Missing returned judgments cannot become relevance zero. Undefined
zero-relevant cases and all denominators must be disclosed. These are pool-relative
metrics, not whole-inventory recall, consistent with candidate-sampling concerns
[P25]. No metric is computed without genuine independent judgments.

A PROPOSED amendment uses equally weighted family means of within-family paired
profile differences, alongside descriptive profile-macro estimates. Seven held-out
families, not 14 or 140 profiles, define dependence blocks. Structured-data
validation motivates respecting such grouping [P27], but does not guarantee valid
inference here. If exchangeability is approved, exact 2^7 family-level sign flips
and Holm adjustment within declared contrast families may be used. Paired family-
block bootstrap intervals with 10,000 seed-42 resamples remain fragile with seven
groups; descriptive reporting may be more defensible. No power is established.
This proposal changes the original profile-IID analysis and needs explicit approval.

## 10. Reproducibility and threats to validity

The master manifest records authoritative and superseded scopes, original raw
dataset lineage, provider/QC versions and separate NR preparation. Commands,
source hashes, dependency versions, test logs, output inventories and historical
checks are packaged. Consolidation reads existing development results; it does
not rerun rankings, routing, model inference or production services.

Threats include synthetic locations/rents/preferences, unverified destination
anchors, road snapping without access paths, modeled times without traffic,
provider graph changes, shared inventory across partitions, candidate-dependent
normalization/features, stored-model bias, pooled judgments, limited family counts
and unmeasured annotation burden. No claim extends to real rental-market demand,
experienced travel, city-wide preference distributions or unseen properties.

## 11. Human results and final scientific conclusion

**PENDING:** consented judgments, pilot timing/comprehension, agreement, adjudication,
judged ranking metrics, paired effects, intervals, adjusted tests and user-study
outcomes. Tables for these findings must remain unfilled until real data are locked.
Completed engineering evidence supports reproducible preparation, not a conclusion
that the hybrid is superior, fair, useful or equivalent to an OSRM-backed method.

## References and citation provenance

- [P14] Tianqi Chen, Carlos Guestrin. 2016. XGBoost: A Scalable Tree Boosting System. https://doi.org/10.1145/2939672.2939785
- [P25] Ngozi Ihemelandu, Michael D. Ekstrand. 2023. Candidate Set Sampling for Evaluating Top-N Recommendation. https://doi.org/10.1109/WI-IAT59888.2023.00018
- [P27] David R. Roberts et al.. 2017. Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. https://doi.org/10.1111/ecog.02881
- [ORS] openrouteservice, Matrix endpoint documentation. https://giscience.github.io/openrouteservice/api-reference/endpoints/matrix/ (transport contract; saved engine/version takes precedence).
- [VINCENTY] T. Vincenty. 1975. Direct and inverse solutions of geodesics on the ellipsoid with application of nested equations. Survey Review 23(176), 88-93. NOAA-hosted paper: https://geodesy.noaa.gov/PUBS_LIB/inverse.pdf

Registry entries and previously examined evidence are preserved; fresh metadata
checks and claim-to-source mappings are in manuscript/citation_provenance.json.
Metadata verification is not claimed as a new systematic review or replication.
