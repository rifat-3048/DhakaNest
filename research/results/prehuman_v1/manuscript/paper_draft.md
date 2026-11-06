# A Constraint-Aware Hybrid Rental Recommender: Synthetic Non-Commute Benchmark and Independent-Assessment Protocol

**Working paper, pre-human draft. Supervisor/ethics approval pending.**
**Effectiveness and final scientific conclusion: PENDING REAL HUMAN ASSESSMENT.**

## Abstract

We describe a reproducible evaluation framework for rental dwelling suitability
that separates mandatory eligibility, property-feature candidate generation and
multi-criteria ordering. The framework combines a cosine-neighbor shortlist with
four unchanged production scoring components: advertised-rent affordability,
space, optional amenities and stored model-based rent reasonableness. It is a
research-only non-commute variant, not the original five-criterion destination-
aware production method. We characterize 2,500 academic synthetic homes and 200
synthetic tenant scenarios, preserve a scenario-family split and prepare blinded
independent judgments. Completed computational evidence includes 31/31
prespecified rule cases and deterministic diagnostics on 60 development
profiles. No genuine human relevance labels, recommendation-effectiveness scores,
agreement estimates or superiority claims are reported. Commute-aware evaluation
is deferred. The planned assessment and gated analysis remain approval-dependent.

## 1. Introduction and motivation

Rental discovery requires reconciling hard constraints with competing soft
preferences. Satisfying budget and room requirements is not sufficient evidence
that an ordering is useful to a person. DhakaNest provides an opportunity to
separate these engineering and evaluative questions in an explicit tenant-request
setting. Its original objective includes commuting to important destinations.
That objective remains scientifically untested here because no genuine route
matrix was acquired within the available laptop resources.

The present work narrows the estimand to dwelling suitability without commuting.
It does not estimate demand, market availability, experienced travel time or the
accuracy of model-predicted rents in today's rental market. The contribution is a
transparent artifact and controlled evaluation design rather than a claim that
combining known algorithms constitutes a new recommendation paradigm.

## 2. Related work

Real-estate recommenders span content, preference and interaction-based approaches
[P02]. Hybrid methods are well established, so each component needs a meaningful
comparison rather than presumed benefit [P13]. XGBoost supplies a known prediction
family [P14]; its use for stored rent reasonableness does not turn model output
into independent relevance truth or guarantee calibrated market estimates.

Baseline strength and evaluation conventions affect recommender conclusions
[P23]. Candidate-set sampling must be explicit because pooled judgments do not
establish whole-inventory recall [P25]. Hierarchical/spatial dependence cautions
against treating related scenario variants as independent observations [P27].
Benchmark variance also motivates repeated measurements and limited claims [P28].
These citations use the repository's previously reviewed literature registry;
this paper does not assert a new exhaustive review or replication of those papers.

## 3. Questions and falsifiable hypotheses

NR_RQ1 asks whether the non-route hybrid improves mean paired NDCG@10 over the
prespecified filtering, KNN-only and WSM-only controls; the corresponding nulls
are non-positive improvements. NR_RQ2 asks what changes from shortlist selection
and reranking, separating retention/efficiency from relevance. NR_RQ3 asks whether
removing stored rent fairness or soft amenities changes independently judged
ranking quality. Original full-framework, destination-awareness and destination-
first user-study hypotheses are deferred, not answered by this narrower task.
All hypotheses remain untested with human evidence.

## 4. Dataset and scenario construction

The immutable benchmark contains 200 synthetic profiles, ten scenario families,
2,500 academic synthetic homes and twelve original destination anchors. The
30,000 logical/physical route pairs remain unmeasured; no route record is reused
as a measurement. The non-route task excludes destinations and synthetic point
coordinates from judging. Home records are reconstructed demonstration data, not
an export of verified market observations or real people's housing preferences.

Original splits retain 60 development profiles in three families and 140 held-out
profiles in seven families. Properties are a shared fixed inventory across profile
splits: this tests held-out scenario families, NOT unseen-property generalization.
Raw data and historical splits are not changed to repair that limitation after
the fact. Near-duplicate characterization is diagnostic; coarse bins do not prove
that two synthetic records represent the same actual dwelling.

