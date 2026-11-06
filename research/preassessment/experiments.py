"""Annotation-independent measurements; development only, never effectiveness."""

from collections import Counter
from copy import deepcopy
from statistics import mean, median
import time

from research.benchmark.common import digest
from research.noncommute.adapter import METHODS
from research.noncommute.tests import profile as fixture_profile, home as fixture_home
from .methods import rank, inputs, jaccard


def rule_cases():
    # Literal expected outcomes specified from the disclosed rule contract.
    # No production outputs or recommender score is used to make these oracles.
    definitions = [
        ("valid", {}, {}, None), ("max_inclusive", {}, {"asking_rent_bdt": 10000}, None),
        ("above_max", {}, {"asking_rent_bdt": 10001}, "budget"),
        ("min_inclusive", {"minimum_rent_bdt": 4000}, {}, None),
        ("below_min", {"minimum_rent_bdt": 4001}, {}, "budget"),
        ("flex_inclusive", {"over_budget_percent": 5}, {"asking_rent_bdt": 10500}, None),
        ("flex_exceeded", {"over_budget_percent": 5}, {"asking_rent_bdt": 10501}, "budget"),
        ("wrong_type", {}, {"property_type": "house"}, "property_type"),
        ("bed_min", {}, {"bedrooms": 2}, None), ("bed_below", {}, {"bedrooms": 1}, "bedrooms"),
        ("bath_min", {"minimum_bathrooms": 2}, {"bathrooms": 2}, None),
        ("bath_below", {"minimum_bathrooms": 2}, {}, "bathrooms"),
        ("area_min", {"minimum_area_sqft": 1000}, {}, None),
        ("area_below", {"minimum_area_sqft": 1001}, {}, "area"),
        ("area_max", {"maximum_area_sqft": 1000}, {}, None),
        ("area_above", {"maximum_area_sqft": 999}, {}, "area"),
        ("preferred_not_hard", {"preferred_area_sqft": 2000}, {}, None),
        ("furnish_match", {"furnishing_statuses": ["unfurnished"]}, {}, None),
        ("furnish_wrong", {"furnishing_statuses": ["furnished"]}, {}, "furnishing"),
        ("move_equal", {"desired_move_in_date": "2026-10-01"}, {}, None),
        ("move_late", {"desired_move_in_date": "2026-09-30"}, {}, "move_in"),
        ("missing_must", {}, {"amenities": []}, "must_have_amenities"),
        ("nice_not_hard", {}, {"amenities": ["Lift"]}, None),
        ("household_descriptive", {"household_size": 50}, {}, None),
        ("unavailable", {}, {"is_available": False}, "base"),
        ("unapproved", {}, {"status": "pending"}, "base"),
        ("no_coordinates_needed", {}, {"latitude": None, "longitude": None}, None),
        ("boolean_rent", {}, {"asking_rent_bdt": True}, "INVALID_DATA"),
        ("nonfinite_area", {}, {"area_sqft": float("nan")}, "INVALID_DATA"),
        ("missing_area", {}, {"REMOVE": "area_sqft"}, "INVALID_DATA"),
        ("missing_assessment", {}, {"REMOVE": "rent_assessment"}, "INVALID_DATA"),
    ]
    outcomes = []
    for name, pp, hp, expected in definitions:
        p, h = fixture_profile(), fixture_home()
        p["request"].update(pp)
        h.update({k: v for k, v in hp.items() if k != "REMOVE"})
        if "REMOVE" in hp:
            h.pop(hp["REMOVE"])
        try:
            _, _, _, exclusions = inputs(p, [h])
            actual = exclusions.get(h["id"])
        except (ValueError, KeyError, TypeError):
            actual = "INVALID_DATA"
        outcomes.append({"case": name, "expected": expected, "actual": actual, "pass": actual == expected,
                         "source_type": "independent_rule_contract_fixture_not_human_relevance"})
    return {"cases": outcomes, "passed": sum(r["pass"] for r in outcomes), "total": len(outcomes),
            "scope": "Correctness on prespecified cases, not empirical rental suitability"}


