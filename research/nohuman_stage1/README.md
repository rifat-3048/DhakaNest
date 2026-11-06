# Stage 1: scientific audit and no-human protocol

This stage audits evidence and prepares prospective computational work. It does
NOT generate either final supervisor document, run new rankings, unlock held-out
execution, collect judgments or approve any scientific/ethics policy.

From the repository root, existing native Windows Python environment:

```powershell
.\backend\.venv\Scripts\python.exe -B -m unittest research.nohuman_stage1.tests
.\backend\.venv\Scripts\python.exe -B -m research.nohuman_stage1.run
```

The builder creates NEW `research/results/nohuman_stage1_audit_v1/` and refuses an
existing or partial directory. Keep prior evidence; do not delete it to rerun.
No package installation, API key, database or server is used. Routing and model
files are read/hash-verified; models are not loaded. Frozen test predictions are
compared to independent saved targets, not regenerated or used for selection.

Start with scientific_audit.md, question_hypothesis_status_matrix.json and
DECISIONS_AND_NEXT_STAGE.md. The matrix retains original claims; engineering
invariants are not human relevance. H5's chance-reference and H6's subgroup tests
remain unperformed despite available descriptive/aggregate evidence. Embedded
hypothesis locators identify existing source fields, not new registered hypotheses.

protocol.json is a DRAFT, not authorization. Full200 computational scope is feasible
after freezing methods/QC and explicit held-out permission. The old annotation-
workload restriction is not carried over. All new source/output stays in research/;
production, datasets, parent reports and original manuscripts remain unchanged.
