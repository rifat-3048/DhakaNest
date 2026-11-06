"""Phase 4A synthetic fixtures only: never human ratings or held-out evaluation."""

from copy import deepcopy
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from . import adapter as a
from .adapter import preferences, dwelling, eligibility, score, rank
from .annotation import export, merge, assert_blind, empty_responses, order_for_assessor, validate_responses, consensus
from .metrics import ranking, retention, ordinal_alpha, holm, paired_family_summary
from .prepare import select_pilot, seals, SPEC
from .resources import Monitor
from research.benchmark.common import ROOT, read, write_once, digest, backend
from research.routing.windows_native.integrity import verify_inputs, sha
from research.routing.windows_native.safety import memory


def profile():
    return {"id": "synthetic-fixture-profile", "partition": "development", "family": "fixture", "source_type": "synthetic_fixture",
        "preferred_micro_area": "Pallabi", "preferred_broad_area": "Mirpur",
        "request": {"minimum_rent_bdt": None, "maximum_rent_bdt": 10000, "over_budget_percent": 0,
        "property_types": ["apartment"], "minimum_bedrooms": 2, "minimum_bathrooms": 1,
        "preferred_area_sqft": 1000, "minimum_area_sqft": None, "maximum_area_sqft": None,
        "furnishing_statuses": [], "desired_move_in_date": "2026-12-01", "household_size": 3,
        "must_have_amenities": ["Lift"], "nice_to_have_amenities": ["Parking"],
        "priorities": {"location": 5, "budget": 4, "space": 3, "amenities": 2, "rent_fairness": 1},
        "important_destinations": [{"id": "not-used", "latitude": 23.8, "longitude": 90.4}]}}


def home(i=0, **changes):
    row = {"id": f"fixture-{i:03}", "asking_rent_bdt": 4000 + i * 100, "property_type": "apartment",
        "bedrooms": 2, "bathrooms": 1, "area_sqft": 1000, "furnishing_status": "unfurnished",
        "amenities": ["Lift", "Parking"], "available_from": "2026-10-01", "status": "approved", "is_available": True,
        "rent_assessment": {"difference_percent": 0}, "broad_area": "Mirpur", "model_micro_area": "Pallabi",
        "latitude": 23.8, "longitude": 90.4}
    return dict(row, **changes)


def pair(p=None, h=None):
    p, h = p or profile(), h or home()
    return {"pair_id": "pair-" + digest([p["id"], h["id"]])[:24], "profile_id": p["id"], "listing_id": h["id"],
            "sampling_sources": ["TEST_ONLY_NOT_A_LABEL"]}


def responses(labels=(0, 1, 2)):
    return [{"pair_id": "synthetic-fixture-pair", "assessor_id": f"assessor-fixture-{i}", "rating": v,
             "cannot_judge": False, "rationale": "SYNTHETIC TEST RESPONSE, NOT A HUMAN JUDGMENT",
             "missing_information": "", "submitted_at": "2026-01-01T00:00:00+00:00",
             "rubric_version": "NR_dwelling_rubric_v1", "source_type": "synthetic_fixture"} for i, v in enumerate(labels)]


