"""Independent literal software cases, separate from benchmark quality claims."""

from copy import deepcopy
from research.benchmark.common import request_schema
from research.nohuman_stage2.rules import fixture, hard_cases
from research.ors_integration.adapter import service
from research.routing.windows_native.integrity import read_json
from research.ors_integration.verify import SOURCE
from .contract import property_record, ContractError, tenant_request, anchors_valid

FIVE = {
    "nonpositive_rent_zero": ({"asking_rent_bdt": 0.}, {"minimum_rent_bdt": None}, "passes_budget"),
    "nonpositive_rent_negative": ({"asking_rent_bdt": -1.}, {"minimum_rent_bdt": None}, "passes_budget"),
    "missing_area_unbounded": ({"area_sqft": None}, {"minimum_area_sqft": None, "maximum_area_sqft": None}, "passes_area"),
    "negative_area_unbounded": ({"area_sqft": -1.}, {"minimum_area_sqft": None, "maximum_area_sqft": None}, "passes_area"),
    "nonfinite_area_unbounded": ({"area_sqft": float("inf")}, {"minimum_area_sqft": None, "maximum_area_sqft": None}, "passes_area"),
}


def reproduce():
    original = hard_cases()
    failures = [c for c in original["cases"] if not c["passed"]]
    if {c["id"] for c in failures} != set(FIVE):
        raise AssertionError("Original five failures changed")
    profile, baseline = fixture()
    results = []
    for name, (changes, preferences, predicate) in FIVE.items():
        row, request = {**baseline, **changes}, {**profile["request"], **preferences}
        raw = bool(service.filter_recommendation_candidates([row], request_schema().model_validate(request)).candidates)
        try:
            property_record(row)
            raise AssertionError("Malformed property accepted")
        except ContractError as error:
            results.append({"id": name, "production_predicate": predicate, "original_actual": "ACCEPT" if raw else "REJECT",
                            "contract_actual": "REJECT", "validation_error": str(error)})
    return {"original_suite": original, "counterexamples": results,
            "historical_failures_preserved": len(failures), "raw_contract_rejected": len(results),
            "production_function_repaired": False,
            "fixture_scope": "Structural raw-input contract; original hard-filter fixture has a copied stale assessment and is NOT a frozen ranking record"}


def valid_filter_cases():
    """A literal independent oracle on structurally valid inputs, not WSM labels."""
    p, base = fixture()
    cases = [
        ("equal_all", {}, {}, True),
        ("rent_min_equal", {"asking_rent_bdt": 5000.}, {}, True),
        ("rent_below_min", {"asking_rent_bdt": 4999.99}, {}, False),
        ("rent_above_max", {"asking_rent_bdt": 10000.01}, {}, False),
        ("flex5_equal", {"asking_rent_bdt": 10500.}, {"over_budget_percent": 5}, True),
        ("flex5_outside", {"asking_rent_bdt": 10500.01}, {"over_budget_percent": 5}, False),
        ("flex10_equal", {"asking_rent_bdt": 11000.}, {"over_budget_percent": 10}, True),
        ("flex10_outside", {"asking_rent_bdt": 11000.01}, {"over_budget_percent": 10}, False),
        ("bedrooms_below", {"bedrooms": 1}, {}, False),
        ("bedrooms_above", {"bedrooms": 3}, {}, True),
        ("bathrooms_below", {"bathrooms": 1}, {}, False),
        ("bathrooms_above", {"bathrooms": 3}, {}, True),
        ("size_min_equal", {"area_sqft": 800.}, {}, True),
        ("size_max_equal", {"area_sqft": 1200.}, {}, True),
        ("size_below", {"area_sqft": 799.99}, {}, False),
        ("size_above", {"area_sqft": 1200.01}, {}, False),
        ("size_unbounded_positive", {"area_sqft": .001}, {"minimum_area_sqft": None, "maximum_area_sqft": None}, True),
        ("small_positive_rent", {"asking_rent_bdt": .001}, {"minimum_rent_bdt": None}, True),
        ("wrong_type", {"property_type": "house"}, {}, False),
        ("wrong_furnishing", {"furnishing_status": "furnished"}, {}, False),
        ("no_furnishing_constraint", {"furnishing_status": "furnished"}, {"furnishing_statuses": []}, True),
        ("movein_late", {"available_from": "2026-11-02"}, {}, False),
        ("movein_early", {"available_from": "2026-10-31"}, {}, True),
        ("movein_optional", {"available_from": "2026-11-02"}, {"desired_move_in_date": None}, True),
        ("missing_must_have", {"amenities": ["Parking"]}, {}, False),
        ("no_nice_to_have", {"amenities": ["Lift"]}, {}, True),
        ("multiple_constraints", {"asking_rent_bdt": 11000., "bedrooms": 1}, {}, False),
    ]
    lookup = anchors_valid(read_json(SOURCE / "destinations.json"))
    results = []
    for name, changes, preferences, expected in cases:
        row, request = {**deepcopy(base), **changes}, {**deepcopy(p["request"]), **preferences}
        property_record(row)
        tenant_request(request, lookup)
        actual = bool(service.filter_recommendation_candidates([row], request_schema().model_validate(request)).candidates)
        results.append({"id": name, "expected": expected, "actual": actual, "passed": expected == actual})
    return {"cases": results, "total": len(results), "passed": sum(c["passed"] for c in results),
            "failed": sum(not c["passed"] for c in results),
            "claim": "Hard-filter correctness CONDITIONAL on structural validity and upstream approved/available selection; scoring provenance tested separately"}
