"""Draft review text; signatures/decisions are intentionally never generated."""

DECISIONS = [
    ("scope", "Approve dwelling-only synthetic-data objective and continued commute deferral"),
    ("hypotheses", "Review NR_RQ1-3 hypotheses, comparisons, estimands and allowed claims"),
    ("methods", "Approve six non-route methods, four criteria, tie rules and independent candidate pools"),
    ("sampling", "Approve the 48-pair usability policy and its incomplete rule/grade coverage"),
    ("repeats", "Approve six concealed repeat presentations, spacing and separate consistency analysis"),
    ("workload", "Approve 144 base or 162 repeat-inclusive assessments plus practice/breaks/compensation"),
    ("rubric", "Approve holistic 0-3 rubric, cannot-judge rules, mandatory versus preferred requirements"),
    ("assessors", "Approve at least three independent adult assessors, conflicts and allocation procedure"),
    ("quality", "Set prospective comprehension, missingness, agreement and session-review gates; forbid outcome-based exclusions"),
    ("ethics", "Institution records ethics approval or exemption, reference, responsible authority and date"),
    ("consent", "Approve final consent language, contacts, withdrawal deadline and voluntary participation"),
    ("privacy", "Approve opaque ID mapping custody, access controls, storage, sharing and retention/deletion"),
    ("statistics", "Approve descriptive usability analysis; preserve NDCG@10 only for the future effectiveness study and family dependence safeguards"),
    ("phase4b", "Separately authorize recruitment/collection only after all applicable approvals and document versions are fixed"),
]


def checklist():
    return {"document_version": "phase4a1_review_v1", "status": "DRAFT - APPROVAL PENDING",
            "items": [{"id": i, "decision_requested": text, "decision": "PENDING", "reviewer": None,
                       "authority_role": None, "date": None, "conditions": "", "evidence_reference": None} for i, text in DECISIONS],
            "supervisor_approved": False, "ethics_approved_or_exempted": False,
            "recruitment_authorized": False, "collection_authorized": False,
            "instruction": "Human authorities complete a new dated decision version; never overwrite this unsigned draft or infer approval from preparation."}


