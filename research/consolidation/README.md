# Final pre-human consolidation v1

Read-only reuse of ORS acquisition/QC, development outputs, NR preparation and
registered protocols. No routing, ranking, training, database, server or human
collection is executed. Existing native Windows Python dependencies only.

```powershell
.\backend\.venv\Scripts\python.exe -B -m unittest research.consolidation.tests
.\backend\.venv\Scripts\python.exe -B -m research.consolidation.run
```

Run from repository root. Outputs go exclusively to NEW
`research/results/final_pre_human_consolidation_v1/`. Existing/partial versions
are rejected, not deleted or overwritten. Reproduce in a fresh copy with absent
target output. Inputs and every historical research file are hash-checked before
and after; `.env`, mutable working caches and bytecode are excluded from snapshots.

Start with SUPERVISOR_HANDOFF.md and master_research_status.json. The manuscript
is a complete pre-human draft with explicit missing human-result sections, not a
completed empirical paper. All approval flags stay false. ORS and NR are distinct.

Full and held-out exact pool sizes cannot be produced under the ranking lock:
study_scope_comparison.json preserves UNKNOWN exact totals and explicit bounds.
The 86-item bound applies only to the eight declared current conditions, not all
original ablations or 1000 whole-inventory random trials. Hours/QA rates are
assumptions pending an approved pilot. No labels are padded, inferred or collected.

PRE-HUMAN CONSOLIDATED means the technical decision package is complete. It does
not enable held-out execution, recruitment, final pool freezing or analysis.