Observed type distribution: {'room': 310, 'apartment': 1490, 'house': 430, 'sublet': 270}.
Observed rent minimum/median/maximum (BDT): [6000.0, 22500.0, 198000.0].
Observed size minimum/median/maximum (sq ft): [350.0, 1162.5, 3315.0].
Exact dwelling-feature duplicate excess: 11.
Coarse near-duplicate groups: 653.
Required-field missingness: {'asking_rent_bdt': 0, 'area_sqft': 0, 'bedrooms': 0, 'bathrooms': 0, 'furnishing_status': 0, 'rent_assessment': 0}.

## 5. Recommendation architecture and eligibility

Every method starts from the same declared non-route eligible inventory or the
same eligible controlled pool. Eligibility covers approved/available status,
finite canonical dwelling facts, budget including explicit flexibility, type,
minimum rooms, explicit size bounds, furnishing, move-in date and must-have
amenities. Household size is descriptive. Preferred size and nice-to-have
amenities are soft, not invented hard exclusions. Coordinate validity is not a
gate in this separately specified non-route task. Malformed scoring inputs stop
execution rather than being silently imputed differently across methods.

## 6. Content features and KNN

The adapter reuses the unchanged production property feature function. Type,
furnishing, structural and canonical amenity blocks are normalized using the
existing construction; structural scales include the tenant target and the
declared candidate set. Cosine brute-neighbor selection uses K=10, stable listing
ID ties and an effective K limited by candidate count. Rent is not a soft KNN
feature. Features/scales are candidate-pool dependent, so inventory and controlled
experiments cannot be mixed as though their input vectors were identical.

## 7. Four-criterion ordering

S_NR = sum(priority_j * component_j) / sum(priority_j), for budget, space,
amenities and rent fairness. No neutral Location value, route object, transport
estimate or KNN similarity is inserted into this weighted sum.

Budget is clamp(1-rent/max_budget,0,1); flexibility affects eligibility, not a
larger ranking denominator. Space averages original room and area components;
preferred-area tolerance remains 40 percent. Amenities use original nice-to-have
coverage, while must-haves stay in eligibility. Stored rent fairness remains
clamp(1-abs(difference_percent)/30,0,1). This symmetric prediction-distance rule
is retained, not claimed to account for uncertainty or establish true fairness.
The underlying scalar definitions are unchanged; removing Location and
renormalizing priorities is a separately named experimental condition.

## 8. Comparisons and ablations

NR_RANDOM_v1 uses seeded permutations; the later judged-pool random reference
averages 1,000 trials per profile. NR_FILTER_v1 orders eligible homes by recency
then ID; absent recency makes it explicitly identifier ordered. NR_KNN_v1 selects
and orders by property similarity. NR_WSM_v1 scores ALL eligible alternatives,
not the hybrid shortlist. NR_HYBRID_v1 reranks KNN's selected ten. NR_AREA_FIRST_v1
uses independently declared neighborhood tiers, budget proximity, recency and ID;
it does not derive neighborhoods from destination access.

No-KNN and no-WSM conditions are aliases of existing comparisons, not inflated
extra baselines. Rent-fairness and amenities ablations retain the same shortlist,
remove only the named criterion and renormalize. Thus reranking at K=10 cannot
change membership or Precision@10 for the KNN/hybrid pair, though NDCG may differ.

## 9. Annotation-independent experiment design

Rule tests use literal expected outcomes specified from the disclosed requirements,
not production outputs as the sole oracle. Development diagnostics cover all 60
development profiles, one warm-up and three measured runs per method, with seeded
rotations of execution order. These are warm in-process costs, excluding database,
frontend, routing, inference and human response time. Ambient Windows memory/CPU
activity limits portability of measured runtimes.

Budget perturbations are fixed at -5/+5 percent and K sensitivity at 5/15 on
development scenarios only. They do not select the deployed parameter. Budget
perturbation changes both eligibility and ranking inputs, not an isolated soft-
budget effect. Score changes, set overlap and ordering changes are computational
facts, not evidence of improved relevance. Held-out preparation creates only
fixed method nominations and controlled artifacts after the configuration lock;
no held-out labels, effectiveness estimates or tuning are inspected.

## 10. Completed computational results