class AdapterTests(unittest.TestCase):
    def test_score_exact_four_criterion_formula(self):
        s = score(dwelling(home()), preferences(profile()))
        expected = (4 * 0.6 + 3 + 2 + 1) / 10
        self.assertAlmostEqual(s["score"], expected)
        self.assertEqual(set(s["weights"]), set(a.CRITERIA))
        self.assertAlmostEqual(sum(s["weights"].values()), 1)

    def test_underlying_functions_reused(self):
        with patch.object(a.wsm, "calculate_budget_score", wraps=a.wsm.calculate_budget_score) as mock:
            score(dwelling(home()), preferences(profile()))
            mock.assert_called_once_with(asking_rent_bdt=4000.0, maximum_rent_bdt=10000.0)

    def test_rent_fairness_both_sides_unchanged(self):
        for difference in (-15, 15):
            self.assertEqual(score(dwelling(home(rent_assessment={"difference_percent": difference})), preferences(profile()))["components"]["rent_fairness"], 0.5)

    def test_no_route_object_or_route_call(self):
        p = profile()
        p["request"]["important_destinations"] = "deliberately invalid and ignored"
        p["request"]["priorities"]["location"] = "ignored"
        rows = [home(i, latitude=None, longitude=None, commutes="must never read") for i in range(15)]
        result = rank(p, rows, "NR_HYBRID_v1")
        self.assertEqual(len(result["ranked_ids"]), 10)
        self.assertNotIn("location", next(iter(result["scores_internal_only"].values()))["weights"])

    def test_route_changes_do_not_change_rank_or_score(self):
        p, rows = profile(), [home(i) for i in range(15)]
        before = rank(p, rows, "NR_HYBRID_v1")
        p["request"]["important_destinations"] = []
        for r in rows:
            r.update(latitude=999, longitude=-999, travel_cost=999999)
        self.assertEqual(before, rank(p, rows, "NR_HYBRID_v1"))

    def test_invalid_priorities_rejected(self):
        for v in (0, 6, True, 1.5):
            p = profile(); p["request"]["priorities"]["budget"] = v
            with self.assertRaises(ValueError): preferences(p)

    def test_missing_values_rejected(self):
        for field in ("asking_rent_bdt", "area_sqft", "rent_assessment", "available_from"):
            h = home(); h.pop(field)
            with self.assertRaises((KeyError, ValueError)): dwelling(h)

    def test_nonfinite_data_rejected(self):
        for h in (home(asking_rent_bdt=math.nan), home(area_sqft=math.inf), home(rent_assessment={"difference_percent": math.nan})):
            with self.assertRaises(ValueError): dwelling(h)

    def test_bounds_and_canonical_values_rejected(self):
        p = profile(); p["request"].update(minimum_area_sqft=2000, maximum_area_sqft=1000)
        with self.assertRaises(ValueError): preferences(p)
        p = profile(); p["request"]["property_types"] = ["villa"]
        with self.assertRaises(ValueError): preferences(p)

    def test_hard_rule_boundaries(self):
        prefs = preferences(profile())
        expected = [(home(asking_rent_bdt=10000), None), (home(asking_rent_bdt=10001), "budget"),
                    (home(bedrooms=1), "bedrooms"), (home(property_type="house"), "property_type"),
                    (home(amenities=[]), "must_have_amenities"), (home(is_available=False), "base"),
                    (home(available_from="2027-01-01"), "move_in")]
        for h, reason in expected: self.assertEqual(eligibility(dwelling(h), prefs), reason)

    def test_flexibility_does_not_change_budget_score(self):
        p = profile(); p["request"]["over_budget_percent"] = 10
        prefs, h = preferences(p), dwelling(home(asking_rent_bdt=11000))
        self.assertIsNone(eligibility(h, prefs))
        self.assertEqual(score(h, prefs)["components"]["budget"], 0)

    def test_household_size_not_a_filter(self):
        p = profile(); p["request"]["household_size"] = 50
        self.assertIsNone(eligibility(dwelling(home()), preferences(p)))

    def test_research_rules_match_production_tenant_filters(self):
        p = profile()
        rows = [home(), home(1, asking_rent_bdt=12000), home(2, bedrooms=1), home(3, furnishing_status="furnished"), home(4, amenities=[])]
        original = backend().filter_recommendation_candidates(rows, preferences(p))
        expected = {h["id"] for h in rows if eligibility(dwelling(h), preferences(p)) is None}
        self.assertEqual({h.id for h in original.candidates}, expected)

    def test_held_out_ranking_fails_closed(self):
        p = profile(); p["partition"] = "final_held_out"
        with self.assertRaises(PermissionError): rank(p, [home()], "NR_WSM_v1")

    def test_input_order_invariance_all_methods(self):
        rows = [home(i) for i in range(16)]
        for method in a.METHODS:
            self.assertEqual(rank(profile(), rows, method), rank(profile(), rows[::-1], method))

    def test_deterministic_knn_ties_by_id(self):
        rows = [home(i, asking_rent_bdt=4000) for i in range(15)]
        self.assertEqual(rank(profile(), rows, "NR_KNN_v1")["ranked_ids"], [home(i)["id"] for i in range(10)])

    def test_wsm_baseline_not_forced_through_knn(self):
        rows = [home(i, asking_rent_bdt=9000) for i in range(15)]
        rows[-1]["asking_rent_bdt"] = 1000
        knn = rank(profile(), rows, "NR_KNN_v1")
        wsm = rank(profile(), rows, "NR_WSM_v1")
        self.assertNotIn(rows[-1]["id"], knn["ranked_ids"])
        self.assertEqual(wsm["ranked_ids"][0], rows[-1]["id"])
        self.assertEqual(len(wsm["eligible_ids"]), 15)

    def test_knn_and_hybrid_same_selected_membership(self):
        rows = [home(i) for i in range(20)]
        self.assertEqual(set(rank(profile(), rows, "NR_KNN_v1")["ranked_ids"]), set(rank(profile(), rows, "NR_HYBRID_v1")["ranked_ids"]))

    def test_controlled_pool_all_methods_share_eligibility(self):
        rows = [home(i) for i in range(20)]
        pool = {h["id"] for h in rows[2:15]}
        for method in a.METHODS:
            self.assertEqual(set(rank(profile(), rows, method, pool_ids=pool)["eligible_ids"]), pool)

    def test_random_trials_repeated_seed_not_favorable_selection(self):
        rows = [home(i) for i in range(20)]
        self.assertEqual(rank(profile(), rows, "NR_RANDOM_v1"), rank(profile(), rows, "NR_RANDOM_v1"))
        self.assertNotEqual(rank(profile(), rows, "NR_RANDOM_v1", trial=1)["ranked_ids"], rank(profile(), rows, "NR_RANDOM_v1")["ranked_ids"])

    def test_area_preferences_required_and_recency_missing(self):
        p = profile(); p.pop("preferred_micro_area")
        with self.assertRaises(ValueError): rank(p, [home()], "NR_AREA_FIRST_v1")
        self.assertEqual(rank(profile(), [home(1), home()], "NR_FILTER_v1")["ranked_ids"], [home()["id"], home(1)["id"]])

    def test_criterion_ablation_renormalizes(self):
        s = score(dwelling(home()), preferences(profile()), omit=("rent_fairness",))
        self.assertEqual(s["weights"]["rent_fairness"], 0)
        self.assertAlmostEqual(s["weights"]["budget"], 4 / 9)
        with self.assertRaises(ValueError): score(dwelling(home()), preferences(profile()), omit=("location",))

    def test_unknown_methods_and_duplicates_fail(self):
        with self.assertRaises(ValueError): rank(profile(), [home()], "B_FULL")
        with self.assertRaises(ValueError): rank(profile(), [home(), home()], "NR_KNN_v1")


