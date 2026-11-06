"""Validate original records without coercion, imputation, or ranking execution."""

from datetime import date
import math

from research.benchmark.common import digest, request_schema
from research.benchmark.validate_properties import AMENITIES, assessment_valid, validate_properties
from research.benchmark.validate_coordinates import validate_coordinate
from research.benchmark.generate_profiles import validate_profiles

TYPES = {"apartment", "house", "sublet", "room"}
FURNISHING = {"unfurnished", "semi_furnished", "furnished"}
STATUS = {"draft", "pending_review", "approved", "revision_requested", "rejected", "rented"}


class ContractError(ValueError):
    """A field-specific rejection, never a default replacement value."""


def require(condition, path, reason):
    if not condition:
        raise ContractError(f"{path}: {reason}")


def text(value, path):
    require(isinstance(value, str) and bool(value.strip()) and value == value.strip()
            and all(ord(c) >= 32 for c in value), path, "required clean nonempty text")
    return value


def number(value, path, minimum=None, positive=False, integer=False):
    require(type(value) in ((int,) if integer else (int, float)), path, "non-boolean numeric type required")
    try:
        finite = math.isfinite(value)
    except OverflowError:
        finite = False
    require(finite, path, "finite number required")
    require(not positive or value > 0, path, "strictly positive number required")
    require(minimum is None or value >= minimum, path, "below documented minimum")


def choice(value, options, path):
    require(isinstance(value, str) and value in options, path, "unsupported canonical value")


def choices(value, options, path):
    require(isinstance(value, list) and all(isinstance(x, str) for x in value), path, "string list required")
    require(len(set(value)) == len(value) and set(value) <= options, path, "duplicate or noncanonical values")


def coordinates(row, path):
    require(isinstance(row, dict), path, "object required")
    for key in ("latitude", "longitude"):
        number(row.get(key), path + "." + key)
    try:
        validate_coordinate(row)
    except ValueError as error:
        raise ContractError(f"{path}: {error}") from error


def day(value, path):
    require(isinstance(value, str), path, "ISO date string required")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as error:
        raise ContractError(f"{path}: invalid date") from error
    require(parsed.isoformat() == value, path, "canonical ISO date required")


def property_record(row, *, frozen=False, model_manifest_sha256=None):
    require(isinstance(row, dict), "property", "object required")
    text(row.get("id"), "property.id")
    for key in ("asking_rent_bdt", "area_sqft", "bedrooms", "bathrooms"):
        number(row.get(key), "property." + key, positive=True, integer=key in {"bedrooms", "bathrooms"})
        maximum = {"asking_rent_bdt": 10_000_000, "area_sqft": 20_000, "bedrooms": 20, "bathrooms": 20}[key]
        require(row[key] <= maximum, "property." + key, "exceeds ListingCreateRequest maximum")
    coordinates(row, "property")
    choice(row.get("property_type"), TYPES, "property.property_type")
    choice(row.get("furnishing_status"), FURNISHING, "property.furnishing_status")
    choice(row.get("status"), STATUS, "property.status")
    require(type(row.get("is_available")) is bool, "property.is_available", "boolean required")
    choices(row.get("amenities"), AMENITIES, "property.amenities")
    day(row.get("available_from"), "property.available_from")
    for key in ("broad_area", "model_micro_area"):
        text(row.get(key), "property." + key)
    if frozen:
        # The structural fixture contract and the full frozen-ranking contract
        # are distinct: scoring requires the original, nonstale assessment.
        require(isinstance(row.get("rent_assessment"), dict), "property.rent_assessment", "object required")
        require(assessment_valid(row), "property.rent_assessment", "missing, nonfinite or stale assessment")
        a, p = row["rent_assessment"], row.get("assessment_provenance")
        number(a.get("difference_percent"), "assessment.difference_percent")
        require(isinstance(p, dict), "assessment_provenance", "required")
        require(p.get("assessment_sha256") == digest(a), "assessment_provenance.assessment_sha256", "mismatch")
        require(p.get("input_snapshot_sha256") == digest(a["input_snapshot"]), "assessment_provenance.input_snapshot_sha256", "mismatch")
        require(p.get("source_type") == "actual_frozen_xgboost_inference", "assessment_provenance.source_type", "unsupported")
        require(model_manifest_sha256 is not None and p.get("model_manifest_sha256") == model_manifest_sha256,
                "assessment_provenance.model_manifest_sha256", "missing or mismatched frozen manifest")
    return row


