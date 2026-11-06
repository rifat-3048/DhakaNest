# ORS scientific validation v1

Research only. No API requests, database, graph processing, inference or production
edits. Uses Python 3.12 in the existing backend virtual environment with installed
packages. No package installation or servers are required.

From the repository root:

```powershell
.\backend\.venv\Scripts\python.exe -B -m unittest research.ors_integration.tests
.\backend\.venv\Scripts\python.exe -B -m research.ors_integration.run --execute
```

The second command writes NEW exclusive versioned output directories. It refuses
to overwrite or rerun a sealed or interrupted version. Keep failed evidence and
review it before creating any later version; do not delete historical directories.

- `research/datasets/benchmark_ors_commute_v1/`: source references, route-quality
  overlay and per-profile lineage/tri-state feasibility. Raw metrics remain in
  the sealed acquisition, never edited or copied into fake OSRM captures.
- `research/results/ors_scientific_validation_v1/`: independent scalar replay,
  all affected-route evidence, quality and feasibility reports, development-only
  internal rankings/accessibility checks, annotation audit/draft, test logs,
  environment, reproducibility manifest, inventory and SHA-256 checksums.
- `research/protocols/amendments/phase3d_ors_v1/AMENDMENT_DRAFT.md`: unapproved
  provider/quality amendment, unchanged scoring and required approval gates.

All quality policies are DRAFT. REVIEW_REQUIRED never means impossible or
definitely feasible. The conservative engineering subset withholds missing snap
offsets, offsets >150 m and zero-valued metrics, without changing raw routes.
This affects Location normalization ranges, so all rankings are nonconfirmatory.
The threshold reuses the preexisting review trigger; no held-out optimization.

The production full reference retains KNN similarity/stable-input ties. Explicit
comparators use registered ID ties, and single random trial zero is only a
software check, not the registered 1000-trial random evaluation. Full KNN/WSM
functions are reused read-only. Advisory travel cost is checked not to change
scores. Frozen model assessments are read, not recomputed.

Held-out family membership stays unchanged. Held-out feasibility is readiness
accounting, not effectiveness. Held-out rankings and candidate nominations stay
locked until methods/exclusions are approved. Draft assessor material contains
only development items, facts and accepted route estimates: no ranking, model
method identity, score, similarity, explanation, assigned label or human rating.
No final pool is approved. The non-commute study remains separately preserved.

After approval, use a NEW version for locked held-out preparation and final pool
assembly. Ethics/consent approval, assessor training and an independent pilot are
still required. No NDCG, precision, relevance or superiority is computed here.
