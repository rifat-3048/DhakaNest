"""One gated command for future verified human annotations; fixtures in tests only."""

import argparse
from collections import defaultdict
from datetime import datetime
import json
from pathlib import Path
import random
from statistics import mean, median

from research.benchmark.common import RESEARCH, read, write_once
from research.noncommute.annotation import validate_responses
from research.noncommute.metrics import ranking, retention, ordinal_alpha, holm
from research.routing.windows_native.integrity import sha
from .annotation_workflow import consent_active, read_private
from .statistics import family_inference
from .storage import Checkpoints
from research.benchmark.common import digest

METHODS = ("NR_RANDOM_v1", "NR_FILTER_v1", "NR_KNN_v1", "NR_WSM_v1", "NR_HYBRID_v1", "NR_AREA_FIRST_v1", "NR_NO_RENT_FAIRNESS_v1", "NR_NO_AMENITIES_v1")


def approval_gate(value, bundle_sha):
    if value.get("status") != "APPROVED_FOR_HUMAN_ANALYSIS" or value.get("bundle_sha256") != bundle_sha:
        raise PermissionError("Verified human approval and exact artifact binding required")
    for key in ("supervisor", "ethics", "collection", "analysis"):
        r = value.get(key, {})
        if r.get("decision") not in ({"approved", "exempted"} if key == "ethics" else {"approved"}) or not r.get("authority") or not r.get("reference"):
            raise PermissionError("Human authority/approval reference missing: " + key)
        datetime.fromisoformat(r["date"])
    if value.get("exchangeability_attested") is not True:
        raise PermissionError("Family-block inference assumptions require explicit human review")


def labels_and_agreement(rows, universe, registry, adjudications, *, fixture=False):
    validate_responses(rows, set(universe), synthetic_only=fixture)
    grouped = defaultdict(list)
    skipped = 0
    for r in rows:
        if consent_active(registry, r["assessor_id"], r["pair_id"]):
            if not r["cannot_judge"]:
                grouped[r["pair_id"]].append(r)
        else:
            skipped += 1
    agreement = ordinal_alpha([[r["rating"] for r in grouped[i]] for i in sorted(grouped)])
    decisions = {r["pair_id"]: r for r in adjudications}
    if len(decisions) != len(adjudications) or not set(decisions) <= set(universe):
        raise ValueError("Duplicate or unknown adjudication")
    labels, pending = {}, []
    for i in universe:
        rated = grouped[i]
        values = [r["rating"] for r in rated]
        if len(values) < 3:
            pending.append(i)
            continue
        center = median(values)
        if max(values) - min(values) >= 2 or not float(center).is_integer():
            d = decisions.get(i)
            if (not d or type(d.get("label")) is not int or d["label"] not in range(4) or not d.get("rationale")
                    or d.get("blinded") is not True or d.get("reviewer_id") in {r["assessor_id"] for r in rated}
                    or not consent_active(registry, d.get("reviewer_id"), i)):
                pending.append(i)
                continue
            if set(d) != {"pair_id", "label", "reviewer_id", "blinded", "rationale"}:
                raise ValueError("Unexpected adjudication fields")
            center = d["label"]
        labels[i] = int(center)
    return labels, {"pre_adjudication_agreement": agreement, "pending_pairs": pending,
                    "withdrawn_unassigned_or_conflicted_responses_excluded": skipped}


def evaluate_profile(bundle, labels, random_trials=1000):
    universe = bundle["eligible_pool_ids"]
    mapping = bundle["listing_to_pair"]
    judged = {i: labels[mapping[i]] for i in universe if mapping[i] in labels}
    results = {}
    for method, ids in bundle["controlled_rankings_INTERNAL"].items():
        if method == "NR_RANDOM_v1":
            if not 1 <= random_trials <= 1000:
                raise ValueError("Bounded random trials required")
            trials = []
            for t in range(random_trials):
                order = sorted(universe)
                random.Random(f"42:{bundle['profile_id']}:{t}").shuffle(order)
                trials.append({str(k): ranking(order[:10], judged, universe, k) for k in (5, 10)})
            results[method] = {str(k): {**trials[0][str(k)], **{field: mean(r[str(k)][field] for r in trials)
                if all(r[str(k)][field] is not None for r in trials) else None for field in ("ndcg", "precision", "recall_pool")}} for k in (5, 10)}
        else:
            results[method] = {str(k): ranking(ids, judged, universe, k) for k in (5, 10)}
    relevant = [i for i, grade in judged.items() if grade >= 2]
    results["candidate_retention_INTERNAL"] = {method: retention(ids, universe, relevant if len(judged) == len(universe) else None)
        for method, ids in bundle["controlled_rankings_INTERNAL"].items() if method != "NR_RANDOM_v1"}
    return results


