"""Deterministic small-pilot design using membership and dwelling facts only."""

from collections import Counter
import hashlib

from research.benchmark.common import digest
from research.noncommute.adapter import METHODS, dwelling, preferences, eligibility

SEED = "DhakaNest-NR-usability-48-42-v1"
POLICY = {
    "id": "NR_usability_sampling_v1", "seed": SEED, "status": "DRAFT - APPROVAL PENDING",
    "purpose": "Usability, rubric comprehension, disagreement, workload and QC; not recommender superiority",
    "source_pairs": 397, "profiles": 6, "families": 3, "pairs_per_profile": 8,
    "steps": [
        "Retain the six Phase 4A development profiles, two per family; never resample profiles based on outcomes.",
        "Select two independently computed mandatory-conflict cases per profile from existing source pairs. Prefer distinct first-failure rules when available; hash resolves ties.",
        "Add a minimum-cardinality nomination-membership set covering every one of six methods equally, with seeded-hash tie order. Read only set membership, never rank position, scores or similarities.",
        "If space remains, add the eligible candidate nearest the inclusive effective maximum-rent boundary.",
        "Fill to eight by greatest new categorical dwelling-feature coverage, then seeded hash. Categories are factual sampling strata, not relevance scores.",
        "Fail with a conflict report if these quotas require more than eight; never quietly drop a method or conflict case.",
    ],
    "diversity_fields": ["property_type", "furnishing", "bedrooms", "bathrooms", "broad_area", "500sqft_size_band", "rent_as_fraction_of_maximum_band", "preferred_size_side", "nice_amenity_presence"],
    "limits": ["Strong/weak relevance is unknown until independent judgments", "Method representation does not cover all top-ten nominations", "Two conflicts need not cover all hard rules or exact numeric boundaries", "Eight pairs are not a full ranking benchmark"],
    "human_judgments_used": False, "sample_membership_policy_locked_before_judgments": True,
    "methodology_approved": False, "larger_397_pair_draft_changed": False,
}


class SamplingConflict(ValueError):
    pass


def tie(identifier, seed=SEED):
    return hashlib.sha256((seed + "\n" + identifier).encode()).hexdigest(), identifier


def minimum_cover(memberships, methods=METHODS):
    """Exact six-set cover on 64 masks. No effectiveness values are inputs."""
    if len(methods) != 6 or len(set(methods)) != 6:
        raise SamplingConflict("Expected six independent named method conditions")
    full = (1 << len(methods)) - 1
    masks = {i: sum(1 << j for j, m in enumerate(methods) if m in values) for i, values in memberships.items()}
    dp = {0: ()}
    for identifier in sorted(masks, key=tie):
        for state, chosen in list(dp.items()):
            combined = state | masks[identifier]
            candidate = chosen + (identifier,)
            old = dp.get(combined)
            key = lambda values: (len(values), tuple(tie(i) for i in values))
            if old is None or key(candidate) < key(old):
                dp[combined] = candidate
    if full not in dp:
        raise SamplingConflict("No existing-pool nomination can represent one or more methods")
    return list(dp[full])


