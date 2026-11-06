"""Property-only research views; reuse pure v4 scores and KNN feature engineering.

Production response types require coordinates/commutes. Do not construct fake
responses to satisfy them. These independent views contain no routing fields.
"""

from datetime import date, datetime, timezone
import importlib
import math
import random
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from research.benchmark.common import backend, digest

backend()  # Existing inert-settings bootstrap; never connects to its dummy URI.
wsm = importlib.import_module("app.services.wsm_service")
features = importlib.import_module("app.services.property_knn_service")
from sklearn.neighbors import NearestNeighbors

CRITERIA = ("budget", "space", "amenities", "rent_fairness")
METHODS = ("NR_RANDOM_v1", "NR_FILTER_v1", "NR_KNN_v1", "NR_WSM_v1", "NR_HYBRID_v1", "NR_AREA_FIRST_v1")
SCORING_FIELDS = ("id", "asking_rent_bdt", "property_type", "bedrooms", "bathrooms", "area_sqft",
                  "furnishing_status", "amenities", "available_from", "status", "is_available", "rent_assessment")


class StrictView(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Priorities(StrictView):
    budget: int = Field(strict=True, ge=1, le=5)
    space: int = Field(strict=True, ge=1, le=5)
    amenities: int = Field(strict=True, ge=1, le=5)
    rent_fairness: int = Field(strict=True, ge=1, le=5)


class Preferences(StrictView):
    minimum_rent_bdt: float | None = Field(default=None, ge=0)
    maximum_rent_bdt: float = Field(gt=0)
    over_budget_percent: Literal[0, 5, 10]
    property_types: list[str] = Field(min_length=1)
    minimum_bedrooms: int = Field(strict=True, ge=1, le=6)
    minimum_bathrooms: int = Field(strict=True, ge=1, le=6)
    preferred_area_sqft: float | None = Field(default=None, gt=0, le=20000)
    minimum_area_sqft: float | None = Field(default=None, ge=0)
    maximum_area_sqft: float | None = Field(default=None, gt=0)
    furnishing_statuses: list[str] = Field(default_factory=list)
    desired_move_in_date: date | None = None
    household_size: int | None = Field(default=None, ge=1)
    must_have_amenities: list[str] = Field(default_factory=list)
    nice_to_have_amenities: list[str] = Field(default_factory=list)
    priorities: Priorities

    @model_validator(mode="after")
    def ranges(self):
        if self.minimum_rent_bdt is not None and self.minimum_rent_bdt > self.maximum_rent_bdt:
            raise ValueError("Inverted rent bounds")
        if self.minimum_area_sqft is not None and self.maximum_area_sqft is not None and self.minimum_area_sqft > self.maximum_area_sqft:
            raise ValueError("Inverted area bounds")
        for values, allowed in ((self.property_types, features.PROPERTY_TYPES),
                                (self.furnishing_statuses, features.FURNISHING_STATUSES),
                                (self.must_have_amenities, features.CANONICAL_AMENITIES),
                                (self.nice_to_have_amenities, features.CANONICAL_AMENITIES)):
            if len(values) != len(set(values)) or not set(values) <= set(allowed):
                raise ValueError("Noncanonical or duplicated preference values")
        return self


class Assessment(StrictView):
    # Other provenance fields are not score inputs; projection explicitly drops them.
    difference_percent: float


class Dwelling(StrictView):
    id: str = Field(min_length=1)
    asking_rent_bdt: float = Field(gt=0)
    property_type: Literal["apartment", "house", "sublet", "room"]
    bedrooms: int = Field(strict=True, ge=1)
    bathrooms: int = Field(strict=True, ge=1)
    area_sqft: float = Field(gt=0)
    furnishing_status: Literal["unfurnished", "semi_furnished", "furnished"]
    amenities: list[str]
    available_from: date
    status: str
    is_available: bool = Field(strict=True)
    rent_assessment: Assessment

    @model_validator(mode="after")
    def canonical(self):
        if len(self.amenities) != len(set(self.amenities)) or not set(self.amenities) <= set(features.CANONICAL_AMENITIES):
            raise ValueError("Invalid listing amenities")
        return self


def preferences(profile):
    source = profile["request"]
    view = {k: source[k] for k in Preferences.model_fields if k in source}
    view["priorities"] = {k: source["priorities"][k] for k in CRITERIA}
    return Preferences.model_validate(view)


def dwelling(row):
    view = {k: row[k] for k in SCORING_FIELDS}
    view["rent_assessment"] = {"difference_percent": row["rent_assessment"]["difference_percent"]}
    return Dwelling.model_validate(view)


def eligibility(home, prefs):
    """Non-route rules, independently tested against production tenant predicates.

    Coordinates are intentionally NOT base eligibility in this experimental task.
    Invalid/missing dwelling facts stop preparation rather than being silently
    imputed or excluded differently for different methods.
    """
    checks = [
        ("base", home.status == "approved" and home.is_available),
        ("budget", (prefs.minimum_rent_bdt is None or home.asking_rent_bdt >= prefs.minimum_rent_bdt)
         and home.asking_rent_bdt <= prefs.maximum_rent_bdt * (1 + prefs.over_budget_percent / 100)),
        ("property_type", home.property_type in prefs.property_types),
        ("bedrooms", home.bedrooms >= prefs.minimum_bedrooms),
        ("bathrooms", home.bathrooms >= prefs.minimum_bathrooms),
        ("area", (prefs.minimum_area_sqft is None or home.area_sqft >= prefs.minimum_area_sqft)
         and (prefs.maximum_area_sqft is None or home.area_sqft <= prefs.maximum_area_sqft)),
        ("furnishing", not prefs.furnishing_statuses or home.furnishing_status in prefs.furnishing_statuses),
        ("move_in", prefs.desired_move_in_date is None or home.available_from <= prefs.desired_move_in_date),
        ("must_have_amenities", set(prefs.must_have_amenities) <= set(home.amenities)),
    ]
    return next((name for name, passed in checks if not passed), None)


def score(home, prefs, omit=()):
    unknown = set(omit) - set(CRITERIA)
    if unknown or len(set(omit)) == 4:
        raise ValueError("Invalid criterion ablation")
    components = {
        "budget": wsm.calculate_budget_score(asking_rent_bdt=home.asking_rent_bdt, maximum_rent_bdt=prefs.maximum_rent_bdt),
        "space": wsm.calculate_space_score(bedrooms=home.bedrooms, bathrooms=home.bathrooms, area_sqft=home.area_sqft, preferences=prefs),
        "amenities": wsm.calculate_amenities_score(listing_amenities=home.amenities, preferred_amenities=prefs.nice_to_have_amenities),
        "rent_fairness": wsm.calculate_rent_fairness_score(home.rent_assessment.model_dump()),
    }
    priorities = prefs.priorities.model_dump()
    total = sum(priorities[k] for k in CRITERIA if k not in omit)
    weights = {k: (0.0 if k in omit else priorities[k] / total) for k in CRITERIA}
    value = math.fsum(weights[k] * components[k] for k in CRITERIA)
    return {"score": value, "components": components, "weights": weights,
            "component_reference": "production_wsm_v4", "experimental_score": "NR_four_criterion_v1",
            "input_sha256": digest({"dwelling": home.model_dump(mode="json"), "preferences": prefs.model_dump(mode="json"), "omit": list(omit)})}


def knn_order(homes, prefs):
    if not homes:
        return [], {}
    # This production helper reads only property attributes, not response types.
    space = features.build_property_feature_space(candidates=homes, preferences=prefs)
    model = NearestNeighbors(n_neighbors=len(homes), metric="cosine", algorithm="brute")
    model.fit(space.candidate_vectors)
    distances, indices = model.kneighbors(space.tenant_vector.reshape(1, -1))
    ordered = sorted(((float(d), homes[int(i)].id) for d, i in zip(distances[0], indices[0])), key=lambda x: (x[0], x[1]))
    return [i for _, i in ordered], {i: max(0.0, min(1.0, 1 - d)) for d, i in ordered}


def timestamp(row):
    value = row.get("created_at")
    if value is None:
        return float("inf")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00")) if isinstance(value, str) else value
    if not isinstance(parsed, datetime):
        raise ValueError("Invalid recency timestamp")
    return -(parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed).timestamp()


def rank(profile, rows, method, *, pool_ids=None, trial=0, omit=()):
    """One profile at a time. Callers must enforce development/held-out policy."""
    if profile.get("partition") != "development":
        raise PermissionError("Phase 4A cannot rank held-out profiles")
    if method not in METHODS or not isinstance(trial, int) or isinstance(trial, bool) or not 0 <= trial < 1000:
        raise ValueError("Unknown method or random trial")
    if len(rows) > 3000 or len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Inventory cap or duplicate listing identity")
    prefs = preferences(profile)
    mapped = {r["id"]: r for r in rows}
    homes = [dwelling(r) for r in sorted(rows, key=lambda r: r["id"])]
    excluded = {h.id: eligibility(h, prefs) for h in homes if eligibility(h, prefs) is not None}
    homes = [h for h in homes if h.id not in excluded]
    if pool_ids is not None:
        if not set(pool_ids) <= set(mapped):
            raise ValueError("Unknown controlled-pool listing")
        homes = [h for h in homes if h.id in pool_ids]
    ids = [h.id for h in homes]
    similarities, scores = {}, {}
    if method == "NR_RANDOM_v1":
        random.Random(f"42:{profile['id']}:{trial}").shuffle(ids)
    elif method == "NR_FILTER_v1":
        ids.sort(key=lambda i: (timestamp(mapped[i]), i))
    elif method == "NR_AREA_FIRST_v1":
        if not profile.get("preferred_micro_area") or not profile.get("preferred_broad_area"):
            raise ValueError("Area-first requires independently declared neighborhood preferences")
        def tier(i):
            r = mapped[i]
            return 0 if r.get("model_micro_area") == profile["preferred_micro_area"] else 1 if r.get("broad_area") == profile["preferred_broad_area"] else 2
        ids.sort(key=lambda i: (tier(i), abs(mapped[i]["asking_rent_bdt"] - prefs.maximum_rent_bdt), timestamp(mapped[i]), i))
    elif method in {"NR_KNN_v1", "NR_HYBRID_v1"}:
        ids, similarities = knn_order(homes, prefs)
        ids = ids[:10]
    if method in {"NR_WSM_v1", "NR_HYBRID_v1"}:
        by_id = {h.id: h for h in homes}
        scores = {i: score(by_id[i], prefs, omit=omit) for i in ids}
        ids.sort(key=lambda i: (-scores[i]["score"], i))
    return {"method": method, "profile_id": profile["id"], "ranked_ids": ids[:10], "eligible_ids": [h.id for h in homes],
            "exclusions": excluded, "scores_internal_only": scores, "similarities_internal_only": similarities,
            "universe": "controlled_pool" if pool_ids is not None else "eligible_inventory", "production_method": False,
            "knn_k": 10, "seed": 42, "random_trial": trial, "ties": "listing_id ascending"}
