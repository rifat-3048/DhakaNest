# Current ORS research results

Current technical results are an append-only combination of:

1. `research/datasets/benchmark_ors_commute_v1/`: unchanged source-reference,
   route-quality and tri-state feasibility overlay.
2. `research/results/ors_scientific_validation_v1/`: independent scalar replay,
   complete QC evidence, 200-profile readiness, 60 development full-reference
   ranks, accessibility checks, 4,800-pair audit and 216 passing regressions.
3. `research/results/ors_scientific_validation_v1_1/`: REQUIRED comparator correction.
   Use its development internal rankings and blinded draft rather than their v1
   counterparts. Its four additional regressions cover exact cosine/ID ties and
   invariance of all other methods. Total executed tests: 220 passing.

The v1 KNN-only comparator inherited full-reference stable-input ties. Registered
comparator semantics instead require exact cosine distance followed by listing ID.
The separate v1.1 correction preserves every sealed v1 file, corrects that method
for 50 nonempty development profiles, and adds 129 missing nomination items.
The other 10 development profiles have only uncertain candidates and no resolved
ranking output. Full hybrid scores/ranks and all QC/commute states are unchanged.
Do not use v1's KNN-only comparator or its incomplete nomination union as final.

To reproduce the correction after the base overlay exists, in a new writable copy
with absent target output, run from repository root:

```powershell
.\backend\.venv\Scripts\python.exe -B -m research.ors_integration.comparator_revision
```

Existing sealed versions are never overwritten. The parent and corrected result
manifests plus dataset manifest provide the complete lineage. The correction
performs another independent 30,000-route replay and no API requests.

## Decisions still pending

Verdict remains PARTIAL; implemented technical checks PASS. This is not a
confirmatory study or a final approved annotation pool. QC is a draft conservative
subset: 27,283 accepted pairs and 2,717 review-required pairs. The 32 profiles with
zero verified candidates ALL have only quality-uncertain candidates; none proves
that no feasible rental exists. Held-out readiness is not a held-out ranking.

All 140 held-out rankings remain locked. Approve provider/QC exclusions, methods,
normalization-universe implications and ethics/annotation design before unlocking
new-version held-out preparation. See ROADMAP_AND_DECISIONS.md and the versioned
AMENDMENT_DRAFT.md. No changes to raw ORS data, production, frozen entities,
non-commute study, KNN, WSM v4 or model assessments were made.

The corrected development draft has 3,419 unique items, or 10,257 judgments at
three independent assessors. This is a workload estimate, not collected data.
It is larger than the old 24-items/profile provisional design because it retains
the method-union nominations instead of silently discarding them. Pilot feasibility
and a prospectively justified pooling design are still necessary. Full-study
workload is unknown until approved held-out nomination preparation is permitted.
