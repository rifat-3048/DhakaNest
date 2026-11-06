"""Software fixtures only; no HTTP, MongoDB or new model inference."""

from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from research.routing.windows_native.integrity import read_json, sha
from .quality import POLICY, classify, pair_state
from .verify import SOURCE, ACQUISITION, independently_verify, verify_manifest, validate_snap
from .adapter import service, feasibility, check_access, rank_development, partition_gate
from research.benchmark.common import request_schema


def route(**changes):
    return {"status": "SUCCESS", "source_snap": {"location": [90.4, 23.8], "snapped_distance": 10},
            "destination_snap": {"location": [90.41, 23.81], "snapped_distance": 15},
            "distance_meters": 1000, "duration_seconds": 600, **changes}


def inputs():
    profile = deepcopy(next(p for p in read_json(SOURCE / "tenant_profiles.json") if p["partition"] == "development"))
    profile["request"].update(maximum_rent_bdt=1000000, minimum_rent_bdt=None, minimum_bedrooms=1, minimum_bathrooms=1,
        property_types=["apartment", "house", "room", "sublet"], minimum_area_sqft=None, maximum_area_sqft=None,
        furnishing_statuses=[], desired_move_in_date=None, must_have_amenities=[])
    destination = deepcopy(profile["request"]["important_destinations"][0])
    destination.update(id="d1", preference=5, max_commute_minutes=30)
    other = {**destination, "id": "d2", "preference": 1}
    profile["request"]["important_destinations"] = [destination, other]
    base = read_json(SOURCE / "properties.json")[0]
    homes = [{**deepcopy(base), "id": i, "title": "SOFTWARE TEST FIXTURE " + i} for i in ("a", "b", "c")]
    request = request_schema().model_validate(profile["request"])
    index = {}
    for i, home in enumerate(homes):
        for j, d in enumerate(request.important_destinations):
            row = route(duration_seconds=600 + (i if j == 0 else 2 - i) * 300)
            index[(home["id"], d.id)] = {**row, **classify(row)}
    return profile, homes, request, index


class QualityTests(TestCase):
    def test_missing_offset_valid_snap_not_provider_error(self):
        validate_snap({"location": [90.4, 23.8]})

    def test_invalid_snap_rejected(self):
        for node in (None, {}, {"location": [90]}, {"location": [True, 23]}, {"location": [90, float("nan")]}, {"location": [190, 23]}, {"location": [90, 23], "snapped_distance": -1}):
            with self.subTest(node=node), self.assertRaises(ValueError):
                validate_snap(node)

    def test_policy_not_approved(self):
        self.assertFalse(POLICY["approved"])

    def test_accept_positive_reported_offsets(self):
        self.assertEqual(classify(route())["quality_status"], "ACCEPTED")

    def test_threshold_boundary(self):
        r = route()
        r["source_snap"]["snapped_distance"] = 150
        self.assertEqual(classify(r)["quality_status"], "ACCEPTED")
        r["source_snap"]["snapped_distance"] = 150.01
        self.assertEqual(classify(r)["quality_status"], "REVIEW_REQUIRED")

    def test_missing_offset_not_assumed_zero(self):
        r = route()
        del r["destination_snap"]["snapped_distance"]
        self.assertEqual(classify(r)["reasons"], ["destination_offset_not_reported"])
        self.assertNotIn("snapped_distance", r["destination_snap"])

    def test_coincident_zero_remains_review(self):
        r = route(distance_meters=0, duration_seconds=0)
        r["destination_snap"] = deepcopy(r["source_snap"])
        before = deepcopy(r)
        self.assertEqual(classify(r)["quality_status"], "REVIEW_REQUIRED")
        self.assertEqual(r, before)

    def test_provider_error_not_accepted(self):
        self.assertEqual(classify(route(status="PROVIDER_NO_ROUTE"))["quality_status"], "PROVIDER_ERROR")

    def test_ambiguous_quality_not_commute_failure(self):
        destinations = [SimpleNamespace(id="d1", max_commute_minutes=1)]
        self.assertEqual(pair_state({"d1": {"quality_status": "REVIEW_REQUIRED", "duration_seconds": 999}}, destinations)["status"], "REVIEW_REQUIRED")

    def test_no_route_not_neutral_score(self):
        self.assertEqual(pair_state({}, [SimpleNamespace(id="d1", max_commute_minutes=None)])["status"], "REVIEW_REQUIRED")

    def test_limits_use_unrounded_seconds(self):
        ds = [SimpleNamespace(id="d1", max_commute_minutes=10)]
        self.assertEqual(pair_state({"d1": {"quality_status": "ACCEPTED", "duration_seconds": 600}}, ds)["status"], "COMMUTE_FEASIBLE")
        self.assertEqual(pair_state({"d1": {"quality_status": "ACCEPTED", "duration_seconds": 600.001}}, ds)["status"], "COMMUTE_VIOLATION")

    def test_known_violation_retained_beside_uncertainty(self):
        ds = [SimpleNamespace(id="d1", max_commute_minutes=1), SimpleNamespace(id="d2", max_commute_minutes=None)]
        state = pair_state({"d1": {"quality_status": "ACCEPTED", "duration_seconds": 600}}, ds)
        self.assertEqual(state["status"], "REVIEW_REQUIRED")
        self.assertEqual(state["known_violating_destinations"], ["d1"])


