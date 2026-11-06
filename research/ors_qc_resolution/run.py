"""Execute immutable offline QC alternatives and DEVELOPMENT-ONLY sensitivity."""

from collections import Counter, defaultdict
from copy import deepcopy
import json
import math
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import time
from unittest.mock import patch

from research.benchmark.common import write_once, request_schema
from research.routing.windows_native.integrity import ROOT, RESEARCH, read_json, digest, sha
from research.routing.windows_native.safety import memory
from research.routing.openrouteservice_cloud.run import prior_integrity
from research.ors_integration.verify import independently_verify, verify_manifest, require, SOURCE, ACQUISITION
from research.ors_integration.quality import classify as original_classify
from research.ors_integration.run import snapshot, lines, describe, draft_export
from .geodesic import inverse, short_line_ode
from .policies import SCENARIOS, POLICY_SPECIFICATION, classify
from .workload import select_profiles, development_pool

HERE = Path(__file__).resolve().parent
OUTPUT = RESEARCH / "results/ors_qc_resolution_v1"
PREVIOUS = RESEARCH / "results/ors_scientific_validation_v1_1"


def point(location):
    return {"latitude": location[1], "longitude": location[0]}


def finite_summary(values):
    return {"count": len(values), "min": min(values) if values else None,
            "median": statistics.median(values) if values else None, "max": max(values) if values else None}


