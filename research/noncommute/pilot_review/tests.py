"""Small-pilot software fixtures; never real assessor judgments."""

from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from research.noncommute.annotation import assert_blind
from research.routing.windows_native.safety import memory
from .sampling import POLICY, select_small, minimum_cover, SamplingConflict, schedule
from .verify import verify_phase4a, load_sources, SOURCE
from .quality import empty_presentation_responses, fixture_qc
from .documents import checklist, ADDENDUM


class SmallPilotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = load_sources()
        cls.small, cls.evidence = select_small(*cls.sources)

    def test_phase4a_matches_report_and_hashes(self):
        self.assertEqual(verify_phase4a()["status"], "PASS_NO_MATERIAL_DISCREPANCY")

    def test_exact_48_unique_pairs_six_by_eight(self):
        from collections import Counter
        self.assertEqual(len(self.small), 48)
        self.assertEqual(len({r["pair_id"] for r in self.small}), 48)
        self.assertEqual(sorted(Counter(r["profile_id"] for r in self.small).values()), [8] * 6)

    def test_original_records_preserved_byte_canonical_identity(self):
        original = {r["pair_id"]: r for r in self.sources[0]}
        self.assertTrue(all(r == original[r["pair_id"]] for r in self.small))
        self.assertEqual(len(original), 397)

    def test_selection_invariant_to_source_order(self):
        shuffled = [list(reversed(s)) for s in self.sources]
        self.assertEqual((self.small, self.evidence), select_small(*shuffled))

    def test_no_scores_ranks_or_new_recommender_execution(self):
        sources = deepcopy(self.sources)
        for c in sources[4]:
            c["ranked_ids"].reverse()
            c["scores_internal_only"] = "never inspect this"
            c["similarities_internal_only"] = "never inspect this"
        with patch("research.noncommute.adapter.rank", side_effect=AssertionError("Do not rerank")):
            self.assertEqual((self.small, self.evidence), select_small(*sources))

    def test_all_six_methods_represented_per_profile(self):
        self.assertTrue(all(all(p["method_membership_counts"].values()) for p in self.evidence["profiles"]))

    def test_two_conflicts_and_six_eligible_are_not_labels(self):
        for p in self.evidence["profiles"]:
            self.assertEqual(p["mandatory_conflict_examples"], 2)
            self.assertEqual(p["eligible_examples"], 6)
        self.assertEqual(self.evidence["coverage_of_human_relevance_grades"], "UNKNOWN_NO_JUDGMENTS")
        self.assertTrue(all("rating" not in r for r in self.small))

    def test_all_three_development_families_and_no_heldout(self):
        profiles = {r["id"]: r for r in self.sources[2]}
        ids = {r["profile_id"] for r in self.small}
        self.assertEqual(len({profiles[i]["family"] for i in ids}), 3)
        self.assertTrue(all(profiles[i]["partition"] == "development" for i in ids))

    def test_heldout_source_profile_rejected(self):
        sources = deepcopy(self.sources)
        pid = self.small[0]["profile_id"]
        next(p for p in sources[2] if p["id"] == pid)["partition"] = "final_held_out"
        with self.assertRaises(SamplingConflict): select_small(*sources)

    def test_missing_method_evidence_fails(self):
        sources = list(self.sources); sources[4] = sources[4][1:]
        with self.assertRaises(SamplingConflict): select_small(*sources)

    def test_source_pair_count_is_not_silently_changed(self):
        sources = list(self.sources); sources[0] = sources[0][:-1]
        with self.assertRaises(SamplingConflict): select_small(*sources)

    def test_minimum_cover_exact_optimization(self):
        methods = tuple("abcdef")
        memberships = {"one": set("abc"), "two": set("def"), "three": set("ad"), "four": set("be"), "five": set("cf")}
        self.assertEqual(set(minimum_cover(memberships, methods)), {"one", "two"})
        with self.assertRaises(SamplingConflict): minimum_cover({"one": set("abc")}, methods)

    def test_exports_have_no_algorithm_fields(self):
        public, _ = schedule(self.small, "PREVIEW_NOT_A_PERSON")
        assert_blind(self.small)
        assert_blind(public)
        self.assertTrue(all(not {"pair_id", "profile_id", "listing_id", "is_repeat_INTERNAL"} & set(r) for r in public))

    def test_six_spaced_repeats_not_new_independent_pairs(self):
        public, mapping = schedule(self.small, "PREVIEW_NOT_A_PERSON")
        self.assertEqual(len(public), 54)
        self.assertEqual(len({r["presentation_id"] for r in public}), 54)
        self.assertEqual(sum(r["is_repeat_INTERNAL"] for r in mapping), 6)
        self.assertTrue(all(r["position_INTERNAL"] - r["first_position_INTERNAL"] - 1 >= 12 for r in mapping if r["is_repeat_INTERNAL"]))

    def test_order_repeatability_and_different_preview_keys(self):
        self.assertEqual(schedule(self.small, "A"), schedule(self.small[::-1], "A"))
        self.assertNotEqual(schedule(self.small, "A")[0], schedule(self.small, "B")[0])

    def test_162_slots_are_empty_not_people_or_labels(self):
        public, _ = schedule(self.small, "PREVIEW_NOT_A_PERSON")
        rows = empty_presentation_responses(public)
        self.assertEqual(len(rows), 162)
        self.assertTrue(all(r["rating"] is None and r["assessor_id"] is None and r["source_type"] == "EMPTY_TEMPLATE_NOT_A_JUDGMENT" for r in rows))

    def test_checklist_is_unsigned_and_unapproved(self):
        value = checklist()
        self.assertFalse(value["supervisor_approved"])
        self.assertFalse(value["collection_authorized"])
        self.assertTrue(all(r["decision"] == "PENDING" and r["reviewer"] is None for r in value["items"]))

    def test_qc_addendum_covers_missingness_repeats_and_boundaries(self):
        for phrase in ("cannot-judge", "BEFORE adjudication", "flexibility", "Household size", "Duplicate submissions", "Concealed repeat"):
            self.assertIn(phrase, ADDENDUM)