class AlgorithmTests(TestCase):
    def test_exact_production_pipeline_and_eight_methods(self):
        p, homes, request, index = inputs()
        part = service.filter_recommendation_candidates(homes, request)
        states, commute = feasibility(part, request, index)
        self.assertEqual({s["status"] for s in states.values()}, {"COMMUTE_FEASIBLE"})
        scored = service.score_destination_access(commute_response=commute, preferences=request)
        self.assertEqual(check_access(commute, scored, request)["checked_destination_cells"], 6)
        result = rank_development(p, homes, request, commute, scored)
        self.assertEqual(len(result["methods"]), 8)
        self.assertEqual(len(result["methods"]["ORS_HYBRID_v1"]), 3)
        self.assertTrue(all(result["checks"].values()))
        self.assertEqual(set(result["weights"]), {"location", "budget", "space", "amenities", "rent_fairness"})

    def test_uncertain_candidate_omitted_without_false_infeasibility(self):
        _, homes, request, index = inputs()
        index[("a", "d1")]["quality_status"] = "REVIEW_REQUIRED"
        states, commute = feasibility(service.filter_recommendation_candidates(homes, request), request, index)
        self.assertEqual(states["a"]["status"], "REVIEW_REQUIRED")
        self.assertEqual({c.id for c in commute.candidates}, {"b", "c"})

    def test_empty_pipeline_not_padded(self):
        p, homes, request, index = inputs()
        request = request.model_copy(update={"maximum_rent_bdt": 1})
        states, commute = feasibility(service.filter_recommendation_candidates(homes, request), request, index)
        self.assertFalse(states)
        scored = service.score_destination_access(commute_response=commute, preferences=request)
        result = rank_development(p, homes, request, commute, scored)
        self.assertTrue(all(not ids for ids in result["methods"].values()))

    def test_destination_weights_and_constant_normalization(self):
        _, homes, request, index = inputs()
        _, commute = feasibility(service.filter_recommendation_candidates(homes, request), request, index)
        scored = service.score_destination_access(commute_response=commute, preferences=request)
        self.assertEqual(scored.candidates[0].destination_access_score, round(5 / 6, 4))
        one = commute.model_copy(update={"candidates": commute.candidates[:1]})
        only = service.score_destination_access(commute_response=one, preferences=request)
        self.assertEqual(only.candidates[0].destination_access_score, 1)

    def test_all_destination_limits_required(self):
        _, homes, request, index = inputs()
        index[("a", "d2")]["duration_seconds"] = 1800.01
        states, _ = feasibility(service.filter_recommendation_candidates(homes, request), request, index)
        self.assertEqual(states["a"]["status"], "COMMUTE_VIOLATION")

    def test_deterministic_ties_and_order(self):
        p, homes, request, index = inputs()
        for r in index.values():
            r["duration_seconds"] = 600
        _, commute = feasibility(service.filter_recommendation_candidates(homes, request), request, index)
        scored = service.score_destination_access(commute_response=commute, preferences=request)
        a = rank_development(p, homes, request, commute, scored)
        b = rank_development(p, homes, request, commute, scored)
        self.assertEqual(a, b)
        self.assertEqual(a["methods"]["ORS_HYBRID_v1"], ["a", "b", "c"])

    def test_heldout_ranking_locked(self):
        with self.assertRaises(PermissionError):
            partition_gate({"partition": "final_held_out"}, "development_engineering")

    def test_unknown_execution_purpose_locked(self):
        with self.assertRaises(PermissionError):
            partition_gate({"partition": "development"}, "confirmatory_evaluation")


class LineageTests(TestCase):
    def test_complete_independent_route_replay(self):
        with patch("socket.socket.connect", side_effect=AssertionError("Network forbidden")):
            index, report = independently_verify()
        self.assertEqual(len(index), 30000)
        self.assertEqual(report["physical_keys"], 30000)
        self.assertEqual(report["new_api_requests"], 0)
        self.assertEqual(report["stage_cells"]["smoke"], 4)

    def test_checksum_corruption_rejected(self):
        with TemporaryDirectory() as temp:
            directory = Path(temp)
            (directory / "value.json").write_text("{}")
            (directory / "checksums.json").write_text(json.dumps({"value.json": "wrong"}))
            with self.assertRaises(ValueError):
                verify_manifest(directory)

    def test_original_annotation_identity(self):
        pool = read_json(SOURCE / "annotation_pool.json")
        self.assertEqual(len(pool), 4800)
        self.assertEqual(len({p["pair_id"] for p in pool}), 4800)
        self.assertTrue(all("rating" not in p and "label" not in p for p in pool))

    def test_family_partitions_disjoint(self):
        profiles = read_json(SOURCE / "tenant_profiles.json")
        families = {}
        for p in profiles:
            families.setdefault(p["family"], set()).add(p["partition"])
        self.assertTrue(all(len(partitions) == 1 for partitions in families.values()))

    def test_blinded_export_has_no_scores_or_methods(self):
        from .run import draft_export
        p, homes, request, index = inputs()
        for r in index.values():
            r["physical_key"] = "software-test-key"
        out = draft_export({}, p, homes[0], index)
        text = json.dumps(out)
        self.assertTrue(all(word not in text for word in ("final_suitability_score", "property_similarity_score", "normalized_destination_score", "ORS_HYBRID", "rating")))
