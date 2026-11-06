"""Read-only production kernels and explicitly named research controls."""

from copy import deepcopy
import math
import random
from time import perf_counter

from research.benchmark.common import request_schema
from research.ors_integration.adapter import service, knn, wsm, feasibility, check_access, verify_knn, components
from research.ors_integration.comparator_revision import comparator_ids
from research.noncommute.adapter import timestamp

CRITERIA = ("location", "budget", "space", "amenities", "rent_fairness")
METHODS = ("HYBRID_V4", "KNN_ID_TIE", "KNN_MATCHED_SHORTLIST", "WSM_ALL_V4", "FILTER", "AREA_FIRST", "RANDOM_TRIAL0")


def gate(profile, development_ids):
    if profile.get("partition") != "development" or profile["id"] not in development_ids:
        raise PermissionError("Held-out and unknown profiles prohibited in Stage2")


def prepare(profile, homes, index, development_ids, request_override=None):
    gate(profile, development_ids)
    start = perf_counter()
    request = request_schema().model_validate(request_override or profile["request"])
    hard = service.filter_recommendation_candidates(homes, request)
    states, commute = feasibility(hard, request, index)
    scored = service.score_destination_access(commute_response=commute, preferences=request)
    access = check_access(commute, scored, request)
    return {"profile": profile, "request": request, "hard": hard, "states": states,
            "commute": commute, "scored": scored, "access_check": access, "prepare_seconds": perf_counter() - start,
            "raw_by_id": {h["id"]: h for h in homes}}


def select(prepared, k=10):
    return knn.select_property_neighbors(scored_response=prepared["scored"], preferences=prepared["request"], configured_k=k)


def evaluate(prepared, method):
    candidates = prepared["scored"].candidates
    request, profile = prepared["request"], prepared["profile"]
    ids = [c.id for c in candidates]
    if method in {"HYBRID_V4", "KNN_MATCHED_SHORTLIST"}:
        neighbors = select(prepared)
        if method == "KNN_MATCHED_SHORTLIST":
            return {"ids": [c.id for c in neighbors.candidates], "scores": {c.id: c.property_similarity_score for c in neighbors.candidates}, "score_semantics": "Cosine similarity only"}
        ranked = wsm.rank_knn_candidates(knn_response=neighbors, preferences=request, transport_cost_per_km_bdt=5)
        return {"ids": [c.id for c in ranked.candidates], "scores": {c.id: c.final_suitability_score for c in ranked.candidates}, "score_semantics": "Production five-criterion WSMv4 display-rounded scores"}
    if method == "KNN_ID_TIE":
        selected, similarities = comparator_ids([prepared["raw_by_id"][c.id] for c in candidates], request)
        return {"ids": selected, "scores": {i: similarities[i] for i in selected}, "score_semantics": "Exact cosine followed by frozen ID ties"}
    if method == "WSM_ALL_V4":
        weights = wsm.normalize_priority_weights(request.priorities)
        scores = {c.id: sum(weights[k] * v for k, v in components(c, request).items()) for c in candidates}
        ids.sort(key=lambda i: (-scores[i], i))
        return {"ids": ids[:10], "scores": {i: scores[i] for i in ids[:10]}, "score_semantics": "Five unchanged scalar components over ALL resolved commute survivors, ID ties, no KNN"}
    rows = prepared["raw_by_id"]
    if method == "FILTER":
        ids.sort(key=lambda i: (timestamp(rows[i]), i))
    elif method == "AREA_FIRST":
        def tier(i):
            h = rows[i]
            return 0 if h["model_micro_area"] == profile["preferred_micro_area"] else 1 if h["broad_area"] == profile["preferred_broad_area"] else 2
        ids.sort(key=lambda i: (tier(i), abs(rows[i]["asking_rent_bdt"] - request.maximum_rent_bdt), timestamp(rows[i]), i))
    elif method == "RANDOM_TRIAL0":
        ids.sort()
        random.Random(42).shuffle(ids)
    else:
        raise ValueError("Unknown method")
    return {"ids": ids[:10], "scores": {}, "score_semantics": "No WSM utility or relevance score"}


