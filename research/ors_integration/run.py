"""Create a separate, draft ORS commute overlay without network or database use."""

import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import time
from unittest.mock import patch

from research.benchmark.common import write_once
from research.routing.windows_native.integrity import ROOT, RESEARCH, sha, read_json, digest
from research.routing.windows_native.safety import memory
from research.routing.openrouteservice_cloud.run import prior_integrity
from .verify import independently_verify, ACQUISITION, SOURCE, require
from .quality import POLICY, classify, pair_state

HERE = Path(__file__).resolve().parent
RESULT = RESEARCH / "results/ors_scientific_validation_v1"
DATASET = RESEARCH / "datasets/benchmark_ors_commute_v1"
AMENDMENT = RESEARCH / "protocols/amendments/phase3d_ors_v1/AMENDMENT_DRAFT.md"


def lines(path, values):
    path.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive new file only. An interrupted overlay is retained, never resumed
    # as if complete; only its final manifest makes it a sealed deliverable.
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        for value in values:
            stream.write(json.dumps(value, sort_keys=True, allow_nan=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def snapshot():
    excluded = {".env", "session.lock", "work.sqlite", "work.sqlite-journal", "work.sqlite-wal", "work.sqlite-shm"}
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(RESEARCH.rglob("*"))
            if p.is_file() and p.name not in excluded and "__pycache__" not in p.parts and ".venv" not in p.parts}


def describe(values):
    return {"count": len(values), "min": min(values) if values else None,
            "median": statistics.median(values) if values else None, "max": max(values) if values else None,
            "zero": sum(v == 0 for v in values), "one_to_four": sum(1 <= v <= 4 for v in values),
            "five_to_nine": sum(5 <= v <= 9 for v in values), "ten_or_more": sum(v >= 10 for v in values)}


def quality_audit(index):
    statuses, issues, affected, origins, destinations = Counter(), Counter(), [], {}, {}
    for pair, row in index.items():
        quality = classify(row)
        row.update(quality)
        statuses[quality["quality_status"]] += 1
        issues.update(quality["reasons"])
        origins[pair[0]] = row["source_snap"]
        destinations[pair[1]] = row["destination_snap"]
        if quality["reasons"]:
            affected.append({"listing_id": pair[0], "destination_id": pair[1], "logical_pair_id": row["logical_pair_id"],
                **{k: row[k] for k in ("physical_key", "origin", "target", "source_snap", "destination_snap", "distance_meters", "duration_seconds", "batch_id", "response_http_sha256", "quality_status", "reasons")},
                "coincident_provider_endpoints": row["source_snap"]["location"] == row["destination_snap"]["location"],
                "raw_measurement_modified": False})
    large = {i: node for i, node in origins.items() if node.get("snapped_distance", 0) > 150}
    def offsets(nodes):
        values = sorted(n["snapped_distance"] for n in nodes.values() if n.get("snapped_distance") is not None)
        return {"unique": len(nodes), "reported": len(values), "missing": len(nodes) - len(values),
                "min_meters": min(values), "median_meters": statistics.median(values), "p95_nearest_rank_meters": values[__import__("math").ceil(.95 * len(values)) - 1],
                "max_meters": max(values), "over_150m": sum(v > 150 for v in values)}
    report = {"status_counts": dict(statuses), "overlapping_reason_counts": dict(issues),
              "affected_pairs_union": len(affected), "origin_offsets": offsets(origins), "destination_offsets": offsets(destinations),
              "large_offset_listings": [{"listing_id": i, "source_snap": node, "route_keys": [r["physical_key"] for (h, _), r in index.items() if h == i]} for i, node in sorted(large.items())],
              "missing_offset_destinations": [{"destination_id": i, "snap": node, "diagnosis": "Consistently absent offset metadata; valid coordinate snap; numerical offset remains unknown"} for i, node in destinations.items() if node.get("snapped_distance") is None],
              "zero_routes": [{"physical_key": r["physical_key"], "listing_id": r["listing_id"], "destination_id": r["destination_id"],
                               "provider_zero_confirmed": True, "same_snapped_endpoints": r["coincident_provider_endpoints"]} for r in affected if "provider_zero_metric" in r["reasons"]],
              "large_offset_diagnosis": "Provider-reported offset at unmodified synthetic coordinates, not dropped metadata or mapping defect; real property suitability cannot be established locally",
              "quality_policy_approved": False, "additional_api_requests": 0, "no_approved_primary_exclusions": True}
    return affected, report


def draft_export(pair, profile, home, index):
    commutes = []
    for destination in profile["request"]["important_destinations"]:
        row = index[(home["id"], destination["id"])]
        commutes.append({"destination_id": destination["id"], "destination": destination["destination"],
                        "distance_meters": row["distance_meters"], "duration_seconds": row["duration_seconds"],
                        "physical_key": row["physical_key"], "provider": "openrouteservice", "quality_status": row["quality_status"]})
    return {"draft_item_id": "ors-draft-" + digest([profile["id"], home["id"]])[:24],
            "status": "DRAFT_NOT_FOR_COLLECTION", "partition": "development", "profile_id": profile["id"],
            "listing_id": home["id"], "original_pair_id": pair.get("pair_id"), "tenant_requirements": profile["request"],
            "property": {k: home[k] for k in ("asking_rent_bdt", "property_type", "bedrooms", "bathrooms", "area_sqft", "furnishing_status", "amenities", "available_from", "broad_area")},
            "stored_rent_assessment": {k: home["rent_assessment"][k] for k in ("predicted_rent_bdt", "estimated_lower_bdt", "estimated_upper_bdt", "difference_percent")},
            "commutes": commutes, "source_type": "synthetic_scenario_and_academic_inventory", "durations_are_modeled": True}


def execute():
    began = time.monotonic()
    require(platform.system() == "Windows", "Windows-native execution required")
    require(not RESULT.exists() and not DATASET.exists(), "Version already exists; do not overwrite evidence")
    require(memory()["available_bytes"] >= 384 * 1024 ** 2, "Insufficient free RAM")
    historical = snapshot()
    protected = prior_integrity()
    RESULT.mkdir()
    DATASET.mkdir()
    write_once(RESULT / "historical_snapshot.json", historical)
    # This is fixed before any development or held-out candidate results exist.
    write_once(DATASET / "quality_policy_DRAFT.json", POLICY)
    write_once(RESULT / "execution_configuration.json", {"quality_policy_sha256": sha(DATASET / "quality_policy_DRAFT.json"),
        "approval": False, "held_out_rankings": "LOCKED", "held_out_counts": "Readiness only, no tuning",
        "k": 10, "seed": 42, "source_dataset": SOURCE.relative_to(ROOT).as_posix(),
        "acquisition": ACQUISITION.relative_to(ROOT).as_posix(), "amendment_sha256": sha(AMENDMENT),
        "source_files": {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(HERE.glob("*.py"))},
        "network": "BLOCKED", "new_api_requests": 0, "maximum_process_working_bytes": 512 * 1024 ** 2})
    index, verification = independently_verify()
    write_once(RESULT / "independent_verification.json", verification)
    print("Independent ORS scalar replay: 30000 pairs verified", flush=True)
    affected, quality_report = quality_audit(index)
    lines(RESULT / "affected_routes.jsonl", affected)
    write_once(RESULT / "routing_quality_audit.json", quality_report)
    lines(DATASET / "route_quality_overlay.jsonl", (
        {"listing_id": pair[0], "destination_id": pair[1], **{k: r[k] for k in ("logical_pair_id", "physical_key", "quality_status", "reasons", "batch_id", "response_http_sha256")}}
        for pair, r in index.items()))
    profiles = read_json(SOURCE / "tenant_profiles.json")
    homes = read_json(SOURCE / "properties.json")
    places = read_json(SOURCE / "destinations.json")
    splits = read_json(SOURCE / "profile_splits.json")
    require(len(profiles) == 200 and len(homes) == 2500 and len(places) == 12, "Entity cardinality")
    require(set(splits["development"]).isdisjoint(splits["final_held_out"]), "Partition overlap")
    family_partitions = defaultdict(set)
    for p in profiles:
        require(p["id"] in splits[p["partition"]], "Frozen partition mismatch")
        family_partitions[p["family"]].add(p["partition"])
    require(all(len(v) == 1 for v in family_partitions.values()), "Family leakage")
    write_once(DATASET / "source_references.json", {"references_not_regenerated": {f: {"path": (SOURCE / f).relative_to(ROOT).as_posix(), "sha256": sha(SOURCE / f)} for f in
        ("tenant_profiles.json", "properties.json", "destinations.json", "profile_splits.json", "annotation_pool.json")},
        "raw_ors_overlay": ACQUISITION.relative_to(ROOT).as_posix(), "raw_ors_checksum_manifest": sha(ACQUISITION / "checksums.json"),
        "interpretation": "Derived DRAFT overlay only; raw routes/entities/stored assessments remain in original files"})
    from .adapter import service, feasibility, rank_development, check_access
    from research.benchmark.common import request_schema
    from app.services.listing_eligibility import is_recommendation_eligible
    from threadpoolctl import threadpool_limits
    from research.noncommute.adapter import preferences, dwelling, eligibility
    home_views = [dwelling(h) for h in homes]
    base_homes = [h for h in homes if is_recommendation_eligible(h)]
    profile_results, state_index, rank_nominations, access = [], {}, {}, []
    for number, profile in enumerate(profiles, 1):
        start = time.monotonic()
        require(memory()["working_bytes"] < 512 * 1024 ** 2 and memory()["available_bytes"] > 192 * 1024 ** 2, "Resource stop condition")
        request = request_schema().model_validate(profile["request"])
        part_one = service.filter_recommendation_candidates(base_homes, request)
        states, commute = feasibility(part_one, request, index)
        # Independent property-only view guards the non-route contract as well.
        prefs = preferences(profile)
        expected = {h.id for h in home_views if eligibility(h, prefs) is None}
        require(expected == set(states), "Production vs research non-route eligibility drift")
        counts = Counter(s["status"] for s in states.values())
        state_index[profile["id"]] = states
        lines(DATASET / "feasibility" / (profile["id"] + ".jsonl"), (
            {"profile_id": profile["id"], "listing_id": i, **state,
             "route_lineage": [{"destination_id": d.id, "physical_key": index[(i, d.id)]["physical_key"], "logical_pair_id": index[(i, d.id)]["logical_pair_id"]} for d in request.important_destinations]}
            for i, state in states.items()))
        if profile["partition"] == "development":
            with threadpool_limits(limits=1):
                scored = service.score_destination_access(commute_response=commute, preferences=request)
                validation = check_access(commute, scored, request)
                result = rank_development(profile, homes, request, commute, scored)
            write_once(RESULT / "development_INTERNAL_rankings" / (profile["id"] + ".json"), result)
            rank_nominations[profile["id"]] = {i for ids in result["methods"].values() for i in ids}
            access.append({"profile_id": profile["id"], **validation})
        profile_results.append({"profile_id": profile["id"], "family": profile["family"], "partition": profile["partition"],
            "hard_filter_candidates": len(states), "commute_feasible": counts["COMMUTE_FEASIBLE"],
            "commute_violations": counts["COMMUTE_VIOLATION"], "quality_uncertain": counts["REVIEW_REQUIRED"],
            "known_violations_among_uncertain": sum(bool(s["known_violating_destinations"]) for s in states.values() if s["status"] == "REVIEW_REQUIRED"),
            "filter_summary": part_one.filter_summary.model_dump(), "ranking_executed": profile["partition"] == "development",
            "nonconfirmatory": True, "elapsed_seconds": time.monotonic() - start, "memory": memory()})
        if number % 20 == 0:
            print(f"Validated readiness {number}/200 profiles; held-out rankings locked", flush=True)
    write_once(RESULT / "profile_diagnostics.json", profile_results)
    require(len(access) == len(splits["development"]), "Development ranking coverage")
    require({p.stem for p in (RESULT / "development_INTERNAL_rankings").glob("*.json")} == set(splits["development"]), "Ranking partition leakage")
    write_once(RESULT / "accessibility_verification.json", access)
    summary = {}
    for partition in ("development", "final_held_out"):
        rows = [r for r in profile_results if r["partition"] == partition]
        summary[partition] = {k: describe([r[k] for r in rows]) for k in ("hard_filter_candidates", "commute_feasible", "commute_violations", "quality_uncertain")}
        summary[partition]["zero_or_low_survivor_profile_ids"] = [r["profile_id"] for r in rows if r["commute_feasible"] < 10]
        summary[partition]["by_family"] = {f: describe([r["commute_feasible"] for r in rows if r["family"] == f]) for f in sorted({r["family"] for r in rows})}
    write_once(RESULT / "commute_feasibility_report.json", summary)
    write_once(RESULT / "partition_integrity.json", {"families": {k: list(v) for k, v in family_partitions.items()},
        "original_splits_sha256": sha(SOURCE / "profile_splits.json"), "development_profiles": len(splits["development"]),
        "held_out_profiles": len(splits["final_held_out"]), "held_out_rankings_generated": 0, "tuning_using_held_out": False,
        "technical_readiness_counts_only": True, "policy_fixed_before_profile_processing": True})

    old_pool = read_json(SOURCE / "annotation_pool.json")
    require(len(old_pool) == 4800, "Provisional annotation count changed")
    profile_map, home_map = {p["id"]: p for p in profiles}, {h["id"]: h for h in homes}
    pool_audit, draft, seen_draft = [], [], set()
    for pair in old_pool:
        p, h = profile_map[pair["profile_id"]], home_map[pair["listing_id"]]
        request = request_schema().model_validate(p["request"])
        route_state = pair_state({d.id: index[(h["id"], d.id)] for d in request.important_destinations}, request.important_destinations)
        non_route = h["id"] in state_index[p["id"]]
        pool_audit.append({**pair, "partition": p["partition"], "non_route_eligible": non_route,
                          "route_state": route_state["status"], "quality_uncertain_destinations": route_state["uncertain_destinations"],
                          "overall_state": route_state["status"] if non_route else "NON_ROUTE_INELIGIBLE",
                          "lineage": [index[(h["id"], d.id)]["physical_key"] for d in request.important_destinations]})
        # Preserve valid, resolved hard negatives for independent human judgments,
        # not automatic relevance-zero labels. Never export ambiguous commutes.
        if p["partition"] == "development" and route_state["status"] != "REVIEW_REQUIRED":
            draft.append(draft_export(pair, p, h, index))
            seen_draft.add((p["id"], h["id"]))
    for p_id, ids in rank_nominations.items():
        p = profile_map[p_id]
        for identifier in sorted(ids):
            if (p_id, identifier) not in seen_draft:
                draft.append(draft_export({}, p, home_map[identifier], index))
                seen_draft.add((p_id, identifier))
    lines(RESULT / "original_annotation_pair_audit.jsonl", pool_audit)
    require(len({r["draft_item_id"] for r in draft}) == len(draft), "Duplicate draft annotation item")
    require(all(r["profile_id"] in splits["development"] and all(c["quality_status"] in {"ACCEPTED", "ACCEPTED_WITH_CAVEAT"} for c in r["commutes"]) for r in draft), "Uncertain or held-out draft annotation material")
    lines(RESULT / "annotation_DRAFT/development_blinded_items.jsonl", sorted(draft, key=lambda r: r["draft_item_id"]))
    counts = Counter(r["overall_state"] for r in pool_audit)
    per_partition = {p: dict(Counter(r["overall_state"] for r in pool_audit if r["partition"] == p)) for p in splits}
    annotation = {"original_pairs": len(old_pool), "overall_counts": dict(counts), "by_partition": per_partition,
        "route_only_counts_including_nonroute_negatives": dict(Counter(r["route_state"] for r in pool_audit)),
        "draft_development_items": len(draft), "draft_development_judgments_at_three_raters": len(draft) * 3,
        "original_4800_pair_three_rater_workload": 14400, "labels_created": 0, "final_pool_frozen": False,
        "held_out_export": "LOCKED pending approved methods/quality/exclusions", "noncommute_package": "Separate, unchanged",
        "unjudged_not_relevance_zero": True, "final_full_workload": "Undetermined until approved held-out nomination union and pilot",
        "new_nomination_items_development": sum(r["original_pair_id"] is None for r in draft),
        "pool_change": "Audit all original pairs; withhold uncertain routes, retain explicit hard negatives, supplement development method-union nominations; held-out nominations await approval",
        "blinding": "No methods, ranks, KNN similarity, WSM components/final scores, explanations or ratings in draft export",
        "readiness": "DRAFT only; approval, ethics and independent-assessor pilot required"}
    write_once(RESULT / "annotation_readiness.json", annotation)
    tests = run_tests()
    require(prior_integrity() == protected, "Production/model/history integrity changed")
    for name, expected in historical.items():
        require(sha(ROOT / name) == expected, "Preexisting research file changed")
    diff = subprocess.run(["git", "-c", "safe.directory=" + ROOT.as_posix(), "diff", "--name-only"], cwd=ROOT, capture_output=True, text=True, check=True)
    require(not diff.stdout.strip(), "Tracked file changed")
    report = {"verdict": "PARTIAL", "technical_validation": "PASS", "independently_verified_routes": len(index),
        "quality_counts": quality_report["status_counts"], "development_rankings_validated": len(access), "methods_per_development_profile": 8,
        "held_out_rankings_locked": True, "quality_policy_approved": False, "amendment_approved": False,
        "pre_human_technical_work_complete": False,
        "remaining": ["Approve provider and quality/exclusion policy", "Then unlock new-version held-out technical rankings and candidate nominations", "Freeze approved annotation design after ethics and pilot"],
        "human_evaluation_executed": False, "effectiveness_metrics_computed": False, "api_requests": 0,
        "existing_research_files_verified": len(historical), "production_model_history_unchanged": True,
        "tests": tests, "elapsed_seconds": time.monotonic() - began, "peak_memory": memory(),
        "commute_feasibility": summary, "annotation": annotation,
        "scientific_limitations": ["Synthetic entities/area anchors", "Modeled car times, not traffic observations", "Unapproved QC conditioning changes normalization universe", "Frozen fairness-model uncertainty unchanged", "No human relevance evidence"]}
    write_once(RESULT / "final_report.json", report)
    write_once(RESULT / "environment.json", {"python": sys.version, "platform": platform.platform(), "packages": package_versions(), "single_thread_numeric_kernels": True})
    write_once(DATASET / "dataset_manifest.json", {"dataset_id": DATASET.name, "status": "DRAFT_NONCONFIRMATORY",
        "parent": SOURCE.relative_to(ROOT).as_posix(), "source_manifest_sha256": sha(SOURCE / "dataset_manifest.json"),
        "ors_overlay_manifest_sha256": sha(ACQUISITION / "checksums.json"), "policy_approved": False,
        "files": {p.relative_to(DATASET).as_posix(): sha(p) for p in sorted(DATASET.rglob("*")) if p.is_file()},
        "results": RESULT.relative_to(ROOT).as_posix()})
    write_once(RESULT / "reproducibility_manifest.json", {"command": ".\\backend\\.venv\\Scripts\\python.exe -B -m research.ors_integration.run --execute",
        "network_required": False, "immutable_version": True, "historical_files": len(historical),
        "dataset_manifest_sha256": sha(DATASET / "dataset_manifest.json"), "amendment": {"path": AMENDMENT.relative_to(ROOT).as_posix(), "sha256": sha(AMENDMENT)},
        "code": {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(HERE.iterdir()) if p.is_file()}})
    write_once(RESULT / "checksums.json", {p.relative_to(RESULT).as_posix(): sha(p) for p in sorted(RESULT.rglob("*")) if p.is_file()})
    print(json.dumps({k: report[k] for k in ("verdict", "technical_validation", "quality_counts", "development_rankings_validated", "held_out_rankings_locked", "tests", "elapsed_seconds", "peak_memory")}, indent=2))


def package_versions():
    from importlib.metadata import version
    return {name: version(name) for name in ("numpy", "scipy", "scikit-learn", "pydantic", "threadpoolctl")}


def run_tests():
    suites = [
        (ROOT, ["research.ors_integration.tests", "research.routing.openrouteservice_cloud.tests"]),
        (ROOT, ["research.tests.test_annotation_pool", "research.tests.test_protocol_validation", "research.tests.test_manifest", "research.tests.test_candidate_construction", "research.tests.test_offline_fixture"]),
        (ROOT / "backend", ["tests.test_recommendation_part1", "tests.test_recommendation_part2", "tests.test_recommendation_part3", "tests.test_recommendation_part4", "tests.test_recommendation_part5", "tests.test_recommendation_part7"]),
    ]
    results = []
    for i, (cwd, modules) in enumerate(suites, 1):
        command = [sys.executable, "-B", "-m", "unittest", *modules]
        run = subprocess.run(command, cwd=cwd, capture_output=True, text=True, timeout=240)
        write_once(RESULT / f"tests/suite_{i}.json", {"command": command, "cwd": str(cwd), "returncode": run.returncode, "stdout": run.stdout, "stderr": run.stderr})
        require(run.returncode == 0, "Regression failure; inspect saved logs")
        results.append({"modules": modules, "returncode": run.returncode})
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    if not args.execute:
        parser.error("Explicit --execute required; versioned outputs cannot be overwritten")
    # Even accidental production HTTP/DB calls cannot connect in this process.
    with ExitStack() as stack:
        stack.enter_context(patch("socket.socket.connect", side_effect=RuntimeError("Offline validation prohibits network")))
        execute()


if __name__ == "__main__":
    main()
