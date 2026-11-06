"""Build one immutable, supervisor-ready handoff without executing any ranking."""

from collections import Counter
from importlib.metadata import version
import json
from pathlib import Path
import platform
from string import Template
import subprocess
import sys
import time
from unittest.mock import patch

from research.benchmark.common import write_once
from research.routing.windows_native.integrity import ROOT, RESEARCH, read_json, sha
from research.routing.windows_native.safety import memory
from research.routing.openrouteservice_cloud.run import prior_integrity
from research.ors_integration.verify import independently_verify, verify_manifest, require, SOURCE, ACQUISITION
from research.ors_integration.run import snapshot, lines
from research.ors_qc_resolution.workload import select_profiles, development_pool
from .workload import build_options

HERE = Path(__file__).resolve().parent
QC = RESEARCH / "results/ors_qc_resolution_v1"
OUTPUT = RESEARCH / "results/final_pre_human_consolidation_v1"


def validate_spec(spec):
    require(spec["approved"] is False and not spec["collection_enabled"] and not spec["held_out_ranking_execution_enabled"], "Approvals or execution cannot be enabled")
    require(spec["statistics"]["execution_enabled"] is False and spec["metrics"]["not_computed_now"] is True, "No evaluation authorized")
    require(len(spec["methods_current_eight"]) == 8, "Panel bound requires eight methods")
    require("PROPOSED amendment" in spec["statistics"]["proposed_primary_estimand"], "Estimand amendment must be explicit")


def workload_table(options):
    result = ["| Option | Profiles Dev/Held-out | Exact dev pairs / initial judgments | Held-out pairs | Total initial judgments |",
              "|---|---:|---:|---|---|"]
    for o in options:
        result.append(f"| {o['id']} | {len(o['development_profile_ids'])}/{len(o['held_out_profile_ids_input_only'])} | {o['development_pairs_exact']:,} / {o['development_base_judgments_exact']:,} | H unknown, at most {o['held_out_pairs_upper_bound']:,} | {o['base_three_assessor_judgments_expression']}; at most {o['base_judgments_upper_bound']:,} |")
    return "\n".join(result)


def policy_table(policies):
    rows = ["| QC scenario | Accepted/caveated routes | Review routes | Dev feasible pairs | Dev uncertain pairs | Dev zero-verified profiles |",
            "|---|---:|---:|---:|---:|---:|"]
    for name, values in policies.items():
        rows.append(f"| {name} | {values['accepted_or_caveat_routes']:,} | {values['review_required_routes']:,} | {values['total_feasible_profile_listing_pairs']:,} | {values['total_uncertain_profile_listing_pairs']:,} | {len(values['profiles_with_zero_verified_candidates'])} |")
    return "\n".join(rows)


def citations():
    registry_path = RESEARCH / "literature/paper_registry.json"
    registry = {p["id"]: p for p in read_json(registry_path)["papers"]}
    checks = {
        "P14": ("XGBoost: A Scalable Tree Boosting System", "10.1145/2939672.2939785", "https://arxiv.org/abs/1603.02754", "Established prediction algorithm; no application-calibration guarantee"),
        "P25": ("Candidate Set Sampling for Evaluating Top-N Recommendation", "10.1109/WI-IAT59888.2023.00018", "https://arxiv.org/abs/2309.11723", "Candidate selection is part of evaluation; do not infer whole-inventory equivalence"),
        "P27": ("Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure", "10.1111/ecog.02881", "https://research.wright.edu/en/publications/cross-validation-strategies-for-data-with-temporal-spatial-hierar/", "Account for structured dependence; does not validate seven-family significance")}
    evidence, refs = [], []
    for identifier, (title, doi, url, claim) in checks.items():
        paper = registry[identifier]
        require(paper["title"] == title and paper["doi"] == doi and paper["evidence_access"] == "full_text_examined", "Bibliographic evidence mismatch")
        authors = ", ".join(paper["authors"]) if len(paper["authors"]) < 4 else paper["authors"][0] + " et al."
        refs.append(f"- [{identifier}] {authors}. {paper['year']}. {title}. https://doi.org/{doi}")
        evidence.append({"id": identifier, "title": title, "doi": doi, "registry_evidence_access": paper["evidence_access"],
                         "metadata_primary_source_checked": url, "claim": claim,
                         "verification_scope": "Previously examined registry evidence + primary title/author/DOI metadata checked this consolidation; not a new full-text review"})
    refs += ["- [ORS] openrouteservice, Matrix endpoint documentation. https://giscience.github.io/openrouteservice/api-reference/endpoints/matrix/ (transport contract; saved engine/version takes precedence).",
             "- [VINCENTY] T. Vincenty. 1975. Direct and inverse solutions of geodesics on the ellipsoid with application of nested equations. Survey Review 23(176), 88-93. NOAA-hosted paper: https://geodesy.noaa.gov/PUBS_LIB/inverse.pdf"]
    return "\n".join(refs), {"registry_sha256": sha(registry_path), "references": evidence,
        "technical_sources": ["research/routing/openrouteservice_cloud/official_evidence.json", "research/ors_qc_resolution/OFFSET_METHODOLOGY.md"],
        "scope": "Only the listed citations are used; legacy bibliography not silently imported. Publisher-access limitations are not upgraded to new full-text evidence."}