Independent-contract cases: 31/31 passed. This establishes behavior
on those cases, not exhaustive correctness. Development non-route eligible count
minimum/median/maximum: [143, 430.0, 1512].
Mean KNN selection reduction: 0.968577.
Output-repeatability checks: 360 method/profile conditions passed
across their three measured repeats. No effectiveness metric was computed.

|Method|Median measured seconds|Measured profile runs|
|---|---:|---:|
|NR_RANDOM_v1|0.038083|180|
|NR_FILTER_v1|0.038982|180|
|NR_KNN_v1|0.053747|180|
|NR_WSM_v1|0.088527|180|
|NR_HYBRID_v1|0.054542|180|
|NR_AREA_FIRST_v1|0.038908|180|

Component-removal ordering changes: {'NR_NO_RENT_FAIRNESS_v1': 56, 'NR_NO_AMENITIES_v1': 28}.
Prespecified perturbation mean top-ten Jaccard: {'budget:0.95': 0.9878787878787879, 'budget:1.05': 1.0, 'k:5': 0.5, 'k:15': 0.6072594072594072}.
These values do not measure true suitability or prove accuracy/benefit.

## 11. Independent assessment and pool construction

The original 4,800 provisional pairs remain unchanged. Proposed main-study pools
union each profile's original 24 cases with deduplicated nominations from all
six methods and prespecified component conditions. Total proposed pairs:
12818; nominal independent judgments at three per pair:
38454, BEFORE repeats, practice or adjudication. This workload needs
institutional/human feasibility review; it is not an achieved annotation count.
The eligible subset is the controlled effectiveness universe; factual negatives
remain available for rubric/eligibility checks without being auto-labeled zero.

The existing 48-pair usability pilot and 397-pair larger development draft remain
separate and unchanged. Usability pilot outcomes can clarify missing facts,
rubric instructions and burden, not choose a favorable algorithm or tune against
held-out outcomes. A substantive design change requires a documented amendment
and review; final study data cannot be made confirmatory by retroactive freezing.

Assessors see only disclosed dwelling facts, raw requirements and neutral declared
neighborhood preferences, not scores, weights, predictions, ranks, method names,
sampling provenance or coordinates. Their 0-3 holistic judgments are independent
of the recommender's weighted formula. Cannot-judge remains null with a rationale;
missing responses are not zero. At least three independent valid ratings are
proposed per pair. Concealed repeats are separate consistency checks, never extra
independent ratings. Approval must cover repeat disclosure/debrief procedures.

## 12. Ethics, privacy and adjudication

Supervisor and institutional ethics decisions remain pending. Recruitment,
consent collection and labeling are disabled. Opaque assessor IDs and consent/
withdrawal/conflict records are private. Windows-user-bound DPAPI protects local
private state without plaintext fallback; it does not defeat administrators or
prove identity/consent authenticity. Identity links and signed consent must not
enter Git, public forms or the reproducibility archive.

Initial independent ratings determine ordinal Krippendorff alpha before any
adjudication. Sparse or no-variation agreement is disclosed, not called perfect.
Rating spread of at least two, incomplete valid ratings or noninteger median
requires blinded review. Preserve original responses, rationales and versions.
No rater is excluded because they disagree with the proposed method. Allocation,
compensation, withdrawal deadlines, access, retention, sharing and quality gates
require responsible-human approval before collection.

## 13. Final evaluation and statistics (implemented, not empirically executed)

NDCG@10 is the single primary effectiveness metric. NDCG@5 and fixed-denominator
Precision@5/@10, candidate retention, judging coverage, unjudged-returned rates,
empty results and zero-relevance counts are supporting. Missing/unjudged values
never become zero labels; complete judged controlled pools are required. Report
undefined zero-relevance NDCG separately. Pooled recall is not market recall.

Analysis is paired by profile with dependence grouped by scenario family. The
implemented exact test flips entire family blocks, not individual related
variants; it uses two-sided paired differences and fixed comparison families.
Family-cluster bootstrap intervals, profile-macro and family-balanced summaries
are reported with explicit small-cluster warnings. Holm adjustment is within
the declared comparison family. With seven held-out families there are only
128 family sign permutations; bootstrap intervals do not manufacture power or
support population generalization. Exchangeability and actual approvals require
human review; software validates records, not the legitimacy of their signatories.

## 14. Effectiveness results

