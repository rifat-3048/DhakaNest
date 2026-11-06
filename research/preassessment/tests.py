"""Reference fixtures and integrity tests; no invented empirical human data."""

from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from research.benchmark.common import ROOT, RESEARCH, read, digest
from research.noncommute import adapter
from research.noncommute.tests import profile, home, responses
from research.noncommute.annotation import export
from research.noncommute.metrics import ranking, ordinal_alpha, holm
from research.noncommute.pilot_review.verify import verify_phase4a
from research.routing.windows_native.integrity import sha
from research.routing.windows_native.safety import memory
from .methods import rank, jaccard
from .statistics import family_inference
from .storage import Checkpoints
from .annotation_workflow import crypt, AuditHistory, consent_active, withdrawn_copy, present_profile, decode_presentations
from .evaluate import approval_gate, labels_and_agreement, evaluate_profile, aggregate
from .experiments import rule_cases


class IntegrityTests(unittest.TestCase):
    def test_previous_packages_match_seals(self):
        self.assertEqual(verify_phase4a()["status"], "PASS_NO_MATERIAL_DISCREPANCY")
        p = RESEARCH / "results/phase_4a1_review_v1"
        self.assertTrue(all(sha(p / n) == h for n, h in read(p / "evidence_checksums.json").items()))
        self.assertTrue(all(sha(ROOT / n) == h for n, h in read(p / "source_checksums.json").items()))

    def test_freeze_preserves_draft_and_single_primary(self):
        f = read(Path(__file__).with_name("freeze_proposal.json"))
        self.assertFalse(f["collection_enabled"])
        self.assertFalse(f["supervisor_approved"])
        self.assertEqual(f["single_primary"], "NDCG@10")


class MethodTests(unittest.TestCase):
    def test_all_six_methods_match_frozen_adapter_on_development_fixture(self):
        rows = [home(i) for i in range(20)]
        for method in adapter.METHODS:
            before = adapter.rank(profile(), rows, method)
            after = rank(profile(), rows, method)
            self.assertEqual(before["ranked_ids"], after["ranked_ids"])
            self.assertEqual(before["eligible_ids"], after["eligible_ids"])
            self.assertEqual(before["scores_internal_only"], after["scores_INTERNAL"])

    def test_explicit_heldout_preparation_never_relabels_partition(self):
        p = profile(); p["partition"] = "final_held_out"
        with self.assertRaises(PermissionError): rank(p, [home()], "NR_HYBRID_v1")
        r = rank(p, [home()], "NR_HYBRID_v1", purpose="nomination_preparation")
        self.assertEqual(r["partition"], "final_held_out")
        self.assertFalse(r["human_effectiveness_computed"])
        with self.assertRaises(PermissionError): adapter.rank(p, [home()], "NR_HYBRID_v1")

    def test_heldout_parameter_tuning_blocked(self):
        p = profile(); p["partition"] = "final_held_out"
        with self.assertRaises(PermissionError): rank(p, [home()], "NR_HYBRID_v1", purpose="nomination_preparation", k=15)

    def test_empty_and_deterministic_ties(self):
        rows = [home(i, asking_rent_bdt=4000) for i in range(20)]
        for m in adapter.METHODS:
            self.assertEqual(rank(profile(), [], m)["ranked_ids"], [])
            self.assertEqual(rank(profile(), rows, m), rank(profile(), rows[::-1], m))

    def test_missing_and_bool_numbers_fail(self):
        for h in (home(asking_rent_bdt=True), {k: v for k, v in home().items() if k != "area_sqft"}):
            with self.assertRaises((ValueError, KeyError)): rank(profile(), [h], "NR_WSM_v1")

    def test_no_route_dependence_and_no_filter_baseline_shortlist(self):
        p = profile(); p["request"]["important_destinations"] = "unused"
        rows = [home(i, latitude=None, longitude=None) for i in range(20)]
        self.assertEqual(len(rank(p, rows, "NR_WSM_v1")["eligible_ids"]), 20)
        self.assertEqual(len(rank(p, rows, "NR_KNN_v1")["ranked_ids"]), 10)

    def test_ablation_and_pool_scope(self):
        rows = [home(i) for i in range(20)]
        a = rank(profile(), rows, "NR_HYBRID_v1")
        b = rank(profile(), rows, "NR_HYBRID_v1", omit=("rent_fairness",))
        self.assertEqual(set(a["ranked_ids"]), set(b["ranked_ids"]))
        self.assertTrue(all(s["weights"]["rent_fairness"] == 0 for s in b["scores_INTERNAL"].values()))
        subset = set(a["ranked_ids"][:5])
        self.assertEqual(set(rank(profile(), rows, "NR_WSM_v1", pool_ids=subset)["eligible_ids"]), subset)


