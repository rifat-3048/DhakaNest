"""Acquire and freeze ORS-only overlays; all historical evidence is read-only."""

import argparse
from collections import Counter
import json
import msvcrt
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import time

from research.routing.windows_native.integrity import ROOT, RESEARCH, DATA, sha, read_json, digest, physical_key, verify_inputs
from research.routing.windows_native.safety import memory
from . import ENDPOINT, PROVIDER, PROFILE
from .security import load_secret, SafeFailure
from .matrix import load_benchmark, batch
from .acquire import Evidence, Client, utc

HERE = Path(__file__).resolve().parent
STATUSES = ("SUCCESS", "PROVIDER_NO_ROUTE", "SNAP_FAILURE", "COVERAGE_UNCERTAIN", "RATE_LIMITED", "API_ERROR", "INVALID_RESPONSE", "PENDING")


def memory_gate():
    value = memory()
    if value["available_bytes"] < 256 * 1024 ** 2 or value["working_bytes"] > 384 * 1024 ** 2:
        raise SafeFailure("BLOCKED_RESOURCE")
    return value


def prior_integrity():
    protected = {}
    for name in ("benchmark_v1", "benchmark_v1_1", "benchmark_v1_2", "benchmark_v1_3"):
        directory = RESEARCH / "datasets" / name
        manifest = directory / "dataset_manifest.json"
        protected[manifest.relative_to(ROOT).as_posix()] = sha(manifest)
        data = read_json(manifest)
        for file, expected in data["files"].items():
            path = directory / file
            if sha(path) != expected:
                raise SafeFailure("HISTORICAL_DATA_CHECKSUM_MISMATCH")
            protected[path.relative_to(ROOT).as_posix()] = expected
        if name == "benchmark_v1_1":
            for file, expected in data["source_files"].items():
                if sha(ROOT / file) != expected:
                    raise SafeFailure("PRODUCTION_MODEL_OR_RESEARCH_SOURCE_CHANGED")
                protected[file] = expected
    directory = RESEARCH / "results/prehuman_v1"
    if directory.is_dir():
        for name, expected in read_json(directory / "checksums.json").items():
            if sha(directory / name) != expected:
                raise SafeFailure("NONCOMMUTE_PACKAGE_CHANGED")
            protected[(directory / name).relative_to(ROOT).as_posix()] = expected
    return protected


def store_payload(db, payload, table="results"):
    if table not in {"results", "verified_results"}:
        raise SafeFailure("INVALID_LOCAL_INDEX_NAME")
    for row in payload["rows"]:
        full = {**row, "response_http_sha256": payload["response_http_sha256"], "acquired_at_utc": payload["at_utc"],
                "engine": payload["engine"], "engine_fingerprint": payload["engine_fingerprint"]}
        text = json.dumps(full, sort_keys=True, allow_nan=False)
        old = db.execute(f"SELECT record FROM {table} WHERE physical_key=?", (row["physical_key"],)).fetchone()
        if old is not None and old[0] != text:
            raise SafeFailure("DUPLICATE_CONFLICTING_MEASUREMENT")
        if old is None:
            db.execute(f"INSERT INTO {table} VALUES (?,?)", (row["physical_key"], text))
    db.commit()


def atomic_lines(path, rows, secret):
    if path.exists() or path.with_suffix(path.suffix + ".part").exists():
        raise SafeFailure("FINAL_OUTPUT_EXISTS_OR_PARTIAL")
    part = path.with_suffix(path.suffix + ".part")
    count = 0
    with part.open("xb") as stream:
        for row in rows:
            data = (json.dumps(secret.clean(row), sort_keys=True, allow_nan=False) + "\n").encode()
            secret.assert_absent(data)
            stream.write(data)
            count += 1
        stream.flush()
        __import__("os").fsync(stream.fileno())
    part.replace(path)
    return count


