"""Exclusive new Phase 4A drafts: never collect labels or rank held-out profiles."""

import argparse
from collections import Counter
import hashlib
import importlib.metadata
import json
from pathlib import Path
import re
import subprocess
import sys
import time

from research.benchmark.common import RESEARCH, ROOT, read, write_once, digest, verify_prior_manifests
from research.routing.windows_native.integrity import sha, verify_inputs
from . import VERSION
from .adapter import METHODS, rank, dwelling
from .annotation import export, merge, empty_responses, order_for_assessor
from .resources import Monitor

HERE = Path(__file__).resolve().parent
SPEC = RESEARCH / "protocols/amendments/phase4_noroute_v1_2"
DATA = RESEARCH / "datasets/benchmark_v1_1"
SEED = "DhakaNest-NR-pilot-42-v1"


def select_pilot(profiles):
    by_family = {}
    for p in profiles:
        if p["partition"] == "development":
            by_family.setdefault(p["family"], []).append(p)
    if len(by_family) != 3 or any(len(v) != 20 for v in by_family.values()):
        raise ValueError("Development families differ from registered split")
    return [p for family in sorted(by_family) for p in sorted(by_family[family],
        key=lambda p: (hashlib.sha256((SEED + "\n" + p["id"]).encode()).hexdigest(), p["id"]))[:2]]


