"""Literal expected software cases; never labels for benchmark recommendations."""

from copy import deepcopy
from research.benchmark.common import request_schema
from research.ors_integration.adapter import service, feasibility, wsm
from research.ors_integration.verify import SOURCE
from research.routing.windows_native.integrity import read_json
from app.services.listing_eligibility import is_recommendation_eligible


def fixture():
    profile = deepcopy(next(p for p in read_json(SOURCE / "tenant_profiles.json") if p["partition"] == "development"))
    destinations = read_json(SOURCE / "destinations.json")[:2]
    profile["request"].update(maximum_rent_bdt=10000., minimum_rent_bdt=5000., over_budget_percent=0,
        property_types=["apartment"], minimum_bedrooms=2, minimum_bathrooms=2, preferred_area_sqft=1000.,
        minimum_area_sqft=800., maximum_area_sqft=1200., furnishing_statuses=["unfurnished"],
        desired_move_in_date="2026-11-01", must_have_amenities=["Lift"], nice_to_have_amenities=["Parking"],
        important_destinations=[{**{k: d[k] for k in ("id", "destination", "latitude", "longitude")}, "preference": 1,
                                 "max_commute_minutes": 10 if i == 0 else 15} for i, d in enumerate(destinations)])
    row = deepcopy(read_json(SOURCE / "properties.json")[0])
    row.update(id="TEST_ONLY_HARD_FILTER", title="SOFTWARE_FIXTURE_NOT_A_BENCHMARK_LISTING", status="approved", is_available=True,
               asking_rent_bdt=10000., property_type="apartment", bedrooms=2, bathrooms=2, area_sqft=1000., furnishing_status="unfurnished",
               available_from="2026-11-01", amenities=["Lift", "Parking"])
    return profile, row


