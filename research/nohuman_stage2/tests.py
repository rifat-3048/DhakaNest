"""Focused Stage2 regressions; malformed-input findings are not hidden as passes."""

from copy import deepcopy
from unittest import TestCase
from threadpoolctl import threadpool_limits
from research.ors_integration.tests import inputs
from research.benchmark.common import request_schema
from . import engine as e
from .rules import hard_cases, soft_cases


def prepared():
    p, homes, request, index = inputs()
    result = e.prepare(p, homes, index, {p["id"]}, request.model_dump(mode="json"))
    return p, homes, request, index, result


class Stage2Tests(TestCase):
    def test_held_out_and_unknown_ids_prohibited(self):
        with self.assertRaises(PermissionError):
            e.gate({"id":"h", "partition":"final_held_out"}, {"h"})
        with self.assertRaises(PermissionError):
            e.gate({"id":"d", "partition":"development"}, {"other"})

    def test_independent_rule_cases_report_all_failures(self):
        report = hard_cases()
        self.assertGreater(report["total"], 40)
        self.assertEqual(report["total"], report["passed"] + report["failed"])
        self.assertEqual(report["failed"], len([r for r in report["cases"] if not r["passed"]]))
        self.assertTrue(all(r["fixture_type"] == "SOFTWARE_TEST_ONLY" for r in report["cases"]))
        # This asserts accounting, not that production passes the stricter oracle.

    def test_soft_guard_cases_pass(self):
        self.assertEqual(soft_cases()["failed"], 0)

    def test_same_candidate_set_for_matched_control(self):
        with threadpool_limits(limits=1):
            _,_,_,_,p = prepared()
            full, control = e.evaluate(p,"HYBRID_V4"), e.evaluate(p,"KNN_MATCHED_SHORTLIST")
        self.assertEqual(set(full["ids"]),set(control["ids"]))

    def test_all_baselines_eligible_deterministic(self):
        with threadpool_limits(limits=1):
            _,_,_,_,p = prepared()
            eligible = {c.id for c in p["scored"].candidates}
            for method in e.METHODS:
                a,b=e.evaluate(p,method),e.evaluate(p,method)
                self.assertEqual(a,b)
                self.assertTrue(set(a["ids"])<=eligible)
                self.assertEqual(len(a["ids"]),min(10,len(eligible)))

    def test_scalar_and_final_WSM_checks(self):
        with threadpool_limits(limits=1):
            _,_,_,_,p=prepared()
            audit=e.validate_wsm(p)
        self.assertEqual(audit["checked"],3)
        self.assertTrue(audit["travel_spending_rank_invariant"])
        self.assertAlmostEqual(sum(audit["normalized_weights"].values()),1)

    def test_ablations_renormalize_and_preserve_shortlist(self):
        with threadpool_limits(limits=1):
            _,_,_,_,p=prepared()
            rows=e.ablations(p)
            chosen=set(e.evaluate(p,"KNN_MATCHED_SHORTLIST")["ids"])
        for k,v in rows.items():
            if k.startswith("CONTROLLED_DROP_"):
                self.assertEqual(set(v["ids"]),chosen)
                self.assertAlmostEqual(sum(v["weights"].values()),1)
                self.assertEqual(sum(x==0 for x in v["weights"].values()),1)

    def test_structural_ablation_does_not_modify_vectors_or_raw_homes(self):
        with threadpool_limits(limits=1):
            _, homes,_,_,p=prepared()
            before=deepcopy(homes)
            result=e.structural_mask(p)
        self.assertEqual(homes,before)
        self.assertEqual(len(result["ids"]),3)

    def test_perturbations_do_not_mutate_original_request(self):
        p,_,_,_,_=prepared()
        before=deepcopy(p)
        rows=e.perturbations(p)
        self.assertEqual(p,before)
        self.assertGreater(len(rows),6)
        for _,r,_ in rows:
            request_schema().model_validate(r)

    def test_top10_overlap_not_called_relevance(self):
        result=e.changed({"ids":["a","b"],"scores":{}},{"ids":["b","c"],"scores":{}})
        self.assertAlmostEqual(result["top10_jaccard"],1/3)
        self.assertFalse(result["same_members"])
        self.assertIn("not relevance",result["interpretation"])

    def test_empty_candidate_results_not_padded(self):
        p, homes, request,index,_=prepared()
        raw=request.model_dump(mode="json")
        raw["maximum_rent_bdt"]=1
        raw["minimum_rent_bdt"]=None
        with threadpool_limits(limits=1):
            r=e.prepare(p,homes,index,{p["id"]},raw)
            for m in e.METHODS:
                self.assertEqual(e.evaluate(r,m)["ids"],[])

    def test_budget_and_preferred_size_eligibility_semantics(self):
        p,homes,req,index,current=prepared()
        raw=req.model_dump(mode="json")
        raw["preferred_area_sqft"]=raw["preferred_area_sqft"]*1.05
        new=e.prepare(p,homes,index,{p["id"]},raw)
        self.assertEqual(set(current["states"]),set(new["states"]))
