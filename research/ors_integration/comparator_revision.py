"""Append-only correction of the registered KNN-only comparator tie rule.

The full reference correctly uses production stable-input ties. The independent
KNN-only comparator instead requires exact cosine distance, then frozen ID. Keep
the sealed v1 evidence; supersede only that comparator and its nomination union.
"""

from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import time
from unittest.mock import patch

from threadpoolctl import threadpool_limits
from research.benchmark.common import write_once, request_schema
from research.noncommute.adapter import knn_order, dwelling
from research.routing.windows_native.integrity import ROOT, RESEARCH, read_json, sha
from research.routing.windows_native.safety import memory
from research.routing.openrouteservice_cloud.run import prior_integrity
from .verify import independently_verify, verify_manifest, require, SOURCE
from .run import RESULT as PARENT, DATASET, lines, draft_export

OUTPUT = RESEARCH / "results/ors_scientific_validation_v1_1"


def comparator_ids(homes, preferences):
    """Same production features/cosine engine, registered distance-then-ID ties."""
    ordered, similarities = knn_order([dwelling(h) for h in homes], preferences)
    return ordered[:10], similarities


def correct_result(result, homes, request):
    eligible = set(result["all_survivor_location_scores"])
    ids, similarities = comparator_ids([h for h in homes if h["id"] in eligible], request)
    out = deepcopy(result)
    out["methods"]["ORS_KNN_ONLY_v1"] = ids
    out["comparator_tie_revision"] = {"id": "ors_knn_id_tie_v1_1", "scope": "ORS_KNN_ONLY_v1 only",
        "rule": "Exact cosine distance ascending, frozen listing ID ascending", "full_hybrid_unchanged": True,
        "previous_ids": result["methods"]["ORS_KNN_ONLY_v1"], "corrected_ids": ids,
        "cosine_similarities": {i: similarities[i] for i in ids}}
    return out


