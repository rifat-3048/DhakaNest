"""Offline quality, ellipsoid-distance, sample and split-protection regressions."""

from copy import deepcopy
import math
from types import SimpleNamespace
from unittest import TestCase

from .geodesic import inverse, short_line_ode, A, E2
from .policies import classify, SCENARIOS, POLICY_SPECIFICATION
from .workload import select_profiles, development_pool
from research.ors_integration.quality import pair_state
from research.ors_integration.tests import route, inputs


def scenario(name):
    return next(s for s in SCENARIOS if s["id"] == name)


def geometry(source=10., destination=.04):
    return {"source": {"derived_coordinate_to_snap_m": source}, "destination": {"derived_coordinate_to_snap_m": destination}}


class GeodesicTests(TestCase):
    def test_analytic_equator_degree(self):
        self.assertAlmostEqual(inverse({"latitude": 0., "longitude": 0.}, {"latitude": 0., "longitude": 1.}), math.pi * A / 180, places=5)

    def test_meridian_independent_quadrature(self):
        from scipy.integrate import quad
        expected = quad(lambda p: A * (1 - E2) / (1 - E2 * math.sin(p) ** 2) ** 1.5, 0, math.pi / 180, epsabs=1e-8)[0]
        self.assertAlmostEqual(inverse({"latitude": 0., "longitude": 0.}, {"latitude": 1., "longitude": 0.}), expected, places=5)

    def test_same_point_zero(self):
        p = {"latitude": 23.8, "longitude": 90.4}
        self.assertEqual(inverse(p, p), 0)

    def test_symmetric(self):
        p, q = {"latitude": 23.8, "longitude": 90.4}, {"latitude": 23.8008, "longitude": 90.4015}
        self.assertAlmostEqual(inverse(p, q), inverse(q, p), places=6)

    def test_dhaka_independent_ode(self):
        for p, q in (({"latitude": 23.7655571, "longitude": 90.3643427}, {"latitude": 23.765557, "longitude": 90.364343}),
                     ({"latitude": 23.8, "longitude": 90.4}, {"latitude": 23.8014, "longitude": 90.4015})):
            self.assertLess(abs(inverse(p, q) - short_line_ode(p, q)), .001)

    def test_antipodal_fails_no_spherical_fallback(self):
        with self.assertRaises(ValueError):
            inverse({"latitude": 0., "longitude": 0.}, {"latitude": 0., "longitude": 180.})

    def test_invalid_coordinates(self):
        for latitude in (True, float("nan"), 91.):
            with self.assertRaises(ValueError):
                inverse({"latitude": latitude, "longitude": 90.4}, {"latitude": 23., "longitude": 90.})

    def test_independent_check_domain_guard(self):
        with self.assertRaises(ValueError):
            short_line_ode({"latitude": 0., "longitude": 0.}, {"latitude": 1., "longitude": 0.})


