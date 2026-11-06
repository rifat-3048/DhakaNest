"""Pure production function reuse, with explicit research quality/partition gates."""

import random

from research.benchmark.common import backend, request_schema
from research.noncommute.adapter import timestamp
from .quality import pair_state

service = backend()
from app.services import property_knn_service as knn, wsm_service as wsm
from app.services.routing_service import RouteMatrix, RouteMeasurement, RoutingMetadata

METHODS = ("ORS_HYBRID_v1", "ORS_KNN_ONLY_v1", "ORS_WSM_ONLY_v1", "ORS_FILTER_v1", "ORS_AREA_FIRST_v1", "ORS_RANDOM_TRIAL0_v1", "ORS_NO_FAIRNESS_v1", "ORS_EQUAL_DESTINATIONS_v1")


def partition_gate(profile, purpose):
    if profile.get("partition") != "development" or purpose != "development_engineering":
        raise PermissionError("Held-out rankings remain locked pending method/quality/exclusion approval")


def feasibility(part_one, request, index):
    states = {}
    for candidate in part_one.candidates:
        rows = {d.id: index[(candidate.id, d.id)] for d in request.important_destinations}
        states[candidate.id] = pair_state(rows, request.important_destinations)
    usable = {i for i, state in states.items() if state["status"] != "REVIEW_REQUIRED"}
    subset = part_one.model_copy(update={"candidates": [c for c in part_one.candidates if c.id in usable]})
    routes = {(c.id, d.id): RouteMeasurement(c.id, d.id, index[(c.id, d.id)]["distance_meters"], index[(c.id, d.id)]["duration_seconds"])
              for c in subset.candidates for d in request.important_destinations}
    result = service.apply_commute_routes(part_one=subset, preferences=request,
        route_matrix=RouteMatrix(routes, RoutingMetadata(provider="frozen_openrouteservice", travel_mode="driving-car", cache_hit=True)))
    expected = {i for i, state in states.items() if state["status"] == "COMMUTE_FEASIBLE"}
    if expected != {c.id for c in result.candidates}:
        raise ValueError("Independent commute constraints disagree with production")
    return states, result


def check_access(commute, scored, request):
    bounds = {}
    for d in request.important_destinations:
        values = [next(x.duration_seconds for x in c.commutes if x.destination_id == d.id) for c in commute.candidates]
        if values:
            bounds[d.id] = min(values), max(values)
    checked = 0
    for c in scored.candidates:
        total, denominator = 0.0, 0
        for route in c.commutes:
            low, high = bounds[route.destination_id]
            expected = 1.0 if high == low else 1 - (route.duration_seconds - low) / (high - low)
            importance = next(d.preference for d in request.important_destinations if d.id == route.destination_id)
            if route.normalized_destination_score != round(expected, 4):
                raise ValueError("Per-destination min-max normalization mismatch")
            total += importance * expected
            denominator += importance
            checked += 1
        if c.destination_access_score != round(total / denominator, 4):
            raise ValueError("Destination preference weighting mismatch")
    return {"checked_candidates": len(scored.candidates), "checked_destination_cells": checked, "ranges_seconds": bounds,
            "normalization": "Per destination across quality-resolved commute survivors before KNN; constant range -> 1",
            "all_scores_nonconfirmatory": True}


def verify_knn(scored, selected, request):
    if not scored.candidates:
        if selected.candidates:
            raise ValueError("Nonempty KNN from empty universe")
        return
    import numpy as np
    space = knn.build_property_feature_space(candidates=scored.candidates, preferences=request)
    norms = np.linalg.norm(space.candidate_vectors, axis=1) * np.linalg.norm(space.tenant_vector)
    cosine = np.divide(space.candidate_vectors @ space.tenant_vector, norms, out=np.zeros_like(norms), where=norms != 0)
    # Numerical libraries may differ at sub-ULP ties; independent similarity
    # checks plus repeated exact production selection test stable ordering.
    distances = {c.id: max(0.0, min(1.0, float(cosine[i]))) for i, c in enumerate(scored.candidates)}
    for c in selected.candidates:
        if abs(c.property_similarity_score - round(distances[c.id], 4)) > 0.000100001:
            raise ValueError("Independent KNN cosine mismatch")
    if len(selected.candidates) != min(10, len(scored.candidates)):
        raise ValueError("KNN K mismatch")
    selected_ids = {c.id for c in selected.candidates}
    threshold = sorted(distances.values(), reverse=True)[len(selected.candidates) - 1]
    if any(distances[c.id] < threshold - 1e-12 for c in selected.candidates):
        raise ValueError("KNN selected below nearest-candidate boundary")
    if any(distances[c.id] > threshold + 1e-12 and c.id not in selected_ids for c in scored.candidates):
        raise ValueError("KNN omitted strict nearest neighbor")


def components(candidate, request):
    return {
        "location": candidate.destination_access_score,
        "budget": wsm.calculate_budget_score(asking_rent_bdt=candidate.asking_rent_bdt, maximum_rent_bdt=request.maximum_rent_bdt),
        "space": wsm.calculate_space_score(bedrooms=candidate.bedrooms, bathrooms=candidate.bathrooms, area_sqft=candidate.area_sqft, preferences=request),
        "amenities": wsm.calculate_amenities_score(listing_amenities=candidate.amenities, preferred_amenities=request.nice_to_have_amenities),
        "rent_fairness": wsm.calculate_rent_fairness_score(candidate.rent_assessment),
    }


