"""Allowlisted blind exports, draft nominations and strict response validation."""

from collections import Counter
import random

from .adapter import CRITERIA, Preferences, preferences
from research.benchmark.common import digest

HOME_FIELDS = ("property_type", "furnishing_status", "broad_area", "model_micro_area", "asking_rent_bdt",
               "area_sqft", "bedrooms", "bathrooms", "amenities", "available_from")
FORBIDDEN = {"important_destinations", "commutes", "latitude", "longitude", "priorities", "weights",
             "rank", "score", "scores", "rent_assessment", "prediction", "predicted_rent", "sampling_sources",
             "method", "algorithm", "location", "suitability_score", "property_similarity_score"}


def assert_blind(value):
    if isinstance(value, dict):
        if set(value) & FORBIDDEN:
            raise ValueError("Forbidden algorithm/route field in assessor material")
        for v in value.values():
            assert_blind(v)
    elif isinstance(value, list):
        for v in value:
            assert_blind(v)


def merge(pool, nominations):
    """Internal provenance only. Never export nomination sources to assessors."""
    merged = {}
    for r in pool:
        key = r["profile_id"], r["listing_id"]
        if key in merged:
            raise ValueError("Duplicate starting pair")
        merged[key] = dict(r)
    for r in nominations:
        key = r["profile_id"], r["listing_id"]
        if key not in merged:
            merged[key] = {"profile_id": key[0], "listing_id": key[1],
                           "pair_id": "pair-" + digest(list(key))[:24], "sampling_sources": ["draft_method_nomination"]}
    return sorted(merged.values(), key=lambda r: r["pair_id"])


def export(pool, profiles, homes):
    tenants, properties = {p["id"]: p for p in profiles}, {h["id"]: h for h in homes}
    if len(tenants) != len(profiles) or len(properties) != len(homes):
        raise ValueError("Duplicate source identity")
    if len({r["pair_id"] for r in pool}) != len(pool) or len({(r["profile_id"], r["listing_id"]) for r in pool}) != len(pool):
        raise ValueError("Duplicate annotation pair")
    result = []
    for pair in sorted(pool, key=lambda r: r["pair_id"]):
        profile, home = tenants[pair["profile_id"]], properties[pair["listing_id"]]
        p = preferences(profile).model_dump(mode="json", exclude={"priorities"})
        result.append({"pair_id": pair["pair_id"], "profile_id": profile["id"], "listing_id": home["id"],
                       "dwelling_requirements": p, "declared_neighborhood_preference": {
                           "micro_area": profile.get("preferred_micro_area"), "broad_area": profile.get("preferred_broad_area")},
                       "dwelling": {k: home[k] for k in HOME_FIELDS},
                       "task": "dwelling_suitability_without_commute", "data_source": "synthetic_scenario_and_academic_synthetic"})
    assert_blind(result)
    return result


def order_for_assessor(records, assessor_id, seed=42):
    if not isinstance(assessor_id, str) or not assessor_id.strip():
        raise ValueError("Use an assigned opaque assessor ID, never a name/email")
    result = sorted(records, key=lambda r: r["pair_id"])
    random.Random(f"{seed}:{assessor_id}").shuffle(result)
    return result


def empty_responses(records):
    return [{"pair_id": r["pair_id"], "assessor_slot": slot, "assessor_id": None,
             "rating": None, "cannot_judge": None, "rationale": "", "missing_information": "",
             "submitted_at": None, "rubric_version": "NR_dwelling_rubric_v1", "source_type": "EMPTY_TEMPLATE_NOT_A_JUDGMENT"}
            for r in records for slot in range(1, 4)]


def validate_responses(rows, allowed_pairs, *, synthetic_only=True):
    """No CLI for human import exists in 4A. Tests use synthetic fixture records."""
    seen, groups = set(), {}
    required = {"pair_id", "assessor_id", "rating", "cannot_judge", "rationale", "missing_information",
                "submitted_at", "rubric_version", "source_type"}
    from datetime import datetime
    for r in rows:
        if set(r) != required or r["pair_id"] not in allowed_pairs:
            raise ValueError("Unknown response fields or pair")
        if r["source_type"] not in ({"synthetic_fixture"} if synthetic_only else {"human"}):
            raise ValueError("Empty templates and unapproved human imports are not judgments")
        if r["rubric_version"] != "NR_dwelling_rubric_v1":
            raise ValueError("Wrong rubric version")
        import re
        if not isinstance(r["assessor_id"], str) or not re.fullmatch(r"assessor-[A-Za-z0-9_-]+", r["assessor_id"]):
            raise ValueError("Opaque independently assigned assessor ID required")
        key = r["pair_id"], r["assessor_id"]
        if key in seen:
            raise ValueError("Duplicate assessor judgment on pair")
        seen.add(key)
        if type(r["cannot_judge"]) is not bool or not isinstance(r["rationale"], str) or not r["rationale"].strip():
            raise ValueError("Cannot-judge flag and short rationale required")
        if not isinstance(r["missing_information"], str):
            raise ValueError("Missing-information note must be text")
        if r["cannot_judge"]:
            if r["rating"] is not None or not r["missing_information"].strip():
                raise ValueError("Cannot judge must be unscored and explain missing information")
        elif type(r["rating"]) is not int or r["rating"] not in range(4):
            raise ValueError("Rating must be integer 0 through 3")
        stamp = datetime.fromisoformat(r["submitted_at"])
        if stamp.tzinfo is None:
            raise ValueError("Timezone-aware submission timestamp required")
        groups.setdefault(r["pair_id"], []).append(r)
    return {"responses": len(rows), "valid_rated_pairs_at_least_three": sum(sum(not r["cannot_judge"] for r in g) >= 3 for g in groups.values()),
            "cannot_judge": sum(r["cannot_judge"] for r in rows), "synthetic_only": synthetic_only}


def consensus(rows):
    from statistics import median
    validate_responses(rows, {r["pair_id"] for r in rows})
    groups = {}
    for r in rows:
        groups.setdefault(r["pair_id"], [])
        if not r["cannot_judge"]:
            groups[r["pair_id"]].append(r["rating"])
    return {i: {"median": median(v) if len(v) >= 3 else None,
                "needs_adjudication": len(v) < 3 or max(v) - min(v) >= 2 or not float(median(v)).is_integer()}
            for i, v in groups.items()}
