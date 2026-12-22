# Reproducibility

Run from an isolated copy of the repository at the commit in FINAL_INTEGRITY_REPORT with identical local evidence including untracked files. Use an empty Stage 5 output location in that copy; never overwrite this delivery. Source under research/advanced_ml_stage5; U is research/results/advanced_ml_stage5_v1 and D the sibling delivery folder. Existing Stage 4.1 base/monitor and the Stage 4 test module are dependencies. Inputs are identified by U/protected.json and ML_RESOURCE_INVENTORY, not redistributed. Check the archive against its separate receipt first, then verify every payload SHA-256 in SHA256_INVENTORY. This manifest excludes itself; receipt covers all bytes.

### Replay sequence (Windows)
Use backend venv Python 3.12.10, packages in STAGE5_ANALYSIS_PROTOCOL; one numerical thread per library. For each line below prefix the module with python -B -m research.advanced_ml_stage5. using that environment. Use the documents venv (Matplotlib 3.11, Pillow) only for plot.

    base
    monitor bootstrap interrupt
    monitor bootstrap
    monitor evaluate
    monitor lineage
    monitor verify
    plot
    monitor tests
    reports
    review
    tables
    monitor crosscheck
    bundle

The first bootstrap exit 73 is intentional after one 250-draw checkpoint. Resume checks the protocol, source locks and RNG state, then compares every validation draw against a fresh uninterrupted stream. A STOP file indicates resource pressure: inspect logs and preserve the attempt. For a replay use a fresh workspace, not partial outputs from a different freeze. Protocol and timing metadata, PNG/PDF/SVG metadata, logs and archive bytes can differ on replay. Compare keyed numeric outputs to tolerance 1e-7 absolute or 1e-10 relative, integer counts exactly. Narrative interpretation is specific to this evidence, not a generic generator for other data. Tables display rounded figures; full precision CSV is authoritative. Learning curves are unmodified historical rasters, not newly drawn vector reconstructions. LaTeX fragments require longtable and may require landscape layout. No package installation, model loading, network, database, ranking or notebook execution required.