def attributes(home, prefs, raw):
    preferred = prefs.preferred_area_sqft
    nice = set(prefs.nice_to_have_amenities)
    matched = nice & set(home.amenities)
    return {("type", home.property_type), ("furnishing", home.furnishing_status),
            ("bedrooms", home.bedrooms), ("bathrooms", home.bathrooms),
            ("area", raw.get("broad_area")), ("size_band_500", int(home.area_sqft // 500)),
            ("rent_fraction_band_quarters", int(4 * home.asking_rent_bdt / prefs.maximum_rent_bdt)),
            ("size_preference_side", "unspecified" if preferred is None else "below" if home.area_sqft < preferred else "above" if home.area_sqft > preferred else "equal"),
            ("nice_amenities", "unspecified" if not nice else "none" if not matched else "all" if matched == nice else "some")}


def select_small(exported, provenance, profiles, homes, checkpoints):
    if len(exported) != 397 or len({r["pair_id"] for r in exported}) != 397:
        raise SamplingConflict("Preserve the exact 397-pair Phase 4A source")
    if {r["pair_id"] for r in provenance} != {r["pair_id"] for r in exported}:
        raise SamplingConflict("Missing source-pool provenance")
    profile_ids = {r["profile_id"] for r in exported}
    tenants = {p["id"]: p for p in profiles if p["id"] in profile_ids}
    if len(tenants) != 6 or any(p["partition"] != "development" for p in tenants.values()):
        raise SamplingConflict("Only six original development profiles are allowed")
    if sorted(Counter(p["family"] for p in tenants.values()).values()) != [2, 2, 2]:
        raise SamplingConflict("Two profiles from each of three development families required")
    by_pair = {r["pair_id"]: r for r in exported}
    by_home = {h["id"]: h for h in homes}
    if len(by_home) != len(homes):
        raise SamplingConflict("Duplicate source dwelling")
    methods_by_profile = {}
    for checkpoint in checkpoints:
        p, m = checkpoint["profile_id"], checkpoint["method"]
        if p not in tenants or m not in METHODS or (p, m) in methods_by_profile:
            raise SamplingConflict("Unrecognized/duplicate nomination checkpoint")
        ids = checkpoint["ranked_ids"]
        if len(ids) != len(set(ids)) or len(ids) != 10:
            raise SamplingConflict("Expected ten unique prior nominations per method/profile")
        methods_by_profile[p, m] = set(ids)  # Ordering and all scores deliberately discarded.
    if len(methods_by_profile) != 36:
        raise SamplingConflict("Every method/profile must be represented by original evidence")
    selected, evidence = [], []
    for pid in sorted(tenants):
        p = tenants[pid]
        prefs = preferences(p)
        rows = [r for r in exported if r["profile_id"] == pid]
        allowed = {r["listing_id"] for r in rows}
        if any(not methods_by_profile[pid, m] <= allowed for m in METHODS):
            raise SamplingConflict("Prior nominations not completely represented in the 397-pair pool")
        views = {r["pair_id"]: dwelling(by_home[r["listing_id"]]) for r in rows}
        failures = {i: eligibility(h, prefs) for i, h in views.items()}
        memberships = {r["pair_id"]: {m for m in METHODS if r["listing_id"] in methods_by_profile[pid, m]} for r in rows}
        if any(failures[i] is not None and memberships[i] for i in memberships):
            raise SamplingConflict("An originally nominated candidate now fails common eligibility")
        chosen, reasons = [], {}
        def add(i, reason):
            if i not in chosen:
                chosen.append(i)
                reasons[i] = []
            reasons[i].append(reason)
        negatives = [i for i in views if failures[i] is not None]
        if len(negatives) < 2:
            raise SamplingConflict("Two original mandatory-conflict examples are unavailable")
        used_rules = set()
        for _ in range(2):
            i = min((i for i in negatives if i not in chosen), key=lambda i: (failures[i] in used_rules, tie(i)))
            add(i, "mandatory_conflict_fact_not_a_relevance_label")
            used_rules.add(failures[i])
        for i in minimum_cover(memberships):
            add(i, "equal_method_nomination_membership_cover")
        if len(chosen) > 8:
            raise SamplingConflict("Eight slots cannot fit two conflicts plus all-method cover; propose ten slots for review")
        eligible = [i for i in views if failures[i] is None]
        boundary = min(eligible, key=lambda i: (abs(views[i].asking_rent_bdt - prefs.maximum_rent_bdt * (1 + prefs.over_budget_percent / 100)), tie(i)))
        if len(chosen) < 8:
            add(boundary, "nearest_available_eligible_effective_rent_boundary")
        tokens = {i: attributes(h, prefs, by_home[h.id]) for i, h in views.items()}
        while len(chosen) < 8:
            seen = set().union(*(tokens[i] for i in chosen))
            i = min((i for i in views if i not in chosen), key=lambda i: (-len(tokens[i] - seen), tie(i)))
            add(i, "categorical_dwelling_diversity_not_relevance")
        selected.extend(by_pair[i] for i in chosen)
        cover = {m: sum(m in memberships[i] for i in chosen) for m in METHODS}
        if not all(cover.values()):
            raise SamplingConflict("A method lost all representation")
        evidence.append({"profile_id": pid, "family": p["family"], "selected_pairs": len(chosen),
            "method_membership_counts": cover, "eligible_examples": sum(failures[i] is None for i in chosen),
            "mandatory_conflict_examples": sum(failures[i] is not None for i in chosen),
            "first_conflict_rules": dict(Counter(failures[i] for i in chosen if failures[i] is not None)),
            "all_top_ten_nominations_covered": False, "all_six_method_conditions_represented": True,
            "nearest_eligible_rent_boundary_represented": boundary in chosen,
            "nearest_eligible_rent_gap_bdt": abs(views[boundary].asking_rent_bdt - prefs.maximum_rent_bdt * (1 + prefs.over_budget_percent / 100)),
            "attribute_category_counts": dict(sorted(Counter(k for k, _ in set().union(*(tokens[i] for i in chosen))).items())),
            "pairs_INTERNAL": [{"pair_id": i, "selection_reasons": reasons[i], "mandatory_conflict_rule": failures[i],
                                "nomination_membership": sorted(memberships[i])} for i in chosen]})
    selected.sort(key=lambda r: r["pair_id"])
    if len(selected) != 48 or len({r["pair_id"] for r in selected}) != 48:
        raise SamplingConflict("Expected exactly 48 distinct profile-listing pairs")
    return selected, {"policy": POLICY, "profiles": evidence, "source_pairs": 397, "selected_pairs": 48,
                      "selected_unique_listings": len({r["listing_id"] for r in selected}),
                      "coverage_of_human_relevance_grades": "UNKNOWN_NO_JUDGMENTS",
                      "all_method_top_ten_coverage_claimed": False,
                      "effectiveness_comparison_authorized": False}


def schedule(records, preview_key):
    """Balanced ordering with six spaced hidden repeats; no actual assessor ID.

    Public views use unique presentation IDs only. Internal pair mappings keep
    repeat responses separate from independent inter-rater agreement ratings.
    """
    if not isinstance(preview_key, str) or not preview_key:
        raise ValueError("A preview/order key is required")
    groups = {}
    for r in records:
        groups.setdefault(r["profile_id"], []).append(r)
    if len(groups) != 6 or any(len(v) != 8 for v in groups.values()):
        raise ValueError("Expected six profiles by eight unique pairs")
    queues = {p: sorted(v, key=lambda r: tie(r["pair_id"], SEED + preview_key)) for p, v in groups.items()}
    originals = []
    for index in range(8):
        for p in sorted(groups, key=lambda p: tie(p, SEED + preview_key + str(index))):
            originals.append(queues[p][index])
    # Each repeated pair's first occurrence is in the first 24 items.
    repeated = [min(queues[p][:4], key=lambda r: tie(r["pair_id"], SEED + "repeat")) for p in sorted(groups)]
    repeated.sort(key=lambda r: tie(r["pair_id"], SEED + preview_key + "tail"))
    public, internal = [], []
    first_position = {}
    for position, r in enumerate(originals + repeated):
        is_repeat = r["pair_id"] in first_position
        presentation = "presentation-" + digest([SEED, preview_key, r["pair_id"], is_repeat])[:24]
        public.append({"presentation_id": presentation, **{k: v for k, v in r.items() if k not in {"pair_id", "profile_id", "listing_id"}}})
        internal.append({"presentation_id": presentation, "pair_id": r["pair_id"], "profile_id": r["profile_id"],
                         "is_repeat_INTERNAL": is_repeat, "position_INTERNAL": position,
                         "first_position_INTERNAL": first_position.get(r["pair_id"], position)})
        first_position.setdefault(r["pair_id"], position)
    if any(r["position_INTERNAL"] - r["first_position_INTERNAL"] - 1 < 12 for r in internal if r["is_repeat_INTERNAL"]):
        raise ValueError("Hidden-repeat spacing requirement failed")
    return public, internal
