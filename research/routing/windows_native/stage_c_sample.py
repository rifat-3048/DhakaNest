"""Outcome-blind geographic strata; original 120 physical/logical pairs copied."""

import hashlib
import json

from .integrity import DATA, RESEARCH, read_json, sha, verify_inputs

SEED = "DhakaNest-stage-c-spatial-120-v1"
POLICY = {
    "version": 1, "seed": SEED, "origins": 10, "destinations_per_origin": 12,
    "method": "Sort origins by latitude/id; split into five equal-count latitude bands; "
              "within each band sort longitude/id and split west/east halves. Select "
              "the minimum SHA256(seed + newline + origin_id) in each of ten strata. "
              "Use all twelve frozen destinations for each selected origin.",
    "selection_uses_routing_outcomes": False,
    "coordinate_precision": "original JSON numeric values, no coordinate regeneration",
}


def select(origins, logical, physical, seed=SEED):
    if len(origins) != 2500 or len({p["id"] for p in origins}) != 2500:
        raise ValueError("Sample requires the verified 2500 unique frozen origins")
    ordered = sorted(origins, key=lambda p: (p["latitude"], p["id"]))
    selected, strata = [], []
    for band in range(5):
        members = sorted(ordered[band * 500:(band + 1) * 500], key=lambda p: (p["longitude"], p["id"]))
        for half in range(2):
            group = members[half * 250:(half + 1) * 250]
            chosen = min(group, key=lambda p: (hashlib.sha256((seed + "\n" + p["id"]).encode()).hexdigest(), p["id"]))
            selected.append(chosen["id"])
            strata.append({"latitude_band": band, "longitude_half": half, "population": len(group),
                           "selected_origin_id": chosen["id"],
                           "latitude_range": [min(p["latitude"] for p in group), max(p["latitude"] for p in group)],
                           "longitude_range": [min(p["longitude"] for p in group), max(p["longitude"] for p in group)]})
    rows = sorted((r for r in logical if r["listing_id"] in selected), key=lambda r: r["logical_pair_id"])
    index = {p["physical_key"]: p for p in physical}
    routes = sorted((index[r["physical_key"]] for r in rows), key=lambda r: r["physical_key"])
    if len(rows) != 120 or len({r["physical_key"] for r in routes}) != 120:
        raise ValueError("Sample must cover exactly 120 distinct frozen pairs")
    targets = {r["destination_id"] for r in rows}
    if len(targets) != 12 or any({r["destination_id"] for r in rows if r["listing_id"] == o} != targets for o in selected):
        raise ValueError("Each selected origin must contain all twelve destinations")
    return {"policy": dict(POLICY, seed=seed), "strata": strata, "origin_ids": selected,
            "logical_pairs": rows, "physical_pairs": routes,
            "validation_sample_only": True, "routing_outcomes_inspected": False}


def frozen_sample():
    integrity = verify_inputs()
    manifest = read_json(DATA / "dataset_manifest.json")
    parent = RESEARCH / manifest["parent_dataset"]
    def lines(name):
        return [json.loads(row) for row in (DATA / "routing" / name).read_text().splitlines()]
    sample = select(read_json(parent / "properties.json"), lines("logical_route_pairs.jsonl"), lines("unique_physical_routes.jsonl"))
    sample["input_integrity"] = integrity
    sample["input_manifest_sha256"] = sha(DATA / "dataset_manifest.json")
    return sample