def supervisor_package(evidence, source_hash):
    return f"""# DhakaNest: supervisor and institutional review

**DRAFT - SUPERVISOR / ETHICS APPROVAL PENDING**
Review package: Phase 4A.1 v1. Protocol parent: 1.2.0-phase4-noroute (draft).

## Decision requested

Review the revised synthetic dwelling-suitability protocol and a small annotation
usability pilot. This package authorizes nothing. Separate human decisions are
required before recruitment, consent collection, labeling or final pool freeze.

## Original objective and engineering completed

DhakaNest was designed for location-aware rental recommendations in Dhaka using
hard eligibility, OSRM commute constraints/location suitability, property-feature
KNN and five-criterion WSM v4. Phase 0 audited code/evidence; Phase 1 registered
questions and protocols; Phase 2 conducted the bounded literature review. Phase 3
prepared synthetic benchmark data and research infrastructure, but real routing
and the original commute-aware effectiveness experiment remain incomplete.
Phase 4A implemented a separately named, fixture-tested non-route adapter and
prepared blind draft materials. Engineering completion is not scientific success.

## Why scope changed

Laptop memory constraints prevented safe real-map validation; no genuine routing
matrix was acquired. Routing work is deferred, not replaced by straight-line,
invented commute or neutral Location values. This package does not restart it.

| Original | Revised draft |
|---|---|
| Complete dwelling plus commute suitability | Disclosed dwelling requirements only |
| Five production criteria including route-aware Location | Four original scalar criteria, newly normalized in research |
| Shared genuine OSRM matrix | No route input, transport estimate or commute claim |
| Full-framework/destination hypotheses | Separately registered NR_RQ1-3; originals deferred |

## Questions and methods for later effectiveness evaluation

NR_RQ1 asks whether NR_HYBRID_v1 improves mean paired NDCG@10 versus filtering,
KNN-only and four-criterion WSM-only; the respective null differences are
non-positive. NR_RQ2 asks whether KNN selection and reranking change retention,
runtime and ordering quality; null effects are zero. NR_RQ3 asks whether removing
rent-fairness or soft amenities changes independent relevance rankings; null
differences are zero. No hypothesis has been tested with human labels.

| Method | Operation |
|---|---|
| NR_RANDOM_v1 | Seeded eligible permutation; trial zero nominates; future judged-pool random reference uses 1,000 trials |
| NR_FILTER_v1 | Eligibility, recency then ID; missing recency is explicitly ID ordered |
| NR_KNN_v1 | Original property features and cosine K=10, no WSM ordering |
| NR_WSM_v1 | All eligible candidates ranked by four-criterion weighted sum |
| NR_HYBRID_v1 | KNN shortlist then budget/space/amenities/rent-fairness weighted sum |
| NR_AREA_FIRST_v1 | Independently declared neighborhood tier, budget proximity, recency and ID |

S_NR=sum(priority*original_component)/sum(priority) over four criteria. This is
NOT unchanged production five-criterion WSM v4. Other methods are not forced
through the hybrid shortlist. Controlled reranking and eligible-inventory studies
remain distinct; all methods share the appropriate eligibility starting set.

## Provenance and pool design

The frozen source has 200 synthetic profiles and 2,500 academic synthetic homes,
not real listings or evidence of current market availability. Coordinates were
synthetic and are absent from assessor materials. Frozen rent assessments are
internal model outputs, never ground truth or visible to assessors.

Phase 4A exported 4,800 provisional pairs. Its six development profiles had 144
starting pairs and 253 added nomination pairs: 397 total. Nominations came from
all six methods, independently of human labels. The full 397-pair draft remains
unchanged (SHA-256 `{source_hash}`). It is the candidate larger development study,
not an approved final benchmark.

The NEW usability subset has 48 distinct pairs, eight for each of the same six
profiles (two per development family). The seeded policy reserves two mandatory
conflicts, covers every method's nomination set equally, includes the nearest
available eligible rent boundary, then adds categorical dwelling diversity.
It uses membership and raw facts, not method score/rank or presumed relevance.
All six methods are represented for every profile, but not all top-ten items.

## What the small pilot can and cannot establish

Use it for comprehension, rubric ambiguity, missing information, disagreement,
fatigue, duration and QC feasibility. Human strong/weak relevance coverage is
UNKNOWN. The 12 factual conflict examples cover only amenities, property type
and furnishing; they do not exhaust hard rules. Two selected nearest-rent cases
are BDT 4,000 / approximately 4,500 below their effective maxima. Eligibility
and surface diversity are design facts, not judgments or scientific outcomes.
If comprehensive numerical/rule coverage is required, the 48-pair subset is
insufficient: approve a separate targeted extension from the frozen development
inventory, prospectively sized after rule-gap review. Do not relabel the small
pilot as comprehensive or quietly change membership. Retain the 397-pair draft
for the larger study; it also is not guaranteed exhaustive rule coverage.

The small pool has only six eligible examples per profile after conflict cases.
It is not a competitive Top-10 benchmark and must NOT determine superiority,
hyperparameters, criterion weights, preferred methods or held-out selection.

## Assessors, blinding and workload

Propose at least three independent adults familiar with Dhaka renting; exclude
profile authors and anyone exposed to system outputs. Randomized/interleaved
public previews contain only opaque presentation IDs and disclosed facts, with no
method, rank, scores, weights, predictions, sampling tags or repeat flags.
Researcher nomination files and the repeat map are INTERNAL, not assessor handouts.

Base workload: 48 x 3 = 144 assessments. Proposed QC adds one concealed repeat
per profile: 54 presentations per assessor and 162 responses in total, excluding
practice. Repeats are separated by at least 12 intervening items and never count
as new pairs or independent ratings. At an UNMEASURED 1-3 minutes per response,
the total is 2.4-7.2 person-hours before repeats or 2.7-8.1 with repeats; no duration
has been empirically established. Consider two sessions with breaks, subject to
approved compensation and pilot measurements.

## Annotation and analysis safeguards

Use holistic 0 unsuitable, 1 weak, 2 reasonable, 3 strong dwelling suitability;
do not reconstruct WSM weights or assess missing commutes. Cannot-judge is null
with a missing-information explanation, never zero. Require short rationales.
Numerical preference weights are hidden; whether disclosed facts communicate
tradeoffs sufficiently is itself a pilot question, not a reason to leak scores.

Compute ordinal Krippendorff alpha on INITIAL independent ratings before blinded
adjudication; no-variation alpha is undefined. Report missingness, distributions,
repeat consistency and uncertainty. Preserve all original responses and versions.
No arbitrary rater exclusion based on agreement with the recommender is allowed.
Set quality thresholds prospectively with the supervisor; poor usability triggers
guide revision on development material, not algorithm selection by pilot labels.

For the FUTURE effectiveness study, NDCG@10 remains the single primary metric;
NDCG@5, fixed-K precision, judged-pool recall/retention, coverage and empty results
are supporting. Never treat unjudged as zero. Seven held-out scenario families
limit inference; use descriptive paired effects and family-aware sensitivity,
with prespecified Holm correction only if justified inferential tests are approved.
Do not pretend 140 related variants are 140 independent human participants.

## Institutional and scientific decisions still open

Approve objective/methods, scoped sampling limits, final materials, independence,
assessor allocation, workload/repeats, QC/missingness gates and analysis boundaries.
The institution must decide ethics approval/exemption and record its authority,
reference and date. Finalize consent language, contacts, voluntariness/no penalty,
compensation, withdrawal deadline, identity-key custody, access, encryption,
sharing, retention and deletion. Do not commit identities or signed consent.
Use the separate unsigned decision checklist; preparation PASS implies no approval.

Expected outputs AFTER authorization: real usability timings, comprehension and
missingness findings, pre-adjudication agreement summaries, guide revisions and
a decision on feasibility of the larger development study. No real-market,
commute, user-benefit, model-calibration or final superiority claim follows here.
"""