def finalize(root, evidence, db, failure, inputs, prior, began, key_worked):
    counts = Counter()
    # Never trust a mutable SQLite cache as provider evidence. Rebuild a temporary
    # disk-backed index from hash-checked requests/responses and reparse every cell.
    db.execute("PRAGMA temp_store=FILE")
    db.execute("CREATE TEMP TABLE verified_results (physical_key TEXT PRIMARY KEY, record TEXT NOT NULL)")
    for path in sorted((root / "batches").glob("*.json")):
        b = read_json(path)["request"]
        payload = evidence.completed(b)
        if b["kind"] in {"bulk", "validation"}:
            store_payload(db, payload, "verified_results")
    def physical_rows():
        with (DATA / "routing/unique_physical_routes.jsonl").open(encoding="utf-8") as stream:
            for line in stream:
                original = json.loads(line)
                found = db.execute("SELECT record FROM verified_results WHERE physical_key=?", (original["physical_key"],)).fetchone()
                row = json.loads(found[0]) if found else {"physical_key": original["physical_key"], "origin": original["origin"], "target": original["target"],
                    "provider": PROVIDER, "provider_profile": PROFILE, "status": "PENDING", "distance_meters": None, "duration_seconds": None,
                    "blocked_reason": failure.code if failure else "NOT_ACQUIRED"}
                counts[row["status"]] += 1
                yield row
    n = atomic_lines(root / "physical_route_results.jsonl", physical_rows(), evidence.secret)
    def logical_rows():
        with (DATA / "routing/logical_route_pairs.jsonl").open(encoding="utf-8") as stream:
            for line in stream:
                row = json.loads(line)
                found = db.execute("SELECT record FROM verified_results WHERE physical_key=?", (row["physical_key"],)).fetchone()
                measured = json.loads(found[0]) if found else {"status": "PENDING", "distance_meters": None, "duration_seconds": None, "batch_id": None}
                yield {**row, "provider": PROVIDER, "provider_profile": PROFILE,
                       **{k: measured.get(k) for k in ("status", "distance_meters", "duration_seconds", "batch_id")}}
    logical_n = atomic_lines(root / "logical_route_mapping_results.jsonl", logical_rows(), evidence.secret)
    if n != 30000 or logical_n != 30000 or sum(counts.values()) != 30000:
        raise SafeFailure("FINAL_DOMAIN_CARDINALITY_MISMATCH")
    if db.execute("SELECT COUNT(*) FROM verified_results").fetchone()[0] != 30000 - counts["PENDING"]:
        raise SafeFailure("UNEXPECTED_PROVIDER_PHYSICAL_KEYS")
    originals = prior_integrity()
    if originals != prior or verify_inputs() != inputs:
        raise SafeFailure("IMMUTABILITY_FAILED_AFTER_ACQUISITION")
    if subprocess.run(["git", "-c", "safe.directory=" + ROOT.as_posix(), "diff", "--name-only"], cwd=ROOT, capture_output=True, text=True).stdout.strip():
        raise SafeFailure("TRACKED_FILES_CHANGED")
    finished = [read_json(p) for p in sorted((root / "journal").glob("*.finished.json"))]
    reserved = [read_json(p) for p in sorted((root / "journal").glob("*.started.json"))]
    http_successes = sum(r.get("http_status") == 200 for r in finished)
    key_worked = True if http_successes else False if any(r.get("http_status") == 401 for r in finished) else None
    payloads = [read_json(p) for p in (root / "batches").glob("*.json")]
    api_cells = sum(len(p["payload"]["rows"]) for p in payloads)
    engines = {p["payload"]["engine_fingerprint"]: p["payload"]["engine"] for p in payloads}
    quota_headers = [{"at_utc": r["at_utc"], "headers": r.get("response_headers", {})} for r in finished if r.get("http_response_received")]
    report = {"verdict": "PASS" if counts["SUCCESS"] == 30000 and failure is None else "PARTIAL" if sum(v for k, v in counts.items() if k != "PENDING") else "BLOCKED",
        "provider": PROVIDER, "profile": PROFILE, "endpoint": ENDPOINT, "api_key_worked": key_worked,
        "blocked_code": failure.code if failure else None, "blocked_detail": failure.message if failure else None,
        "physical_keys": n, "logical_keys": logical_n, "status_counts": {k: counts[k] for k in STATUSES},
        "request_attempts_reserved": len(reserved), "http_responses_received": sum(r.get("http_response_received", False) for r in finished),
        "successful_http_requests": http_successes, "provider_cells_in_validated_responses_including_probe": api_cells,
        "unique_successful_frozen_pairs": counts["SUCCESS"], "genuine_provider_results_nonpending": 30000 - counts["PENDING"],
        "quota_usage": {"workflow_attempts_conservatively_counted": len(reserved), "account_total_usage": "Not independently observable; account may have other consumers",
                        "provider_quota_headers": quota_headers, "published_defaults_not_account_entitlement": {"matrix_daily": 500, "matrix_per_minute": 40}, "no_billing_or_upgrade": True},
        "engines": engines, "input_integrity": inputs, "preserved_files": len(prior), "production_and_history_unchanged": True,
        "elapsed_seconds": time.monotonic() - began, "local_memory": memory(), "max_concurrency": 1,
        "measurements_are_osrm": False, "durations_are_observed_traffic": False,
        "methodology_amendment_approved": False, "commute_hypotheses_reactivated": False,
        "uncertainties": ["Synthetic listing coordinates, not verified property locations", "Provider-null does not prove physical impossibility", "Cloud graph may change; provenance stored and mixed graphs blocked", "Snapping offsets and zero metrics require research review", "Original OSRM and non-commute artifacts are not replaced"]}
    evidence.publish("acquisition_report.json", report)
    evidence.publish("source_manifest.json", {"provider": PROVIDER, "profile": PROFILE, "endpoint": ENDPOINT, "input_sha256": inputs["source_sha256"],
        "original_source_manifest_sha256": sha(DATA / "routing/routing_source_manifest.json"), "engines": engines,
        "original_file_order_preserved": True, "coordinate_precision": "Original float values preserved, lon/lat only at transport boundary", "new_overlay_only": True})
    evidence.publish("failure_and_uncertainty_summary.json", {"status_counts": report["status_counts"], "stop_code": report["blocked_code"], "unknown_transport_receipts": sum(not r.get("http_response_received", False) for r in finished),
        "nulls_are_not_physical_impossibility": True})
    evidence.publish("methodology_amendment_DRAFT.json", {"status": "DRAFT - SUPERVISOR / INSTITUTIONAL APPROVAL PENDING", "provider": PROVIDER,
        "original_provider": "osrm", "approved": False, "document": (HERE / "METHODOLOGY_AND_INTEGRATION.md").read_text(encoding="utf-8")})
    evidence.publish("research_integration_assessment.json", {"status": "PREPARATION_ONLY_NOT_EXECUTED", "acquisition_verdict": report["verdict"],
        "available_verified_successes": counts["SUCCESS"], "requires_new_provider_fixture": True, "existing_noncommute_package_unchanged": True,
        "next_steps": ["Approve ORS provider amendment, graph provenance, snapping and null-policy acceptance", "Create a new ORS-aware fixture; never forge OSRM responses",
            "Revalidate commute-constraint and destination-access calculations on the same matrix for all methods", "Recompute provider-bound candidate attrition before KNN and five-criterion WSM",
            "Rebuild independent annotation materials after eligibility acceptance; do not reuse no-route labels as commute ground truth", "Reactivate hypotheses only after responsible-human approval"],
        "production_or_human_evaluation_changed": False})
    evidence.publish("checksums.json", {p.relative_to(root).as_posix(): sha(p) for p in sorted(root.rglob("*")) if p.is_file() and p.name not in {"checksums.json", "work.sqlite", "session.lock", "work.sqlite-journal"}})
    return report


