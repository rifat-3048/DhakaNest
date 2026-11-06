"""Offline, read-only verification of sealed ORS evidence and regression tests.

Writes only a new verification directory. Never sends network requests or edits
acquisition outputs, frozen inputs, production files, or historical evidence.
"""

from collections import Counter
import json
from itertools import zip_longest
from pathlib import Path
import subprocess
import sys
import time

from research.routing.openrouteservice_cloud.acquire import Evidence
from research.routing.openrouteservice_cloud.matrix import parse, validate_request
from research.routing.openrouteservice_cloud.run import HERE, prior_integrity
from research.routing.openrouteservice_cloud.security import load_secret
from research.routing.windows_native.integrity import ROOT, DATA, read_json, sha, digest, physical_key
from research.routing.windows_native.safety import memory


def require(condition, code):
    if not condition:
        raise RuntimeError(code)


def verify():
    began = time.monotonic()
    secret = load_secret()
    root = ROOT / "research/results/ors_commute_acquisition_v2"
    output = ROOT / "research/results/ors_commute_verification_v2"
    output.mkdir(exist_ok=False)
    writer = Evidence(output, secret)
    manifests = {}
    for name in ("ors_commute_acquisition_v1", "ors_commute_acquisition_v2"):
        directory = root.parent / name
        manifest = read_json(directory / "checksums.json")
        for file, expected in manifest.items():
            require(sha(directory / file) == expected, "SEALED_OUTPUT_HASH_MISMATCH")
        manifests[name] = {"members_verified": len(manifest), "manifest_sha256": sha(directory / "checksums.json")}
    configuration = read_json(root / "configuration.json")
    for file, expected in configuration["source_checksums"].items():
        require(sha(HERE / file) == expected, "ACQUISITION_SOURCE_CHANGED")
    protected = prior_integrity()
    require(protected == read_json(root / "historical_checksums.json"), "HISTORICAL_EVIDENCE_CHANGED")

    journals = [read_json(p) for p in sorted((root / "journal").glob("*.finished.json"))]
    receipts = {r["batch_id"]: r for r in journals}
    require(len(receipts) == len(journals) == 27, "UNEXPECTED_REQUEST_RECEIPTS")
    require(all(r["http_status"] == 200 for r in journals), "UNEXPECTED_HTTP_STATUS")
    expected_rows, metrics = {}, {}
    kinds = Counter()
    for path in sorted((root / "batches").glob("*.json")):
        checkpoint = read_json(path)
        b = checkpoint["request"]
        validate_request(b)
        payload = Evidence(root, secret).completed(b)
        require(payload is not None, "MISSING_CHECKPOINT")
        receipt = receipts[b["batch_id"]]
        require(receipt["response"] == payload["response"], "RECEIPT_RESPONSE_MISMATCH")
        require(receipt["response_http_sha256"] == payload["response_http_sha256"], "RECEIPT_HTTP_HASH_MISMATCH")
        require(payload["engine"] == payload["response"]["metadata"]["engine"], "ENGINE_METADATA_MISMATCH")
        require(digest(payload["engine"]) == payload["engine_fingerprint"], "ENGINE_FINGERPRINT_MISMATCH")
        kinds[b["kind"]] += len(payload["rows"])
        if b["kind"] not in {"bulk", "validation"}:
            continue
        # Reconstruct exports without using the mutable SQLite work cache.
        for row in parse(b, receipt["response"]):
            key = row["physical_key"]
            require(key not in expected_rows, "DUPLICATED_FROZEN_MEASUREMENT")
            full = {**row, "response_http_sha256": payload["response_http_sha256"],
                    "acquired_at_utc": payload["at_utc"], "engine": payload["engine"],
                    "engine_fingerprint": payload["engine_fingerprint"]}
            expected_rows[key] = digest(full)
            metrics[key] = {k: row[k] for k in ("status", "distance_meters", "duration_seconds", "batch_id")}
    require(len(expected_rows) == 30000, "INCOMPLETE_PROVIDER_DOMAIN")

    statuses, warnings, seen = Counter(), Counter(), set()
    snaps = {"origins": {}, "destinations": {}}
    distances, durations = [], []
    with (DATA / "routing/unique_physical_routes.jsonl").open() as original, (root / "physical_route_results.jsonl").open() as measured:
        for old_line, new_line in zip_longest(original, measured):
            require(old_line is not None and new_line is not None, "PHYSICAL_LENGTH_MISMATCH")
            old, row = json.loads(old_line), json.loads(new_line)
            key = old["physical_key"]
            require(key not in seen, "DUPLICATE_PHYSICAL_KEY")
            seen.add(key)
            require(all(row[k] == old[k] for k in ("physical_key", "origin", "target")), "PHYSICAL_ORDER_OR_PRECISION_CHANGED")
            require(physical_key(row["origin"], row["target"]) == key, "PHYSICAL_KEY_DERIVATION_CHANGED")
            require(digest(row) == expected_rows[key], "EXPORTED_CELL_DIFFERS_FROM_PROVIDER")
            statuses[row["status"]] += 1
            warnings.update(row["warnings"])
            distances.append(row["distance_meters"])
            durations.append(row["duration_seconds"])
            for side, coordinate, node in (("origins", row["origin"], row["source_snap"]), ("destinations", row["target"], row["destination_snap"])):
                identity = digest(coordinate)
                require(identity not in snaps[side] or snaps[side][identity] == node, "INCONSISTENT_SNAPPING")
                snaps[side][identity] = node
    require(seen == set(expected_rows), "PHYSICAL_DOMAIN_MISMATCH")
    logical = set()
    with (DATA / "routing/logical_route_pairs.jsonl").open() as original, (root / "logical_route_mapping_results.jsonl").open() as measured:
        for old_line, new_line in zip_longest(original, measured):
            require(old_line is not None and new_line is not None, "LOGICAL_LENGTH_MISMATCH")
            old, row = json.loads(old_line), json.loads(new_line)
            require(all(row[k] == value for k, value in old.items()), "LOGICAL_ORDER_OR_IDENTIFIER_CHANGED")
            require(row["logical_pair_id"] not in logical, "DUPLICATE_LOGICAL_KEY")
            logical.add(row["logical_pair_id"])
            require(all(row[k] == value for k, value in metrics[row["physical_key"]].items()), "LOGICAL_MEASUREMENT_MISMATCH")
    require(len(logical) == 30000 and statuses == {"SUCCESS": 30000}, "INCOMPLETE_SUCCESS_DOMAIN")

    suites = [
        (ROOT, ["research.routing.openrouteservice_cloud.tests"]),
        (ROOT, ["research.tests.test_annotation_pool", "research.tests.test_protocol_validation", "research.tests.test_manifest"]),
        (ROOT / "backend", ["tests.test_recommendation_part1", "tests.test_recommendation_part5", "tests.test_recommendation_part7"]),
    ]
    tests = []
    for index, (cwd, modules) in enumerate(suites, 1):
        command = [sys.executable, "-B", "-m", "unittest", *modules]
        execution = subprocess.run(command, cwd=cwd, capture_output=True, text=True, timeout=240)
        evidence = {"command": command, "cwd": str(cwd), "exit_code": execution.returncode,
                    "stdout": execution.stdout, "stderr": execution.stderr}
        writer.publish(f"tests/suite_{index}.json", evidence)
        require(execution.returncode == 0, "REGRESSION_TEST_FAILED")
        tests.append({"modules": modules, "exit_code": execution.returncode})
    require(prior_integrity() == protected, "HISTORY_CHANGED_DURING_VERIFICATION")
    diff = subprocess.run(["git", "-c", "safe.directory=" + ROOT.as_posix(), "diff", "--name-only"], cwd=ROOT, capture_output=True, text=True, check=True)
    require(not diff.stdout.strip(), "TRACKED_FILES_MODIFIED")

    # Include working SQLite bytes in the credential scan; overlap chunks to
    # detect a credential straddling a boundary without loading entire files.
    scanned = 0
    for directory in (HERE, root, root.parent / "ors_commute_acquisition_v1", output):
        for path in directory.rglob("*"):
            if path.is_file():
                with path.open("rb") as stream:
                    overlap = b""
                    while chunk := stream.read(1024 * 1024):
                        secret.assert_absent(overlap + chunk)
                        overlap = chunk[-4096:]
                scanned += 1

    summary = {}
    for side, values in snaps.items():
        offsets = [node["snapped_distance"] for node in values.values() if node.get("snapped_distance") is not None]
        summary[side] = {"unique_coordinates": len(values), "reported_offsets": len(offsets),
                         "offset_not_reported": len(values) - len(offsets), "max_meters": max(offsets) if offsets else None,
                         "over_150m": sum(d > 150 for d in offsets), "over_350m": sum(d > 350 for d in offsets)}
    report = {"verdict": "PASS", "verification_is_offline": True,
              "all_exported_cells_match_saved_http_200_response": True,
              "raw_http_body_sha256_is_receipt_provenance_not_recomputed_from_json": True,
              "physical_pairs": len(seen), "logical_pairs": len(logical), "status_counts": dict(statuses),
              "provider_cells_by_stage": dict(kinds), "unique_snapping": summary,
              "warnings_by_route": dict(warnings), "zero_distance_routes": sum(d == 0 for d in distances),
              "zero_duration_routes": sum(d == 0 for d in durations),
              "distance_meters_range": [min(distances), max(distances)],
              "duration_seconds_range": [min(durations), max(durations)],
              "sealed_manifests": manifests, "preserved_files_verified": len(protected),
              "acquisition_source_files_verified": len(configuration["source_checksums"]),
              "credential_scan_files": scanned, "credential_found": False,
              "test_suites": tests, "elapsed_seconds": time.monotonic() - began, "memory": memory(),
              "confirmed_http_200_requests": len(journals),
              "reserved_attempts_including_prior_network_failure": 28,
              "prior_failed_attempt_provider_receipt": "UNKNOWN; no response received",
              "methodology_approval_pending": True, "production_and_historical_evidence_unchanged": True}
    writer.publish("final_verification.json", report)
    writer.publish("verification_script_provenance.json", {"file": Path(__file__).relative_to(ROOT).as_posix(), "sha256": sha(Path(__file__))})
    writer.publish("checksums.json", {p.relative_to(output).as_posix(): sha(p) for p in sorted(output.rglob("*")) if p.is_file()})
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    verify()
