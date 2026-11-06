"""Fail closed before reaching the unchanged production research kernels."""

from .contract import unique, property_record, anchors_valid, tenant_request, require, text, number


def prepare(profile, homes, index, development_ids, anchors, model_manifest_sha256,
            request_override=None, *, kernel=None):
    require(isinstance(profile, dict), "profile", "object required")
    text(profile.get("id"), "profile.id")
    require(profile.get("partition") == "development" and profile["id"] in development_ids,
            "profile.partition", "held-out or unknown profile locked")
    unique(homes, "properties")
    for home in homes:
        property_record(home, frozen=True, model_manifest_sha256=model_manifest_sha256)
        require(home["status"] == "approved" and home["is_available"] is True,
                "inventory", "Stage2 kernel requires preselected active approved inventory")
    raw_request = profile.get("request") if request_override is None else request_override
    tenant_request(raw_request, anchors_valid(anchors))
    require(isinstance(index, dict), "routes", "mapping required")
    for home in homes:
        for destination in raw_request["important_destinations"]:
            route = index.get((home["id"], destination["id"]))
            require(isinstance(route, dict), "route.reference", "missing frozen route")
            require(isinstance(route.get("quality_status"), str) and route["quality_status"] in {"ACCEPTED", "ACCEPTED_WITH_CAVEAT", "REVIEW_REQUIRED"},
                    "route.quality_status", "unsupported or unclassified route")
            for key in ("distance_meters", "duration_seconds"):
                number(route.get(key), "route." + key, minimum=0)
    if kernel is None:
        from research.nohuman_stage2.engine import prepare as kernel
    return kernel(profile, homes, index, development_ids, request_override=request_override)
