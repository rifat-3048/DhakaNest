"""Audit classification, no-human boundaries and historical metric consistency."""

from copy import deepcopy
from unittest import TestCase

from research.routing.windows_native.integrity import read_json
from .audit import question_matrix, CATEGORIES
from .xgboost_audit import metrics, audit_frozen_test
from .run import HERE, claim_matrix


class QuestionAuditTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = question_matrix()
        cls.by_id = {r["audit_id"]: r for r in cls.rows}

    def test_all_original_and_amended_locators_covered(self):
        self.assertEqual(len(self.rows), 27)
        self.assertEqual(len(self.by_id), 27)
        self.assertTrue(all(r["classification"] in CATEGORIES for r in self.rows))
        self.assertTrue({"RQ1", "RQ2", "RQ3", "RQ4", "RQ5", "RQ6", "H1", "H2", "H3", "H4A", "H4B", "H4C", "H5", "H6"} <= set(self.by_id))

    def test_relevance_hypotheses_not_renamed_computational_success(self):
        for identifier in ("H1", "H2", "H3", "H4A", "H4B", "H4C", "NR_RQ1::embedded_hypothesis", "ORS_RQ1::embedded_hypothesis"):
            self.assertEqual(self.by_id[identifier]["classification"], "HUMAN_EVIDENCE_REQUIRED")
            self.assertFalse(self.by_id[identifier]["original_hypothesis_satisfied"])

    def test_H5_chance_reference_not_completed_by_overlap(self):
        self.assertEqual(self.by_id["H5"]["classification"], "COMPUTATIONALLY_TESTABLE")
        self.assertIn("NOT satisfied", self.by_id["H5"]["valid_computational_work"])

    def test_H6_not_completed_by_aggregate_error(self):
        self.assertEqual(self.by_id["H6"]["classification"], "COMPUTATIONALLY_TESTABLE")
        self.assertIn("EXTERNAL_GROUND_TRUTH_REQUIRED", self.by_id["H6"]["additional_conditions"])

    def test_only_bounded_ORS_QC_is_complete(self):
        done = [r["audit_id"] for r in self.rows if r["classification"] == "COMPLETED_WITH_VALID_EVIDENCE"]
        self.assertEqual(done, ["ORS_RQ4"])

    def test_exact_original_null_retained(self):
        self.assertIn("mean paired NDCG@10", self.by_id["H1"]["original_intended_claim"])
        self.assertIn("no positive", self.by_id["H1"]["original_intended_claim"])


class MetricAuditTests(TestCase):
    def test_toy_predictive_metric_arithmetic(self):
        result = metrics([10., 20., 30.], [12., 18., 30.])
        self.assertAlmostEqual(result["mae_bdt"], 4 / 3)
        self.assertAlmostEqual(result["rmse_bdt"], (8 / 3) ** .5)
        self.assertAlmostEqual(result["r2"], .96)
        self.assertAlmostEqual(result["mape_percent"], 10.)

    def test_invalid_targets_or_constant_R2_rejected(self):
        for truth, predicted in (([], []), ([0., 1.], [1., 1.]), ([1., 1.], [2., 2.]), ([1., 2.], [float("nan"), 2.])):
            with self.assertRaises(ValueError):
                metrics(truth, predicted)

    def test_frozen_independent_target_replay(self):
        result = audit_frozen_test()
        self.assertEqual(result["records"], 2291)
        self.assertAlmostEqual(result["metrics_recomputed_from_frozen_predictions"]["mae_bdt"], 3193.6925590871465, places=6)
        self.assertFalse(result["model_loaded"])
        self.assertFalse(result["new_inference"])
        self.assertFalse(result["candidate_is_production_refit"])
        self.assertFalse(result["subgroup_analysis_executed"])


class ProtocolBoundaryTests(TestCase):
    def test_no_unlock_or_final_documents(self):
        spec = read_json(HERE / "protocol.json")
        self.assertFalse(spec["approved"])
        self.assertFalse(spec["held_out_ranking_execution_enabled"])
        self.assertFalse(spec["human_collection_enabled"])
        self.assertFalse(spec["final_two_documents_generated"])

    def test_no_annotation_cap_on_computational_scope(self):
        spec = read_json(HERE / "protocol.json")
        self.assertEqual(spec["inputs"]["profiles"], 200)
        self.assertIn("all 200", spec["scope_recommendation"])
        self.assertEqual(spec["capacity"]["numeric_threads"], 1)

    def test_no_fabricated_labels_or_coordinate_substitution(self):
        spec = read_json(HERE / "protocol.json")
        self.assertIn("NOT permitted", spec["experiment_parameters_to_freeze_before_heldout"]["coordinate_perturbation"])
        self.assertTrue(any("NDCG" in x for x in spec["metrics_not_valid_without_judgments"]))

    def test_claims_require_sources_and_reject_relevance_proxy(self):
        claims = claim_matrix()
        self.assertEqual(len(claims["claims"]), 12)
        self.assertTrue(all(len(c["source_sha256"]) == 64 for c in claims["claims"]))
        self.assertFalse(claims["hypothesis_success_from_computational_proxy"])
        self.assertIn("Proven user satisfaction", claims["explicitly_excluded"])

    def test_final_documents_deferred_explicitly(self):
        text = (HERE / "DECISIONS_AND_NEXT_STAGE.md").read_text()
        self.assertIn("NOT either final", text)
        self.assertIn("separate authorization", text)
