"""Freeze alternatives before development outcomes; no automatic adoption."""

SCENARIOS = (
    {"id": "A_CONSERVATIVE", "threshold_m": 150, "derived_missing": False, "modeled_zero": False},
    {"id": "B_METADATA_AWARE", "threshold_m": 150, "derived_missing": True, "modeled_zero": False},
    {"id": "C_STRICT_100", "threshold_m": 100, "derived_missing": True, "modeled_zero": False},
    {"id": "C_RELAXED_200", "threshold_m": 200, "derived_missing": True, "modeled_zero": False},
    {"id": "C_RELAXED_250", "threshold_m": 250, "derived_missing": True, "modeled_zero": False},
    {"id": "Z_MODELED_ZERO", "threshold_m": 150, "derived_missing": True, "modeled_zero": True},
)

POLICY_SPECIFICATION = {
    "status": "DRAFT - SUPERVISOR APPROVAL PENDING", "approved": False,
    "scenarios": SCENARIOS, "derived_coordinate_rounding_guard_m": 1.0,
    "calibration_tolerance": "max(1 metre, 1% of provider offset); fixed before comparisons",
    "independent_solver_tolerance_m": .001,
    "threshold_justification": {"100": "Stricter spatial-displacement screen", "150": "Inherited review trigger, not an optimum",
        "200": "50 m relaxed boundary around inherited trigger", "250": "Outer sensitivity bound, not a justified primary threshold"},
    "zero_sensitivity": "Road-model-only scenario; never claims zero access/door-to-door time",
    "threshold_selection": "No winner chosen from candidate counts or ranks; no held-out outcome access",
    "metadata_aware_preference_basis": "Independently validated coordinate evidence, not recommender performance",
    "extra_travel_time": "None invented or added; doorstep access remains unmeasured",
}


def classify(row, geometry, scenario, calibration_passed):
    if row["status"] != "SUCCESS":
        return {"quality_status": "PROVIDER_ERROR", "reasons": [row["status"]], "caveats": []}
    reasons, caveats = [], []
    for side in ("source", "destination"):
        provider = row[side + "_snap"].get("snapped_distance")
        if provider is None:
            derived = geometry[side]["derived_coordinate_to_snap_m"]
            if scenario["derived_missing"] and calibration_passed and derived + 1 <= scenario["threshold_m"]:
                caveats.append(side + "_derived_separation_not_provider_offset")
            else:
                reasons.append(side + "_offset_not_reported")
        elif provider > scenario["threshold_m"]:
            reasons.append(side + "_provider_offset_over_threshold")
    if row["distance_meters"] == 0 or row["duration_seconds"] == 0:
        coincide = row["source_snap"]["location"] == row["destination_snap"]["location"]
        if scenario["modeled_zero"] and row["distance_meters"] == row["duration_seconds"] == 0 and coincide:
            caveats.append("modeled_road_zero_not_door_to_door_zero")
        else:
            reasons.append("provider_zero_metric")
    return {"quality_status": "REVIEW_REQUIRED" if reasons else "ACCEPTED_WITH_CAVEAT" if caveats else "ACCEPTED", "reasons": reasons, "caveats": caveats}
