from .base import *
import tempfile,zipfile
def bundle():
    guard()
    validate()
    before=read(U/'protected.json')
    check(inventory()==before)
    state=git()
    head=subprocess.check_output(['git','-c','safe.directory=D:/DhakaNest','rev-parse','HEAD'],text=True).strip()
    check(head==read(F)['initial'].split()[0] and state[0]=='## main...origin/main')
    check(all(any(s.startswith('?? '+a.as_posix()+'/') for a in [H,U,D]) for s in state[1:]))
    logs=[read(p) for p in sorted((U/'logs').glob('*.json'))]
    groups=[]
    for event in logs:
        check(event['code']==(73 if event['args']==['interrupt'] else 0))
        samples=event['samples']
        groups.append(dict(module=event['module'],code=event['code'],seconds=round(event['seconds'],3),
            parent=max(s['rss'].get(str(event['parent']),0) for s in samples),
            largest_child=max(v for s in samples for k,v in s['rss'].items() if k!=str(event['parent'])),
            total=max(s['total'] for s in samples),private=max(s['private'] for s in samples),min_available=min(s['available'] for s in samples)))
    resource=dict(groups=groups,sampled_tree_peak_bytes=max(t['total'] for t in groups),min_available_bytes=min(t['min_available'] for t in groups),
        seconds=sum(t['seconds'] for t in groups),bootstrap_seconds=sum(t['seconds'] for t in groups if t['module']=='bootstrap'),
        scope='200ms nominal Windows RSS sums including monitor, launcher and descendants; shared pages may repeat and short peaks can be missed. Analytical modules and tests only; excludes freeze, plotting, editorial and packaging time.',
        elapsed_since_protocol_seconds=round(time.time()-F.stat().st_mtime,2))
    atomic(D/'RESOURCE_MONITORING_REPORT.json',resource)
    print(resource['seconds'],resource['bootstrap_seconds'],resource['sampled_tree_peak_bytes']/2**20,resource['min_available_bytes']/2**20)
    atomic(D/'FINAL_INTEGRITY_REPORT.json',dict(head=head,initial=read(F)['initial'],final_scope='Only new files in the three Stage 5 directories',status_before_packaging=state,protected=len(before),exact_match=True,protocol=sha(F),training=0,inference=0,external_requests=0,database=0,held_out_runs=0,protected_changes=0,verification='INDEPENDENT_VERIFICATION.json and PUBLICATION_CHECKS.json; see external receipt for archive verification'))
    write('README',"""Start with EXECUTIVE_SUMMARY and MODEL_SELECTION_DECISION_REPORT. STAGE5_SCIENTIFIC_FINDINGS integrates the retrospective analyses; read MODEL_APPLICABILITY_REPORT for the additional generator audit. FIGURE_AND_TABLE_INDEX links publication tables; figures/contact.png previews the complete set. See REPRODUCIBILITY for validation, protected inputs and limits. Do not publish row-level files without reviewing source rights. This package neither authorizes nor executes Stage 5.1.""")
    write('REPRODUCIBILITY',"""Run from an isolated copy of the repository at the commit in FINAL_INTEGRITY_REPORT with identical local evidence including untracked files. Use an empty Stage 5 output location in that copy; never overwrite this delivery. Source under research/advanced_ml_stage5; U is research/results/advanced_ml_stage5_v1 and D the sibling delivery folder. Existing Stage 4.1 base/monitor and the Stage 4 test module are dependencies. Inputs are identified by U/protected.json and ML_RESOURCE_INVENTORY, not redistributed. Check the archive against its separate receipt first, then verify every payload SHA-256 in SHA256_INVENTORY. This manifest excludes itself; receipt covers all bytes.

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

The first bootstrap exit 73 is intentional after one 250-draw checkpoint. Resume checks the protocol, source locks and RNG state, then compares every validation draw against a fresh uninterrupted stream. A STOP file indicates resource pressure: inspect logs and preserve the attempt. For a replay use a fresh workspace, not partial outputs from a different freeze. Protocol and timing metadata, PNG/PDF/SVG metadata, logs and archive bytes can differ on replay. Compare keyed numeric outputs to tolerance 1e-7 absolute or 1e-10 relative, integer counts exactly. Narrative interpretation is specific to this evidence, not a generic generator for other data. Tables display rounded figures; full precision CSV is authoritative. Learning curves are unmodified historical rasters, not newly drawn vector reconstructions. LaTeX fragments require longtable and may require landscape layout. No package installation, model loading, network, database, ranking or notebook execution required.""")
    expected=["ML_RESOURCE_INVENTORY.json","ML_RESOURCE_INVENTORY.md","MODEL_ARTIFACT_LINEAGE.json","DATASET_LINEAGE_REPORT.md","DATA_LEAKAGE_AUDIT.md","SPLIT_INTEGRITY_REPORT.json","DUPLICATE_AND_DEPENDENCE_ANALYSIS.csv","STAGE5_ANALYSIS_PROTOCOL.json","MODEL_PERFORMANCE_RECONSTRUCTION.csv","MODEL_PERFORMANCE_RECONSTRUCTION.json","METRIC_DEFINITIONS.md","PAIRED_MODEL_COMPARISON.csv","OBSERVATION_LEVEL_MODEL_COMPARISON.csv","COMPARABLE_EVALUATION_POPULATION.json","STATISTICAL_UNCERTAINTY_REPORT.md","BOOTSTRAP_INTERVALS.csv","PAIRWISE_STATISTICAL_TESTS.csv","DEPENDENCE_ASSUMPTIONS.md","RENT_SEGMENT_PERFORMANCE.csv","RENT_SEGMENT_COMPARISON.md","HIGH_RENT_INFLUENCE_ANALYSIS.md","MODEL_ADVANTAGE_DECOMPOSITION.csv","INFLUENTIAL_OBSERVATIONS.csv","PRICE_THRESHOLD_SENSITIVITY.csv","GEOGRAPHIC_ERROR_ANALYSIS.csv","PROPERTY_SUBGROUP_ANALYSIS.csv","SUBGROUP_RELIABILITY_REPORT.md","RESIDUAL_DIAGNOSTICS.md","REGRESSION_CALIBRATION.csv","ERROR_DISTRIBUTION.json","PRACTICAL_ACCURACY_THRESHOLDS.csv","PRACTICAL_PREDICTION_RELIABILITY.md","RENT_PREMIUM_RELIABILITY.md","PREMIUM_SCORE_DISTRIBUTION.csv","MODEL_ERROR_AND_PREMIUM_THRESHOLD_ANALYSIS.csv","TARGET_TRANSFORMATION_AUDIT.md","LOG_SCALE_DIAGNOSTICS.csv","FEATURE_IMPORTANCE_AUDIT.md","FEATURE_EXPLANATION_SUMMARY.csv","FEATURE_PROVENANCE.json","MODEL_TRAINING_CONFIGURATION.md","HYPERPARAMETER_COMPARISON.csv","MODEL_SELECTION_AUDIT.md","REFERENCE_BASELINE_COMPARISON.csv","REFERENCE_BASELINE_METHODOLOGY.md","MODEL_APPLICABILITY_REPORT.md","TRAINING_BENCHMARK_COVERAGE.csv","FEATURE_DISTRIBUTION_COMPARISON.csv","XGBOOST_METHODOLOGY_AND_INTERPRETATION.md","MODEL_SELECTION_DECISION_REPORT.md","STAGE51_ERROR_PROPAGATION_INPUTS.json","STAGE51_EXPERIMENT_RECOMMENDATIONS.md","STAGE51_HANDOFF_CHECKSUMS.json","CRITICAL_JOURNAL_REVIEW_STAGE5.md","STAGE5_CLAIM_TO_EVIDENCE_MATRIX.json","STAGE5_CLAIM_TO_EVIDENCE_MATRIX.md","EXECUTIVE_SUMMARY.md","STAGE5_SCIENTIFIC_FINDINGS.md","MANUSCRIPT_INTEGRATION_RECOMMENDATIONS.md","FIGURE_AND_TABLE_INDEX.md","INDEPENDENT_VERIFICATION.json","RESOURCE_MONITORING_REPORT.json","REGRESSION_TEST_REPORT.json","FINAL_INTEGRITY_REPORT.json","REPRODUCIBILITY.md","README.md"]
    check(all((D/k).exists() or (D/'stage51_handoff'/k).exists() for k in expected))
    def paths():
        return sorted(p for root in [H,U,D] for p in root.rglob('*') if p.is_file() and not {'cache','__pycache__'}.intersection(p.parts) and p.suffix not in ['.zip','.pyc'] and p.name not in ['receipt.json','SHA256_INVENTORY.json'])
    manifest={p.as_posix():sha(p) for p in paths()}
    inventory_path=D/'SHA256_INVENTORY.json'
    atomic(inventory_path,manifest)
    members={**manifest,inventory_path.as_posix():sha(inventory_path)}
    target=D/'DhakaNest_Stage5_ML_Validation_Evidence.zip'
    with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in members:z.write(p,p)
    with tempfile.TemporaryDirectory(dir=U) as temp,zipfile.ZipFile(target) as z:
        check(z.namelist()==list(members) and z.testzip() is None)
        z.extractall(temp)
        check({p.relative_to(temp).as_posix():sha(p) for p in Path(temp).rglob('*') if p.is_file()}==members)
    check(all(any(s.startswith('?? '+a.as_posix()+'/') for a in [H,U,D]) for s in git()[1:]))
    receipt=dict(sha256=sha(target),bytes=target.stat().st_size,members=len(members),extracted_verified=True,elapsed_from_protocol_seconds=round(time.time()-F.stat().st_mtime,2),files_excluding_cache_including_archive_and_receipt=len(members)+2)
    atomic(D/'receipt.json',receipt)
    print(receipt)
if __name__=='__main__':bundle()