class AnnotationTests(unittest.TestCase):
    def test_export_is_blind_and_retains_identity(self):
        rows = export([pair()], [profile()], [home()])
        assert_blind(rows)
        self.assertEqual(rows[0]["listing_id"], home()["id"])
        self.assertNotIn("priorities", rows[0]["dwelling_requirements"])
        self.assertNotIn("rent_assessment", rows[0]["dwelling"])

    def test_deep_leak_rejected(self):
        with self.assertRaises(ValueError): assert_blind({"a": [{"latitude": 1}]})

    def test_nominations_deduplicate_without_ground_truth(self):
        p = pair(); n = {"profile_id": p["profile_id"], "listing_id": p["listing_id"]}
        self.assertEqual(merge([p], [n, n]), [p])
        self.assertNotIn("rating", merge([], [n])[0])

    def test_duplicate_starting_pairs_rejected(self):
        with self.assertRaises(ValueError): merge([pair(), pair()], [])

    def test_order_is_repeatable(self):
        rows = [{"pair_id": str(i)} for i in range(20)]
        self.assertEqual(order_for_assessor(rows, "a"), order_for_assessor(rows[::-1], "a"))
        self.assertNotEqual(order_for_assessor(rows, "a"), order_for_assessor(rows, "b"))

    def test_empty_template_is_not_a_label(self):
        rows = empty_responses(export([pair()], [profile()], [home()]))
        self.assertEqual(len(rows), 3)
        self.assertTrue(all(r["rating"] is None and r["assessor_id"] is None for r in rows))
        with self.assertRaises(ValueError): validate_responses(rows, {pair()["pair_id"]})

    def test_synthetic_response_workflow(self):
        rows = responses((2, 2, 3))
        self.assertEqual(validate_responses(rows, {rows[0]["pair_id"]})["valid_rated_pairs_at_least_three"], 1)
        self.assertEqual(consensus(rows)[rows[0]["pair_id"]]["median"], 2)
        self.assertFalse(consensus(rows)[rows[0]["pair_id"]]["needs_adjudication"])

    def test_response_is_explicitly_not_human(self):
        rows = responses(); rows[0]["source_type"] = "human"
        with self.assertRaises(ValueError): validate_responses(rows, {rows[0]["pair_id"]})

    def test_duplicate_assessor_rejected(self):
        rows = responses(); rows[1]["assessor_id"] = rows[0]["assessor_id"]
        with self.assertRaises(ValueError): validate_responses(rows, {rows[0]["pair_id"]})

    def test_unknown_pair_or_fields_rejected(self):
        with self.assertRaises(ValueError): validate_responses(responses(), {"other"})
        rows = responses(); rows[0]["score"] = 1
        with self.assertRaises(ValueError): validate_responses(rows, {rows[0]["pair_id"]})

    def test_cannot_judge_not_zero(self):
        rows = responses(); rows[0].update(cannot_judge=True, rating=None, missing_information="Synthetic fixture missing fact")
        self.assertEqual(validate_responses(rows, {rows[0]["pair_id"]})["cannot_judge"], 1)
        self.assertIsNone(consensus(rows)[rows[0]["pair_id"]]["median"])

    def test_invalid_label_boolean_rationale_timestamp(self):
        for changes in ({"rating": True}, {"rating": 4}, {"rationale": ""}, {"submitted_at": "2026-01-01"}):
            rows = responses(); rows[0].update(changes)
            with self.assertRaises(ValueError): validate_responses(rows, {rows[0]["pair_id"]})

    def test_adjudication_retains_originals(self):
        rows = responses((0, 2, 3)); original = deepcopy(rows)
        self.assertTrue(consensus(rows)[rows[0]["pair_id"]]["needs_adjudication"])
        self.assertEqual(rows, original)

    def test_noninteger_median_requires_adjudication(self):
        rows = responses((1, 1, 2, 2))
        self.assertTrue(consensus(rows)[rows[0]["pair_id"]]["needs_adjudication"])