def seals():
    """Hash existing manifests/members without invoking any routing workflow."""
    snapshot = {}
    def add(path):
        if not path.is_relative_to(RESEARCH):
            raise ValueError("Manifest outside research")
        snapshot[path.relative_to(ROOT).as_posix()] = sha(path)
    for version in ("benchmark_v1", "benchmark_v1_1", "benchmark_v1_2", "benchmark_v1_3"):
        directory = RESEARCH / "datasets" / version
        manifest = directory / "dataset_manifest.json"
        add(manifest)
        for name, expected in read(manifest)["files"].items():
            path = (directory / name).resolve()
            add(path)
            if snapshot[path.relative_to(ROOT).as_posix()] != expected:
                raise ValueError("Frozen data changed: " + str(path))
    for path in (RESEARCH / "protocols").glob("*.json"):
        add(path)
    for path in (RESEARCH / "protocols/amendments").glob("phase_3_prebenchmark_amendment.*"):
        add(path)
    for name in ("windows_native_stage_b_v1", "windows_native_stage_c_v1"):
        for path in (RESEARCH / "results" / name).iterdir():
            if path.is_file():
                add(path)
    return snapshot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--result-id", default="phase_4a_noroute_v1")
    args = parser.parse_args()
    if not re.fullmatch(r"phase_4a_noroute_[A-Za-z0-9_-]+", args.result_id):
        raise ValueError("New simple version identifier required")
    output = RESEARCH / "results" / args.result_id
    output.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    def save(name, value):
        write_once(output / name, value)
    def command(name, cmd, cwd=ROOT):
        result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=240)
        save(name + ".json", {"command": cmd, "exit_code": result.returncode, "stdout": result.stdout, "stderr": result.stderr})
        if result.returncode:
            raise RuntimeError(name + " failed; preserve evidence; no labels or held-out evaluation")
        return result
    with Monitor() as monitor:
        initial = seals()
        save("historical_checksums_before.json", initial)
        save("frozen_pair_integrity.json", verify_inputs())
        save("prior_phase_checks.json", {"prior_phase_outputs_verified": verify_prior_manifests()})
        monitor.check()
        profiles, homes, pool, splits = [read(DATA / n) for n in
            ("tenant_profiles.json", "properties.json", "annotation_pool.json", "profile_splits.json")]
        if len(profiles) != 200 or len(homes) != 2500 or len(pool) != 4800:
            raise ValueError("Unexpected source cardinality")
        for partition in ("development", "final_held_out"):
            if {p["id"] for p in profiles if p["partition"] == partition} != set(splits[partition]):
                raise ValueError("Partition membership differs")
        if len({p["family"] for p in profiles if p["partition"] == "development"} &
               {p["family"] for p in profiles if p["partition"] == "final_held_out"}):
            raise ValueError("Family split leakage")
        for home in homes:
            dwelling(home)  # Complete canonical facts; no model inference.
        pilot = select_pilot(profiles)
        pilot_ids = {p["id"] for p in pilot}
        save("pilot_selection.json", {"seed": SEED, "profile_ids": sorted(pilot_ids),
            "families": {p["id"]: p["family"] for p in pilot}, "selection_frozen_before_rankings": True,
            "sample_source": "Original development partition only", "final_annotation_pool_frozen": False})
        save("noncommute_starting_pool_draft.json", export(pool, profiles, homes))
        starting = [r for r in pool if r["profile_id"] in pilot_ids]
        if len(starting) != 144:
            raise ValueError("Pilot must start with exactly 144 original pairs")
        nominations, coverage, timings = [], [], []
        checkpoint_root = output / "internal_draft_nominations"
        checkpoint_root.mkdir()
        for profile in pilot:
            monitor.check()
            t = time.monotonic()
            # Deliberately no final/held-out ranking loop or CLI override.
            for method in METHODS:
                result = rank(profile, homes, method)
                monitor.check()
                nominations.extend({"profile_id": profile["id"], "listing_id": i, "method_internal": method}
                                   for i in result["ranked_ids"])
                coverage.append({"profile_id": profile["id"], "method": method, "nominated": len(result["ranked_ids"]),
                                 "eligible": len(result["eligible_ids"])})
                write_once(checkpoint_root / f"{profile['id']}_{method}.json", result)
            timings.append({"profile_id": profile["id"], "seconds": time.monotonic() - t})
        expanded = merge(starting, nominations)
        pilot_export = export(expanded, pilot, homes)
        save("pilot_pool_provenance_INTERNAL.json", expanded)
        save("pilot_export_draft.json", pilot_export)
        save("pilot_empty_response_template.json", empty_responses(pilot_export))
        # Order preview uses a clearly NONPARTICIPANT key, not an invented assessor.
        preview = order_for_assessor(pilot_export, "PREPARATION_PREVIEW_NOT_A_PERSON")
        save("blinding_order_preview.json", {"nonparticipant_preview": True, "pair_ids": [r["pair_id"] for r in preview],
                                            "seed": 42, "order_sha256": digest([r["pair_id"] for r in preview])})
        pairs = {(r["profile_id"], r["listing_id"]) for r in expanded}
        if any((r["profile_id"], r["listing_id"]) not in pairs for r in nominations):
            raise ValueError("Method nomination missing from pilot export")
        save("nomination_coverage.json", {"method_profile_counts": coverage, "methods": list(METHODS),
            "all_36_method_profile_outputs_covered": True, "nomination_rows": len(nominations),
            "unique_nominated_pairs": len({(r["profile_id"], r["listing_id"]) for r in nominations}),
            "pilot_starting_pairs": len(starting), "pilot_expanded_pairs": len(expanded),
            "additional_pairs": len(expanded) - len(starting), "pilot_nomination_coverage": 1.0,
            "held_out_nomination_coverage": None, "final_pool_frozen": False})
        monitor.check()
        tests = command("phase4a_tests", [sys.executable, "-B", "-m", "unittest", "research.noncommute.tests", "-v"])
        modules = ["annotation_pool", "benchmark_generation", "benchmark_integrity", "candidate_construction",
                   "literature", "manifest", "offline_fixture", "phase3b", "phase3c", "protocol_validation"]
        core = command("research_regressions", [sys.executable, "-B", "-m", "unittest"] + ["research.tests.test_" + n for n in modules])
        production = command("backend_regressions", [sys.executable, "-B", "-m", "unittest", "tests.test_recommendation_part1",
            "tests.test_recommendation_part2", "tests.test_recommendation_part5", "tests.test_recommendation_part7", "tests.test_academic_inventory"], ROOT / "backend")
        command("original_protocol_validation", [sys.executable, "-B", "-m", "research.protocols.validate_protocols"])
        monitor.check()
        if seals() != initial:
            raise ValueError("Historical files changed")
        diff = command("tracked_diff", ["git", "-c", "safe.directory=" + ROOT.as_posix(), "diff", "--name-only"])
        if diff.stdout.strip():
            raise ValueError("Existing tracked changes require review")
        save("source_checksums.json", {p.relative_to(ROOT).as_posix(): sha(p) for directory in (HERE, SPEC)
            for p in sorted(directory.rglob("*")) if p.is_file() and "__pycache__" not in p.parts})
        save("production_function_checksums.json", {name: sha(ROOT / "backend/app/services" / name) for name in
            ("wsm_service.py", "property_knn_service.py", "recommendation_service.py", "listing_eligibility.py")})
        counts = {name: int(re.search(r"Ran (\d+) tests", r.stderr)[1]) for name, r in
                  (("phase4a", tests), ("research_regressions", core), ("backend_regressions", production))}
        child_memory = json.loads(next(line.split("=", 1)[1] for line in tests.stdout.splitlines()
                                      if line.startswith("PHASE4A_TEST_MEMORY=")))
        report = {"phase_4a_verdict": "PASS", "scope": "PREPARATION_ONLY_NOT_EFFECTIVENESS_EVIDENCE", "protocol_version": VERSION,
            "approval": {"supervisor": False, "ethics": False, "recruitment": False, "human_collection": False, "held_out_evaluation": False},
            "original_pool_pairs": len(pool), "pilot_profiles": sorted(pilot_ids), "pilot_starting_pairs": len(starting),
            "pilot_draft_expanded_pairs": len(expanded), "empty_response_slots": len(expanded) * 3, "human_judgments_created": 0,
            "final_annotation_pool_frozen": False, "held_out_rankings_generated": 0, "route_calculations": 0,
            "methods_prepared": list(METHODS), "test_counts": counts, "test_failures": 0,
            "memory": monitor.report(), "phase4a_test_process_memory": child_memory,
            "regression_process_memory": "Not separately measured; system-available floor monitored by parent, no aggregate tree-peak claim",
            "timings_per_pilot_profile": timings, "elapsed_seconds": time.monotonic() - started,
            "historical_files_verified_unchanged": len(initial), "tracked_diff": "empty", "synthetic_properties": len(homes),
            "versions": {n: importlib.metadata.version(n) for n in ("pydantic", "numpy", "scikit-learn", "scipy")},
            "pilot_technical_readiness": "Draft exports and workflow ready for review; final nomination/method/QC approval required before pool freeze or collection",
            "limitations": ["No human labels, agreement estimate or measured workload", "Only synthetic housing/scenarios", "Only 7 held-out families", "Pool-relative rather than market relevance", "No commute results", "Model rent predictions are not independent ground truth"]}
        save("phase_4a_report.json", report)
        save("evidence_checksums.json", {p.relative_to(output).as_posix(): sha(p) for p in sorted(output.rglob("*")) if p.is_file()})
    print(json.dumps({"report": str(output / "phase_4a_report.json"), "verdict": report["phase_4a_verdict"],
                      "tests": counts, "pilot_pairs": len(expanded), "empty_response_slots": len(expanded) * 3,
                      "memory": report["memory"]}, indent=2))


if __name__ == "__main__":
    main()