class ExperimentTests(unittest.TestCase):
    def test_independent_contract_cases(self):
        r = rule_cases()
        self.assertEqual(r["passed"], r["total"], r)
        self.assertGreaterEqual(r["total"], 30)

    def test_overlap_not_effectiveness(self):
        self.assertEqual(jaccard([1, 2], [2, 3]), 1 / 3)
        self.assertEqual(jaccard([], []), 1)

    def test_bound_checkpoint_resume_and_corruption(self):
        with tempfile.TemporaryDirectory() as d:
            cache = Checkpoints(d, {"version": 1})
            value = {"source_type": "synthetic_fixture", "a": [1, 2]}
            cache.put("profile", value)
            again = Checkpoints(d, {"version": 1})
            self.assertEqual(again.get("profile"), value)
            self.assertEqual(again.put("profile", value), value)
            with self.assertRaises(ValueError): Checkpoints(d, {"version": 2})
            with self.assertRaises(ValueError): again.put("profile", {"changed": True})
            path = cache.path("profile")
            value = read(path); value["payload"] = {}
            path.write_text(json.dumps(value))  # Disposable corruption fixture only.
            with self.assertRaises(ValueError): again.get("profile")

    def test_partial_checkpoint_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            cache = Checkpoints(d, {"version": 1})
            cache.path("profile").with_suffix(".part").write_text("interrupted fixture")
            with self.assertRaises(ValueError): cache.get("profile")


class AnnotationTests(unittest.TestCase):
    def registry(self, pair, ids):
        return {"assessors": {i: {"status": "active", "adult": True, "independent": True, "consent_reference": "SYNTHETIC_FIXTURE_NOT_CONSENT",
            "assigned_pairs": [pair], "conflicted_pairs": []} for i in ids}}

    def test_windows_dpapi_no_plaintext_fallback(self):
        text = b"SYNTHETIC SOFTWARE PRIVATE FIXTURE"
        cipher = crypt(text)
        self.assertNotIn(text, cipher)
        self.assertEqual(crypt(cipher, decrypt=True), text)

    def test_encrypted_history_resume_withdrawal_and_conflicting_revision(self):
        with tempfile.TemporaryDirectory() as d:
            store = AuditHistory(d)
            event = store.append("consent", {"source_type": "synthetic_fixture"}, "fixture-1")
            self.assertEqual(AuditHistory(d).append("consent", {"source_type": "synthetic_fixture"}, "fixture-1"), event)
            with self.assertRaises(ValueError): store.append("consent", {"different": True}, "fixture-1")
            store.append("withdrawal", {"source_type": "synthetic_fixture"}, "fixture-2")
            self.assertEqual(len(AuditHistory(d).events), 2)

    def test_consent_withdrawal_removes_access(self):
        reg = self.registry("fixture-pair", ["assessor-fixture"])
        self.assertTrue(consent_active(reg, "assessor-fixture", "fixture-pair"))
        self.assertFalse(consent_active(withdrawn_copy(reg, "assessor-fixture"), "assessor-fixture", "fixture-pair"))
        self.assertFalse(consent_active(reg, "assessor-fixture", "unassigned"))

    def test_missing_and_cannot_judge_not_zero(self):
        rows = responses((1, 2, 2))
        reg = self.registry(rows[0]["pair_id"], [r["assessor_id"] for r in rows])
        rows[0].update(rating=None, cannot_judge=True, missing_information="Synthetic fixture missing attribute")
        labels, qc = labels_and_agreement(rows, {rows[0]["pair_id"]}, reg, [], fixture=True)
        self.assertFalse(labels)
        self.assertEqual(len(qc["pending_pairs"]), 1)

    def test_conflict_needs_independent_blinded_adjudication(self):
        rows = responses((0, 2, 3)); pair = rows[0]["pair_id"]
        reg = self.registry(pair, [r["assessor_id"] for r in rows] + ["assessor-senior-fixture"])
        labels, qc = labels_and_agreement(rows, {pair}, reg, [], fixture=True)
        self.assertFalse(labels)
        decisions = [{"pair_id": pair, "label": 2, "reviewer_id": "assessor-senior-fixture", "blinded": True, "rationale": "SYNTHETIC FIXTURE"}]
        labels, qc2 = labels_and_agreement(rows, {pair}, reg, decisions, fixture=True)
        self.assertEqual(labels[pair], 2)
        self.assertEqual(qc["pre_adjudication_agreement"], qc2["pre_adjudication_agreement"])

    def test_main_presentation_blinding_repeats_and_independent_orders(self):
        records = [{"pair_id": f"fixture-{i}", "profile_id": "fixture-profile", "listing_id": str(i), "dwelling": {"rent": 10}} for i in range(24)]
        public, mapping = present_profile(records, "NONPARTICIPANT_FIXTURE")
        self.assertEqual(len(public), 25)
        self.assertEqual(sum(m["repeat"] for m in mapping), 1)
        self.assertTrue(all("pair_id" not in r for r in public))
        self.assertEqual((public, mapping), present_profile(records[::-1], "NONPARTICIPANT_FIXTURE"))

    def test_duplicate_submission_and_repeats(self):
        row = responses((2,))[0]
        mapping = [{"presentation_id": "first", "pair_id": row["pair_id"], "repeat": False}, {"presentation_id": "repeat", "pair_id": row["pair_id"], "repeat": True}]
        reg = self.registry(row["pair_id"], [row["assessor_id"]])
        r = {k: v for k, v in row.items() if k != "pair_id"}
        rows = [dict(r, presentation_id="first"), dict(r, presentation_id="repeat")]
        a, b = decode_presentations(rows, mapping, reg, source_type="synthetic_fixture")
        self.assertEqual((len(a), len(b)), (1, 1))
        with self.assertRaises(ValueError): decode_presentations(rows + rows, mapping, reg, source_type="synthetic_fixture")


