# ORS QC resolution v1

Research-only offline Windows execution using existing Python/SciPy/NumPy and
existing acquisition/integration helpers. No installation, API key, network,
database, graph processing or model inference is needed.

From the repository root:

```powershell
.\backend\.venv\Scripts\python.exe -B -m unittest research.ors_qc_resolution.tests
.\backend\.venv\Scripts\python.exe -B -m research.ors_qc_resolution.run
```

The execution writes only NEW `research/results/ors_qc_resolution_v1/` files and
refuses to overwrite an existing or partial version. All original research source,
datasets and outputs are checksummed before/after. Keep prior versions intact.
No held-out sensitivity or ranking execution is allowed. Global route-input QC
counts are not held-out recommender outcomes. Six prospective alternatives are
written and hashed before development processing, not selected by better ranks.

Read `final_readiness_report.json`, `qc_policy_comparison.json`, investigation
files, independent coordinate-method validation, amendment/decision checklist,
workload proposal and regression logs. The final `checksums.json` inventories
every output; `reproducibility_manifest.json` identifies source, environment,
parents and frozen policy hashes. JSONL quality overlays never replace raw metrics.

All scenario classifications and assessor materials are DRAFT. Geodesic coordinate
separation is not an ORS-reported offset or a route. Any small study is explicitly
not the whole benchmark, and held-out workload is a bound, not an executed pool.
