"""Record bounded Stage C preparation and stop on correctness/resource blockers.

This entrypoint has NO map downloader, real-map worker or acquisition fallback.
Even a future green memory gate cannot turn this audit into routing execution.
"""

import argparse
from datetime import datetime, timezone
import importlib.metadata as metadata
import json
from pathlib import Path
import platform
import re
import shutil
import site
import subprocess
import sys
import time

from .integrity import ROOT, RESEARCH, read_json, sha, verify_inputs
from .safety import GIB, Guard, ResourceStop, memory
from .stage_c_job import Budget, Job, entry_gate, supervise_fixture
from .stage_c_sample import frozen_sample
from .verify_stage_b import save

HERE = Path(__file__).resolve().parent


def barrier_diagnostic():
    """Reproduce a discovered defect without correcting historical implementation."""
    from .routing import Router
    from .tests.fixtures import node, prepared
    with Guard(synthetic=True) as guard:
        graph = prepared(guard, nodes={1: node(0), 2: node(100, barrier="gate", motorcar="no", motor_vehicle="yes"), 3: node(200)})
        actual = Router(graph, guard).destination("3").route("1")
    return {"id": "C-BARRIER-ACCESS-PRECEDENCE", "severity": "HIGH",
            "source": "research/routing/windows_native/graph.py:build_graph barrier loop",
            "fixture": {"barrier": "gate", "motorcar": "no", "motor_vehicle": "yes"},
            "expected_status": "no_route_in_modeled_network", "actual": actual,
            "barrier_nodes": sorted(graph.barriers),
            "critical_discrepancy_confirmed": actual["status"] == "success" and 2 not in graph.barriers,
            "cause": "any permitted motorcar/motor_vehicle tag opens the gate, ignoring higher-priority motorcar=no",
            "smallest_recommended_fix": "Use ordered node access precedence for known barriers, with explicit denial "
                "winning over lower-priority permission. Add conflicting node-tag regression cases before Stage C.",
            "fix_implemented": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--result-id", default="windows_native_stage_c_v1")
    args = parser.parse_args()
    if not re.fullmatch(r"windows_native_stage_c_[a-zA-Z0-9_-]+", args.result_id):
        raise ValueError("Use a new simple Stage C result identifier")
    began = time.monotonic()
    before = memory()
    output = RESEARCH / "results" / args.result_id
    output.mkdir(parents=True, exist_ok=False)
    baseline_path = RESEARCH / "results/windows_native_stage_b_v1/stage_b_report.json"
    baseline = read_json(baseline_path)
    for name, expected in baseline["source_checksums"].items():
        if sha(ROOT / name) != expected:
            raise ValueError(f"Stage B source changed: {name}; stop and review")
    original_evidence = baseline_path.parent
    evidence_seal = {p.relative_to(ROOT).as_posix(): sha(p) for p in original_evidence.iterdir() if p.is_file()}
    if len(baseline["source_checksums"]) != 22 or len(evidence_seal) != 8:
        raise ValueError("Original Stage B inventory no longer consists of 30 files")
    save(output / "stage_b_baseline.json", {"report_sha256": sha(baseline_path),
        "original_source_hashes_verified": 22, "original_evidence_file_hashes": evidence_seal,
        "original_file_count": 30})

    def run(name, command, cwd=ROOT):
        started = time.monotonic()
        result = subprocess.run(command, cwd=cwd, capture_output=True, text=True, timeout=180)
        record = {"command": command, "cwd": str(cwd), "exit_code": result.returncode,
                  "stdout": result.stdout, "stderr": result.stderr, "elapsed_seconds": time.monotonic() - started}
        save(output / (name + ".json"), record)
        if result.returncode:
            raise RuntimeError(f"{name} failed; preserve {output}; do not start real-map execution")
        return result.stdout, result.stderr

    expected_prefix = (HERE / "runtime/.venv").resolve()
    if (sys.platform != "win32" or sys.version_info[:3] != (3, 12, 10) or platform.machine().upper() != "AMD64"
            or Path(sys.prefix).resolve() != expected_prefix or sys.prefix == sys.base_prefix or site.ENABLE_USER_SITE):
        raise RuntimeError("Use the isolated Windows CPython 3.12.10 Stage B environment")
    if "include-system-site-packages = false" not in (expected_prefix / "pyvenv.cfg").read_text().lower():
        raise RuntimeError("System site-packages must stay disabled")
    wheels = read_json(HERE / "wheel-provenance-v1.json")
    for row in wheels:
        if metadata.version(row["name"]) != row["version"] or sha(HERE / "runtime/wheelhouse" / row["filename"]) != row["sha256"]:
            raise ValueError("Installed dependency or wheel hash differs")
    run("pip_check", [sys.executable, "-B", "-m", "pip", "check"])
    run("import_validation", [sys.executable, "-B", "-c", "import osmium,networkx,numpy,scipy,pyproj,shapely; print('All six imports passed')"])
    integrity = verify_inputs()
    save(output / "frozen_input_integrity.json", integrity)
    # Persist sample and policy BEFORE any potential real-map measurement.
    sample = frozen_sample()
    save(output / "sample_policy.json", sample["policy"])
    save(output / "sample_120.json", sample)
    sample_hash = sha(output / "sample_120.json")

    raw, _ = run("stage_b_tests", [sys.executable, "-B", "-m", "research.routing.windows_native.test_runner"])
    tests = json.loads(raw)
    _, log = run("stage_c_tests", [sys.executable, "-B", "-m", "unittest", "research.routing.windows_native.tests.test_stage_c", "-v"])
    c_count = int(re.search(r"Ran (\d+) tests", log)[1])
    backend = str(ROOT / "backend/.venv/Scripts/python.exe")
    modules = ["annotation_pool", "benchmark_generation", "benchmark_integrity", "candidate_construction",
               "literature", "manifest", "offline_fixture", "phase3b", "phase3c", "protocol_validation"]
    _, log = run("core_research_regressions", [backend, "-B", "-m", "unittest"] + ["research.tests.test_" + n for n in modules])
    core_count = int(re.search(r"Ran (\d+) tests", log)[1])
    _, log = run("backend_regressions", [backend, "-B", "-m", "unittest", "tests.test_recommendation_part1", "tests.test_recommendation_part2",
        "tests.test_recommendation_part5", "tests.test_recommendation_part7", "tests.test_academic_inventory"], ROOT / "backend")
    backend_count = int(re.search(r"Ran (\d+) tests", log)[1])
    raw, _ = run("historical_checksums", [backend, "-B", "-c",
        "import json; from research.routing.osrm_colab.workflow import historical; print(json.dumps(historical()))"])
    historical = json.loads(raw)
    raw, _ = run("synthetic_resume_check", [sys.executable, "-B", "-m", "research.routing.windows_native.synthetic_demo", str(HERE / "runtime" / args.result_id)])
    resume = json.loads(raw)
    diagnostic = barrier_diagnostic()
    save(output / "barrier_access_diagnostic.json", diagnostic)

    # Test 2 GiB kernel limit configuration without allocating 2 GiB.
    job = Job(Budget())
    try:
        configured = {"job_memory_limit_bytes": job.limits().job_memory, "limit_flags": job.limits().basic.flags,
                      "two_gib_allocated": False}
    finally:
        job.close()
    watchdog = {mode: supervise_fixture(mode, budget=Budget(committed_bytes=(96 if mode == "tree" else 64) * 1024 ** 2))
                for mode in ("success", "allocation", "tree", "error")}
    for mode, record in watchdog.items():
        if record["status"] != {"success": "SUCCESS", "allocation": "BLOCKED_RESOURCE", "tree": "SUCCESS", "error": "PROCESSING_ERROR"}[mode]:
            raise RuntimeError(f"Unexpected watchdog evidence for {mode}: {record}")
    save(output / "watchdog_evidence.json", {"real_worker_policy_readback": configured, "synthetic_workers": watchdog})
    after = memory()
    try:
        entry_gate(after)
        resource_blocked = False
    except ResourceStop:
        resource_blocked = True
    raw, _ = run("tracked_diff", ["git", "-c", "safe.directory=" + ROOT.as_posix(), "diff", "--name-only"])
    if raw.strip():
        raise RuntimeError("Tracked files changed; inspect before finalizing")
    run("git_status", ["git", "-c", "safe.directory=" + ROOT.as_posix(), "status", "--short", "--untracked-files=all"])
    for name, expected in {**baseline["source_checksums"], **evidence_seal}.items():
        if sha(ROOT / name) != expected:
            raise ValueError("Original Stage B files changed during preparation")
    if verify_inputs() != integrity or sha(output / "sample_120.json") != sample_hash:
        raise ValueError("Frozen inputs or sealed sample changed during preparation")
    report = {
        "at_utc": datetime.now(timezone.utc).isoformat(), "stage_c_verdict": "BLOCKED",
        "blockers": (["BLOCKED_RESOURCE"] if resource_blocked else []) +
            (["STAGE_B_CRITICAL_ACCESS_PRECEDENCE_DEFECT"] if diagnostic["critical_discrepancy_confirmed"] else []) +
            ["REAL_MAP_WORKER_NOT_ENABLED"],
        "stop_required_by_stage_b_verification_rule": diagnostic["critical_discrepancy_confirmed"],
        "tests_passed": {"stage_b": tests["tests_run"], "stage_c_preparation": c_count, "core_research": core_count, "backend": backend_count},
        "new_test_failures": 0, "legacy_native_toolchain_suites_excluded": True,
        "stage_b_test_report": tests, "historical_checksums": historical, "frozen_inputs": integrity,
        "stage_b_original_30_files_unchanged": True, "verified_wheels": len(wheels), "environment_isolated": True,
        "sample": {"physical_pairs": 120, "origins": 10, "destinations": 12, "sha256": sample_hash,
                   "policy_sha256": sha(output / "sample_policy.json"), "policy": sample["policy"], "membership_frozen_before_real_routing": True},
        "source_map": {"candidate_url": "https://download.geofabrik.de/asia/bangladesh-latest.osm.pbf",
                       "source_page": "https://download.geofabrik.de/asia/bangladesh.html", "downloaded": False,
                       "retrieved_at": None, "osm_data_timestamp": None, "bytes": None, "sha256": None,
                       "attribution": "OpenStreetMap contributors", "license": "ODbL 1.0",
                       "license_reference": "https://www.openstreetmap.org/copyright"},
        "real_routes_attempted": 0, "real_routes_successful": 0,
        "route_outcome_counts": dict.fromkeys(["SUCCESS", "NO_PATH_IN_MODEL", "UNSNAPPABLE", "COVERAGE_UNCERTAIN",
                                              "UNSUPPORTED_ROUTING_SEMANTICS", "PROCESSING_ERROR"], 0),
        "sample_pairs_unattempted": 120,
        "blocked_resource_is_preflight_status_not_route_measurement": True,
        "coverage_snap_path_reference_speed_validation": "NOT_EXECUTED_NO_REAL_MAP",
        "synthetic_resume": resume, "access_correctness_diagnostic": diagnostic,
        "memory_before": before, "memory_at_real_gate": after, "real_budget": Budget().__dict__,
        "real_worker_resource_measurements": None, "watchdog_evidence": "watchdog_evidence.json",
        "disk_free_bytes": shutil.disk_usage(ROOT).free, "elapsed_preparation_seconds": time.monotonic() - began,
        "disk_evidence_bytes_before_final_report": sum(p.stat().st_size for p in output.iterdir() if p.is_file()),
        "tracked_diff": "empty", "production_changed": False, "frozen_benchmarks_changed": False,
        "methodology_amendment_approved": False, "pilot_3000_authorized": False, "full_acquisition_authorized": False,
        "pilot_3000_justified": False, "full_acquisition_feasibility": "UNESTABLISHED",
        "remaining": ["Review/fix critical node access precedence with explicit authorization; rerun Stage B and diagnostic",
                      "Free >=3 GiB physical RAM before substantial ingestion", "Enable and validate real-map ingestion in a contained worker; retain 1 GiB physical floor and 2 GiB job commit cap",
                      "Acquire map/provenance and test fixed sample with 15/25 km buffer stability; no automatic pilot"],
    }
    save(output / "stage_c_report.json", report)
    seal = {p.name: sha(p) for p in sorted(output.iterdir()) if p.is_file()}
    save(output / "evidence_checksums.json", seal)
    print(json.dumps({"report": str(output / "stage_c_report.json"), "verdict": report["stage_c_verdict"], "blockers": report["blockers"],
                      "tests_passed": report["tests_passed"], "sample_sha256": sample_hash,
                      "available_physical_bytes": after["available_bytes"]}, indent=2))


if __name__ == "__main__":
    main()
