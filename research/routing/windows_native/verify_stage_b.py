"""Freeze NEW Stage B evidence only: synthetic runs, hashes and Python regressions."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys

from .integrity import RESEARCH, ROOT, read_json, sha

HERE = Path(__file__).resolve().parent


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--result-id", default="windows_native_stage_b_v1")
    args = parser.parse_args()
    if not re.fullmatch(r"windows_native_stage_b_[a-zA-Z0-9_-]+", args.result_id):
        raise ValueError("Use a new simple Stage B result identifier")
    output = RESEARCH / "results" / args.result_id
    output.mkdir(parents=True, exist_ok=False)
    backend = ROOT / "backend/.venv/Scripts/python.exe"
    def run(name, command, cwd=ROOT):
        result = subprocess.run(command, cwd=cwd, capture_output=True, text=True)
        save(output / (name + ".json"), {"command": command, "cwd": str(cwd), "exit_code": result.returncode,
                                            "stdout": result.stdout, "stderr": result.stderr})
        if result.returncode:
            raise RuntimeError(f"{name} failed; preserve evidence at {output}")
        return result.stdout, result.stderr
    raw, _ = run("synthetic_tests", [sys.executable, "-B", "-m", "research.routing.windows_native.test_runner"])
    tests = json.loads(raw)
    raw, _ = run("synthetic_pbf_end_to_end", [sys.executable, "-B", "-m", "research.routing.windows_native.synthetic_demo",
                                             str(HERE / "runtime" / args.result_id)])
    demo = json.loads(raw)
    raw, _ = run("frozen_input_integrity", [sys.executable, "-B", "-c",
              "import json; from research.routing.windows_native.integrity import verify_inputs; print(json.dumps(verify_inputs()))"])
    frozen = json.loads(raw)
    raw, _ = run("historical_checksums", [str(backend), "-B", "-c",
              "import json; from research.routing.osrm_colab.workflow import historical; print(json.dumps(historical()))"])
    historical = json.loads(raw)
    # Exclude legacy native/Colab infrastructure suites: do not launch Bash/CMake/compiler tools.
    research_modules = ["annotation_pool", "benchmark_generation", "benchmark_integrity", "candidate_construction",
                        "literature", "manifest", "offline_fixture", "phase3b", "phase3c", "protocol_validation"]
    _, log = run("core_research_regressions", [str(backend), "-B", "-m", "unittest"] + ["research.tests.test_" + n for n in research_modules])
    core_count = int(re.search(r"Ran (\d+) tests", log)[1])
    _, log = run("backend_regressions", [str(backend), "-B", "-m", "unittest", "tests.test_recommendation_part1",
                 "tests.test_recommendation_part2", "tests.test_recommendation_part5", "tests.test_recommendation_part7",
                 "tests.test_academic_inventory"], ROOT / "backend")
    backend_count = int(re.search(r"Ran (\d+) tests", log)[1])
    raw, _ = run("tracked_diff", ["git", "-c", "safe.directory=" + ROOT.as_posix(), "diff", "--name-only"])
    if raw.strip():
        raise RuntimeError("Tracked files changed; do not claim non-regression without review")
    wheels = read_json(HERE / "wheel-provenance-v1.json")
    for row in wheels:
        if sha(HERE / "runtime/wheelhouse" / row["filename"]) != row["sha256"]:
            raise ValueError("Verified wheel changed")
    code = {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(HERE.rglob("*"))
            if p.is_file() and not {"runtime", "__pycache__"}.intersection(p.relative_to(HERE).parts)}
    record = {"at_utc": datetime.now(timezone.utc).isoformat(), "stage_b_verdict": "PASS",
              "source_checksums": code, "new_tests": tests, "core_research_tests_passed": core_count,
              "backend_tests_passed": backend_count, "synthetic_end_to_end": demo, "frozen_inputs": frozen,
              "historical_checksums": historical, "verified_wheels": len(wheels),
              "environment": read_json(HERE / "environment-v1.json"), "tracked_diff": "empty",
              "methodology_amendment_approved": False, "stage_c_started": False, "stage_d_authorized": False,
              "real_map_downloads": 0, "real_benchmark_measurements": 0,
              "legacy_infrastructure_tests_excluded": "Do not run native OSRM/Colab toolchain suites in this Windows Python-only task"}
    save(output / "stage_b_report.json", record)
    print(json.dumps({"verdict": record["stage_b_verdict"], "new_tests": tests["tests_run"],
                      "core_research_tests": core_count, "backend_tests": backend_count,
                      "peak_new_test_memory_bytes": tests["memory"]["peak_working_bytes"],
                      "result": str(output / "stage_b_report.json")}, indent=2))


if __name__ == "__main__":
    main()