def independent_components(candidate, request):
    """Independent arithmetic oracle; Location checked from routes by check_access."""
    clamp = lambda x: max(0., min(1., x))
    area = candidate.area_sqft
    if request.preferred_area_sqft is not None:
        area_score = clamp(1 - abs(area - request.preferred_area_sqft) / (.4 * request.preferred_area_sqft))
    elif request.minimum_area_sqft is None and request.maximum_area_sqft is None:
        area_score = 1.
    elif request.minimum_area_sqft is not None and request.maximum_area_sqft is not None:
        low, high = request.minimum_area_sqft, request.maximum_area_sqft
        area_score = float(area == low) if low == high else clamp(1 - abs(area - (low + high) / 2) / ((high - low) / 2))
    elif request.minimum_area_sqft is not None:
        area_score = 1 / (1 + max(0, area - request.minimum_area_sqft) / max(request.minimum_area_sqft, 1))
    else:
        area_score = 1 / (1 + max(0, request.maximum_area_sqft - area) / max(request.maximum_area_sqft, 1))
    room = lambda value, minimum: 1 / (1 + max(0, value - minimum))
    desired = set(request.nice_to_have_amenities)
    return {"location": candidate.destination_access_score, "budget": clamp(1 - candidate.asking_rent_bdt / request.maximum_rent_bdt),
        "space": (room(candidate.bedrooms, request.minimum_bedrooms) + room(candidate.bathrooms, request.minimum_bathrooms) + area_score) / 3,
        "amenities": len(desired & set(candidate.amenities)) / len(desired) if desired else 1.,
        "rent_fairness": clamp(1 - abs(candidate.rent_assessment["difference_percent"]) / 30)}


def validate_wsm(prepared):
    neighbors = select(prepared)
    verify_knn(prepared["scored"], neighbors, prepared["request"])
    checked = []
    for c in prepared["scored"].candidates:
        expected, actual = independent_components(c, prepared["request"]), components(c, prepared["request"])
        if any(not 0 <= v <= 1 or not math.isfinite(v) or abs(v - expected[k]) > 1e-9 for k, v in actual.items()):
            raise ValueError("Independent WSM scalar arithmetic mismatch")
        checked.append({"listing_id": c.id, **actual})
    first = wsm.rank_knn_candidates(knn_response=neighbors, preferences=prepared["request"], transport_cost_per_km_bdt=5)
    other = wsm.rank_knn_candidates(knn_response=neighbors, preferences=prepared["request"], transport_cost_per_km_bdt=7)
    if [(c.id, c.final_suitability_score) for c in first.candidates] != [(c.id, c.final_suitability_score) for c in other.candidates]:
        raise ValueError("Advisory travel cost changes ranking")
    weights = wsm.normalize_priority_weights(prepared["request"].priorities)
    if abs(sum(weights.values()) - 1) > 1e-12:
        raise ValueError("Weights not normalized")
    exact = {c.id: independent_components(c, prepared["request"]) for c in neighbors.candidates}
    unrounded = {i: sum(weights[k] * v for k, v in values.items()) for i, values in exact.items()}
    positions = {c.id: i for i, c in enumerate(neighbors.candidates)}
    similarity = {c.id: c.property_similarity_score for c in neighbors.candidates}
    expected_order = sorted(positions, key=lambda i: (-unrounded[i], -similarity[i], positions[i]))
    if expected_order != [c.id for c in first.candidates] or any(round(unrounded[c.id], 4) != c.final_suitability_score for c in first.candidates):
        raise ValueError("Raw five-criterion weighted order differs")
    return {"all_survivor_components": checked, "normalized_weights": weights, "checked": len(checked),
            "travel_spending_rank_invariant": True, "independent_score_order_check": True}


def changed(reference, current):
    a, b = reference["ids"], current["ids"]
    union = set(a) | set(b)
    scores = set(reference["scores"]) & set(current["scores"])
    return {"same_order": a == b, "same_members": set(a) == set(b), "top10_jaccard": len(set(a) & set(b)) / len(union) if union else 1.,
        "common_item_position_displacement_sum": sum(abs(a.index(i) - b.index(i)) for i in set(a) & set(b)),
        "gained": sorted(set(b) - set(a)), "lost": sorted(set(a) - set(b)),
        "common_output_score_mean_abs_change": sum(abs(reference["scores"][i] - current["scores"][i]) for i in scores) / len(scores) if scores else None,
        "interpretation": "Descriptive algorithm behavior, not relevance accuracy"}


