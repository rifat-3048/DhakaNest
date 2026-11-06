"""Budget arithmetic, truthful gates, scope separation and manuscript regressions."""

from copy import deepcopy
from pathlib import Path
from string import Template
from unittest import TestCase

from .workload import option, build_options
from .run import validate_spec, workload_table, citations, HERE
from research.routing.windows_native.integrity import read_json
from research.ors_qc_resolution.workload import select_profiles


class WorkloadTests(TestCase):
    def test_exact_development_and_unknown_heldout(self):
        result = option("test", ["d"], ["h"], {"d": 12})
        self.assertEqual(result["development_pairs_exact"], 12)
        self.assertEqual(result["development_base_judgments_exact"], 36)
        self.assertIsNone(result["held_out_pairs_exact"])
        self.assertIsNone(result["total_pairs_exact"])
        self.assertEqual(result["total_pairs_upper_bound"], 98)
        self.assertEqual(result["base_judgments_upper_bound"], 294)

    def test_20_profile_known_development_workload(self):
        result = option("B", ["d"], [f"h{i}" for i in range(14)], {"d": 318})
        self.assertEqual(result["base_judgments_upper_bound"], 4566)
        self.assertEqual(result["planning_repeat_judgments_at_bound"], 229)
        self.assertEqual(result["planning_extra_adjudicator_decisions_at_bound"], 153)
        self.assertEqual(result["all_decisions_planning_budget_at_bound"], 4948)

    def test_hours_explicit_assumptions(self):
        result = option("B", ["d"], [f"h{i}" for i in range(14)], {"d": 318})
        self.assertEqual(result["aggregate_person_hours_at_bound_by_minutes_per_initial_or_repeat"]["2"], 178.58)
        self.assertIn("Unmeasured", result["time_assumptions"])
        self.assertIsNone(result["actual_overhead"])

    def test_no_padding_empty_development_pool(self):
        result = option("empty", ["d"], ["h"], {"d": 0})
        self.assertEqual(result["development_pairs_exact"], 0)
        self.assertEqual(result["development_base_judgments_exact"], 0)

    def test_profile_sampling_uses_input_only(self):
        profiles = [{"id": f"{p}-{f}-{i}", "partition": p, "family": f} for p in ("development", "final_held_out") for f in ("a", "b") for i in range(20)]
        a, b = select_profiles(profiles, 2), select_profiles(profiles, 1)
        counts = {p["id"]: 10 for p in profiles if p["partition"] == "development"}
        options = build_options(profiles, a, b, counts)
        self.assertEqual(options[0]["development_pairs_exact"], 400)
        self.assertEqual(options[1]["development_pairs_exact"], 40)
        self.assertEqual(options[2]["development_pairs_exact"], 20)
        self.assertTrue(all(o["held_out_ranks_executed"] == 0 for o in options))

    def test_counts_not_confused_with_measured_full_pool(self):
        result = option("A", ["d"], ["h"], {"d": 5})
        self.assertIn("NOT covered", result["full_original_panel_caveat"])
        self.assertFalse(result["power_demonstrated"])
        self.assertIn("unknown", result["total_pairs_expression"])


class SpecificationTests(TestCase):
    def setUp(self):
        self.spec = read_json(HERE / "prospective_specification.json")

    def test_draft_is_valid(self):
        validate_spec(self.spec)

    def test_approval_cannot_be_enabled(self):
        for key in ("approved", "collection_enabled", "held_out_ranking_execution_enabled"):
            changed = deepcopy(self.spec)
            changed[key] = True
            with self.assertRaises(ValueError):
                validate_spec(changed)

    def test_computed_human_metrics_rejected(self):
        self.spec["metrics"]["not_computed_now"] = False
        with self.assertRaises(ValueError):
            validate_spec(self.spec)

    def test_family_amendment_explicit(self):
        self.assertIn("PROPOSED amendment", self.spec["statistics"]["proposed_primary_estimand"])
        self.assertIn("Seven held-out families", self.spec["statistics"]["dependence"])
        self.assertFalse(self.spec["statistics"]["execution_enabled"])

    def test_NR_distinction_and_control_limitations(self):
        self.assertIn("NR_FOUR_CRITERION", self.spec["separate_variant"])
        self.assertIn("EXACT production KNN shortlist", self.spec["comparators"]["matched_shortlist_reranking"])
        self.assertIn("not the original 1000-trial", self.spec["comparators"]["random"])

    def test_citations_registry_binding(self):
        refs, provenance = citations()
        self.assertEqual({p["id"] for p in provenance["references"]}, {"P14", "P25", "P27"})
        self.assertIn("10.1145/2939672.2939785", refs)

    def test_templates_keep_pending_human_results(self):
        source = (HERE / "manuscript.template.md").read_text()
        paper = Template(source).substitute(workload_table="WORKLOAD", policy_table="QC", references="REFERENCES")
        self.assertIn("PENDING", paper)
        self.assertIn("No labels", paper)
        self.assertNotIn("$workload_table", paper)
        self.assertIn("not equivalent", paper)

    def test_handoff_order_and_ethics(self):
        source = (HERE / "HANDOFF.template.md").read_text()
        self.assertIn("12. Archive", source)
        self.assertIn("consent", source)
        self.assertIn("No ethics identifiers", source)
        self.assertIn("separate explicit held-out", source)
