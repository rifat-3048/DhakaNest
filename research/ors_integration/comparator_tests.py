"""Regression for comparator ID ties versus full-reference input-order ties."""

from copy import deepcopy
from unittest import TestCase

from research.ors_integration.tests import inputs
from research.ors_integration.adapter import feasibility, service, rank_development
from research.ors_integration.comparator_revision import comparator_ids, correct_result


class ComparatorRevisionTests(TestCase):
    def test_exact_ties_use_ids_even_with_reversed_input(self):
        _, homes, request, _ = inputs()
        ids, _ = comparator_ids(list(reversed(homes)), request)
        self.assertEqual(ids, ["a", "b", "c"])

    def test_empty_candidates_not_padded(self):
        _, _, request, _ = inputs()
        self.assertEqual(comparator_ids([], request), ([], {}))

    def test_full_reference_not_modified(self):
        p, homes, request, index = inputs()
        homes.reverse()
        for row in index.values():
            row["duration_seconds"] = 600
        _, commute = feasibility(service.filter_recommendation_candidates(homes, request), request, index)
        scored = service.score_destination_access(commute_response=commute, preferences=request)
        old = rank_development(p, homes, request, commute, scored)
        before = deepcopy(old)
        new = correct_result(old, homes, request)
        self.assertEqual(old, before)
        self.assertEqual(new["methods"]["ORS_HYBRID_v1"], ["c", "b", "a"])
        self.assertEqual(new["methods"]["ORS_KNN_ONLY_v1"], ["a", "b", "c"])
        self.assertEqual(new["full_ranked_top10"], old["full_ranked_top10"])

    def test_nonknn_comparators_unchanged(self):
        p, homes, request, index = inputs()
        _, commute = feasibility(service.filter_recommendation_candidates(homes, request), request, index)
        scored = service.score_destination_access(commute_response=commute, preferences=request)
        old = rank_development(p, homes, request, commute, scored)
        new = correct_result(old, homes, request)
        for method in old["methods"]:
            if method != "ORS_KNN_ONLY_v1":
                self.assertEqual(old["methods"][method], new["methods"][method])
