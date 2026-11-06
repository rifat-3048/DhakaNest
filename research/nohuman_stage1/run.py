"""Execute Stage 1 scientific audit only. Neither final supervisor document is generated."""

from collections import Counter
from importlib.metadata import version
import json
from pathlib import Path
import platform
import subprocess
import sys
import time
from unittest.mock import patch

from research.benchmark.common import write_once
from research.routing.windows_native.integrity import ROOT, RESEARCH, sha, read_json
from research.routing.windows_native.safety import memory
from research.routing.openrouteservice_cloud.run import prior_integrity
from research.ors_integration.verify import independently_verify, verify_manifest, require, SOURCE
from research.ors_integration.run import snapshot
from .audit import question_matrix, CATEGORIES
from .xgboost_audit import audit_frozen_test

HERE = Path(__file__).resolve().parent
OUTPUT = RESEARCH / "results/nohuman_stage1_audit_v1"


def claim_matrix():
    def claim(identifier, text, source, experiment, limit, approval=False, status="VERIFIED_TECHNICAL"):
        return {"id": identifier, "claim": text, "source_artifact": source, "source_sha256": sha(ROOT / source),
                "supporting_dataset": "benchmark_v1_1/ORS frozen overlays" if not source.startswith("ml/") else "Frozen official-test asking-rent split",
                "supporting_experiment": experiment, "verification_status": status, "limitations": limit, "supervisor_approval_required_for_interpretation": approval}
    rows = [
        claim("C01", "2500 synthetic listings, 200 synthetic profiles, 12 anchors with original family split", "research/datasets/benchmark_v1_1/dataset_manifest.json", "Frozen generation and hash validation", "Not real tenant preferences, live properties or verified entrances"),
        claim("C02", "30000 genuine ORS driving-car pairs from 27 successful calls", "research/results/ors_commute_acquisition_v2/acquisition_report.json", "Actual API receipt and scalar replay", "Not OSRM, real traffic, reverse trips or door-to-road observations"),
        claim("C03", "Policy B proposes 27283 accepted + 2481 caveated +236 uncertain routes", "research/results/ors_qc_resolution_v1/qc_policy_comparison.json", "Frozen six-scenario QC classification", "Proposed, not approved; unknown quality is not infeasibility", True, "VERIFIED_COUNTS_PROPOSED_POLICY"),
        claim("C04", "Destination03 derived coordinate-to-snap separation about0.0325244 m", "research/results/ors_qc_resolution_v1/destination03_investigation.json", "Independent WGS84 inverse plus ODE validation", "Not a restored ORS offset or actual road-access length", True),
        claim("C05", "228 long-snap pairs and eight modeled-zero pairs remain under B review", "research/results/ors_qc_resolution_v1/route_quality_reconciliation.json", "Disjoint key reconciliation", "No fabricated access time or automatic exclusion/acceptance", True),
        claim("C06", "Development B yields28545 verified and223 uncertain profile/listing candidates", "research/results/ors_qc_resolution_v1/qc_policy_comparison.json", "60-profile pure-function commute computation", "Conditional synthetic computational counts, not relevance or market availability", True),
        claim("C07", "Development QC alternatives change feasibility and rank composition", "research/results/ors_qc_resolution_delivery_v1/postverification.json", "360 development policy/profile runs and comparison", "Overlap is not correctness against independent relevance ground truth"),
        claim("C08", "KNN-only ID ties required an explicit v1.1 correction", "research/results/ors_scientific_validation_v1_1/final_report.json", "Comparator exact-distance/ID audit", "End-to-end KNN contrast is not pure same-shortlist WSM effect"),
        claim("C09", "NR computational preparation exists separately, without collected judgments", "research/results/prehuman_v1/readiness_report.json", "Four-criterion technical preparation and tests", "No Location criterion; prior NR held-out preparation does not unlock ORS"),
        claim("C10", "Historical XGBoost candidate test metrics have saved independent targets/predictions", "ml/evidence/metrics/xgboost_official_test_metrics.json", "Stage1 metric/identity audit without model loading", "Dataset asking-rent error only; not production-refit or current-market accuracy"),
        claim("C11", "Synthetic asking rents are model-derived multipliers, not independent rent-fairness truth", "research/datasets/benchmark_v1_1/assessment_validation.json", "Frozen assessment provenance", "Synthetic fairness agreement cannot validate market fairness"),
        claim("C12", "Earlier recommendation NDCG/precision claims lack current WSMv4 frozen validation", "research/datasets/evidence_inventory.json", "Phase0 evidence audit", "Do not reuse eight-profile older metrics or model-score-derived labels as v4 effectiveness", False, "UNSUPPORTED_FOR_CURRENT_RELEVANCE")]
    excluded = ["Proven user satisfaction", "Validated recommendation relevance", "Superior NDCG without independent labels", "Real tenant preference accuracy",
                "Real-traffic commute prediction accuracy", "Current-market rent/fairness accuracy from own predictions", "Support for original H1-H4 from invariants", "H5 chance-reference support from raw overlap alone", "Production-refit accuracy borrowed from different evaluated candidate"]
    return {"claims": rows, "explicitly_excluded": excluded, "hypothesis_success_from_computational_proxy": False,
            "strongest_defensible_contribution": "Reproducible constraint-aware synthetic recommendation architecture with genuine frozen ORS road estimates, independent data/score audits and transparent computational sensitivity, without validated relevance or user benefit"}


