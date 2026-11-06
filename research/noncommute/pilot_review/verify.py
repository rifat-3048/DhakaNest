"""Read-only Phase 4A acceptance audit; no reranking or rerunning preparation."""

import re

from research.benchmark.common import ROOT, RESEARCH, read
from research.routing.windows_native.integrity import sha
from research.noncommute.adapter import METHODS
from research.noncommute.annotation import assert_blind

SOURCE = RESEARCH / "results/phase_4a_noroute_v1"
SPEC = RESEARCH / "protocols/amendments/phase4_noroute_v1_2"


def verify_phase4a():
    preserved = {}
    def check(path, expected):
        if sha(path) != expected:
            raise ValueError("Material Phase 4A discrepancy: " + str(path))
        preserved[path.relative_to(ROOT).as_posix()] = expected
    for name, expected in read(SOURCE / "evidence_checksums.json").items():
        check(SOURCE / name, expected)
    for manifest in ("source_checksums.json", "historical_checksums_before.json"):
        for name, expected in read(SOURCE / manifest).items():
            check(ROOT / name, expected)
    for name, expected in read(SOURCE / "production_function_checksums.json").items():
        path = ROOT / "backend/app/services" / name
        if sha(path) != expected:
            raise ValueError("Production function changed since Phase 4A")
        preserved[path.relative_to(ROOT).as_posix()] = expected
    report = read(SOURCE / "phase_4a_report.json")
    exported = read(SOURCE / "pilot_export_draft.json")
    assert_blind(exported)
    if len(exported) != 397 or len({r["pair_id"] for r in exported}) != 397 or tuple(report["methods_prepared"]) != METHODS:
        raise ValueError("Phase 4A report/pool contract differs")
    for name, kind in (("phase4a_tests.json", "phase4a"), ("research_regressions.json", "research_regressions"), ("backend_regressions.json", "backend_regressions")):
        log = read(SOURCE / name)
        if log["exit_code"] or int(re.search(r"Ran (\d+) tests", log["stderr"])[1]) != report["test_counts"][kind]:
            raise ValueError("Test evidence differs from report")
    specs = {p.stem: read(p) for p in SPEC.glob("*.json")}
    if len(specs) != 7 or any("DRAFT" not in s["status"] for s in specs.values()):
        raise ValueError("Companion specifications or draft status differ")
    if specs["metrics"]["single_primary"] != "NDCG@10" or {m["id"] for m in specs["baselines"]["methods"]} != set(METHODS):
        raise ValueError("Metric/method contract differs")
    if any(v for k, v in specs["amendment"]["approval"].items() if k != "preparation_authorized"):
        raise ValueError("Do not infer institutional approval from preparation authorization")
    for path in SOURCE.rglob("*"):
        if path.is_file():
            preserved[path.relative_to(ROOT).as_posix()] = sha(path)
    return {"status": "PASS_NO_MATERIAL_DISCREPANCY", "source_pairs": 397,
            "verified_original_test_counts": report["test_counts"], "methods": list(METHODS),
            "source_pool_sha256": sha(SOURCE / "pilot_export_draft.json"),
            "preserved_files": preserved, "researcher_judgments": 0}


def load_sources():
    data = RESEARCH / "datasets/benchmark_v1_1"
    return (read(SOURCE / "pilot_export_draft.json"), read(SOURCE / "pilot_pool_provenance_INTERNAL.json"),
            read(data / "tenant_profiles.json"), read(data / "properties.json"),
            [read(p) for p in sorted((SOURCE / "internal_draft_nominations").glob("*.json"))])
