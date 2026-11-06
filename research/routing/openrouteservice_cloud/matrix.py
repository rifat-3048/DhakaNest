"""Exact frozen direction/identity mapping with provider-specific response checks."""

import json
import math

from research.routing.windows_native.integrity import DATA, RESEARCH, read_json, physical_key, digest, verify_inputs
from . import ENDPOINT, PROVIDER, PROFILE
from .security import SafeFailure


def load_benchmark():
    proof = verify_inputs()
    parent = RESEARCH / read_json(DATA / "dataset_manifest.json")["parent_dataset"]
    homes = read_json(parent / "properties.json")
    destinations = read_json(parent / "destinations.json")
    def coordinate(c):
        return {"latitude": c["latitude"], "longitude": c["longitude"]}
    # Original array ordering/precision is retained; no sorted coordinate rebuild.
    origins = [{"id": h["id"], **coordinate(h)} for h in homes]
    targets = [{"id": d["id"], **coordinate(d)} for d in destinations]
    physical = [json.loads(line) for line in (DATA / "routing/unique_physical_routes.jsonl").read_text().splitlines()]
    keys = {p["physical_key"] for p in physical}
    if len(keys) != 30000 or {physical_key(o, t) for o in origins for t in targets} != keys:
        raise SafeFailure("INTEGRITY_MATRIX_DOMAIN_MISMATCH")
    return origins, targets, proof


def batch(origins, targets, kind="bulk"):
    n, m = len(origins), len(targets)
    if not n or not m or n > 100 or m > 12 or n * m > 3500:
        raise SafeFailure("INVALID_BATCH_BOUNDS")
    request = {"locations": [[r["longitude"], r["latitude"]] for r in origins + targets],
               "sources": [str(i) for i in range(n)], "destinations": [str(n + i) for i in range(m)],
               "metrics": ["distance", "duration"], "units": "m"}
    record = {"endpoint": ENDPOINT, "provider": PROVIDER, "profile": PROFILE, "kind": kind,
              "origins": origins, "targets": targets, "request": request}
    record["batch_id"] = digest(record)
    return record


def validate_request(b):
    expected = batch(b["origins"], b["targets"], b["kind"])
    if b != expected:
        raise SafeFailure("REQUEST_OR_FINGERPRINT_CHANGED")


def finite(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def parse(b, response):
    validate_request(b)
    if not isinstance(response, dict):
        raise SafeFailure("INVALID_RESPONSE_OBJECT")
    n, m = len(b["origins"]), len(b["targets"])
    for metric in ("distances", "durations"):
        matrix = response.get(metric)
        if not isinstance(matrix, list) or len(matrix) != n or any(not isinstance(r, list) or len(r) != m for r in matrix):
            raise SafeFailure("INVALID_RESPONSE_MATRIX_SHAPE")
    for name, count in (("sources", n), ("destinations", m)):
        if not isinstance(response.get(name), list) or len(response[name]) != count:
            raise SafeFailure("INVALID_RESPONSE_SNAP_DIMENSIONS")
        for node in response[name]:
            if node is None:
                continue
            if not isinstance(node, dict):
                raise SafeFailure("INVALID_RESPONSE_SNAP_NODE")
            location = node.get("location")
            if not isinstance(location, list) or len(location) != 2 or any(type(v) not in (int, float) or not math.isfinite(v) for v in location):
                raise SafeFailure("INVALID_RESPONSE_SNAPPED_COORDINATES")
            if not -180 <= location[0] <= 180 or not -90 <= location[1] <= 90:
                raise SafeFailure("INVALID_RESPONSE_SNAPPED_RANGE")
            if node.get("snapped_distance") is not None and not finite(node["snapped_distance"]):
                raise SafeFailure("INVALID_RESPONSE_SNAPPED_DISTANCE")
    metadata = response.get("metadata")
    if not isinstance(metadata, dict) or metadata.get("service") not in (None, "matrix") or not isinstance(metadata.get("engine"), dict):
        raise SafeFailure("INVALID_PROVIDER_METADATA")
    query = metadata.get("query", {})
    if query.get("profile", PROFILE) != PROFILE or query.get("units", "m") != "m":
        raise SafeFailure("INVALID_RESPONSE_PROFILE_OR_UNITS")
    if "locations" in query and query["locations"] != b["request"]["locations"]:
        raise SafeFailure("INVALID_RESPONSE_COORDINATE_ECHO")
    for key in ("sources", "destinations"):
        if key in query and [str(i) for i in query[key]] != b["request"][key]:
            raise SafeFailure("INVALID_RESPONSE_INDEX_ECHO")
    rows = []
    for i, origin in enumerate(b["origins"]):
        for j, target in enumerate(b["targets"]):
            distance, duration = response["distances"][i][j], response["durations"][i][j]
            if (distance is None) != (duration is None):
                raise SafeFailure("INVALID_RESPONSE_PARTIAL_NULL_METRICS")
            if distance is not None and (not finite(distance) or not finite(duration)):
                raise SafeFailure("INVALID_RESPONSE_NEGATIVE_NONFINITE_METRICS")
            src, dst = response["sources"][i], response["destinations"][j]
            status = "SNAP_FAILURE" if src is None or dst is None else "PROVIDER_NO_ROUTE" if distance is None else "SUCCESS"
            warnings = []
            if distance == 0 or duration == 0:
                warnings.append("PROVIDER_ZERO_METRIC_REQUIRES_SNAP_REVIEW")
            if any(node and node.get("snapped_distance", 0) is not None and node.get("snapped_distance", 0) > 150 for node in (src, dst)):
                warnings.append("SNAP_OFFSET_OVER_150M_REVIEW_BEFORE_RESEARCH_USE")
            rows.append({"physical_key": physical_key(origin, target), "origin": {k: origin[k] for k in ("latitude", "longitude")},
                "target": {k: target[k] for k in ("latitude", "longitude")}, "provider": PROVIDER, "provider_profile": PROFILE,
                "original_key_profile": "driving", "status": status, "distance_meters": distance, "duration_seconds": duration,
                "source_index": i, "destination_index": j, "source_snap": src, "destination_snap": dst,
                "batch_id": b["batch_id"], "warnings": warnings, "modeled_driving_not_observed_traffic": True})
    return rows