def rank_development(profile, homes, request, commute, scored, *, purpose="development_engineering"):
    partition_gate(profile, purpose)
    selected = knn.select_property_neighbors(scored_response=scored, preferences=request, configured_k=10)
    verify_knn(scored, selected, request)
    duplicate = knn.select_property_neighbors(scored_response=scored, preferences=request, configured_k=10)
    if selected.model_dump() != duplicate.model_dump():
        raise ValueError("Nondeterministic KNN")
    ranked = wsm.rank_knn_candidates(knn_response=selected, preferences=request, transport_cost_per_km_bdt=5)
    weights = wsm.normalize_priority_weights(request.priorities)
    exact = {c.id: components(c, request) for c in selected.candidates}
    unrounded = {i: sum(weights[k] * values[k] for k in weights) for i, values in exact.items()}
    similarity = {c.id: c.property_similarity_score for c in selected.candidates}
    positions = {c.id: i for i, c in enumerate(selected.candidates)}
    expected = sorted(positions, key=lambda i: (-unrounded[i], -similarity[i], positions[i]))
    if expected != [c.id for c in ranked.candidates]:
        raise ValueError("Five-criterion ranking ordering mismatch")
    for c in ranked.candidates:
        if abs(c.final_suitability_score - round(unrounded[c.id], 4)) > 0.00000001:
            raise ValueError("Five-criterion score mismatch")
        if not all(0 <= v <= 1 for v in exact[c.id].values()) or set(exact[c.id]) != {"location", "budget", "space", "amenities", "rent_fairness"}:
            raise ValueError("Invalid five-criterion contract")
        if c.estimated_monthly_travel_cost_bdt is not None and abs(c.estimated_monthly_spend_bdt - c.asking_rent_bdt - c.estimated_monthly_travel_cost_bdt) > .011:
            raise ValueError("Advisory spending mismatch")
    full = [c.id for c in ranked.candidates]
    eligible = [c.id for c in scored.candidates]
    mapped = {r["id"]: r for r in homes}
    # Comparator tie rules are ID-based per baseline protocol, unlike the full
    # production reference's similarity/stable-input tie rule.
    all_values = {c.id: components(c, request) for c in scored.candidates}
    scores = {i: sum(weights[k] * values[k] for k in weights) for i, values in all_values.items()}
    wsm_all = sorted(eligible, key=lambda i: (-scores[i], i))[:10]
    filters = sorted(eligible, key=lambda i: (timestamp(mapped[i]), i))[:10]
    def area_tier(i):
        row = mapped[i]
        return 0 if row["model_micro_area"] == profile["preferred_micro_area"] else 1 if row["broad_area"] == profile["preferred_broad_area"] else 2
    area = sorted(eligible, key=lambda i: (area_tier(i), abs(mapped[i]["asking_rent_bdt"] - request.maximum_rent_bdt), timestamp(mapped[i]), i))[:10]
    random_ids = sorted(eligible)
    random.Random(42).shuffle(random_ids)
    no_fairness = {i: sum(weights[k] * values[k] for k in weights if k != "rent_fairness") / (1 - weights["rent_fairness"]) for i, values in exact.items()}
    equal_request = request.model_copy(update={"important_destinations": [d.model_copy(update={"preference": 1}) for d in request.important_destinations]})
    equal_scored = service.score_destination_access(commute_response=commute, preferences=equal_request)
    equal_selected = knn.select_property_neighbors(scored_response=equal_scored, preferences=equal_request, configured_k=10)
    if [c.id for c in equal_selected.candidates] != [c.id for c in selected.candidates]:
        raise ValueError("Destination weights unexpectedly change property-feature KNN")
    equal_ranked = wsm.rank_knn_candidates(knn_response=equal_selected, preferences=equal_request, transport_cost_per_km_bdt=5)
    methods = dict(zip(METHODS, (full, [c.id for c in selected.candidates], wsm_all, filters, area, random_ids[:10],
                               sorted(no_fairness, key=lambda i: (-no_fairness[i], i)), [c.id for c in equal_ranked.candidates])))
    # Travel spending is advisory. Changing its unit cost must not alter ranks.
    alternate = wsm.rank_knn_candidates(knn_response=selected, preferences=request, transport_cost_per_km_bdt=7)
    if [(c.id, c.final_suitability_score) for c in alternate.candidates] != [(c.id, c.final_suitability_score) for c in ranked.candidates]:
        raise ValueError("Travel spending leaked into ranking")
    if any(len(v) != len(set(v)) or not set(v) <= set(eligible) for v in methods.values()):
        raise ValueError("Comparator eligibility failure")
    return {"profile_id": profile["id"], "partition": profile["partition"], "purpose": purpose,
            "nonconfirmatory": True, "methods": methods, "weights": weights, "knn_k": 10,
            "knn_selected_ids": [c.id for c in selected.candidates], "full_components": exact,
            "full_exact_scores": unrounded, "full_ranked_top10": [c.model_dump(mode="json") for c in ranked.candidates],
            "all_survivor_location_scores": {c.id: c.destination_access_score for c in scored.candidates},
            "all_survivor_wsm_scores": scores, "checks": {"knn_cosine": True, "determinism": True, "five_criteria": True,
                "raw_score_order": True, "travel_cost_rank_invariance": True, "equal_destination_knn_invariance": True},
            "random_baseline": "Single seed-42 engineering trial only; not the registered 1000-trial effectiveness evaluation",
            "held_out_rankings_accessed": False}