def geometry_and_audit(index):
    nodes, routes, issues, partition = {}, {}, defaultdict(list), defaultdict(list)
    for pair, row in index.items():
        geometry = {}
        for side, identifier, original, snap in (("source", pair[0], row["origin"], row["source_snap"]), ("destination", pair[1], row["target"], row["destination_snap"])):
            key = side, identifier
            if key not in nodes:
                nodes[key] = {"id": identifier, "side": side, "original": original, "snapped": point(snap["location"]),
                              "provider_offset_field_present": "snapped_distance" in snap,
                              "provider_reported_offset_m": snap.get("snapped_distance"),
                              "derived_coordinate_to_snap_m": inverse(original, point(snap["location"])),
                              "derived_method": "Vincenty inverse WGS84; NOT ORS-reported offset"}
            require(nodes[key]["original"] == original and nodes[key]["snapped"] == point(snap["location"]), "Inconsistent coordinate snapshot")
            require(nodes[key]["provider_reported_offset_m"] == snap.get("snapped_distance"), "Inconsistent offset metadata")
            geometry[side] = nodes[key]
        routes[pair] = geometry
        tags = []
        if row["destination_snap"].get("snapped_distance") is None:
            tags.append("M_MISSING_DESTINATION_OFFSET")
        if row["source_snap"].get("snapped_distance", 0) > 150:
            tags.append("L_LONG_ORIGIN")
        if row["distance_meters"] == 0 or row["duration_seconds"] == 0:
            tags.append("Z_ZERO_PROVIDER")
        old = original_classify(row)
        require(bool(tags) == (old["quality_status"] == "REVIEW_REQUIRED"), "Unaccounted uncertainty source")
        for tag in tags:
            issues[tag].append(row["physical_key"])
        partition[" & ".join(tags) if tags else "NONE"].append(row["physical_key"])
    require(sum(len(v) for v in partition.values()) == len(index) == 30000, "Partition cardinality")
    require(sum(len(v) for k, v in partition.items() if k != "NONE") == 2717, "Review population discrepancy")
    require(len(set(k for values in partition.values() for k in values)) == 30000, "Partition duplicate")
    calibration = []
    for node in nodes.values():
        reported = node["provider_reported_offset_m"]
        if reported is not None:
            error = node["derived_coordinate_to_snap_m"] - reported
            calibration.append({"id": node["id"], "side": node["side"], "provider_reported_offset_m": reported,
                                "derived_coordinate_to_snap_m": node["derived_coordinate_to_snap_m"], "signed_difference_m": error,
                                "tolerance_m": max(1., .01 * reported), "within_tolerance": abs(error) <= max(1., .01 * reported)})
    destination_calibration = [r for r in calibration if r["side"] == "destination"]
    require(len(destination_calibration) == 11, "Known destination count")
    # Validate missing destination, known destinations and every long origin
    # against an independent numerical ellipsoid geodesic solver.
    independent = []
    for node in nodes.values():
        if node["side"] == "destination" or (node["provider_reported_offset_m"] or 0) > 150:
            check = short_line_ode(node["original"], node["snapped"])
            difference = abs(check - node["derived_coordinate_to_snap_m"])
            require(difference <= .001, "Independent WGS84 solver disagreement")
            independent.append({"id": node["id"], "side": node["side"], "ode_separation_m": check, "vincenty_separation_m": node["derived_coordinate_to_snap_m"], "absolute_difference_m": difference})
    require(all(r["within_tolerance"] for r in destination_calibration), "Known destination calibration failed; metadata-aware scenarios blocked")
    long_origins = []
    for (side, identifier), node in nodes.items():
        if side == "source" and (node["provider_reported_offset_m"] or 0) > 150:
            long_origins.append({**node, "listing_id": identifier, "route_evidence": [
                {"physical_key": row["physical_key"], "logical_pair_id": row["logical_pair_id"], "destination_id": pair[1], "batch_id": row["batch_id"]}
                for pair, row in index.items() if pair[0] == identifier],
                "interpretation": "Technically valid provider snap; synthetic off-road displacement and actual access remain geographically uncertain"})
    missing = [n for n in nodes.values() if n["side"] == "destination" and n["provider_reported_offset_m"] is None]
    require(len(missing) == 1 and missing[0]["id"] == "destination-03", "Missing-offset destination discrepancy")
    evidence = []
    for path in sorted((ACQUISITION / "batches").glob("*.json")):
        b = read_json(path)
        for j, d in enumerate(b["request"]["targets"]):
            if d["id"] == "destination-03":
                node = b["payload"]["response"]["destinations"][j]
                require("snapped_distance" not in node, "Expected absent field, not invented null")
                evidence.append({"capture": path.relative_to(ROOT).as_posix(), "capture_sha256": sha(path),
                    "batch_id": b["request"]["batch_id"], "destination_matrix_index": j, "saved_provider_node": node,
                    "response_http_sha256": b["payload"]["response_http_sha256"]})
    zero_rows = []
    for pair, row in index.items():
        if row["distance_meters"] == 0 or row["duration_seconds"] == 0:
            zero_rows.append({**{k: row[k] for k in ("physical_key", "logical_pair_id", "listing_id", "destination_id", "origin", "target", "source_snap", "destination_snap", "distance_meters", "duration_seconds", "batch_id", "response_http_sha256")},
                "original_coordinates_coincide": row["origin"] == row["target"],
                "snapped_coordinates_coincide": row["source_snap"]["location"] == row["destination_snap"]["location"],
                "derived_original_endpoint_separation_m": inverse(row["origin"], row["target"]),
                "provider_zero_confirmed_by_independent_scalar_replay": True,
                "alternatives": ["Valid modeled zero-length ROAD path", "Valid provider result, spatially ambiguous access", "Review required for primary door-to-door interpretation"],
                "raw_values_changed": False})
    reconciliation = {"all_routes": 30000, "review_required_union": 2717, "accepted_original": 27283,
        "issue_counts_overlapping": {k: len(v) for k, v in issues.items()}, "disjoint_partition_counts": {k: len(v) for k, v in partition.items()},
        "issue_physical_keys": dict(issues), "disjoint_physical_keys": dict(partition), "other_uncertainty_sources": [],
        "pairwise_intersections": {a + " / " + b: sorted(set(issues[a]) & set(issues[b])) for a in issues for b in issues if a < b}}
    return routes, nodes, calibration, independent, long_origins, {**missing[0], "capture_evidence": evidence,
        "known_destination_comparison": destination_calibration, "numerically_resolved": True,
        "missing_provider_metadata_restored": False, "proposed_classification": "ACCEPTED_WITH_CAVEAT under Policy B; approval pending"}, zero_rows, reconciliation


def compare(current, reference):
    old_locations, new_locations = reference["all_survivor_location_scores"], current["all_survivor_location_scores"]
    common = set(old_locations) & set(new_locations)
    deltas = [abs(new_locations[i] - old_locations[i]) for i in common]
    methods = {}
    for name, ids in current["methods"].items():
        previous = reference["methods"][name]
        both = set(ids) | set(previous)
        methods[name] = {"top10_same_order": ids == previous, "top10_same_members": set(ids) == set(previous),
            "top10_jaccard_descriptive_only": len(set(ids) & set(previous)) / len(both) if both else 1.,
            "gained_ids": sorted(set(ids) - set(previous)), "lost_ids": sorted(set(previous) - set(ids))}
    return {"common_candidate_count": len(common), "gained_feasible_ids": sorted(set(new_locations) - set(old_locations)),
        "lost_feasible_ids": sorted(set(old_locations) - set(new_locations)), "location_score_absolute_changes": finite_summary(deltas),
        "common_locations_changed": sum(d > 1e-10 for d in deltas), "methods": methods,
        "interpretation": "Algorithm-input/output sensitivity only; no relevance or superiority finding"}