def aggregate(profiles, freeze):
    stats = {}
    hybrid = "NR_HYBRID_v1"
    for family_name, methods in (("primary", freeze["primary_comparisons"]), ("secondary", freeze["secondary_comparisons"])):
        current = {}
        for method in methods:
            paired = [{"profile_id": r["profile_id"], "family": r["family"],
                       "difference": r["metrics"][hybrid]["10"]["ndcg"] - r["metrics"][method]["10"]["ndcg"]}
                      for r in profiles if r["metrics"][hybrid]["10"]["ndcg"] is not None and r["metrics"][method]["10"]["ndcg"] is not None]
            current[method] = family_inference(paired) if paired else {"status": "NO_EVALUABLE_PAIRS"}
        adjusted = holm({m: r["two_sided_family_permutation_p"] for m, r in current.items() if "two_sided_family_permutation_p" in r})
        for m, p in adjusted.items():
            current[m]["holm_adjusted_p"] = p
        stats[family_name] = current
    summaries = {}
    for method in METHODS:
        if not all(method in r["metrics"] for r in profiles):
            continue
        summaries[method] = {str(k): {field: mean(v) if (v := [r["metrics"][method][str(k)][field] for r in profiles if r["metrics"][method][str(k)][field] is not None]) else None
                                     for field in ("ndcg", "precision", "judgment_coverage", "unjudged_returned_rate")} for k in (5, 10)}
    return {"profile_macro": summaries, "paired_statistics": stats, "profiles": len(profiles),
            "families": len({r["family"] for r in profiles}), "zero_relevance_profiles": sum(r["metrics"][hybrid]["10"]["zero_relevant"] is True for r in profiles)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", required=True)
    parser.add_argument("--approvals", required=True)
    parser.add_argument("--annotations", required=True)
    parser.add_argument("--private-registry", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    manifest_path = Path(args.bundle)
    approvals = read(Path(args.approvals))
    approval_gate(approvals, sha(manifest_path))  # No labels read before approval gate.
    manifest = read(manifest_path)
    root = manifest_path.parent
    for name, expected in manifest["files"].items():
        path = (root / name).resolve()
        if not path.is_relative_to(root.resolve()) or sha(path) != expected:
            raise ValueError("Evaluation bundle checksum mismatch")
    payload = read(Path(args.annotations))
    if payload.get("source_type") != "human" or payload.get("bundle_sha256") != sha(manifest_path):
        raise ValueError("Actual human provenance and bundle binding required")
    registry = read_private(args.private_registry)
    binding = {"bundle": sha(manifest_path), "approvals": sha(Path(args.approvals)), "annotations": sha(Path(args.annotations)),
               "registry_cipher_sha256": sha(Path(args.private_registry)),
               "code": {n: sha(Path(__file__).with_name(n)) for n in ("evaluate.py", "statistics.py", "methods.py", "storage.py", "annotation_workflow.py")}}
    output = Path(args.output).resolve()
    results_root = (RESEARCH / "results").resolve()
    if output.parent != results_root or not output.name.startswith("human_evaluation_"):
        raise ValueError("Use a new research/results/human_evaluation_<version> directory")
    if output.exists():
        if read(output / "analysis_binding.json") != binding or any(sha(output / n) != h for n, h in read(output / "checksums.json").items()):
            raise ValueError("Partial/conflicting analysis output; retain and inspect, never overwrite")
        return
    cache = Checkpoints(Path(__file__).with_name("private_runtime") / digest(binding), binding)
    results, alpha_rows = [], []
    frozen = read(root / "freeze_proposal.json")
    heldout_files = manifest["heldout_bundles"]
    if len(set(heldout_files)) != len(heldout_files):
        raise ValueError("Duplicate profile bundles")
    known = set()
    for file in heldout_files:
        bundle = read(root / file)
        if bundle["partition"] != "final_held_out":
            raise ValueError("Development profiles cannot enter held-out evaluation")
        known.update(bundle["listing_to_pair"].values())
    if any(r["pair_id"] not in known for r in payload["responses"]):
        raise ValueError("Do not mix development/pilot responses into held-out analysis")
    if any(r["pair_id"] not in known for r in payload.get("adjudications", [])):
        raise ValueError("Unknown adjudication pair")
    # Validate each profile fully before publishing any scientific output.
    for file in heldout_files:
        bundle = read(root / file)
        pairs = set(bundle["listing_to_pair"].values())
        rows = [r for r in payload["responses"] if r["pair_id"] in pairs]
        decisions = [r for r in payload.get("adjudications", []) if r["pair_id"] in pairs]
        labels, qc = labels_and_agreement(rows, pairs, registry, decisions)
        if qc["pending_pairs"]:
            raise ValueError("Incomplete or disputed annotation pool; no final metrics published")
        for i in pairs:
            alpha_rows.append([r["rating"] for r in rows if r["pair_id"] == i and not r["cannot_judge"] and consent_active(registry, r["assessor_id"], i)])
        saved = cache.get(bundle["profile_id"])
        if saved is None:
            saved = {"profile_id": bundle["profile_id"], "family": bundle["family"], "metrics": evaluate_profile(bundle, labels), "qc": qc}
            cache.put(bundle["profile_id"], saved)
        results.append(saved)
    report = aggregate(results, frozen)
    report.update(source_type="verified_human_annotations", approval_reference=approvals["analysis"]["reference"],
                  pre_adjudication_agreement=ordinal_alpha(alpha_rows))
    output.mkdir()
    write_once(output / "analysis_binding.json", binding)
    write_once(output / "per_profile.json", results)
    write_once(output / "evaluation_tables.json", report)
    text = "# Verified human evaluation tables\n\nReview limitations; no automatic superiority conclusion.\n\n|Method|NDCG@10|Precision@10|\n|---|---:|---:|\n"
    for method, values in report["profile_macro"].items():
        text += f"|{method}|{values['10']['ndcg']}|{values['10']['precision']}|\n"
    with (output / "results_tables.md").open("x", encoding="utf-8") as stream:
        stream.write(text)
    write_once(output / "checksums.json", {p.name: sha(p) for p in output.iterdir() if p.is_file()})


if __name__ == "__main__":
    main()