def hard_cases():
    profile, baseline = fixture()
    cases = []
    def add(name, change, expected, request_change=None, boundary=False):
        cases.append({"id": name, "listing_changes": change, "request_changes": request_change or {}, "expected": expected, "boundary": boundary})
    add("all_simultaneous_equal_requirements", {}, "ACCEPT", boundary=True)
    for field, values in {
        "asking_rent_bdt": [(5000., "ACCEPT"), (4999.99, "REJECT"), (10000., "ACCEPT"), (10000.01, "REJECT"), (None, "REJECT"), (True, "REJECT"), (float("nan"), "REJECT"), (float("inf"), "REJECT"), ("10000", "REJECT")],
        "bedrooms": [(2, "ACCEPT"), (1, "REJECT"), (3, "ACCEPT"), (None, "REJECT"), (True, "REJECT"), (-1, "REJECT")],
        "bathrooms": [(2, "ACCEPT"), (1, "REJECT"), (None, "REJECT"), (False, "REJECT")],
        "area_sqft": [(800., "ACCEPT"), (1200., "ACCEPT"), (799.99, "REJECT"), (1200.01, "REJECT"), (None, "REJECT"), (-1., "REJECT")],
        "amenities": [(["Lift"], "ACCEPT"), ([], "REJECT"), (None, "REJECT")],
        "available_from": [("2026-11-01", "ACCEPT"), ("2026-11-02", "REJECT"), (None, "REJECT"), ("not-a-date", "REJECT")],
        "furnishing_status": [("furnished", "REJECT")], "status": [("pending", "REJECT")],
        "is_available": [(False, "REJECT")], "latitude": [(None, "REJECT"), (91., "REJECT")], "longitude": [(181., "REJECT")]
    }.items():
        for i, (value, expected) in enumerate(values):
            add(f"{field}_{i}", {field: value}, expected, boundary=type(value) in (int, float) and value is not None)
    add("flex_5_exact", {"asking_rent_bdt": 10500.}, "ACCEPT", {"over_budget_percent": 5}, True)
    add("flex_5_outside", {"asking_rent_bdt": 10500.01}, "REJECT", {"over_budget_percent": 5}, True)
    add("flex_10_exact", {"asking_rent_bdt": 11000.}, "ACCEPT", {"over_budget_percent": 10}, True)
    add("multiple_violations", {"asking_rent_bdt": 11000., "bedrooms": 1, "amenities": []}, "REJECT")
    add("wrong_type", {"property_type": "house"}, "REJECT")
    # Required input-readiness oracle is intentionally stronger than trusting
    # storage schemas: malformed raw records must not count as ready candidates.
    for name, changes in (("nonpositive_rent_zero", {"asking_rent_bdt": 0.}), ("nonpositive_rent_negative", {"asking_rent_bdt": -1.})):
        add(name, changes, "REJECT", {"minimum_rent_bdt": None}, True)
    for name, value in (("missing_area_unbounded", None), ("negative_area_unbounded", -1.), ("nonfinite_area_unbounded", float("inf"))):
        add(name, {"area_sqft": value}, "REJECT", {"minimum_area_sqft": None, "maximum_area_sqft": None})
    results = []
    for case in cases:
        row = {**deepcopy(baseline), **case["listing_changes"]}
        raw = {**deepcopy(profile["request"]), **case["request_changes"]}
        try:
            req = request_schema().model_validate(raw)
            actual = "ACCEPT" if service.filter_recommendation_candidates([row] if is_recommendation_eligible(row) else [], req).candidates else "REJECT"
            mechanism = "Base eligibility + Part1 raw-record filter"
        except ValueError:
            actual, mechanism = "REJECT", "Schema/validation rejection"
        except Exception as e:
            actual, mechanism = "ERROR", type(e).__name__
        results.append({"id": case["id"], "expected": case["expected"], "actual": actual, "passed": actual == case["expected"],
                        "boundary": case["boundary"], "mechanism": mechanism, "fixture_type": "SOFTWARE_TEST_ONLY",
                        "scope": "Pure eligibility/Part1 functions on raw records; not API or validated listing-write schema"})
    req = request_schema().model_validate(profile["request"])
    hard = service.filter_recommendation_candidates([baseline], req)
    for name, durations, uncertain, expected in (
        ("commute_all_equal", [600., 900.], False, "COMMUTE_FEASIBLE"),
        ("commute_first_outside", [600.001, 900.], False, "COMMUTE_VIOLATION"),
        ("commute_second_outside", [600., 900.001], False, "COMMUTE_VIOLATION"),
        ("commute_uncertain_not_failure", [9000., 900.], True, "REVIEW_REQUIRED")):
        index = {(baseline["id"], d.id): {"duration_seconds": durations[i], "distance_meters": 1000.,
                  "quality_status": "REVIEW_REQUIRED" if uncertain and i == 0 else "ACCEPTED"} for i, d in enumerate(req.important_destinations)}
        states, _ = feasibility(hard, req, index)
        actual = states[baseline["id"]]["status"]
        results.append({"id": name, "expected": expected, "actual": actual, "passed": actual == expected, "boundary": True, "fixture_type": "SOFTWARE_TEST_ONLY"})
    empty = service.filter_recommendation_candidates([], req)
    results.append({"id": "empty_inventory", "expected": 0, "actual": len(empty.candidates), "passed": not empty.candidates, "boundary": False, "fixture_type": "SOFTWARE_TEST_ONLY"})
    return {"cases": results, "total": len(results), "passed": sum(r["passed"] for r in results),
        "failed": sum(not r["passed"] for r in results), "boundary_failures": [r["id"] for r in results if r["boundary"] and not r["passed"]],
        "unsupported": ["HTTP/API error translation not exercised", "Database writes and listing-create schema not exercised"],
        "blocked_claim_if_failed": "Unconditional raw-input validation correctness. All frozen valid-fixture experiments remain explicitly conditional; no production fix authorized."}


def soft_cases():
    cases = []
    for rent, maximum, expected in ((4000, 9000, 5/9), (9000, 9000, 0.), (10000, 9000, 0.), (0, 0, "REJECT"), (-1, 9000, "REJECT"), (1000, float("nan"), "REJECT")):
        try:
            value = wsm.calculate_budget_score(asking_rent_bdt=rent, maximum_rent_bdt=maximum)
            passed = expected != "REJECT" and abs(value - expected) < 1e-10
        except ValueError:
            passed = expected == "REJECT"
        cases.append({"id": f"budget_{rent}_{maximum}", "passed": passed})
    for assessment in (None, {}, {"difference_percent": float("nan")}):
        try:
            wsm.calculate_rent_fairness_score(assessment)
            passed = False
        except (ValueError, TypeError):
            passed = True
        cases.append({"id": "invalid_fairness_" + str(len(cases)), "passed": passed})
    for difference, expected in ((0,1.), (15,.5), (-15,.5), (30,0.), (-30,0.)):
        cases.append({"id": "fairness_" + str(difference), "passed": wsm.calculate_rent_fairness_score({"difference_percent": difference}) == expected})
    profile, _ = fixture()
    for priority in (0, 6):
        changed = deepcopy(profile["request"])
        changed["priorities"]["budget"] = priority
        try:
            request_schema().model_validate(changed)
            passed = False
        except ValueError:
            passed = True
        cases.append({"id": "priority_schema_" + str(priority), "passed": passed})
    return {"cases": cases, "total": len(cases), "failed": sum(not c["passed"] for c in cases)}