**PENDING REAL HUMAN ASSESSMENT.** No NDCG, precision, human agreement, adjusted
p-value or relevance improvement is reported from the real benchmark. Separate
table templates and the gated final-analysis command are supplied. Unit-test
numbers are marked software fixtures and are not inserted into this results section.

## 15. Threats to validity and limitations

Synthetic attributes may omit important housing facts, and geographic labels
are not verified addresses. Stored model reasonableness is correlated with other
dwelling facts and not independent rent truth. Numerical preference weights are
hidden; whether remaining disclosure communicates tradeoffs sufficiently needs
pilot evidence. Pooling can miss relevant inventory items. Common inventory
across splits prevents unseen-property claims; family holdout is not human-
population sampling. Near-duplicate and rater dependence need transparent
reporting. Small family counts limit inference. Warm local timings exclude
deployment bottlenecks. No observed commute, market demand, real user benefit or
temporal model calibration is established. No human study has been conducted.

## 16. Reproducibility and artifact availability

The pre-human overlay preserves original protocols, benchmark versions, model
files and production functions. Inputs, source hashes, configuration, partitions,
per-profile checkpoints, environment versions, test logs and generated artifacts
are recorded. Reproduction uses native Windows Python 3.12 and existing packages;
no road ingestion, compilation, database mutation or external paid service.
The handoff is an overlay for the checksum-matching repository, not an assertion
that private human data or model datasets are publicly redistributable.

## 17. Conclusion status

Engineering and annotation-independent findings are documented. Whether the
hybrid improves independently assessed dwelling suitability is **PENDING REAL
HUMAN ASSESSMENT**. No final effectiveness conclusion can precede those judgments.

## References

- [P02] Alireza Gharahighehi, Konstantinos Pliakos, Celine Vens. 2021. Recommender Systems in the Real Estate Market-A Survey. https://doi.org/10.3390/app11167502
- [P13] Erion Cano, Maurizio Morisio. 2017. Hybrid Recommender Systems: A Systematic Literature Review. https://doi.org/10.3233/IDA-163209
- [P14] Tianqi Chen, Carlos Guestrin. 2016. XGBoost: A Scalable Tree Boosting System. https://doi.org/10.1145/2939672.2939785
- [P23] Maurizio Ferrari Dacrema, Paolo Cremonesi, Dietmar Jannach. 2019. Are We Really Making Much Progress? A Worrying Analysis of Recent Neural Recommendation Approaches. https://doi.org/10.1145/3298689.3347058
- [P25] Ngozi Ihemelandu, Michael D. Ekstrand. 2023. Candidate Set Sampling for Evaluating Top-N Recommendation. https://doi.org/10.1109/WI-IAT59888.2023.00018
- [P27] David R. Roberts, Volker Bahn, Simone Ciuti, Mark S. Boyce, Jane Elith, Gurutzeta Guillera-Arroita, Severin Hauenstein, Jose J. Lahoz-Monfort, Boris Schroder, Wilfried Thuiller, David I. Warton, Brendan A. Wintle, Florian Hartig, Carsten F. Dormann. 2017. Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. https://doi.org/10.1111/ecog.02881
- [P28] Xavier Bouthillier, Pierre Delaunay, Mirko Bronzi, Assya Trofimov, Brennan Nichyporuk, Justin Szeto, Naz Sepah, Edward Raff, Kanika Madan, Vikram Voleti, Samira Ebrahimi Kahou, Vincent Michalski, Dmitriy Serdyuk, Tal Arbel, Chris Pal, Gael Varoquaux, Pascal Vincent. 2021. Accounting for Variance in Machine Learning Benchmarks. https://proceedings.mlsys.org/paper_files/paper/2021/file/0184b0cd3cfb185989f858a1d9f5c1eb-Paper.pdf

## Appendix A: prospective handoff

Obtain supervisor and ethics approval/exemption; finalize consent and burden;
review/approve pilot and main pools, assessor allocation, quality gates and
withdrawal handling; collect independent blinded judgments; review usability
without selecting algorithms from outcomes; collect the approved held-out pool;
perform pre-adjudication agreement and blinded adjudication; run the checksum-
bound analysis command; populate tables and interpret uncertainty without
altering the frozen methods. Any substantive amendment remains transparent.
Original commute-aware evaluation remains explicitly deferred.