def ablations(prepared):
    neighbors = select(prepared)
    request = prepared["request"]
    weights = wsm.normalize_priority_weights(request.priorities)
    values = {c.id: components(c, request) for c in neighbors.candidates}
    result = {}
    for omit in CRITERIA:
        start = perf_counter()
        total = sum(v for k, v in weights.items() if k != omit)
        normalized = {k: (0. if k == omit else v / total) for k, v in weights.items()}
        scores = {i: sum(normalized[k] * v for k, v in row.items()) for i, row in values.items()}
        ids = sorted(scores, key=lambda i: (-scores[i], i))
        result["CONTROLLED_DROP_" + omit.upper()] = {"ids": ids, "scores": scores, "weights": normalized,
            "candidate_count": len(values), "seconds": perf_counter() - start,
            "universe": "Exact production KNN shortlist; commute constraints retained even when Location removed",
            "score_semantics": "Explicit renormalized four-criterion research variant, not unchanged WSMv4"}
    start = perf_counter()
    result["DISABLE_KNN"] = {**evaluate(prepared, "WSM_ALL_V4"), "candidate_count": len(prepared["scored"].candidates), "universe": "All resolved commute survivors", "seconds": perf_counter()-start}
    # Registered internal Space ablation keeps hard size constraints intact.
    start = perf_counter()
    scores = {}
    for c in neighbors.candidates:
        row = dict(values[c.id])
        row["space"] = (1 / (1 + max(0, c.bedrooms - request.minimum_bedrooms)) + 1 / (1 + max(0, c.bathrooms - request.minimum_bathrooms))) / 2
        scores[c.id] = sum(weights[k] * v for k, v in row.items())
    result["NO_PREFERRED_SIZE_COMPONENT"] = {"ids": sorted(scores, key=lambda i: (-scores[i], i)), "scores": scores,
        "candidate_count": len(values), "seconds": perf_counter()-start, "score_semantics": "Registered altered Space component; hard size filters and five outer weights retained"}
    return result


def perturbations(profile):
    base = deepcopy(profile["request"])
    result = []
    for multiplier in (.95, 1.05):
        changed_request = deepcopy(base)
        changed_request["maximum_rent_bdt"] *= multiplier
        if changed_request.get("minimum_rent_bdt") is None or changed_request["minimum_rent_bdt"] <= changed_request["maximum_rent_bdt"]:
            result.append((f"budget_x{multiplier}", changed_request, "Hard rent requirement intentionally changed"))
        if base.get("preferred_area_sqft") is not None:
            changed_request = deepcopy(base)
            changed_request["preferred_area_sqft"] *= multiplier
            result.append((f"preferred_size_x{multiplier}", changed_request, "Soft target/feature vector changed; hard bounds unchanged"))
    for criterion in CRITERIA:
        for delta in (-1, 1):
            changed_request = deepcopy(base)
            value = max(1, min(5, base["priorities"][criterion] + delta))
            if value != base["priorities"][criterion]:
                changed_request["priorities"][criterion] = value
                result.append((f"priority_{criterion}_{delta:+}", changed_request, "Criterion priority only; no hard eligibility change"))
    for mode in ("equal", "reverse"):
        changed_request = deepcopy(base)
        for d in changed_request["important_destinations"]:
            d["preference"] = 1 if mode == "equal" else 6 - d["preference"]
        result.append(("destination_" + mode, changed_request, "Destination importance only; all commute limits retained"))
    return result


def structural_mask(prepared):
    """Named computational embedding ablation; zero structural block, not raw data."""
    from sklearn.neighbors import NearestNeighbors
    from app.schemas.recommendation_schema import PropertySimilarCandidate
    from app.services.property_knn_service import STRUCTURAL_FEATURES
    candidates = prepared["scored"].candidates
    if not candidates:
        return {"ids": [], "scores": {}, "selected": 0, "research_variant": "STRUCTURAL_BLOCK_ZEROED"}
    space = knn.build_property_feature_space(candidates=candidates, preferences=prepared["request"])
    tenant, matrix = space.tenant_vector.copy(), space.candidate_vectors.copy()
    for name in STRUCTURAL_FEATURES:
        column = space.feature_names.index(name)
        tenant[column], matrix[:, column] = 0., 0.
    model = NearestNeighbors(n_neighbors=len(candidates), metric="cosine", algorithm="brute").fit(matrix)
    distances, indices = model.kneighbors(tenant.reshape(1, -1))
    chosen = sorted(zip(distances[0], indices[0]), key=lambda x: (float(x[0]), int(x[1])))[:10]
    selected = [PropertySimilarCandidate.model_validate({**candidates[int(i)].model_dump(exclude={"commutes"}),
                "commutes": candidates[int(i)].commutes, "property_similarity_score": round(max(0., min(1., 1-float(d))), 4)}) for d, i in chosen]
    response = select(prepared).model_copy(update={"candidates": selected})
    ranked = wsm.rank_knn_candidates(knn_response=response, preferences=prepared["request"], transport_cost_per_km_bdt=5)
    return {"ids": [c.id for c in ranked.candidates], "scores": {c.id: c.final_suitability_score for c in ranked.candidates},
            "selected": len(selected), "research_variant": "STRUCTURAL_BLOCK_ZEROED; no raw feature or production modification; production input-index tie rule retained"}