def execute():
    began = time.monotonic()
    require(platform.system() == "Windows", "Native Windows required")
    require(not OUTPUT.exists(), "Version exists: preserve it, do not overwrite")
    require(memory()["available_bytes"] > 384 * 1024 ** 2, "Insufficient RAM")
    historical = snapshot()
    protected = prior_integrity()
    for name in ("ors_scientific_validation_v1", "ors_scientific_validation_v1_1", "ors_scientific_validation_postcheck_v1", "ors_scientific_validation_delivery_v1"):
        verify_manifest(RESEARCH / "results" / name)
    ds = RESEARCH / "datasets/benchmark_ors_commute_v1"
    for name, expected in read_json(ds / "dataset_manifest.json")["files"].items():
        require(sha(ds / name) == expected, "Prior dataset overlay changed")
    OUTPUT.mkdir()
    write_once(OUTPUT / "historical_snapshot.json", historical)
    # Prospective scenario rules and input-only profile selection precede all
    # geometry calibration, candidate outcomes and rank sensitivity results.
    write_once(OUTPUT / "policy_scenarios_DRAFT.json", POLICY_SPECIFICATION)
    profiles = read_json(SOURCE / "tenant_profiles.json")
    selected = select_profiles(profiles)
    write_once(OUTPUT / "input_only_profile_sample_DRAFT.json", {"selection": selected, "method": "SHA256 deterministic seed-42, two per original family; no outcome-based replacement",
        "held_out_rankings": "LOCKED", "not_whole_benchmark_equivalent": True})
    write_once(OUTPUT / "execution_configuration.json", {"policy_sha256": sha(OUTPUT / "policy_scenarios_DRAFT.json"),
        "source": {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(HERE.iterdir()) if p.is_file()},
        "parent_result_manifest_sha256": sha(PREVIOUS / "checksums.json"), "api_requests": 0,
        "sensitivity_partitions": ["development"], "approval_granted": False, "held_out_rankings": "LOCKED"})
    index, verification = independently_verify()
    write_once(OUTPUT / "independent_acquisition_verification.json", verification)
    geometry, nodes, calibration, independent, long_origins, destination, zeros, reconciliation = geometry_and_audit(index)
    write_once(OUTPUT / "route_quality_reconciliation.json", reconciliation)
    write_once(OUTPUT / "destination03_investigation.json", destination)
    write_once(OUTPUT / "long_snap_origins.json", {"origins": long_origins, "provider_offset_summary_m": finite_summary([r["provider_reported_offset_m"] for r in long_origins]),
        "derived_separation_summary_m": finite_summary([r["derived_coordinate_to_snap_m"] for r in long_origins])})
    write_once(OUTPUT / "zero_route_investigation.json", zeros)
    write_once(OUTPUT / "coordinate_offset_validation.json", {"ellipsoid": {"a_m": 6378137., "inverse_flattening": 298.257223563},
        "method": "Vincenty 1975 WGS84 inverse; independent SciPy ellipsoid-geodesic ODE endpoint solver",
        "not_route_measurements": True, "never_provider_offsets": True, "known_offset_comparisons": calibration,
        "independent_ode_comparisons": independent, "known_destination_pass": True,
        "all_known_offsets_within_tolerance": all(r["within_tolerance"] for r in calibration),
        "max_absolute_provider_difference_m": max(abs(r["signed_difference_m"]) for r in calibration),
        "rounding_and_semantics": "Snap coordinates rounded to 6 decimals; provider projection/distance model unspecified. Agreement tolerance is not proof of identical semantics.",
        "sources": ["https://geodesy.noaa.gov/PUBS_LIB/inverse.pdf", "https://geodesy.noaa.gov/TOOLS/Inv_Fwd/Inv_Fwd.html"]})
    print("Reconciled 2717 uncertain routes; independent WGS84 checks passed", flush=True)
    from research.ors_integration.adapter import service, feasibility, check_access, rank_development
    from research.ors_integration.comparator_revision import correct_result
    from app.services.listing_eligibility import is_recommendation_eligible
    from threadpoolctl import threadpool_limits
    homes = read_json(SOURCE / "properties.json")
    base = [h for h in homes if is_recommendation_eligible(h)]
    development = [p for p in profiles if p["partition"] == "development"]
    splits = read_json(SOURCE / "profile_splits.json")
    require({p["id"] for p in development} == set(splits["development"]), "Development identity drift")
    summaries, per_policy = {}, {}
    for scenario in SCENARIOS:
        scenario_id = scenario["id"]
        counts, pair_output = Counter(), []
        for pair, row in index.items():
            row.update(classify(row, geometry[pair], scenario, True))
            counts[row["quality_status"]] += 1
            pair_output.append({"physical_key": row["physical_key"], "logical_pair_id": row["logical_pair_id"], "listing_id": pair[0], "destination_id": pair[1],
                                "quality_status": row["quality_status"], "reasons": row["reasons"], "caveats": row["caveats"], "raw_values_unchanged": True})
        lines(OUTPUT / "quality_overlays" / (scenario_id + ".jsonl"), pair_output)
        del pair_output
        require(sum(counts.values()) == 30000, "Scenario domain loss")
        rows = []
        for profile in development:
            require(profile["partition"] == "development", "Held-out sensitivity prohibited")
            require(memory()["working_bytes"] < 600 * 1024 ** 2 and memory()["available_bytes"] > 128 * 1024 ** 2, "Resource stop condition")
            start = time.monotonic()
            request = request_schema().model_validate(profile["request"])
            hard = service.filter_recommendation_candidates(base, request)
            states, commute = feasibility(hard, request, index)
            with threadpool_limits(limits=1):
                scored = service.score_destination_access(commute_response=commute, preferences=request)
                check_access(commute, scored, request)
                result = correct_result(rank_development(profile, homes, request, commute, scored), homes, request)
            result["qc_scenario"] = scenario_id
            result["not_approved"] = True
            original = read_json(PREVIOUS / "development_INTERNAL_rankings" / (profile["id"] + ".json"))
            if scenario_id == "A_CONSERVATIVE":
                require(result["methods"] == original["methods"] and result["full_ranked_top10"] == original["full_ranked_top10"], "Policy A does not reproduce sealed corrected reference")
            result["sensitivity_vs_A"] = compare(result, original)
            write_once(OUTPUT / "development_INTERNAL" / scenario_id / (profile["id"] + ".json"), result)
            c = Counter(s["status"] for s in states.values())
            rows.append({"profile_id": profile["id"], "family": profile["family"], "partition": "development",
                "hard_candidates": len(states), "feasible_candidates": c["COMMUTE_FEASIBLE"], "uncertain_candidates": c["REVIEW_REQUIRED"],
                "infeasible_candidates": c["COMMUTE_VIOLATION"], "known_violation_among_uncertain": sum(bool(s["known_violating_destinations"]) for s in states.values() if s["status"] == "REVIEW_REQUIRED"),
                "comparison": result["sensitivity_vs_A"], "processing_seconds": time.monotonic() - start})
        require({p.stem for p in (OUTPUT / "development_INTERNAL" / scenario_id).glob("*.json")} == set(splits["development"]), "Partition leakage")
        write_once(OUTPUT / "development_sensitivity" / (scenario_id + ".json"), rows)
        per_policy[scenario_id] = rows
        summaries[scenario_id] = {"route_status_counts": dict(counts), "accepted_or_caveat_routes": counts["ACCEPTED"] + counts["ACCEPTED_WITH_CAVEAT"],
            "review_required_routes": counts["REVIEW_REQUIRED"], "feasible_candidate_distribution": describe([r["feasible_candidates"] for r in rows]),
            "total_feasible_profile_listing_pairs": sum(r["feasible_candidates"] for r in rows), "total_uncertain_profile_listing_pairs": sum(r["uncertain_candidates"] for r in rows),
            "profiles_with_uncertainty": sum(r["uncertain_candidates"] > 0 for r in rows), "profiles_with_zero_verified_candidates": [r["profile_id"] for r in rows if not r["feasible_candidates"]],
            "zero_verified_all_uncertain": sum(r["feasible_candidates"] == 0 and r["uncertain_candidates"] == r["hard_candidates"] for r in rows),
            "hybrid_top10_order_changed_profiles_vs_A": sum(not r["comparison"]["methods"]["ORS_HYBRID_v1"]["top10_same_order"] for r in rows),
            "hybrid_top10_members_changed_profiles_vs_A": sum(not r["comparison"]["methods"]["ORS_HYBRID_v1"]["top10_same_members"] for r in rows),
            "common_location_scores_changed": sum(r["comparison"]["common_locations_changed"] for r in rows),
            "outcome_metrics": "None; descriptive sensitivity is not accuracy, relevance or superiority", "approved": False}
        print(f"Completed {scenario_id}: development-only 60 profiles", flush=True)
    write_once(OUTPUT / "qc_policy_comparison.json", summaries)
    # Restore B for construction of a proposed reduced-workload DEVELOPMENT pool.
    proposed = next(s for s in SCENARIOS if s["id"] == "B_METADATA_AWARE")
    for pair, row in index.items():
        row.update(classify(row, geometry[pair], proposed, True))
    original_pool = read_json(SOURCE / "annotation_pool.json")
    home_map = {h["id"]: h for h in homes}
    selected_ids = {i for ids in selected["development"].values() for i in ids}
    sample_items, internal = [], []
    for profile in development:
        if profile["id"] not in selected_ids:
            continue
        result = read_json(OUTPUT / "development_INTERNAL/B_METADATA_AWARE" / (profile["id"] + ".json"))
        pool = development_pool(profile, result, original_pool, index)
        require(all(set(ids) <= set(pool) for ids in result["methods"].values()), "Top10 nomination omitted")
        for i, sources in sorted(pool.items()):
            item = draft_export({}, profile, home_map[i], index)
            require(all(c["quality_status"] in {"ACCEPTED", "ACCEPTED_WITH_CAVEAT"} for c in item["commutes"]), "Uncertain draft route")
            sample_items.append(item)
            internal.append({"draft_item_id": item["draft_item_id"], "profile_id": profile["id"], "listing_id": i, "sources_INTERNAL": sources})
    lines(OUTPUT / "annotation_DRAFT/small_development_blinded_items.jsonl", sample_items)
    lines(OUTPUT / "annotation_INTERNAL/pool_lineage.jsonl", internal)
    heldout_count = sum(len(v) for v in selected["final_held_out"].values())
    workload = {"status": "DRAFT_SUPERVISOR_AND_ETHICS_APPROVAL_PENDING", "development_profiles": sorted(selected_ids),
        "selected_development_count": len(selected_ids), "selected_held_out_count_input_only": heldout_count,
        "development_unique_pairs": len(sample_items), "development_judgments_three_assessors": 3 * len(sample_items),
        "held_out_max_unique_pairs_bound": heldout_count * 86, "held_out_judgments_max_bound": heldout_count * 86 * 3,
        "combined_max_judgments_bound": 3 * len(sample_items) + heldout_count * 86 * 3,
        "bound_basis": "8 current engineering conditions x 10 nominations + at most 4 random eligible + 2 hard negatives per profile; deduplicated within profile",
        "old_development_items": 3419, "old_development_judgments": 10257,
        "scopes_not_equivalent": "Small 20-profile family-balanced substudy, not the original 200-profile benchmark; only six development pools computed",
        "no_outcome_based_replacement": True, "deduplication": "Same (profile,listing) across methods once; different tenant contexts NEVER merged",
        "held_out_pools_or_ranks_generated": 0, "labels_created": 0,
        "limits": ["Eight existing engineering conditions are not the complete registered ablation panel", "Random trial 0 coverage does not cover 1000 inventory-random trials", "Any controlled-pool random comparison must be separately preregistered and cannot imply end-to-end equivalence", "Pilot/attention repeats/adjudication add work beyond these initial-judgment bounds", "Family representation is balanced but two profiles per family is not a powered whole-benchmark estimate", "Empty or low-survivor sampled profiles are retained, not replaced by better outcomes"],
        "recommendation": "Approve a smaller explicitly scoped family-balanced substudy with complete Top10 union for its declared panel; keep full-benchmark/1000-trial claims deferred"}
    write_once(OUTPUT / "annotation_workload_recommendation.json", workload)
    tests = run_tests()
    require(prior_integrity() == protected, "Production/source/model history changed")
    for path, expected in historical.items():
        require(sha(ROOT / path) == expected, "Historical artifact changed")
    diff = subprocess.run(["git", "-c", "safe.directory=" + ROOT.as_posix(), "diff", "--name-only"], cwd=ROOT, capture_output=True, text=True, check=True)
    require(not diff.stdout.strip(), "Tracked file changed")
    report = {"verdict": "PARTIAL", "technical_investigation": "PASS", "route_keys_preserved": 30000,
        "reconciliation_counts": reconciliation["disjoint_partition_counts"], "destination03_derived_separation_m": destination["derived_coordinate_to_snap_m"],
        "provider_offset_remains_absent": True, "proposed_metadata_resolution": "ACCEPTED_WITH_CAVEAT, not invented ORS offset",
        "long_origins": len(long_origins), "zero_routes": len(zeros), "policies": summaries,
        "recommended_policy": "B_METADATA_AWARE, approval pending", "recommendation_basis": "Validated coordinate metadata evidence while retaining original 150 m review trigger and ambiguous road-zero review; not chosen for rank or coverage gains",
        "held_out_rankings_generated": 0, "held_out_policy_outcomes_inspected": False, "new_routing_api_requests": 0,
        "scientific_approval_granted": False, "human_judgments": 0, "workload": workload, "tests": tests,
        "historical_files_verified": len(historical), "production_and_frozen_evidence_unchanged": True,
        "elapsed_seconds": time.monotonic() - began, "memory": memory(),
        "remaining_pre_human_technical_work_complete": False,
        "pending": ["Supervisor chooses and approves QC/provider amendment", "Freeze study scope, methods, sample and workload, retaining independent held-out families", "Explicit authorization after approval for held-out preparation in a NEW version", "Ethics and independent-assessor training/pilot before final pool and collection"],
        "authorized_qc_investigation_complete": True, "no_confirmatory_claim": True}
    write_once(OUTPUT / "final_readiness_report.json", report)
    for name in ("AMENDMENT_AND_DECISIONS_DRAFT.md", "OFFSET_METHODOLOGY.md"):
        with (OUTPUT / name).open("x", encoding="utf-8", newline="\n") as stream:
            stream.write((HERE / name).read_text(encoding="utf-8"))
    write_once(OUTPUT / "reproducibility_manifest.json", {"command": ".\\backend\\.venv\\Scripts\\python.exe -B -m research.ors_qc_resolution.run",
        "python": sys.version, "platform": platform.platform(), "existing_packages_only": True, "network_blocked": True,
        "source": {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(HERE.iterdir()) if p.is_file()},
        "policy_specification_sha256": sha(OUTPUT / "policy_scenarios_DRAFT.json"), "source_acquisition_manifest_sha256": sha(ACQUISITION / "checksums.json"),
        "parent_validation_manifest_sha256": sha(PREVIOUS / "checksums.json")})
    write_once(OUTPUT / "checksums.json", {p.relative_to(OUTPUT).as_posix(): sha(p) for p in sorted(OUTPUT.rglob("*")) if p.is_file()})
    print(json.dumps({k: report[k] for k in ("verdict", "technical_investigation", "destination03_derived_separation_m", "recommended_policy", "historical_files_verified", "elapsed_seconds", "memory")}, indent=2))