class FixtureQCTests(unittest.TestCase):
    def setUp(self):
        self.mapping = [{"presentation_id": "fixture-original", "pair_id": "pair-software-fixture", "is_repeat_INTERNAL": False},
                        {"presentation_id": "fixture-repeat", "pair_id": "pair-software-fixture", "is_repeat_INTERNAL": True}]
        def row(p, rating):
            return {"presentation_id": p, "assessor_id": "assessor-software-fixture", "rating": rating,
                    "cannot_judge": False, "rationale": "Synthetic software test; not a human response", "missing_information": "",
                    "submitted_at": "2026-01-01T00:00:00+00:00", "source_type": "synthetic_fixture", "rubric_version": "NR_dwelling_rubric_v1"}
        self.rows = [row("fixture-original", 1), row("fixture-repeat", 2)]

    def test_repeats_are_not_independent_ratings(self):
        r = fixture_qc(self.rows, self.mapping, ["assessor-software-fixture"])
        self.assertEqual(r["initial_independent_responses"], 1)
        self.assertEqual(r["repeat_responses_excluded_from_agreement"], 1)
        self.assertEqual(r["repeat_absolute_differences"], [1])

    def test_duplicate_submissions_rejected(self):
        with self.assertRaises(ValueError): fixture_qc(self.rows + self.rows, self.mapping, ["assessor-software-fixture"])

    def test_missing_response_remains_missing(self):
        r = fixture_qc(self.rows[:1], self.mapping, ["assessor-software-fixture"])
        self.assertEqual(r["missing_presentation_responses"], 1)

    def test_cannot_judge_is_not_zero_or_consistency_failure(self):
        self.rows[1].update(rating=None, cannot_judge=True, missing_information="Synthetic missing field")
        r = fixture_qc(self.rows, self.mapping, ["assessor-software-fixture"])
        self.assertEqual(r["repeat_incomparable"], 1)
        self.assertEqual(r["repeat_absolute_differences"], [])

    def test_real_human_or_empty_records_rejected(self):
        for value in ("human", "EMPTY_TEMPLATE_NOT_A_JUDGMENT"):
            rows = deepcopy(self.rows); rows[0]["source_type"] = value
            with self.assertRaises(PermissionError): fixture_qc(rows, self.mapping, ["assessor-software-fixture"])


def tearDownModule():
    print("PHASE4A1_TEST_MEMORY=" + json.dumps(memory(), sort_keys=True))


if __name__ == "__main__":
    unittest.main(verbosity=2)