def characterize(profiles, homes):
    fingerprints = Counter()
    near = Counter()
    for h in homes:
        fingerprints[digest({k: h[k] for k in ("asking_rent_bdt", "property_type", "bedrooms", "bathrooms", "area_sqft", "furnishing_status", "amenities", "available_from", "broad_area", "model_micro_area")})] += 1
        near[(h["broad_area"], h["property_type"], h["bedrooms"], h["bathrooms"], int(h["area_sqft"] // 100), int(h["asking_rent_bdt"] // 1000))] += 1
    required = ("asking_rent_bdt", "area_sqft", "bedrooms", "bathrooms", "furnishing_status", "rent_assessment")
    return {"profiles": len(profiles), "homes": len(homes), "family_counts": dict(Counter(p["family"] for p in profiles)),
            "split_counts": dict(Counter(p["partition"] for p in profiles)),
            "source_types": dict(Counter(h["provenance"]["source_type"] for h in homes)),
            "type_counts": dict(Counter(h["property_type"] for h in homes)),
            "area_counts": dict(Counter(h["broad_area"] for h in homes)),
            "rent_min_median_max": [min(h["asking_rent_bdt"] for h in homes), median(h["asking_rent_bdt"] for h in homes), max(h["asking_rent_bdt"] for h in homes)],
            "size_min_median_max": [min(h["area_sqft"] for h in homes), median(h["area_sqft"] for h in homes), max(h["area_sqft"] for h in homes)],
            "required_field_missingness": {k: sum(h.get(k) is None for h in homes) for k in required},
            "exact_dwelling_fingerprint_duplicate_excess": sum(v - 1 for v in fingerprints.values()),
            "coarse_near_duplicate_groups": sum(v > 1 for v in near.values()),
            "near_duplicate_policy": "Diagnostic coarse bins only; no claim these are actual duplicate properties and no historical records removed"}


def diagnostic(profile, homes, monitor):
    if profile["partition"] != "development":
        raise PermissionError("No held-out diagnostics")
    measured = {}
    for method in METHODS:
        rank(profile, homes, method)  # Identical untimed warm-up per method.
    for repetition in range(3):
        offset = (int(digest([profile["id"], repetition])[:8], 16) % len(METHODS))
        order = METHODS[offset:] + METHODS[:offset]
        for method in order:
            monitor.check()
            start = time.perf_counter()
            result = rank(profile, homes, method)
            elapsed = time.perf_counter() - start
            stable = digest({k: v for k, v in result.items() if k != "purpose"})
            if method in measured and measured[method]["sha256"] != stable:
                raise ValueError("Nondeterministic method output")
            measured.setdefault(method, {"seconds": [], "sha256": stable, "eligible": len(result["eligible_ids"]), "returned": len(result["ranked_ids"])})["seconds"].append(elapsed)
    base = rank(profile, homes, "NR_HYBRID_v1")
    perturb = []
    for factor in (.95, 1.05):
        p = deepcopy(profile)
        p["request"]["maximum_rent_bdt"] *= factor
        if p["request"].get("minimum_rent_bdt") is not None and p["request"]["minimum_rent_bdt"] > p["request"]["maximum_rent_bdt"]:
            perturb.append({"kind": "budget", "factor": factor, "status": "INVALID_PRESPECIFIED_PERTURBATION"})
            continue
        result = rank(p, homes, "NR_HYBRID_v1")
        perturb.append({"kind": "budget", "factor": factor, "eligible": len(result["eligible_ids"]), "top10_jaccard": jaccard(base["ranked_ids"], result["ranked_ids"])})
    for k in (5, 15):
        result = rank(profile, homes, "NR_HYBRID_v1", k=k)
        perturb.append({"kind": "k", "k": k, "selected": len(result["selected_before_top10"]), "top10_jaccard": jaccard(base["ranked_ids"], result["ranked_ids"])})
    ablations = []
    for name, omit in (("NR_NO_RENT_FAIRNESS_v1", ("rent_fairness",)), ("NR_NO_AMENITIES_v1", ("amenities",))):
        result = rank(profile, homes, "NR_HYBRID_v1", omit=omit)
        shared = set(base["scores_INTERNAL"]) & set(result["scores_INTERNAL"])
        ablations.append({"variant": name, "same_knn_membership": set(base["ranked_ids"]) == set(result["ranked_ids"]),
                          "top10_jaccard": jaccard(base["ranked_ids"], result["ranked_ids"]),
                          "order_changed": base["ranked_ids"] != result["ranked_ids"],
                          "mean_absolute_score_change": mean(abs(base["scores_INTERNAL"][i]["score"] - result["scores_INTERNAL"][i]["score"]) for i in shared) if shared else None})
    return {"profile_id": profile["id"], "family": profile["family"], "partition": "development",
            "methods": measured, "knn_reduction_fraction": 1 - min(10, len(base["eligible_ids"])) / len(base["eligible_ids"]) if base["eligible_ids"] else None,
            "perturbations": perturb, "ablations": ablations, "relevance_effectiveness_computed": False}