class MetricTests(unittest.TestCase):
    def test_ndcg_perfect_at_both_cutoffs(self):
        for k in (5, 10): self.assertEqual(ranking(["a", "b"], {"a": 3, "b": 1}, ["a", "b"], k)["ndcg"], 1)

    def test_ndcg_hand_calculation(self):
        value = ranking(["b", "a"], {"a": 3, "b": 1}, ["a", "b"])["ndcg"]
        self.assertAlmostEqual(value, (1 + 7 / math.log2(3)) / (7 + 1 / math.log2(3)))

    def test_precision_fixed_k_and_shortfall(self):
        for k in (5, 10): self.assertEqual(ranking(["a"], {"a": 3}, ["a"], k)["precision"], 1 / k)

    def test_unjudged_not_irrelevant(self):
        result = ranking(["a"], {"a": 3}, ["a", "b"])
        self.assertIsNone(result["ndcg"])
        self.assertIsNone(result["precision"])
        self.assertEqual(result["judgment_coverage"], 0.5)

    def test_unjudged_returned_count(self):
        self.assertEqual(ranking(["a"], {}, ["a"])["unjudged_returned"], 1)

    def test_empty_result_zero_gain_with_relevant_universe(self):
        r = ranking([], {"a": 3}, ["a"])
        self.assertEqual(r["ndcg"], 0)
        self.assertTrue(r["empty_result"])

    def test_zero_relevant_is_undefined_not_perfect(self):
        r = ranking(["a"], {"a": 0}, ["a"])
        self.assertIsNone(r["ndcg"])
        self.assertTrue(r["zero_relevant"])

    def test_duplicate_ranks_and_invalid_labels_rejected(self):
        with self.assertRaises(ValueError): ranking(["a", "a"], {"a": 3}, ["a"])
        with self.assertRaises(ValueError): ranking(["a"], {"a": True}, ["a"])

    def test_retention_and_empty_denominator(self):
        self.assertEqual(retention(["a"], ["a", "b"], ["a", "b"])["relevant_retention"], 0.5)
        self.assertIsNone(retention([], [], [])["selection_fraction"])

    def test_alpha_perfect_with_variation(self):
        self.assertEqual(ordinal_alpha([[0, 0, 0], [3, 3, 3]])["alpha"], 1)

    def test_alpha_ordinal_hand_example(self):
        self.assertAlmostEqual(ordinal_alpha([[0, 1], [1, 2]])["alpha"], 0.25)

    def test_alpha_missing_singletons_and_no_variation(self):
        self.assertIsNone(ordinal_alpha([[1, 1], [1]])["alpha"])
        self.assertEqual(ordinal_alpha([[0, 1], [1, 2], [3, None]])["alpha"], 0.25)

    def test_holm_hand_example(self):
        self.assertEqual(holm({"a": 0.01, "b": 0.04, "c": 0.03}), {"a": 0.03, "c": 0.06, "b": 0.06})

    def test_family_dependence_not_naive_profile_bootstrap(self):
        rows = [{"profile_id": str(i), "family": f, "difference": v} for i, (f, v) in enumerate((("A", 1), ("A", 3), ("B", 4)))]
        r = paired_family_summary(rows, resamples=100)
        self.assertEqual(r["family_balanced_difference"], 3)
        self.assertAlmostEqual(r["profile_macro_difference"], 8 / 3)
        self.assertEqual(r, paired_family_summary(rows[::-1], resamples=100))
        self.assertIsNone(r["p_value"])


