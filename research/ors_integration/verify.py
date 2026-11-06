"""Independent scalar-cell replay, hashes and original Cartesian key lineage."""

from collections import Counter
from itertools import zip_longest
import json
import math

from research.routing.windows_native.integrity import ROOT, RESEARCH, DATA, sha, read_json, digest, physical_key, verify_inputs
from research.routing.openrouteservice_cloud.matrix import validate_request
from research.routing.openrouteservice_cloud.run import prior_integrity

ACQUISITION = RESEARCH / "results/ors_commute_acquisition_v2"
EXPECTED_MANIFEST = "17b9992a3d3255107659e753785f2f5ebeac50f4b7ef370014f1221d4fd80a04"
SOURCE = RESEARCH / "datasets/benchmark_v1_1"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_snap(node):
    require(isinstance(node, dict), "Invalid successful snap")
    values = node.get("location")
    require(isinstance(values, list) and len(values) == 2, "Invalid snap shape")
    require(all(type(v) in (int, float) and math.isfinite(v) for v in values), "Nonfinite snap")
    require(-180 <= values[0] <= 180 and -90 <= values[1] <= 90, "Snap range")
    offset = node.get("snapped_distance")
    require(offset is None or type(offset) in (int, float) and math.isfinite(offset) and offset >= 0, "Invalid snap offset")


def verify_manifest(directory):
    manifest = read_json(directory / "checksums.json")
    for name, expected in manifest.items():
        path = (directory / name).resolve()
        require(path.is_relative_to(directory.resolve()) and sha(path) == expected, "Evidence checksum mismatch")
    return len(manifest)