class PolicyTests(TestCase):
    def test_no_policy_approved(self):
        self.assertFalse(POLICY_SPECIFICATION["approved"])
        self.assertEqual(len(SCENARIOS), 6)

    def test_A_retains_missing(self):
        r = route()
        del r["destination_snap"]["snapped_distance"]
        self.assertEqual(classify(r, geometry(), scenario("A_CONSERVATIVE"), True)["quality_status"], "REVIEW_REQUIRED")

    def test_B_caveat_not_fabricated_provider_value(self):
        r = route()
        del r["destination_snap"]["snapped_distance"]
        before = deepcopy(r)
        result = classify(r, geometry(), scenario("B_METADATA_AWARE"), True)
        self.assertEqual(result["quality_status"], "ACCEPTED_WITH_CAVEAT")
        self.assertIn("destination_derived_separation_not_provider_offset", result["caveats"])
        self.assertEqual(r, before)
        self.assertNotIn("snapped_distance", r["destination_snap"])

    def test_failed_calibration_blocks_missing_resolution(self):
        r = route()
        del r["destination_snap"]["snapped_distance"]
        self.assertEqual(classify(r, geometry(), scenario("B_METADATA_AWARE"), False)["quality_status"], "REVIEW_REQUIRED")

    def test_derived_guard_not_threshold_loophole(self):
        r = route()
        del r["destination_snap"]["snapped_distance"]
        self.assertEqual(classify(r, geometry(destination=149.1), scenario("B_METADATA_AWARE"), True)["quality_status"], "REVIEW_REQUIRED")

    def test_threshold_exact_boundary(self):
        r = route()
        r["source_snap"]["snapped_distance"] = 150.
        self.assertEqual(classify(r, geometry(), scenario("B_METADATA_AWARE"), True)["quality_status"], "ACCEPTED")
        r["source_snap"]["snapped_distance"] = 150.0001
        self.assertEqual(classify(r, geometry(), scenario("B_METADATA_AWARE"), True)["quality_status"], "REVIEW_REQUIRED")

    def test_long_offset_not_automatically_accepted(self):
        r = route()
        r["source_snap"]["snapped_distance"] = 203.
        self.assertEqual(classify(r, geometry(), scenario("B_METADATA_AWARE"), True)["quality_status"], "REVIEW_REQUIRED")
        self.assertEqual(classify(r, geometry(), scenario("C_RELAXED_250"), True)["quality_status"], "ACCEPTED")

    def test_zero_requires_coincident_endpoints_in_Z(self):
        r = route(distance_meters=0., duration_seconds=0.)
        self.assertEqual(classify(r, geometry(), scenario("Z_MODELED_ZERO"), True)["quality_status"], "REVIEW_REQUIRED")
        r["destination_snap"]["location"] = r["source_snap"]["location"][:]
        self.assertEqual(classify(r, geometry(), scenario("Z_MODELED_ZERO"), True)["quality_status"], "ACCEPTED_WITH_CAVEAT")
        self.assertEqual(classify(r, geometry(), scenario("B_METADATA_AWARE"), True)["quality_status"], "REVIEW_REQUIRED")

    def test_zero_raw_not_changed(self):
        r = route(distance_meters=0., duration_seconds=0.)
        before = deepcopy(r)
        for s in SCENARIOS:
            classify(r, geometry(), s, True)
        self.assertEqual(r, before)

    def test_unknown_is_not_infeasible(self):
        self.assertEqual(pair_state({"d": {"quality_status": "REVIEW_REQUIRED", "duration_seconds": 10000}},
            [SimpleNamespace(id="d", max_commute_minutes=1)])["status"], "REVIEW_REQUIRED")

    def test_provider_error_remains_error(self):
        self.assertEqual(classify(route(status="API_ERROR"), geometry(), scenario("B_METADATA_AWARE"), True)["quality_status"], "PROVIDER_ERROR")


class WorkloadTests(TestCase):
    def test_balanced_input_only_deterministic(self):
        p = [{"id": f"{part}-{family}-{i}", "partition": part, "family": family} for part in ("development", "final_held_out") for family in ("one", "two") for i in range(20)]
        a, b = select_profiles(p), select_profiles(list(reversed(p)))
        self.assertEqual(a, b)
        self.assertTrue(all(len(ids) == 2 for families in a.values() for ids in families.values()))

    def test_no_cross_partition_reassignment(self):
        p = [{"id": "dev", "partition": "development", "family": "one"}, {"id": "held", "partition": "final_held_out", "family": "two"}]
        s = select_profiles(p)
        self.assertEqual(s["development"]["one"], ["dev"])
        self.assertEqual(s["final_held_out"]["two"], ["held"])

    def test_nomination_union_not_arbitrarily_capped(self):
        p, _, _, _ = inputs()
        nominations = {"first": [f"id-{i}" for i in range(10)], "second": [f"id-{i}" for i in range(8, 18)]}
        result = {"methods": nominations, "all_survivor_location_scores": {f"id-{i}": .5 for i in range(24)}}
        pool = development_pool(p, result, [], {})
        self.assertTrue(set(nominations["first"]) | set(nominations["second"]) <= set(pool))
        self.assertEqual(len(pool), 22)

    def test_no_fake_labels(self):
        from .run import compare
        before = {"all_survivor_location_scores": {"a": .5}, "methods": {"x": ["a"]}}
        result = compare(before, before)
        self.assertNotIn("ndcg", result)
        self.assertNotIn("precision", result)
        self.assertTrue(result["methods"]["x"]["top10_same_order"])