class IntegrityTests(unittest.TestCase):
    def test_historical_benchmarks_and_route_keys_unchanged(self):
        self.assertGreater(len(seals()), 60)
        self.assertEqual(verify_inputs()["physical_routes"], 30000)

    def test_pilot_development_only_selection_repeatable(self):
        rows = read(ROOT / "research/datasets/benchmark_v1_1/tenant_profiles.json")
        first, second = select_pilot(rows), select_pilot(rows[::-1])
        self.assertEqual(first, second)
        self.assertEqual(len(first), 6)
        self.assertTrue(all(p["partition"] == "development" for p in first))

    def test_draft_protocols_no_approval_and_metric_consistency(self):
        for p in SPEC.glob("*.json"):
            self.assertIn("DRAFT", read(p)["status"])
        self.assertEqual(read(SPEC / "metrics.json")["single_primary"], "NDCG@10")
        self.assertFalse(read(SPEC / "amendment.json")["approval"]["supervisor_approved"])

    def test_repeatable_bytes_and_exclusive_checkpoints(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "research") as temp:
            p = Path(temp) / "test_only.json"
            write_once(p, {"source_type": "synthetic_fixture", "payload": [1, 2]})
            before = sha(p)
            self.assertEqual(before, sha(p))
            with self.assertRaises(FileExistsError): write_once(p, {})

    def test_resource_guard_fails_closed(self):
        with patch("research.noncommute.resources.memory", return_value={"available_bytes": 1, "working_bytes": 1, "peak_working_bytes": 1}):
            with self.assertRaises(MemoryError): Monitor().check()


def tearDownModule():
    print("PHASE4A_TEST_MEMORY=" + json.dumps(memory(), sort_keys=True))


if __name__ == "__main__":
    unittest.main(verbosity=2)