def independently_verify():
    require(sha(ACQUISITION / "checksums.json") == EXPECTED_MANIFEST, "Authoritative acquisition seal differs")
    inputs = verify_inputs()
    seals = {name: verify_manifest(RESEARCH / "results" / name) for name in (
        "ors_commute_acquisition_v1", "ors_commute_acquisition_v2", "ors_commute_verification_v2", "ors_commute_review_v1")}
    config = read_json(ACQUISITION / "configuration.json")
    code = RESEARCH / "routing/openrouteservice_cloud"
    for name, expected in config["source_checksums"].items():
        require(sha(code / name) == expected, "Acquisition implementation drift")
    require(prior_integrity() == read_json(ACQUISITION / "historical_checksums.json"), "Protected history drift")
    receipts = {r["batch_id"]: r for p in (ACQUISITION / "journal").glob("*.finished.json") for r in [read_json(p)]}
    require(len(receipts) == 27 and all(r["http_status"] == 200 for r in receipts.values()), "Receipt discrepancy")
    cell_digests, stage_counts, engines = {}, Counter(), {}
    for path in sorted((ACQUISITION / "batches").glob("*.json")):
        value = read_json(path)
        b, payload = value["request"], value["payload"]
        validate_request(b)
        require(digest(payload) == value["payload_sha256"], "Checkpoint digest mismatch")
        receipt = receipts[b["batch_id"]]
        response = receipt["response"]
        require(response == payload["response"] and receipt["response_http_sha256"] == payload["response_http_sha256"], "Receipt/checkpoint disagreement")
        engine = response["metadata"]["engine"]
        require(engine == payload["engine"] and digest(engine) == payload["engine_fingerprint"], "Engine mismatch")
        query = response["metadata"]["query"]
        require(query["profile"] == "driving-car" and query["units"] == "m", "Provider response unit/profile echo")
        require(query["locations"] == b["request"]["locations"], "Provider coordinate echo mismatch")
        for name in ("sources", "destinations"):
            require([str(v) for v in query[name]] == b["request"][name], "Provider source/destination echo")
        engines[digest(engine)] = engine
        n, m = len(b["origins"]), len(b["targets"])
        require(len(response["sources"]) == n and len(response["destinations"]) == m, "Snap dimensions")
        for node in response["sources"] + response["destinations"]:
            validate_snap(node)
        for metric in ("distances", "durations"):
            require(len(response[metric]) == n and all(len(r) == m for r in response[metric]), "Matrix dimensions")
        require(b["request"]["metrics"] == ["distance", "duration"] and b["request"]["units"] == "m", "Metric units")
        for i, origin in enumerate(b["origins"]):
            for j, target in enumerate(b["targets"]):
                distance, duration = response["distances"][i][j], response["durations"][i][j]
                require(all(type(v) in (int, float) and math.isfinite(v) and v >= 0 for v in (distance, duration)), "Non-success measurement")
                src, dst = response["sources"][i], response["destinations"][j]
                require(src is not None and dst is not None, "Invalid successful snap")
                key = physical_key(origin, target)
                row = payload["rows"][i * m + j]
                require((row["physical_key"], row["distance_meters"], row["duration_seconds"], row["source_snap"], row["destination_snap"], row["status"], row["source_index"], row["destination_index"]) ==
                        (key, distance, duration, src, dst, "SUCCESS", i, j), "Independent scalar replay differs")
                full = {**row, "response_http_sha256": receipt["response_http_sha256"], "acquired_at_utc": payload["at_utc"], "engine": engine, "engine_fingerprint": digest(engine)}
                stage_counts[b["kind"]] += 1
                if b["kind"] in {"validation", "bulk"}:
                    require(key not in cell_digests, "Duplicated primary cell")
                    cell_digests[key] = digest(full)
    require(len(cell_digests) == 30000 and len(engines) == 1, "Coverage or mixed graph")
    engine = next(iter(engines.values()))
    require(engine["version"] == "9.10.0" and engine["graph_date"] == "2026-09-21T10:31:27Z", "Reported provider discrepancy")
    physical, logical = {}, {}
    with (DATA / "routing/unique_physical_routes.jsonl").open() as old, (ACQUISITION / "physical_route_results.jsonl").open() as new:
        for a, b in zip_longest(old, new):
            require(a is not None and b is not None, "Physical export length")
            original, row = json.loads(a), json.loads(b)
            key = original["physical_key"]
            require(key not in physical and digest(row) == cell_digests[key], "Export mismatch")
            require(all(row[k] == original[k] for k in ("origin", "target", "physical_key")), "Direction or original coordinates changed")
            require(row["provider"] == "openrouteservice" and row["provider_profile"] == "driving-car", "Provider confusion")
            physical[key] = row
    homes = {h["id"]: h for h in read_json(SOURCE / "properties.json")}
    places = {d["id"]: d for d in read_json(SOURCE / "destinations.json")}
    with (DATA / "routing/logical_route_pairs.jsonl").open() as old, (ACQUISITION / "logical_route_mapping_results.jsonl").open() as new:
        for a, b in zip_longest(old, new):
            require(a is not None and b is not None, "Logical export length")
            original, row = json.loads(a), json.loads(b)
            require(all(row[k] == v for k, v in original.items()), "Logical lineage changed")
            pair = row["listing_id"], row["destination_id"]
            require(pair not in logical and row["physical_key"] == physical_key(homes[pair[0]], places[pair[1]]), "Logical coordinate relation")
            raw = physical[row["physical_key"]]
            require(all(row[k] == raw[k] for k in ("status", "distance_meters", "duration_seconds", "batch_id")), "Logical metrics differ")
            logical[pair] = {**raw, "listing_id": pair[0], "destination_id": pair[1], "logical_pair_id": row["logical_pair_id"]}
    require(len(logical) == 30000 and set(logical) == {(h, d) for h in homes for d in places}, "Cartesian domain")
    return logical, {"verdict": "PASS", "independent_scalar_replay": True, "physical_keys": len(physical), "logical_pairs": len(logical),
                     "inputs": inputs, "seals_verified": seals, "stage_cells": dict(stage_counts), "engines": engines,
                     "http_requests": len(receipts), "raw_body_hash_note": "Original byte hashes retained; semantic JSON replay does not reconstruct original wire formatting",
                     "duration_unit": "seconds per ORS Matrix contract", "distance_unit": "m per saved request", "new_api_requests": 0}