class EvaluationTests(unittest.TestCase):
    def test_perfect_reversed_equal_and_empty(self):
        labels = {"a": 3, "b": 1}
        self.assertEqual(ranking(["a", "b"], labels, list(labels))["ndcg"], 1)
        self.assertLess(ranking(["b", "a"], labels, list(labels))["ndcg"], 1)
        self.assertEqual(ranking(["b", "a"], {"a": 2, "b": 2}, ["a", "b"])["ndcg"], 1)
        self.assertEqual(ranking([], labels, list(labels))["ndcg"], 0)

    def test_incomplete_and_zero_relevance(self):
        self.assertIsNone(ranking(["a"], {}, ["a"])["ndcg"])
        self.assertIsNone(ranking(["a"], {"a": 0}, ["a"])["ndcg"])

    def test_agreement_known_reference_fixture(self):
        self.assertAlmostEqual(ordinal_alpha([[0, 1], [1, 2]])["alpha"], .25)
        self.assertIsNone(ordinal_alpha([[1, 1]])["alpha"])

    def test_exact_family_permutation_and_holm_reference(self):
        rows = [{"profile_id": str(i), "family": str(i), "difference": 1} for i in range(3)]
        r = family_inference(rows, resamples=100)
        self.assertEqual(r["exact_permutations"], 8)
        self.assertEqual(r["two_sided_family_permutation_p"], .25)
        self.assertEqual(r, family_inference(rows[::-1], resamples=100))
        self.assertEqual(holm({"a": .01, "b": .04, "c": .03}), {"a": .03, "c": .06, "b": .06})

    def test_family_clustering_not_profile_pseudoreplication(self):
        rows = [{"profile_id": str(i), "family": str(i // 20), "difference": 1} for i in range(140)]
        r = family_inference(rows, resamples=100)
        self.assertEqual(r["families"], 7)
        self.assertEqual(r["exact_permutations"], 128)

    def test_future_cli_rejects_draft_or_mismatched_approval(self):
        for v in ({}, {"status": "DRAFT"}, {"status": "APPROVED_FOR_HUMAN_ANALYSIS", "bundle_sha256": "wrong"}):
            with self.assertRaises(PermissionError): approval_gate(v, "fixture-hash")

    def test_complete_fixture_profile_and_aggregate_pipeline(self):
        bundle = {"profile_id": "fixture", "eligible_pool_ids": ["a", "b"], "listing_to_pair": {"a": "pa", "b": "pb"},
                  "controlled_rankings_INTERNAL": {m: ["a", "b"] for m in ("NR_RANDOM_v1", "NR_FILTER_v1", "NR_KNN_v1", "NR_WSM_v1", "NR_HYBRID_v1", "NR_AREA_FIRST_v1", "NR_NO_RENT_FAIRNESS_v1", "NR_NO_AMENITIES_v1")}}
        metrics = evaluate_profile(bundle, {"pa": 3, "pb": 1}, random_trials=2)
        frozen = read(Path(__file__).with_name("freeze_proposal.json"))
        rows = [{"profile_id": str(i), "family": str(i), "metrics": metrics} for i in range(3)]
        result = aggregate(rows, frozen)
        self.assertEqual(result["profile_macro"]["NR_HYBRID_v1"]["10"]["ndcg"], 1)
        self.assertEqual(result["paired_statistics"]["primary"]["NR_KNN_v1"]["holm_adjusted_p"], 1)


def tearDownModule():
    print("PREHUMAN_TEST_MEMORY=" + json.dumps(memory(), sort_keys=True))


if __name__ == "__main__":
    unittest.main(verbosity=2)
