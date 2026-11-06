"""Read sealed QC outputs independently; add a separate delivery verification."""

from collections import Counter
from importlib.metadata import version
import json
from pathlib import Path
import subprocess
import sys

from research.benchmark.common import write_once
from research.routing.windows_native.integrity import ROOT, DATA, sha, read_json
from research.ors_integration.verify import require, verify_manifest
from .run import OUTPUT
from .policies import SCENARIOS


def execute():
    delivery = ROOT / "research/results/ors_qc_resolution_delivery_v1"
    require(not delivery.exists(), "Preserve existing delivery evidence")
    members = verify_manifest(OUTPUT)
    config = read_json(OUTPUT / "execution_configuration.json")
    require(all(sha(ROOT / name) == expected for name, expected in config["source"].items()), "Frozen QC source drift")
    with (DATA / "routing/unique_physical_routes.jsonl").open() as stream:
        physical_keys = {json.loads(line)["physical_key"] for line in stream}
    policy_summary = read_json(OUTPUT / "qc_policy_comparison.json")
    for scenario in SCENARIOS:
        keys, counts = set(), Counter()
        with (OUTPUT / "quality_overlays" / (scenario["id"] + ".jsonl")).open() as stream:
            for line in stream:
                row = json.loads(line)
                require(row["physical_key"] not in keys and row["raw_values_unchanged"], "Duplicate or changed route")
                keys.add(row["physical_key"])
                counts[row["quality_status"]] += 1
        require(keys == physical_keys and len(keys) == 30000, "QC key coverage")
        require(dict(counts) == policy_summary[scenario["id"]]["route_status_counts"], "QC counts disagree")
    source = ROOT / "research/datasets/benchmark_v1_1"
    splits = read_json(source / "profile_splits.json")
    paths = sorted((OUTPUT / "development_INTERNAL").glob("*/*.json"))
    require(len(paths) == 360 and all(p.stem in splits["development"] for p in paths), "Held-out leak or missing development result")
    comparisons = {}
    for scenario in SCENARIOS:
        order_changed, member_changed, location_changed = [], [], 0
        for identifier in splits["development"]:
            reference = read_json(OUTPUT / "development_INTERNAL/B_METADATA_AWARE" / (identifier + ".json"))
            current = read_json(OUTPUT / "development_INTERNAL" / scenario["id"] / (identifier + ".json"))
            old = reference["methods"]["ORS_HYBRID_v1"]
            new = current["methods"]["ORS_HYBRID_v1"]
            if old != new:
                order_changed.append(identifier)
            if set(old) != set(new):
                member_changed.append(identifier)
            common = set(reference["all_survivor_location_scores"]) & set(current["all_survivor_location_scores"])
            location_changed += sum(reference["all_survivor_location_scores"][i] != current["all_survivor_location_scores"][i] for i in common)
        comparisons[scenario["id"]] = {"hybrid_order_changed_profiles_vs_B": order_changed,
            "hybrid_members_changed_profiles_vs_B": member_changed, "common_location_scores_changed_vs_B": location_changed,
            "not_effectiveness": True}
    sample = read_json(OUTPUT / "input_only_profile_sample_DRAFT.json")["selection"]
    selected = {i for ids in sample["development"].values() for i in ids}
    seen, by_profile = set(), {}
    forbidden = {"rating", "label", "methods", "rank", "final_suitability_score", "property_similarity_score", "normalized_destination_score"}
    def blinded(value):
        if isinstance(value, dict):
            require(not forbidden.intersection(value), "Blinding violation")
            for item in value.values():
                blinded(item)
        elif isinstance(value, list):
            for item in value:
                blinded(item)
    with (OUTPUT / "annotation_DRAFT/small_development_blinded_items.jsonl").open() as stream:
        for line in stream:
            row = json.loads(line)
            blinded(row)
            pair = row["profile_id"], row["listing_id"]
            require(pair not in seen and pair[0] in selected, "Duplicate or held-out assessor item")
            require(all(c["quality_status"] in {"ACCEPTED", "ACCEPTED_WITH_CAVEAT"} for c in row["commutes"]), "Uncertain assessor route")
            seen.add(pair)
            by_profile.setdefault(pair[0], set()).add(pair[1])
    for identifier in selected:
        result = read_json(OUTPUT / "development_INTERNAL/B_METADATA_AWARE" / (identifier + ".json"))
        require(all(set(ids) <= by_profile.get(identifier, set()) for ids in result["methods"].values()), "Missing Top10 nomination")
    zero = read_json(OUTPUT / "zero_route_investigation.json")
    require(len(zero) == 8 and all(r["distance_meters"] == r["duration_seconds"] == 0 and r["snapped_coordinates_coincide"] and not r["original_coordinates_coincide"] and not r["raw_values_changed"] for r in zero), "Zero-route discrepancy")
    report = read_json(OUTPUT / "final_readiness_report.json")
    require(not report["scientific_approval_granted"] and report["held_out_rankings_generated"] == 0, "Approval or split violation")
    diff = subprocess.run(["git", "-c", "safe.directory=" + ROOT.as_posix(), "diff", "--name-only"], cwd=ROOT, capture_output=True, text=True, check=True)
    require(not diff.stdout.strip(), "Tracked modification")
    inventory = {p.relative_to(ROOT).as_posix(): sha(p) for directory in (Path(__file__).parent, OUTPUT)
                 for p in sorted(directory.rglob("*")) if p.is_file() and "__pycache__" not in p.parts}
    delivery.mkdir()
    write_once(delivery / "postverification.json", {"verdict": "PASS", "sealed_qc_members_verified": members,
        "original_physical_keys_each_scenario": 30000, "development_rank_files_verified": len(paths), "held_out_rank_files": 0,
        "blinded_sample_items": len(seen), "top10_nomination_coverage": "All current eight conditions for six sampled development profiles",
        "stability_relative_to_B": comparisons, "python": sys.version,
        "packages": {n: version(n) for n in ("numpy", "scipy", "scikit-learn", "pydantic", "threadpoolctl")},
        "qc_checksums_sha256": sha(OUTPUT / "checksums.json"), "all_frozen_source_hashes_match": True,
        "postcheck_source_sha256": sha(Path(__file__)), "tracked_changes": False})
    write_once(delivery / "file_inventory_sha256.json", inventory)
    write_once(delivery / "checksums.json", {p.name: sha(p) for p in sorted(delivery.iterdir()) if p.is_file()})
    print(json.dumps({"verdict": "PASS", "sealed_qc_files": members, "inventory_files": len(inventory),
        "sample_items": len(seen), "qc_manifest_sha256": sha(OUTPUT / "checksums.json"),
        "delivery_manifest_sha256": sha(delivery / "checksums.json"),
        "relative_B": {k: {"changed_hybrid_order": len(v["hybrid_order_changed_profiles_vs_B"]),
                           "changed_members": len(v["hybrid_members_changed_profiles_vs_B"]),
                           "changed_locations": v["common_location_scores_changed_vs_B"]} for k, v in comparisons.items()}}, indent=2))


if __name__ == "__main__":
    execute()