ADDENDUM = """# Assessor/QC addendum for supervisor review

DRAFT - NOT FOR RECRUITMENT OR COLLECTION. The original rubric remains unchanged.

This task is dwelling suitability, not complete rental suitability. Ignore
destinations, commute, transport costs and supposed neighborhood travel access.
Raw neighborhood preferences mean only the stated preference. No model values
or method nominations are shown. The homes and scenarios are synthetic.

Use 0 unsuitable, 1 weak, 2 reasonable, 3 strong; explain your main consideration
in a short rationale. Judge independently. Do not calculate a weighted formula.
No numerical preference weights are shown; flag ambiguous tradeoffs instead of
inventing them. Missing necessary facts permit cannot-judge: leave the rating
null and describe the missing information. Never interpret a missing response as 0.

Boundary instructions for approval:
- Rent equal to the stated maximum is within budget, not automatically the best.
- Explicit over-budget flexibility extends the permitted ceiling inclusively;
  rent within that extension is not automatically a mandatory violation.
- Minimum room counts and explicit size bounds are inclusive. Preferred floor
  size is a soft preference, not an undisclosed hard cutoff.
- Furnishing restrictions and must-have amenities are mandatory as disclosed;
  nice-to-have amenities are not mandatory. Availability must meet a move-in date.
- Household size is descriptive; do not invent a legal occupancy requirement.
- No system-generated eligibility tag is a human relevance answer key.

Duplicate submissions are rejected or resolved via versioned correction, never
double counted. Concealed repeat presentations, if ethically approved, measure
within-assessor consistency. Their second ratings are excluded from independent
agreement, consensus and effectiveness labels. They are not new independent pairs.
Original pair IDs/nomination maps/repeat maps stay with the administrator.
Public preview files use distinct presentation IDs and omit internal pair IDs.

Compute agreement on initial independent ratings BEFORE adjudication. A spread
of >=2, mandatory-rule disagreement, too few valid ratings or noninteger median
requires blinded review; retain originals. Undefined alpha is not perfect agreement.
Late/missing/cannot-judge responses and incomparable repeats are reported explicitly.
Time flags initiate review, not automatic punishment or outcome-based exclusion.

Supervisor must approve comprehension checks, practice items, repeat disclosure
or debrief policy, session-level QC and prospective acceptance gates. Practice
items are excluded from benchmark labels. Pilot outcomes can refine usability
on development data only; do not inspect held-out results or select algorithms.
Any later substantive method/rubric change requires a new documented version and
review, with independent final labels still sealed. No human responses exist here.
"""
