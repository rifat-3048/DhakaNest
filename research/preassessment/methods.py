"""Master-authorized overlay; preserve partitions, features and score semantics.

The older Phase 4A rank() deliberately rejects held-out input. This new overlay
does not falsify that input's partition or change the frozen source. It permits
held-out PREPARATION only under an explicit purpose; results remain internal.
"""

import random
from research.noncommute import adapter as a


def inputs(profile, rows, pool_ids=None):
    if len(rows) > 3000 or len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Inventory cap or duplicate ID")
    prefs = a.preferences(profile)
    for r in rows:
        for key in ("asking_rent_bdt", "area_sqft", "bedrooms", "bathrooms"):
            if isinstance(r.get(key), bool):
                raise ValueError("Booleans are not dwelling measurements")
    mapped = {r["id"]: r for r in rows}
    views = [a.dwelling(r) for r in sorted(rows, key=lambda r: r["id"])]
    excluded = {h.id: a.eligibility(h, prefs) for h in views if a.eligibility(h, prefs) is not None}
    if pool_ids is not None and not set(pool_ids) <= set(mapped):
        raise ValueError("Unknown controlled-pool candidate")
    homes = [h for h in views if h.id not in excluded and (pool_ids is None or h.id in pool_ids)]
    return prefs, mapped, homes, excluded


def rank(profile, rows, method, *, purpose="development_diagnostic", pool_ids=None, omit=(), k=10):
    partition = profile.get("partition")
    if partition not in {"development", "final_held_out"} or purpose not in {"development_diagnostic", "nomination_preparation", "controlled_preparation", "verified_evaluation"}:
        raise PermissionError("Unknown partition or execution purpose")
    if partition != "development" and purpose not in {"nomination_preparation", "controlled_preparation", "verified_evaluation"}:
        raise PermissionError("Held-out diagnostics/tuning are prohibited")
    if k not in {5, 10, 15} or (k != 10 and (partition != "development" or purpose != "development_diagnostic")):
        raise PermissionError("Sensitivity is bounded and development-only")
    if method not in a.METHODS:
        raise ValueError("Unknown method")
    if omit and method not in {"NR_WSM_v1", "NR_HYBRID_v1"}:
        raise ValueError("Criterion removal only for explicit WSM conditions")
    prefs, mapped, homes, excluded = inputs(profile, rows, pool_ids)
    ids = [h.id for h in homes]
    similarities, values = {}, {}
    if method == "NR_RANDOM_v1":
        random.Random(f"42:{profile['id']}:0").shuffle(ids)
    elif method == "NR_FILTER_v1":
        ids.sort(key=lambda i: (a.timestamp(mapped[i]), i))
    elif method == "NR_AREA_FIRST_v1":
        if not profile.get("preferred_micro_area") or not profile.get("preferred_broad_area"):
            raise ValueError("Area preference must be independently declared")
        def tier(i):
            row = mapped[i]
            return 0 if row.get("model_micro_area") == profile["preferred_micro_area"] else 1 if row.get("broad_area") == profile["preferred_broad_area"] else 2
        ids.sort(key=lambda i: (tier(i), abs(mapped[i]["asking_rent_bdt"] - prefs.maximum_rent_bdt), a.timestamp(mapped[i]), i))
    elif method in {"NR_KNN_v1", "NR_HYBRID_v1"}:
        ids, similarities = a.knn_order(homes, prefs)
        ids = ids[:k]
    if method in {"NR_WSM_v1", "NR_HYBRID_v1"}:
        by_id = {h.id: h for h in homes}
        values = {i: a.score(by_id[i], prefs, omit=omit) for i in ids}
        ids.sort(key=lambda i: (-values[i]["score"], i))
    return {"profile_id": profile["id"], "partition": partition, "purpose": purpose, "method": method,
            "ranked_ids": ids[:10], "selected_before_top10": ids if method in {"NR_KNN_v1", "NR_HYBRID_v1"} else [],
            "eligible_ids": [h.id for h in homes], "exclusions": excluded,
            "scores_INTERNAL": values, "similarities_INTERNAL": similarities,
            "pool": "inventory" if pool_ids is None else "controlled", "k": k, "omit": list(omit),
            "human_effectiveness_computed": False}


def jaccard(a_ids, b_ids):
    a_set, b_set = set(a_ids), set(b_ids)
    return len(a_set & b_set) / len(a_set | b_set) if a_set | b_set else 1.0
