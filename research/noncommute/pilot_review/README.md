# Phase 4A.1 review preparation

Windows-native, research-only preparation. Original Phase 4A sources/specifications,
397-pair pilot and evidence are verified by checksum and never edited. No new
recommendations are computed; original nomination IDs are treated as unordered
sets. No routing, human labeling or held-out evaluation is performed.

From the repository root:

```powershell
.\backend\.venv\Scripts\python.exe -B -m research.noncommute.pilot_review.prepare
```

Outputs are created exclusively in `research/results/phase_4a1_review_v1/`.
Existing output refuses overwrite; inspect any failure evidence before an
explicitly authorized new version with `--result-id phase_4a1_review_v2`.
The frozen selection policy/seed precedes selection and any human judgments.
Repeat selection must reproduce the exact 48 original source records.

Eight pairs per original development profile include two mandatory conflicts,
equal-condition nomination coverage, nearest eligible rent boundary and categorical
dwelling diversity. Strong/weak relevance remains unknown, not model-assigned.
Only three conflict-rule types are represented. This is adequate scoped usability
preparation, not exhaustive eligibility validation or final Top-10 effectiveness.
The review package offers a separately approved targeted extension if required.

Give the supervisor the review package and unsigned decision checklist first.
Do not distribute internal nominations, selection evidence or repeat maps to
assessors. Public preview files have opaque presentation IDs only; the 48-pair
export preserves original identities for administrative provenance. Three preview
keys are NOT recruited people. After approval assign independent assessor IDs and
produce a newly versioned allocation/order map; no actual identities go in Git.

Base workload is 144 assessments. Proposed six hidden repeats per assessor make
54 tasks each / 162 responses overall. The empty presentation template contains
one preview order per slot (three slots), not 162 fictitious ratings. Repeat maps
are internal, and second occurrences cannot count as independent judgments.
`fixture_qc()` tests per-assessor assigned-order validation with marked software
responses only. Later authorized collection must translate first occurrences to
canonical pairs for independent agreement, retain repeats separately, and remove
administrative slot columns before completed-response validation. No human import
or collection CLI exists here. Missing/cannot-judge is never zero.

All approval decisions are pending. Changes based on usability can clarify the
guide on development materials, not choose algorithms by pilot effectiveness or
inspect held-out outcomes. NDCG@10 remains the future primary effectiveness metric;
this small pilot must not establish recommendation superiority. No protocol,
institutional ethics, consent or final pool approval is implied by a passing test.