def unique(rows, path):
    require(isinstance(rows, list), path, "list required")
    seen = set()
    for row in rows:
        require(isinstance(row, dict), path, "object required")
        key = text(row.get("id"), path + ".id")
        require(key not in seen, path + ".id", "duplicate identifier")
        seen.add(key)
    return seen


def anchors_valid(anchors):
    unique(anchors, "anchors")
    for anchor in anchors:
        coordinates(anchor, "anchor")
        for key in ("destination", "broad_area", "model_micro_area"):
            text(anchor.get(key), "anchor." + key)
        require(isinstance(anchor.get("provenance"), dict) and bool(anchor["provenance"].get("coordinate_source")),
                "anchor.provenance", "coordinate source required")
    return {a["id"]: a for a in anchors}


def tenant_request(raw, anchors):
    require(isinstance(raw, dict), "request", "object required")
    number(raw.get("maximum_rent_bdt"), "request.maximum_rent_bdt", positive=True)
    for key in ("minimum_rent_bdt", "minimum_area_sqft", "maximum_area_sqft", "preferred_area_sqft"):
        if raw.get(key) is not None:
            number(raw[key], "request." + key, minimum=0, positive=key in {"maximum_area_sqft", "preferred_area_sqft"})
    for key in ("over_budget_percent", "minimum_bedrooms", "minimum_bathrooms"):
        number(raw.get(key), "request." + key, integer=True)
    if raw.get("household_size") is not None:
        number(raw["household_size"], "request.household_size", integer=True, positive=True)
    choices(raw.get("property_types"), TYPES, "request.property_types")
    for key, values in (("furnishing_statuses", FURNISHING), ("must_have_amenities", AMENITIES), ("nice_to_have_amenities", AMENITIES)):
        if key in raw:
            choices(raw[key], values, "request." + key)
    require(not set(raw.get("must_have_amenities", [])) & set(raw.get("nice_to_have_amenities", [])), "request.amenities", "overlapping groups")
    if raw.get("desired_move_in_date") is not None:
        day(raw["desired_move_in_date"], "request.desired_move_in_date")
    priorities = raw.get("priorities")
    require(isinstance(priorities, dict), "request.priorities", "required")
    for key in ("location", "budget", "space", "amenities", "rent_fairness"):
        number(priorities.get(key), "request.priorities." + key, integer=True)
    destinations = raw.get("important_destinations")
    unique(destinations, "request.important_destinations")
    for d in destinations:
        coordinates(d, "request.destination")
        text(d.get("destination"), "request.destination.destination")
        require(d["destination"] == " ".join(d["destination"].split()), "request.destination.destination", "would require text normalization")
        for key in ("preference", "max_commute_minutes", "travel_days_per_month"):
            if key == "preference" or d.get(key) is not None:
                number(d.get(key), "request.destination." + key, integer=True)
        anchor = anchors.get(d["id"])
        require(anchor is not None and all(d[k] == anchor[k] for k in ("latitude", "longitude", "destination")),
                "request.destination.reference", "unknown or mismatched anchor")
    try:
        request_schema().model_validate(raw)  # Check authoritative ranges; do not return coerced output.
    except ValueError as error:
        raise ContractError("request: authoritative schema rejection: " + str(error)) from error
    return raw


def population(homes, profiles, anchors, splits, model_manifest_sha256):
    """All-profile validation is input inspection, never held-out scoring."""
    unique(homes, "properties")
    unique(profiles, "profiles")
    lookup = anchors_valid(anchors)
    for row in homes:
        property_record(row, frozen=True, model_manifest_sha256=model_manifest_sha256)
    for profile in profiles:
        for key in ("family", "group_id", "preferred_broad_area", "preferred_micro_area"):
            text(profile.get(key), "profile." + key)
        tenant_request(profile.get("request"), lookup)
    validate_properties(homes)
    validate_profiles(profiles, anchors, expected=len(profiles))
    require(set(splits) >= {"development", "final_held_out"}, "split", "missing partitions")
    a, b = splits["development"], splits["final_held_out"]
    require(len(a) == len(set(a)) and len(b) == len(set(b)) and not set(a) & set(b), "split", "duplicate/overlap")
    require(set(a) | set(b) == {p["id"] for p in profiles}, "split", "coverage mismatch")
    require(all(p["id"] in splits[p["partition"]] for p in profiles), "split", "profile partition mismatch")
    return {"properties": len(homes), "profiles": len(profiles), "destinations": len(anchors),
            "frozen_assessments": len(homes), "invalid_records": 0, "missing_required_fields": 0,
            "duplicate_identifiers": 0, "unsupported_values": 0, "held_out_rankings": 0}