def run_tests():
    suites = [(ROOT, ["research.ors_qc_resolution.tests", "research.ors_integration.tests", "research.ors_integration.comparator_tests", "research.routing.openrouteservice_cloud.tests"]),
        (ROOT, ["research.tests.test_annotation_pool", "research.tests.test_protocol_validation", "research.tests.test_manifest", "research.tests.test_candidate_construction", "research.tests.test_offline_fixture"]),
        (ROOT / "backend", ["tests.test_recommendation_part1", "tests.test_recommendation_part2", "tests.test_recommendation_part3", "tests.test_recommendation_part4", "tests.test_recommendation_part5", "tests.test_recommendation_part7"])]
    result = []
    for i, (cwd, modules) in enumerate(suites, 1):
        call = subprocess.run([sys.executable, "-B", "-m", "unittest", *modules], cwd=cwd, capture_output=True, text=True, timeout=240)
        write_once(OUTPUT / f"tests/suite_{i}.json", {"modules": modules, "returncode": call.returncode, "stdout": call.stdout, "stderr": call.stderr})
        require(call.returncode == 0, "Regression failure: inspect evidence")
        result.append({"modules": modules, "returncode": call.returncode})
    return result


if __name__ == "__main__":
    with patch("socket.socket.connect", side_effect=RuntimeError("Offline QC prohibits network")):
        execute()