def execute():
    began = time.monotonic()
    require(platform.system() == "Windows", "Native Windows required")
    require(not OUTPUT.exists(), "Keep existing evidence; new version required")
    require(memory()["available_bytes"] > 384 * 1024 ** 2, "Resource guard")
    before = snapshot()
    protected = prior_integrity()
    ml_before = {p.relative_to(ROOT).as_posix(): sha(p) for name in ("evidence", "data", "exports") for p in sorted((ROOT / "ml" / name).rglob("*")) if p.is_file() and "__pycache__" not in p.parts}
    parent_names = ("ors_commute_acquisition_v2", "ors_scientific_validation_v1_1", "ors_qc_resolution_v1", "ors_qc_resolution_delivery_v1",
        "prehuman_v1", "prehuman_postverification_v1", "final_pre_human_consolidation_v1", "final_pre_human_consolidation_delivery_v1")
    parent_proof = {name: {"manifest_sha256": sha(RESEARCH / "results" / name / "checksums.json"), "verified_members": verify_manifest(RESEARCH / "results" / name)} for name in parent_names}
    _, routing = independently_verify()
    from research.literature.validate_literature import validate_workspace
    literature = validate_workspace()
    properties = read_json(SOURCE / "properties.json")
    profiles = read_json(SOURCE / "tenant_profiles.json")
    splits = read_json(SOURCE / "profile_splits.json")
    require(len(properties) == 2500 and len(profiles) == 200 and len(splits["development"]) == 60 and len(splits["final_held_out"]) == 140, "Entity/split mismatch")
    assessed = sum(bool(p.get("rent_assessment", {}).get("predicted_rent_bdt")) for p in properties)
    require(assessed == 2500, "Incomplete frozen rent assessments")
    xgb = audit_frozen_test()
    matrix = question_matrix()
    require(len(matrix) == 27 and all(r["classification"] in CATEGORIES for r in matrix), "Question coverage")
    protocol = read_json(HERE / "protocol.json")
    require(not protocol["approved"] and not protocol["held_out_ranking_execution_enabled"] and not protocol["final_two_documents_generated"], "Unauthorized scope")
    OUTPUT.mkdir()
    write_once(OUTPUT / "historical_snapshot.json", before)
    write_once(OUTPUT / "ML_input_checksums.json", ml_before)
    write_once(OUTPUT / "authoritative_evidence_verification.json", {"parents": parent_proof, "routing": routing,
        "literature": literature, "frozen_assessments": assessed, "split_sizes": {k: len(v) for k, v in splits.items()},
        "interpretation": "PASS means package/data integrity, not hypothesis or empirical relevance confirmation",
        "prior_master": "research/results/final_pre_human_consolidation_v1/master_research_status.json"})
    write_once(OUTPUT / "question_hypothesis_status_matrix.json", matrix)
    write_once(OUTPUT / "nohuman_evaluation_protocol_DRAFT.json", protocol)
    write_once(OUTPUT / "xgboost_frozen_evidence_audit.json", xgb)
    write_once(OUTPUT / "claim_to_evidence_matrix.json", claim_matrix())
    status_counts = Counter(r["classification"] for r in matrix)
    with (OUTPUT / "question_hypothesis_status_matrix.md").open("x", encoding="utf-8") as stream:
        stream.write("# Stage 1 question/hypothesis audit\n\nOriginal claims remain unchanged. Embedded hypothesis locators are not new registrations.\n\n| Audit ID | Classification | Paper treatment |\n|---|---|---|\n")
        for r in matrix:
            stream.write(f"| {r['audit_id']} | {r['classification']} | {r['final_paper_treatment']} |\n")
    scope = {"recommendation": "COMBINED_FULL_COMPUTATIONAL_PLUS_INPUT_SELECTED_CASE_STUDY", "approval": False,
        "options": [
            {"id": "FULL_200_COMPUTATIONAL", "strength": "All existing synthetic scenarios, no annotation burden; full computational distributions", "limit": "140 held-out ranks remain gated; only seven held-out families, not200 independent people"},
            {"id": "FAMILY_BALANCED_SUBSTUDY", "strength": "Cheap detailed illustration", "limit": "Unnecessarily discards available computational cases if used alone; no equivalence to200"},
            {"id": "COMBINED", "strength": "Full computational coverage after authorization plus fixed input-selected detailed cases", "limit": "Case study not outcome-selected or independent relevance evidence"}],
        "can_process_all_200": "Technically feasible with per-profile bounded allocations and frozen30000-cell matrix; future runtime measured only when authorized",
        "evidence": ["Prior 200-profile readiness artifacts exist", "Prior six-policy x60 development runs completed in363.859 seconds including audits/tests", "No local road graph, new data or annotation required"],
        "current_execution": "No new rankings or perturbation experiments in Stage1; only audits and protocol generation", "held_out_unlock": False,
        "annotation_20_profile_cap_applied": False, "future_controls": protocol["capacity"]}
    write_once(OUTPUT / "recommended_experimental_scope.json", scope)
    write_once(OUTPUT / "held_out_execution_authorization_PROPOSAL.json", {"authorized": False, **protocol["held_out_proposal"],
        "proposed_after_approval": "One versioned computational-only140-profile run with all methods/parameters/QC frozen, all cases reported and no human metrics", "tuning_after_inspection": False})
    decisions = [
        {"id": "D01", "topic": "No-human scope preserves unanswered relevance claims", "decision": "PENDING_SUPERVISOR"},
        {"id": "D02", "topic": "ORS provider amendment", "decision": "PENDING_SUPERVISOR"},
        {"id": "D03", "topic": "Policy B and236 uncertain routes", "decision": "PENDING_SUPERVISOR"},
        {"id": "D04", "topic": "Combined full computational scope", "decision": "PENDING_SUPERVISOR"},
        {"id": "D05", "topic": "Freeze development experiment/control/analysis definitions", "decision": "PENDING"},
        {"id": "D06", "topic": "Explicit held-out computational authorization", "decision": "NOT_AUTHORIZED"},
        {"id": "D07", "topic": "H5 chance reference and H6 subgroup inference", "decision": "PENDING_PROTOCOL"},
        {"id": "D08", "topic": "Final two supervisor documents", "decision": "SEPARATE_AUTHORIZATION_REQUIRED"},
        {"id": "D09", "topic": "Future annotation visibility conflict, if human assessment ever resumes", "decision": "INACTIVE_PENDING_REVIEW"}]
    write_once(OUTPUT / "supervisor_decision_register.json", decisions)
    amendment = {"id": "stage1-nohuman-ORS-provider-QC-amendment-v1", "status": "DRAFT - SUPERVISOR APPROVAL PENDING", "approved": False,
        "registered_provider": "OSRM", "actual": {"provider": "openrouteservice", "profile": "driving-car", "engine": "9.10.0", "graph_date": "2026-09-21T10:31:27Z", "OSM_date_provider_reported": "2026-09-13T23:59:59Z"},
        "measurements": 30000, "proposed_B": {"ACCEPTED": 27283, "ACCEPTED_WITH_CAVEAT": 2481, "REVIEW_REQUIRED": 236},
        "metadata": "Destination03 derived WGS84 separation0.0325244m is NOT its absent ORS offset; known-destination/ODE validation supports a caveated proposal",
        "review": "228 long-snap pairs plus8 modeled-road-zero pairs. Unknown quality never automatically feasible/infeasible; preserve provider zeros and original coordinates",
        "ranking_impact": "QC changes candidate universe and min-max Location normalization; no silent criterion/weight change; frozen v4 components and KNN unchanged",
        "interpretation_limits": ["Synthetic rental points and area anchors", "Modeled car times, not observed traffic or doorstep access", "ORS not OSRM-equivalent", "Frozen stored rents do not validate market fairness"],
        "affected_hypotheses": ["Original H1/H2 and full-method H4 require provider amendment and independent relevance evidence for their original claims", "H5 computational chance-reference test needs a frozen approved design", "Workflow H3 remains human-evidence-dependent"],
        "new_scope": "Independent computational assertions and sensitivity, not renamed successes for original relevance hypotheses", "no_human_collection": True,
        "approval_and_final_docs": "No approval or final two documents generated in Stage1"}
    write_once(OUTPUT / "provider_QC_methodology_amendment_DRAFT.json", amendment)
    audit_text = f"""# Stage 1 scientific audit (not a final supervisor report or paper)

Original source aims: research/results/phase_1/research_contribution.md and original
registered questions/hypotheses. Literature, benchmark, source and parent seals
were inspected; authoritative versions are recorded in authoritative_evidence_verification.json.

## Scientific status

The matrix contains27 original/amended question/hypothesis locators: {dict(status_counts)}.
Original relevance/usefulness claims are not converted into correctness claims.
ORS_RQ4 alone is complete within its narrow60-development-profile QC scope.
RQ5/H5 and RQ6/H6 have computationally testable components; formal H5 chance-reference
and H6 subgroup tests remain unperformed. Other original and NR/ORS relevance
claims require independent human evidence and remain untested/deferred.

Historical XGBoost candidate records match2291 independently recorded test targets.
Metric replay is saved separately. The evaluated candidate fingerprint differs
from the production refit; do not transfer its errors to current production or
claim market truth. Synthetic benchmark rents are model-derived multipliers, so
their fairness agreement is circular evidence, not independent validation.

## Audit findings requiring explicit distinctions

1. Original OSRM methodology remains historically incomplete; genuine ORS evidence
   exists separately, with unapproved provider/QC amendments.
2. Current Policy B proposes29764 accepted/caveated and236 uncertain routes. No
   policy approval or unknown-to-infeasible conversion is authorized here.
3. Older phase3 blinded-annotation rules hide model assessments; later drafts
   display them. Preserve both and flag a future protocol decision, not a silent
   resolution. Human materials are inactive under the new workflow.
4. Corrected KNN-only ID ties can change candidate boundaries. A pure reranking
   experiment needs a matched-shortlist control, not an end-to-end comparator.
5. Old eight-profile recommendation NDCG values predate current WSMv4 and lack its
   complete frozen validation. They cannot fill current effectiveness sections.
6. Historical NR held-out preparation does not unlock ORS. All140 ORS held-out
   rankings remain locked despite technical feasibility of a full computational run.
7. Literature-registry validation confirms recorded consistency/access classes,
   not exhaustive review, independent replication, novelty or publication success.

## Scope and next work

Recommend full200-profile computational coverage after explicit authorization,
plus an input-selected detailed case study. Do not impose the prior annotation-
driven20-profile cap. Frozen30000 routes permit bounded per-profile work without
new API calls, models or maps. Stage1 does not execute new rankings or final
held-out work. Next: development-only no-human harness and bounded experiments,
then frozen methods/QC/analysis and a separate held-out authorization request.

Strongest contribution: reproducible computational architecture, data integrity,
constraint correctness and transparent sensitivity on synthetic data with real
provider road estimates. No validated relevance, user satisfaction, traffic
accuracy, current-market fairness or final scientific superiority follows.

Read DECISIONS_AND_NEXT_STAGE.md for the ordered remaining work. Neither final
comprehensive research/development report nor final academic paper is produced.
"""
    with (OUTPUT / "scientific_audit.md").open("x", encoding="utf-8") as stream:
        stream.write(audit_text)
    with (OUTPUT / "DECISIONS_AND_NEXT_STAGE.md").open("x", encoding="utf-8") as stream:
        stream.write((HERE / "DECISIONS_AND_NEXT_STAGE.md").read_text(encoding="utf-8"))
    print("Stage1 audit prepared:27 question/hypothesis locators; frozen test metric replay PASS; no new rankings", flush=True)
    tests = run_tests()
    require(prior_integrity() == protected, "Protected production/source history changed")
    for path, expected in {**before, **ml_before}.items():
        require(sha(ROOT / path) == expected, "Historical artifact changed")
    diff = subprocess.run(["git", "-c", "safe.directory=" + ROOT.as_posix(), "diff", "--name-only"], cwd=ROOT, capture_output=True, text=True, check=True)
    require(not diff.stdout.strip(), "Tracked modifications")
    report = {"verdict": "PASS", "meaning": "Stage1 audit/protocol preparation complete, NOT research hypotheses satisfied or study approved",
        "question_status_counts": dict(status_counts), "question_hypothesis_locators": len(matrix), "recommended_scope": scope["recommendation"],
        "all_200_computationally_feasible": True, "all_200_new_run_measured": False,
        "held_out_rankings_executed": 0, "new_rankings_executed": 0, "final_two_documents_generated": False,
        "policy_B_approved": False, "supervisor_or_ethics_approval_granted": False, "human_judgments_created": 0,
        "new_routing_API_calls": 0, "historical_research_files_verified": len(before), "ML_files_unchanged": len(ml_before),
        "production_protected_files_verified": len(protected), "tracked_diff": "empty", "test_evidence": tests,
        "runtime_seconds": time.monotonic() - began, "memory": memory(),
        "next_stage": "Development-only no-human computational harness and bounded experiments; explicit frozen-plan/QC authorization before held-out execution; separate final-document authorization afterward"}
    write_once(OUTPUT / "final_stage1_report.json", report)
    write_once(OUTPUT / "reproducibility_manifest.json", {"command": ".\\backend\\.venv\\Scripts\\python.exe -B -m research.nohuman_stage1.run", "python": sys.version,
        "platform": platform.platform(), "packages": {n: version(n) for n in ("numpy", "scipy", "scikit-learn", "pydantic")},
        "source": {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(HERE.iterdir()) if p.is_file()}, "parents": parent_proof,
        "scope": "Audit only; independent target metrics replay, no new inference, rankings, held-out work or final documents"})
    write_once(OUTPUT / "checksums.json", {p.relative_to(OUTPUT).as_posix(): sha(p) for p in sorted(OUTPUT.rglob("*")) if p.is_file()})
    print(json.dumps({k: report[k] for k in ("verdict", "question_status_counts", "historical_research_files_verified", "ML_files_unchanged", "runtime_seconds", "memory")}, indent=2))


def run_tests():
    suites = [(ROOT, ["research.nohuman_stage1.tests", "research.tests.test_protocol_validation", "research.tests.test_literature"]),
        (ROOT, ["research.ors_qc_resolution.tests", "research.ors_integration.tests", "research.ors_integration.comparator_tests"]),
        (ROOT / "backend", ["tests.test_recommendation_part1", "tests.test_recommendation_part2", "tests.test_recommendation_part3", "tests.test_recommendation_part4", "tests.test_recommendation_part5", "tests.test_recommendation_part7"])]
    result = []
    for i, (cwd, modules) in enumerate(suites, 1):
        run = subprocess.run([sys.executable, "-B", "-m", "unittest", *modules], cwd=cwd, capture_output=True, text=True, timeout=240)
        write_once(OUTPUT / f"tests/suite_{i}.json", {"modules": modules, "returncode": run.returncode, "stdout": run.stdout, "stderr": run.stderr})
        require(run.returncode == 0, "Regression failure; preserve and inspect evidence")
        result.append({"modules": modules, "returncode": run.returncode})
    return result


if __name__ == "__main__":
    with patch("socket.socket.connect", side_effect=RuntimeError("Stage1 offline audit prohibits network")):
        execute()