def execute(root, secret, continuation=None):
    began = time.monotonic()
    memory_gate()
    prior = prior_integrity()
    origins, targets, proof = load_benchmark()
    evidence = Evidence(root, secret)
    code = {p.name: sha(p) for p in sorted(HERE.iterdir()) if p.is_file()}
    config = {"endpoint": ENDPOINT, "provider": PROVIDER, "profile": PROFILE, "batch_size": 100, "destinations": 12,
              "max_attempts_24h": 90, "max_retries": 2, "interval_seconds": 2.1, "max_response_bytes": 8 * 1024 ** 2,
              "input_integrity": proof, "source_checksums": code, "concurrent_requests": 1, "billing": False}
    evidence.publish("configuration.json", config)
    evidence.publish("official_documentation_evidence.json", read_json(HERE / "official_evidence.json"))
    evidence.publish("historical_checksums.json", prior)
    if (root / "acquisition_report.json").exists():
        # Completed immutable overlays must not be resumed in place. A continuation
        # publishes a NEW version and may import verified batch evidence explicitly.
        raise SafeFailure("SEALED_RESULT_EXISTS_USE_NEW_OVERLAY_VERSION")
    if continuation is not None:
        if read_json(continuation / "configuration.json") != config:
            raise SafeFailure("CONTINUATION_CONFIGURATION_CHANGED")
        inherited = {}
        for name, expected in read_json(continuation / "checksums.json").items():
            if sha(continuation / name) != expected:
                raise SafeFailure("CONTINUATION_EVIDENCE_CHECKSUM_MISMATCH")
        for path in sorted((continuation / "batches").glob("*.json")):
            value = read_json(path)
            Evidence(continuation, secret).completed(value["request"])
            evidence.publish("batches/" + path.name, value)
            inherited[path.name] = sha(path)
        for path in sorted((continuation / "splits").glob("*.json")):
            evidence.publish("splits/" + path.name, read_json(path))
        evidence.publish("continuation_provenance.json", {"source": continuation.relative_to(ROOT).as_posix(), "verified_batch_files": inherited,
            "prior_journal_not_duplicated": True, "quota_guard_includes_prior_version_attempts": True})
    with (root / "session.lock").open("a+b") as lock:
        if lock.tell() == 0:
            lock.write(b"1"); lock.flush()
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise SafeFailure("ANOTHER_ACQUISITION_IS_RUNNING") from None
        db = sqlite3.connect(root / "work.sqlite")
        db.execute("CREATE TABLE IF NOT EXISTS results (physical_key TEXT PRIMARY KEY, record TEXT NOT NULL)")
        client = Client(evidence)
        failure, key_worked = None, False
        try:
            # Two preregistered array positions from actual frozen origins, actual
            # first/last destination anchors. No synthetic replacement coordinates.
            smoke = batch([origins[0], origins[-1]], [targets[0], targets[-1]], "smoke")
            evidence.publish("smoke_request.json", smoke)
            received = client.get(smoke)
            key_worked = True
            if any(r["status"] != "SUCCESS" for r in received["rows"]):
                raise SafeFailure("DHAKA_SMOKE_COVERAGE_UNSUITABLE")
            print("Live smoke passed: four genuine ORS cells; credential not logged", flush=True)
            selected_indices = [int(i * (len(origins) - 1) / 9) for i in range(10)]
            sample = [origins[i] for i in selected_indices]
            evidence.publish("validation_selection.json", {"original_indices": selected_indices, "origin_ids": [o["id"] for o in sample], "destination_ids": [t["id"] for t in targets],
                "selection_before_measurements": True, "sample_rows_used_in_final_overlay": True, "smoke_probe_not_double_counted": True})
            validated = client.get(batch(sample, targets, "validation"))
            if not any(r["status"] == "SUCCESS" for r in validated["rows"]):
                raise SafeFailure("VALIDATION_COVERAGE_UNSUITABLE")
            store_payload(db, validated)
            print("Bounded validation passed: 120 mapped frozen cells; bulk authorized by supplied scope", flush=True)
            sample_ids = {o["id"] for o in sample}
            remaining = [o for o in origins if o["id"] not in sample_ids]
            batches = [batch(remaining[i:i + 100], targets) for i in range(0, len(remaining), 100)]
            planned_keys = [r["physical_key"] for r in validated["rows"]] + [physical_key(o, t) for b in batches for o in b["origins"] for t in b["targets"]]
            if len(planned_keys) != 30000 or len(set(planned_keys)) != 30000:
                raise SafeFailure("BULK_DOMAIN_DUPLICATION_OR_LOSS")
            evidence.publish("batch_plan.json", {"batches": batches, "validation_cells": 120, "remaining_cells": len(remaining) * 12,
                "bulk_requests_planned": len(batches), "expected_successful_calls_without_retries": len(batches) + 2})
            def acquire(b, depth=0):
                memory_gate()
                split_path = root / "splits" / (b["batch_id"] + ".json")
                if split_path.exists():
                    children = read_json(split_path)["children"]
                else:
                    try:
                        payload = client.get(b)
                        store_payload(db, payload)
                        return
                    except SafeFailure as error:
                        if error.code != "LEGITIMATE_BATCH_SIZE_REDUCTION" or depth >= 2 or len(b["origins"]) < 2:
                            raise
                        mid = len(b["origins"]) // 2
                        children = [batch(b["origins"][:mid], b["targets"]), batch(b["origins"][mid:], b["targets"])]
                        evidence.publish("splits/" + b["batch_id"] + ".json", {"parent": b["batch_id"], "reason": "Provider-declared size limit, not quota circumvention", "children": children})
                if [o for c in children for o in c["origins"]] != b["origins"] or any(c["targets"] != b["targets"] for c in children):
                    raise SafeFailure("ADAPTIVE_BATCH_MAPPING_CHANGED")
                for child in children:
                    acquire(child, depth + 1)
            for i, b in enumerate(batches):
                acquire(b)
                print(f"Verified bulk batch {i + 1}/{len(batches)}; unique stored cells {db.execute('SELECT COUNT(*) FROM results').fetchone()[0]}", flush=True)
            probes = []
            for (text,) in db.execute("SELECT record FROM results ORDER BY physical_key"):
                row = json.loads(text)
                if row["status"] != "SUCCESS" and len(probes) < 3:
                    o = {"id": row["physical_key"] + "-o", **row["origin"]}
                    t = {"id": row["physical_key"] + "-t", **row["target"]}
                    probe = client.get(batch([o], [t], "uncertainty_verification"))
                    probes.append({"physical_key": row["physical_key"], "primary_status": row["status"], "verification_status": probe["rows"][0]["status"],
                                   "automatic_replacement": False, "batch_id": probe["rows"][0]["batch_id"]})
            evidence.publish("limited_uncertainty_verification.json", {"max_extra_calls": 3, "findings": probes, "not_physical_impossibility_proof": True})
        except SafeFailure as error:
            failure = error
            evidence.publish("stop_diagnostic.json", {"at_utc": utc(), "code": error.code, "message": error.message, "no_credential_material": True})
        except Exception as error:
            failure = SafeFailure("LOCAL_IMPLEMENTATION_ERROR_" + type(error).__name__)
            evidence.publish("stop_diagnostic.json", {"at_utc": utc(), "code": failure.code, "exception_text_intentionally_not_logged": True})
        finally:
            report = finalize(root, evidence, db, failure, proof, prior, began, key_worked)
            db.close()
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--result-id", default="ors_commute_acquisition_v1")
    parser.add_argument("--continue-from")
    args = parser.parse_args()
    if not args.execute or not re.fullmatch(r"ors_commute_acquisition_[A-Za-z0-9_-]+", args.result_id):
        raise SafeFailure("EXPLICIT_EXECUTION_AND_NEW_VERSION_REQUIRED")
    secret = load_secret()
    root = RESEARCH / "results" / args.result_id
    if not root.exists():
        root.mkdir(parents=True)
        with (root / ".gitignore").open("x", encoding="utf-8") as stream:
            stream.write("work.sqlite*\nsession.lock\n")
    continuation = None
    if args.continue_from:
        if not re.fullmatch(r"ors_commute_acquisition_[A-Za-z0-9_-]+", args.continue_from) or args.continue_from == args.result_id:
            raise SafeFailure("INVALID_CONTINUATION_VERSION")
        continuation = RESEARCH / "results" / args.continue_from
    report = execute(root, secret, continuation)
    print(json.dumps({k: report[k] for k in ("verdict", "api_key_worked", "blocked_code", "successful_http_requests", "provider_cells_in_validated_responses_including_probe", "status_counts", "elapsed_seconds", "local_memory")}, indent=2))


if __name__ == "__main__":
    try:
        main()
    except SafeFailure as error:
        print(json.dumps({"verdict": "BLOCKED", "code": error.code, "message": error.message}))
        raise SystemExit(2)
