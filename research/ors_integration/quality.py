"""Draft quality decisions are separate from immutable provider measurements."""

POLICY = {
    "id": "ors_quality_draft_v1", "approved": False,
    "status": "DRAFT - SUPERVISOR APPROVAL PENDING",
    "review_threshold_meters": 150,
    "threshold_basis": "Existing acquisition review trigger; not optimized on candidate counts or held-out outcomes",
    "missing_offset": "REVIEW_REQUIRED; valid snap location is not an invalid route, but offset remains unknown",
    "zero_metric": "REVIEW_REQUIRED even if provider endpoints coincide; no door-to-road substitution",
    "primary_interpretation": "No confirmatory primary analysis authorized",
    "engineering_subset": "ACCEPTED or ACCEPTED_WITH_CAVEAT only; unresolved is not infeasible",
    "sensitivity": "No threshold search; approve prospectively before confirmatory use",
}


def classify(row):
    if row["status"] != "SUCCESS":
        return {"quality_status": "PROVIDER_ERROR", "reasons": [row["status"]]}
    reasons = []
    for side in ("source", "destination"):
        node = row.get(side + "_snap")
        if not node or not isinstance(node.get("location"), list):
            reasons.append(side + "_invalid_snap")
        elif node.get("snapped_distance") is None:
            reasons.append(side + "_offset_not_reported")
        elif node["snapped_distance"] > POLICY["review_threshold_meters"]:
            reasons.append(side + "_offset_over_150m")
    if row["distance_meters"] == 0 or row["duration_seconds"] == 0:
        reasons.append("provider_zero_metric")
    return {"quality_status": "REVIEW_REQUIRED" if reasons else "ACCEPTED", "reasons": reasons}


def pair_state(rows, destinations):
    """Tri-state: do not turn uncertain quality into commute failure or success."""
    uncertain, violations = [], []
    for destination in destinations:
        row = rows.get(destination.id)
        if row is None or row["quality_status"] not in {"ACCEPTED", "ACCEPTED_WITH_CAVEAT"}:
            uncertain.append(destination.id)
        elif destination.max_commute_minutes is not None and row["duration_seconds"] > 60 * destination.max_commute_minutes:
            violations.append(destination.id)
    return {"status": "REVIEW_REQUIRED" if uncertain else "COMMUTE_VIOLATION" if violations else "COMMUTE_FEASIBLE",
            "uncertain_destinations": uncertain, "known_violating_destinations": violations}
