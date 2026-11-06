# Phase 4A: non-commute preparation

Status: **DRAFT - SUPERVISOR / ETHICS APPROVAL PENDING**.
Protocol: `1.2.0-phase4-noroute`. This is a synthetic dwelling-suitability task,
not the registered full commute-aware experiment and not real-market evidence.
No genuine labels, effectiveness outcomes or significance results are produced.

## Contents

- `adapter.py`: strict property-only views, non-route eligibility, six methods;
  reuses unmodified production property features and four scalar v4 scores.
- `annotation.py`: allowlisted blind exports, deduplicated nomination union,
  assessor-specific ordering, empty templates and fixture-tested import checks.
- `metrics.py`: fixed-K metrics, missing-judgment safeguards, ordinal alpha,
  descriptive family-aware comparisons and Holm correction.
- `prepare.py`: exclusive versioned outputs, deterministic development-only pilot,
  per-profile nomination checkpoints, checksums and regression evidence.
- `resources.py`: native Windows memory monitoring for bounded allocations.
- `materials/`: draft rubric, ethics/consent-review checklist and response schema.
- `tests.py`: explicitly synthetic fixtures; no human judgments are invented.
- Companion specifications: `research/protocols/amendments/phase4_noroute_v1_2/`.

No production function or registered historical protocol is edited. Experimental
base eligibility excludes coordinates explicitly; production base eligibility
requires them. Dwelling/assessment completeness is mandatory for EVERY comparison.
No dummy route, Location score, transport cost or live model prediction is used.
The backend's existing inert offline-settings bootstrap prevents reading its
private .env; no network/database clients are called. Feature/helper type hints
name production routed responses, but the pure feature helper only accesses
property attributes; the adapter passes research property views, not fake routes.

`NR_HYBRID_v1` and `NR_KNN_v1` select identical ten IDs. At K=10 their precision
and candidate retention cannot improve by reranking; NDCG can change. WSM-only
ranks all eligible homes, not the hybrid shortlist. Controlled-pool and inventory
results have different declared universes and cannot be mixed. Area-first is a
secondary comparator using original declared neighborhood preferences, not inferred
destination access. Recency-missing filtering is explicitly identifier ordered.

## Execute preparation from the project root

```powershell
.\backend\.venv\Scripts\python.exe -B -m unittest research.noncommute.tests -v
.\backend\.venv\Scripts\python.exe -B -m research.noncommute.prepare
```

No packages/server installations are needed. Preparation writes a NEW
`research/results/phase_4a_noroute_v1/` and refuses to overwrite it. For a separately
authorized repeated preparation, use a fresh `--result-id phase_4a_noroute_v2`.
Existing checkpoints and failure evidence must remain unchanged. Each development
profile/method produces a separate deterministic internal nomination checkpoint.
There is no automatic resume or automatic retry; partial output requires review
and a new result version. A partial folder is not evidence of completed preparation.

Original 4,800 pairs are projected to a draft non-commute export without their
sampling tags. Six pilot profiles are selected before rankings by seeded hash,
two per original development family. Their 144 starting pairs are expanded by
deduplicated top-ten nominations from ALL SIX methods. Random nomination is only
trial zero; the proposed 1,000-trial random reference is for future fully judged
pools, not 1,000 trials of annotation nominations. Final pool remains unfrozen.

The 60 development / 140 held-out profiles stay in their original three/seven
families. Phase 4A exports factual held-out starting materials but generates NO
held-out rankings, nominations, labels, agreement results or evaluations.
`rank()` rejects any non-development partition. Main output has no human labels.
Completed response examples exist only in memory within marked synthetic tests.
Blank response slots and preview-order keys are not recruited people or judgments.

## Before Phase 4B

1. Supervisor approves revised questions, synthetic-data scope, method definitions,
   neighborhood treatment, nominations and limited family-aware statistics.
2. Institutional ethics approval/exemption, consent, compensation, privacy and
   retention/withdrawal details are finalized; opaque IDs allocated independently.
3. Approve pilot rubric, assessor eligibility, conflicts, QC/agreement gates,
   missingness rules, adjudication and expanded workload before freezing the pool.
4. Freeze approved pilot pool, document copies and source/environment checksums;
   create independent assessor-specific orders only after consent/assignment.
5. Obtain separate authorization to recruit and collect at least three independent
   responses per pair. There is no real human-import or collection CLI in Phase 4A.

Pool expansion may substantially exceed 144 pairs / 432 assessments; use actual
coverage counts for workload review. All labels are holistic and independent of
model values. Alpha uses pre-adjudication ratings and is undefined for no variation.
Do not manufacture missing ratings or treat cannot-judge as zero. No real-market
rent calibration follows from synthetic home judgments. Only seven held-out
families makes inferential uncertainty fragile; descriptive estimates come first.
