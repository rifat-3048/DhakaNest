"""Input-only balanced selection; no held-out ranks, outcomes or human labels."""

from collections import defaultdict
import hashlib


def select_profiles(profiles, per_family=2):
    groups = defaultdict(list)
    for profile in profiles:
        groups[(profile["partition"], profile["family"])].append(profile["id"])
    return {partition: {family: sorted(ids, key=lambda i: hashlib.sha256(("ORS-QC-workload-v1:42:" + i).encode()).hexdigest())[:per_family]
                        for (p, family), ids in sorted(groups.items()) if p == partition}
            for partition in ("development", "final_held_out")}


def development_pool(profile, result, original_pool, index):
    """Retain every current method Top-10; add four random and two hard negatives."""
    from research.ors_integration.quality import pair_state
    from research.benchmark.common import request_schema
    request = request_schema().model_validate(profile["request"])
    nominated = {i for ids in result["methods"].values() for i in ids}
    selected = {i: ["method_union_INTERNAL"] for i in nominated}
    remaining = sorted(set(result["all_survivor_location_scores"]) - nominated,
                       key=lambda i: hashlib.sha256(("ORS-QC-random-v1:42:" + profile["id"] + i).encode()).hexdigest())
    for i in remaining[:4]:
        selected[i] = ["random_resolved_eligible_INTERNAL"]
    negatives = sorted({p["listing_id"] for p in original_pool if p["profile_id"] == profile["id"]
                        and any(s.startswith("hard_filter_boundary_negative:") for s in p["sampling_sources"])})
    hard_negatives = []
    for identifier in negatives:
        state = pair_state({d.id: index[(identifier, d.id)] for d in request.important_destinations}, request.important_destinations)
        if state["status"] != "REVIEW_REQUIRED" and identifier not in selected:
            hard_negatives.append(identifier)
    for i in hard_negatives[:2]:
        selected[i] = ["resolved_original_hard_negative_INTERNAL"]
    return selected