def validate_generated(path, options):
    spec = read_json(path / "prospective_specification_DRAFT.json")
    validate_spec(spec)
    master = read_json(path / "master_research_status.json")
    require(master["approval_granted"] is False and not master["annotation_collection_ready"], "Collection readiness misrepresented")
    require(master["ORS_held_out_rankings_generated_this_stage"] == 0, "Held-out execution")
    for o in options:
        require(o["total_pairs_exact"] is None and o["held_out_pairs_exact"] is None, "Invented exact held-out workload")
        require(o["development_base_judgments_exact"] == 3 * o["development_pairs_exact"], "Judgment arithmetic")
        require(o["base_judgments_upper_bound"] == 3 * o["total_pairs_upper_bound"], "Bound arithmetic")
    paper = (path / "manuscript/paper_draft.md").read_text(encoding="utf-8")
    require("PENDING" in paper and "No labels" in paper and "PROPOSED amendment" in paper, "Paper evidence gates missing")
    require("$workload_table" not in paper and "$policy_table" not in paper, "Unrendered manuscript")


def execute():
    began = time.monotonic()
    require(platform.system() == "Windows", "Native Windows required")
    require(not OUTPUT.exists(), "Preserve existing consolidation versions")
    require(memory()["available_bytes"] > 384 * 1024 ** 2, "Resource guard")
    before = snapshot()
    protected = prior_integrity()
    names = ("ors_qc_resolution_v1", "ors_qc_resolution_delivery_v1", "ors_scientific_validation_v1", "ors_scientific_validation_v1_1",
             "ors_scientific_validation_delivery_v1", "ors_scientific_validation_postcheck_v1", "prehuman_v1", "prehuman_postverification_v1")
    seals = {name: {"members_verified": verify_manifest(RESEARCH / "results" / name), "manifest_sha256": sha(RESEARCH / "results" / name / "checksums.json")} for name in names}
    raw, independent = independently_verify()
    qc = read_json(QC / "final_readiness_report.json")
    policies = read_json(QC / "qc_policy_comparison.json")
    nr = read_json(RESEARCH / "results/prehuman_v1/readiness_report.json")
    nr_post = read_json(RESEARCH / "results/prehuman_postverification_v1/final_integrity.json")
    require(sha(RESEARCH / "results/prehuman_v1/prehuman_handoff.zip") == nr_post["archive_sha256"], "Historical NR archive drift")
    for path, expected in read_json(RESEARCH / "results/ors_qc_resolution_delivery_v1/file_inventory_sha256.json").items():
        require(sha(ROOT / path) == expected, "QC delivery source/evidence drift")
    overlay = RESEARCH / "datasets/benchmark_ors_commute_v1"
    for path, expected in read_json(overlay / "dataset_manifest.json")["files"].items():
        require(sha(overlay / path) == expected, "Derived dataset overlay drift")
    require(qc["technical_investigation"] == "PASS" and qc["human_judgments"] == 0 and not qc["scientific_approval_granted"], "QC authoritative state discrepancy")
    b = policies["B_METADATA_AWARE"]
    require(b["route_status_counts"] == {"ACCEPTED": 27283, "ACCEPTED_WITH_CAVEAT": 2481, "REVIEW_REQUIRED": 236}, "Policy B count mismatch")
    require(b["total_feasible_profile_listing_pairs"] == 28545 and b["total_uncertain_profile_listing_pairs"] == 223 and b["profiles_with_uncertainty"] == 44, "Manuscript candidate counts must match evidence")
    require(nr["main_pool_pairs_proposed"] == 12818 and nr["nominal_main_judgments_before_repeats"] == 38454 and not nr["collection_enabled"], "NR proposal differs")
    require(nr_post["final_cli_rejects_draft_approval_before_reading_missing_annotations"], "NR approval guard not evidenced")
    for path, expected in nr["source_files"].items():
        require(sha(ROOT / path) == expected, "NR preparation source drift")
    with (QC / "quality_overlays/B_METADATA_AWARE.jsonl").open() as stream:
        quality = {(r["listing_id"], r["destination_id"]): r for line in stream for r in [json.loads(line)]}
    require(set(quality) == set(raw) and len(quality) == 30000, "Quality overlay lineage")
    for pair, row in raw.items():
        row.update({k: quality[pair][k] for k in ("quality_status", "reasons", "caveats")})
    profiles = read_json(SOURCE / "tenant_profiles.json")
    original_pool = read_json(SOURCE / "annotation_pool.json")
    sample20, sample10 = select_profiles(profiles, 2), select_profiles(profiles, 1)
    # Read only already-sealed DEVELOPMENT outputs. No rank function is invoked.
    counts, pools, audit = {}, {}, []
    for profile in profiles:
        if profile["partition"] != "development":
            continue
        result = read_json(QC / "development_INTERNAL/B_METADATA_AWARE" / (profile["id"] + ".json"))
        require(result["partition"] == "development", "Ranking partition mismatch")
        pool = development_pool(profile, result, original_pool, raw)
        require(all(set(ids) <= set(pool) for ids in result["methods"].values()), "Dropped Top10 nomination")
        require(len(pool) <= 86, "Eight-condition pool bound violated")
        counts[profile["id"]], pools[profile["id"]] = len(pool), sorted(pool)
        audit.append({"profile_id": profile["id"], "partition": "development", "pair_count": len(pool),
                      "all_eight_method_top10_nominations_preserved": True, "listing_ids_INTERNAL": sorted(pool), "sources_INTERNAL": pool})
    require(len(counts) == 60, "Development pool audit missing")
    options = build_options(profiles, sample20, sample10, counts)
    option_b = options[1]
    require(option_b["development_pairs_exact"] == 318 and option_b["development_base_judgments_exact"] == 954 and option_b["base_judgments_upper_bound"] == 4566, "Prior 20-profile proposal not reproduced")
    specification = read_json(HERE / "prospective_specification.json")
    validate_spec(specification)
    refs, provenance = citations()
    OUTPUT.mkdir()
    write_once(OUTPUT / "historical_snapshot.json", before)
    write_once(OUTPUT / "independent_source_integrity.json", {"seals": seals, "route_verification": independent,
        "production_source_model_protected_files": len(protected), "NR_source_files_verified": len(nr["source_files"]), "new_rankings_executed": 0})
    write_once(OUTPUT / "prospective_specification_DRAFT.json", specification)
    write_once(OUTPUT / "study_scope_comparison.json", {"options": options, "recommendation": "B_BALANCED_20_CURRENT_PANEL",
        "rationale": "Resource-feasible input-balanced substudy with two scenarios per family and complete declared Top10 union; no relevance outcomes used",
        "exact_full_or_heldout_counts_available": False, "reason": "Held-out rankings remain locked. Constructing exact nominations would violate authorization.",
        "no_scope_approved": True, "full_original_programme_complete": False})
    lines(OUTPUT / "annotation_INTERNAL/development_pool_coverage.jsonl", audit)
    write_once(OUTPUT / "input_only_profile_selection_DRAFT.json", {"B_20": sample20, "C_10": sample10, "selection": "Inherited SHA256 seed-42 ID order; no outcome replacements", "held_out_pools_constructed": 0})
    authoritative = {
        "original_osrm": {"path": "research/datasets/benchmark_v1_3", "status": "Original registered method, no successful measurements; not completed by ORS"},
        "ors_acquisition": {"path": "research/results/ors_commute_acquisition_v2", "status": "PASS 30000 routes; engine9.10.0 driving-car; not traffic observations"},
        "ors_integration": {"path": "research/results/ors_scientific_validation_v1_1", "status": "Corrected ID-tie comparator authoritative over v1 comparator; full hybrid unaffected"},
        "ors_qc": {"path": "research/results/ors_qc_resolution_v1", "status": "Technical PASS, proposed B, no approval"},
        "ors_qc_postcheck": {"path": "research/results/ors_qc_resolution_delivery_v1", "status": "Independent coverage, blinding and source verification PASS"},
        "nr_noncommute": {"path": "research/results/prehuman_v1", "status": "Separate four-criterion technical PRE-HUMAN READY; 12818 proposed pairs, collection disabled; 140 prior NR held-out preparations do not unlock ORS"},
        "nr_postcheck": {"path": "research/results/prehuman_postverification_v1", "status": "Guard/blinding/archive integrity PASS; no human evidence"}}
    master = {"id": "dhakanest-final-prehuman-consolidation-v1", "verdict": "PRE-HUMAN CONSOLIDATED", "meaning": "Technical decision package, NOT approval or empirical completion",
        "technical_consolidation_complete": True, "approval_granted": False, "annotation_collection_ready": False,
        "authoritative": authoritative, "seal_integrity": seals,
        "superseded_or_conditional": [
            {"artifact": "ors_commute_acquisition_v1", "scope": "Blocked attempt; preserved, not source of successful routes"},
            {"artifact": "ors_commute_verification_v1", "scope": "Incomplete optional-offset summary; corrected by v2"},
            {"artifact": "ors_scientific_validation_v1 KNN-only ordering/pool", "scope": "Use v1.1 correction for comparator/nominations; v1 hybrid and QC remain evidence"},
            {"artifact": "3419-item ORS conservative development draft", "scope": "Valid separate proposal under A, not equivalent to 318-item B six-profile sample"},
            {"artifact": "phase4 noroute and historical NR manuscript", "scope": "Preserved predecessor/NR-scope evidence; old no-route statements are historical, not current ORS state"}],
        "proposed_policy": {"id": "B_METADATA_AWARE", "approved": False, "route_counts": b["route_status_counts"], "uncertain_candidates": "Unknown, not infeasible"},
        "raw_ors_manifest_sha256": sha(ACQUISITION / "checksums.json"), "qc_manifest_sha256": sha(QC / "checksums.json"),
        "dataset_lineage": {"frozen_entities": "research/datasets/benchmark_v1_1", "route_keys": "research/datasets/benchmark_v1_2/routing", "ORS_raw": authoritative["ors_acquisition"]["path"], "derived_overlay": "research/datasets/benchmark_ors_commute_v1"},
        "human_judgments": 0, "effectiveness_metrics": None, "agreement": None, "significance": None,
        "ORS_held_out_rankings_generated_this_stage": 0, "new_rankings_any_variant": 0, "new_routing_requests": 0,
        "remaining_approvals": specification["pending"], "study_recommendation": option_b["id"],
        "exact_heldout_pool_sizes": "UNKNOWN_BY_DESIGN until explicitly authorized preparation", "NR_pool_and_ORS_pool_interchangeable": False}
    write_once(OUTPUT / "master_research_status.json", master)
    review = f"""# Policy B recommendation for supervisor review

DRAFT - NOT APPROVED. All 30,000 original routes remain unchanged.

Proposed classification: 27,283 ACCEPTED, 2,481 ACCEPTED_WITH_CAVEAT, 236 REVIEW_REQUIRED.
The original uncertainty partition is 2,481 missing-only + 209 long-only + 19 overlap + eight zeros.
The 19 overlap cases still have long-snap review after missing-offset resolution; no double counting.

Destination-03 has valid snap coordinates. Independent WGS84 coordinate separation is
0.032524423882 m, not the absent ORS offset. Eleven known destination offsets differ
by at most 0.071410586 m. Independent geodesic ODE checks pass; no provider field is
filled. Policy B retains a separate derived quantity and caveat, with a 1 m guard.

The remaining 236 are 228 pairs from 19 long-snapped origins plus eight road-zero
pairs. Long reported offsets are 152.81-203.07 m, median176.93 m. Synthetic point
access cannot be verified from a snap alone. Zero endpoints share a road snap but
original points differ by16.83-48.23 m; do not invent nonzero travel or assume zero
doorstep travel. Unknown required-route quality stays UNKNOWN, not a commute failure.

{policy_table(policies)}

Policy B has 28,545 verified development candidate pairs, 223 uncertain pairs in44
profiles, median424 verified candidates and no zero-verified profiles. Changing QC
can alter survivor-based Location normalization; scenarios are not effectiveness
results. Relative to B, 100 m changes12 hybrid Top10 outputs; 200/250 m change4;
zero acceptance changes2633 Location scores without changing hybrid Top10 outputs.

Recommend B because the missing-metadata evidence is independently validated while
retaining inherited150 m and zero-review conservatism, NOT because of better ranks.
Approval must cover provider change, caveats, long/zero treatment, uncertainty,
synthetic locations and conditional Location normalization. No held-out policy
outcomes or human relevance were used. Raw/model/production files remain immutable.
"""
    with (OUTPUT / "POLICY_B_REVIEW.md").open("x", encoding="utf-8") as stream:
        stream.write(review)
    table = workload_table(options)
    with (OUTPUT / "SUPERVISOR_HANDOFF.md").open("x", encoding="utf-8") as stream:
        stream.write(Template((HERE / "HANDOFF.template.md").read_text(encoding="utf-8")).substitute(workload_table=table))
    (OUTPUT / "manuscript").mkdir()
    with (OUTPUT / "manuscript/paper_draft.md").open("x", encoding="utf-8") as stream:
        stream.write(Template((HERE / "manuscript.template.md").read_text(encoding="utf-8")).substitute(workload_table=table, policy_table=policy_table(policies), references=refs))
    write_once(OUTPUT / "manuscript/citation_provenance.json", provenance)
    validate_generated(OUTPUT, options)
    print("Consolidated source lineage; exact development pools and three conditional workload options prepared", flush=True)
    tests = run_tests()
    require(prior_integrity() == protected, "Production/model/source history changed")
    for path, expected in before.items():
        require(sha(ROOT / path) == expected, "Historical research file changed")
    diff = subprocess.run(["git", "-c", "safe.directory=" + ROOT.as_posix(), "diff", "--name-only"], cwd=ROOT, capture_output=True, text=True, check=True)
    require(not diff.stdout.strip(), "Tracked modifications")
    report = {"verdict": "PRE-HUMAN CONSOLIDATED", "technical_consolidation": "PASS", "approval_or_annotation_ready": False,
        "recommended_option": option_b, "exact_heldout_workload": None, "unknown_reason": "Held-out rank execution explicitly prohibited",
        "manuscript": "Complete pre-human draft; human results, significance and scientific conclusions PENDING",
        "remaining_human_dependent": specification["pending"], "tests": tests, "new_rankings_executed": 0,
        "new_API_requests": 0, "human_labels_created": 0, "historical_files_verified": len(before),
        "source_model_production_protected_files_verified": len(protected), "tracked_diff": "empty",
        "elapsed_seconds": time.monotonic() - began, "memory": memory()}
    write_once(OUTPUT / "final_consolidation_report.json", report)
    write_once(OUTPUT / "reproducibility_manifest.json", {"command": ".\\backend\\.venv\\Scripts\\python.exe -B -m research.consolidation.run", "python": sys.version,
        "platform": platform.platform(), "packages": {n: version(n) for n in ("numpy", "scipy", "scikit-learn", "pydantic", "threadpoolctl")},
        "source": {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(HERE.iterdir()) if p.is_file()},
        "parent_seals": seals, "network": "Blocked", "rank_execution": "None; existing development output read-only"})
    write_once(OUTPUT / "checksums.json", {p.relative_to(OUTPUT).as_posix(): sha(p) for p in sorted(OUTPUT.rglob("*")) if p.is_file()})
    print(json.dumps({"verdict": report["verdict"], "historical_files_verified": len(before), "elapsed_seconds": report["elapsed_seconds"],
        "memory": report["memory"], "workloads": [{k: o[k] for k in ("id", "development_pairs_exact", "development_base_judgments_exact", "total_pairs_exact", "base_judgments_upper_bound", "all_decisions_planning_budget_at_bound", "aggregate_person_hours_at_bound_by_minutes_per_initial_or_repeat")} for o in options]}, indent=2))


def run_tests():
    suites = [(ROOT, ["research.consolidation.tests", "research.ors_qc_resolution.tests"]),
              (ROOT, ["research.noncommute.tests", "research.preassessment.tests"]),
              (ROOT, ["research.tests.test_manifest", "research.tests.test_protocol_validation", "research.tests.test_annotation_pool"]),
              (ROOT / "backend", ["tests.test_recommendation_part1", "tests.test_recommendation_part2", "tests.test_recommendation_part3", "tests.test_recommendation_part4", "tests.test_recommendation_part5", "tests.test_recommendation_part7"])]
    results = []
    for i, (cwd, modules) in enumerate(suites, 1):
        call = subprocess.run([sys.executable, "-B", "-m", "unittest", *modules], cwd=cwd, capture_output=True, text=True, timeout=240)
        write_once(OUTPUT / f"tests/suite_{i}.json", {"modules": modules, "returncode": call.returncode, "stdout": call.stdout, "stderr": call.stderr})
        require(call.returncode == 0, "Regression failure: inspect saved evidence")
        results.append({"modules": modules, "returncode": call.returncode})
    return results


if __name__ == "__main__":
    with patch("socket.socket.connect", side_effect=RuntimeError("Offline consolidation prohibits network")):
        execute()
