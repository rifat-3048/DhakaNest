# Stage2 development-only computational suite

Uses exactly60 immutable development IDs. All140 held-out profiles remain locked.
No network, database, training, inference, recruitment, human judgments or final
supervisor documents. Every source/output stays under research/.

```powershell
.\backend\.venv\Scripts\python.exe -B -m unittest research.nohuman_stage2.tests
.\backend\.venv\Scripts\python.exe -B -m research.nohuman_stage2.run
```

From repository root, existing native Windows Python environment. No installs.
The new results directory `research/results/nohuman_stage2_development_v1/` must
not exist; interrupted/sealed outputs are preserved, never deleted or overwritten.

Read experiment_configuration.json before results. All six previous QC scenarios
are re-executed with exact prior hybrid replay. B is provisional, not approved.
Independent literal raw-record tests may reveal stronger readiness failures than
production listing-write schemas guarantee. Such failures are retained and block
unconditional validation claims; production is not changed, and valid frozen-data
experiments are explicitly conditional on positive/complete canonical inputs.

Seven commute-aware baseline kernels get one warmup and three measured runs per
profile in counterbalanced deterministic order. Preparation is measured separately.
NR four-criterion WSM gets separately labeled full-adapter timings; they must not
be treated as a directly comparable commute-ranking kernel benchmark. Working
memory samples/highwater are process observations, not isolated method allocations.

Five controlled criterion removals keep the exact KNN shortlist and renormalize
remaining weights. Location removal here does NOT remove commute eligibility;
the end-to-end NR control is separate. Registered no-size, no-KNN and no-maximum-
commute variants and structural feature-block masking are named research variants.
Bounded request/priority/destination/K sensitivity is not an optimization exercise.

No relevance retention, NDCG, Precision, p-values or superiority are inferred from
candidate reduction, WSM scores, random permutations, overlap or internal utility.
All original criteria, production functions, raw coordinates and measurements stay
unchanged. Full-repository archival scans are skipped using verified Stage1 full
audit plus targeted sealed-parent/source/data/model checks, as requested.
