"""Read-only frozen matrix verification; no regeneration or production imports."""

from collections import Counter
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RESEARCH = ROOT / "research"
DATA = RESEARCH / "datasets/benchmark_v1_2"


def digest(value):
    return hashlib.sha256((json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()).hexdigest()


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def physical_key(origin, target):
    values = [float(c[k]).hex() for c in (origin, target) for k in ("latitude", "longitude")]
    return "physical-" + digest(["driving", values])


def read_json(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON field")
            result[key] = value
        return result
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError("Non-finite JSON")))


def validate_pairs(logical, physical, properties, destinations):
    if len(logical) != 30000 or len(physical) != 30000 or len(properties) != 2500 or len(destinations) != 12:
        raise ValueError("Frozen benchmark cardinalities changed")
    index = {r["physical_key"]: r for r in physical}
    if len(index) != 30000 or len({r["logical_pair_id"] for r in logical}) != 30000:
        raise ValueError("Duplicate frozen keys")
    homes, places = {p["id"]: p for p in properties}, {p["id"]: p for p in destinations}
    coordinates, pairs = set(), set()
    for row in physical:
        if row["profile"] != "driving":
            raise ValueError("Unexpected frozen mode")
        for c in (row["origin"], row["target"]):
            lat, lon = c["latitude"], c["longitude"]
            if isinstance(lat, bool) or isinstance(lon, bool) or not math.isfinite(lat) or not math.isfinite(lon) or not -90 <= lat <= 90 or not -180 <= lon <= 180:
                raise ValueError("Invalid coordinates")
            coordinates.add((lat, lon))
        if row["physical_key"] != physical_key(row["origin"], row["target"]):
            raise ValueError("Physical identifier changed")
    for row in logical:
        pair = row["listing_id"], row["destination_id"]
        if pair in pairs or row["logical_pair_id"] != "logical-" + digest(list(pair)):
            raise ValueError("Conflicting logical pair")
        pairs.add(pair)
        home, place = homes[pair[0]], places[pair[1]]
        expected = physical_key(home, place)
        if row["physical_key"] != expected or expected not in index:
            raise ValueError("Logical/physical mapping mismatch")
        actual = index[expected]
        if any(actual[s][k] != record[k] for s, record in (("origin", home), ("target", place)) for k in ("latitude", "longitude")):
            raise ValueError("Coordinate relationship changed")
    if len(coordinates) != 2512 or {r["physical_key"] for r in logical} != set(index):
        raise ValueError("Frozen coordinate/key coverage differs")
    return {"logical_pairs": len(logical), "physical_routes": len(physical), "coordinates": len(coordinates),
            "origins": len(homes), "destinations": len(places), "statuses": dict(Counter(r["status"] for r in physical))}


def verify_inputs(directory=DATA):
    directory = Path(directory).resolve()
    manifest = read_json(directory / "dataset_manifest.json")
    def verify_files(base, mapping):
        for name, expected in mapping.items():
            path = (base / name).resolve()
            if not path.is_relative_to(base) or sha(path) != expected:
                raise ValueError(f"Frozen input checksum differs: {name}")
    verify_files(directory, manifest["files"])
    parent = (RESEARCH / manifest["parent_dataset"]).resolve()
    if not parent.is_relative_to(RESEARCH) or sha(parent / "dataset_manifest.json") != manifest["parent_manifest_sha256"]:
        raise ValueError("Parent manifest changed")
    verify_files(parent, manifest["parent_references"])
    def lines(name):
        return [json.loads(line, parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))
                for line in (directory / "routing" / name).read_text().splitlines()]
    logical, physical = lines("logical_route_pairs.jsonl"), lines("unique_physical_routes.jsonl")
    report = validate_pairs(logical, physical, read_json(parent / "properties.json"), read_json(parent / "destinations.json"))
    report["source_sha256"] = {name: sha(directory / "routing" / name) for name in ("logical_route_pairs.jsonl", "unique_physical_routes.jsonl")}
    report["read_only"] = True
    return report