def execute():
    began = time.monotonic()
    require(not OUTPUT.exists(), "Corrective version already exists")
    parent_seal = sha(PARENT / "checksums.json")
    parent_members = verify_manifest(PARENT)
    dataset_manifest = read_json(DATASET / "dataset_manifest.json")
    for name, expected in dataset_manifest["files"].items():
        require(sha(DATASET / name) == expected, "Dataset overlay changed")
    protected = prior_integrity()
    index, verification = independently_verify()
    quality = {}
    with (DATASET / "route_quality_overlay.jsonl").open() as stream:
        for line in stream:
            row = json.loads(line)
            quality[(row["listing_id"], row["destination_id"])] = row
    for pair, row in index.items():
        row.update({k: quality[pair][k] for k in ("quality_status", "reasons")})
    homes = read_json(SOURCE / "properties.json")
    profiles = {p["id"]: p for p in read_json(SOURCE / "tenant_profiles.json")}
    home_map = {h["id"]: h for h in homes}
    splits = read_json(SOURCE / "profile_splits.json")
    OUTPUT.mkdir()
    changes, nominations = [], {}
    with threadpool_limits(limits=1):
        for path in sorted((PARENT / "development_INTERNAL_rankings").glob("*.json")):
            old = read_json(path)
            require(old["profile_id"] in splits["development"], "Held-out comparator access prohibited")
            request = request_schema().model_validate(profiles[path.stem]["request"])
            new = correct_result(old, homes, request)
            require(new["full_ranked_top10"] == old["full_ranked_top10"], "Full hybrid unexpectedly changed")
            if new["methods"]["ORS_KNN_ONLY_v1"] != old["methods"]["ORS_KNN_ONLY_v1"]:
                changes.append({"profile_id": path.stem, "old_ids": old["methods"]["ORS_KNN_ONLY_v1"],
                                "new_ids": new["methods"]["ORS_KNN_ONLY_v1"],
                                "boundary_set_changed": set(new["methods"]["ORS_KNN_ONLY_v1"]) != set(old["methods"]["ORS_KNN_ONLY_v1"])})
            write_once(OUTPUT / "development_INTERNAL_rankings" / path.name, new)
            nominations[path.stem] = {i for ids in new["methods"].values() for i in ids}
    draft = {}
    with (PARENT / "annotation_DRAFT/development_blinded_items.jsonl").open() as stream:
        for line in stream:
            item = json.loads(line)
            draft[(item["profile_id"], item["listing_id"])] = item
    additions = []
    for p_id, ids in nominations.items():
        for identifier in sorted(ids):
            if (p_id, identifier) not in draft:
                item = draft_export({}, profiles[p_id], home_map[identifier], index)
                require(all(c["quality_status"] == "ACCEPTED" for c in item["commutes"]), "Uncertain comparator nomination")
                draft[(p_id, identifier)] = item
                additions.append({"profile_id": p_id, "listing_id": identifier, "draft_item_id": item["draft_item_id"]})
    lines(OUTPUT / "annotation_DRAFT/development_blinded_items.jsonl", sorted(draft.values(), key=lambda r: r["draft_item_id"]))
    annotation = {**read_json(PARENT / "annotation_readiness.json"),
                  "draft_development_items": len(draft), "draft_development_judgments_at_three_raters": len(draft) * 3,
                  "new_nomination_items_development": sum(i["original_pair_id"] is None for i in draft.values()),
                  "comparator_revision_additions": additions, "supersedes_development_draft": str(PARENT.relative_to(ROOT))}
    write_once(OUTPUT / "annotation_readiness.json", annotation)
    test = subprocess.run([sys.executable, "-B", "-m", "unittest", "research.ors_integration.comparator_tests"], cwd=ROOT, capture_output=True, text=True, timeout=120)
    write_once(OUTPUT / "comparator_test_evidence.json", {"returncode": test.returncode, "stdout": test.stdout, "stderr": test.stderr})
    require(test.returncode == 0, "Comparator regression failed")
    require(verify_manifest(PARENT) == parent_members and sha(PARENT / "checksums.json") == parent_seal, "Sealed parent changed")
    require(prior_integrity() == protected, "Production/model/history changed")
    report = {**read_json(PARENT / "final_report.json"), "current_version": "ors_scientific_validation_v1_1",
        "parent_results": PARENT.relative_to(ROOT).as_posix(), "parent_checksum_manifest_sha256": parent_seal,
        "superseded_scope": ["Development ORS_KNN_ONLY_v1 exact-distance/ID tie ordering", "Development draft nomination union/workload"],
        "full_hybrid_scores_and_ranks_unchanged": True, "quality_and_feasibility_unchanged": True,
        "corrected_comparator_profiles": len(changes), "changes": changes, "annotation": annotation,
        "additional_comparator_tests": "See comparator_test_evidence.json", "api_requests": 0,
        "independent_verification": verification, "correction_elapsed_seconds": time.monotonic() - began,
        "correction_memory": memory(), "base_elapsed_seconds": read_json(PARENT / "final_report.json")["elapsed_seconds"],
        "engineering_completed_not_confirmatory": True}
    write_once(OUTPUT / "final_report.json", report)
    write_once(OUTPUT / "reproducibility_manifest.json", {"command": ".\\backend\\.venv\\Scripts\\python.exe -B -m research.ors_integration.comparator_revision",
        "parent_results_manifest_sha256": parent_seal, "dataset_manifest_sha256": sha(DATASET / "dataset_manifest.json"),
        "code": {str(Path(__file__).relative_to(ROOT)): sha(Path(__file__)), "research/ors_integration/comparator_tests.py": sha(Path(__file__).with_name("comparator_tests.py"))},
        "no_parent_file_modified": True, "held_out_rankings_generated": 0})
    write_once(OUTPUT / "checksums.json", {p.relative_to(OUTPUT).as_posix(): sha(p) for p in sorted(OUTPUT.rglob("*")) if p.is_file()})
    print(json.dumps({"verdict": report["verdict"], "technical_validation": report["technical_validation"], "corrected_comparator_profiles": len(changes),
        "additional_nomination_items": len(additions), "draft_items": len(draft), "judgments_at_three_raters": len(draft)*3,
        "full_hybrid_unchanged": True, "memory": memory()}, indent=2))


if __name__ == "__main__":
    with patch("socket.socket.connect", side_effect=RuntimeError("Offline only")):
        execute()
