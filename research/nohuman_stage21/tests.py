"""Stage2.1 raw validity, independent filter oracle and fail-closed gate tests."""

from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from research.benchmark.common import digest
from research.ors_integration.verify import SOURCE
from research.routing.windows_native.integrity import ROOT, read_json, sha
from . import contract as c
from .adapter import prepare
from .checks import reproduce, valid_filter_cases
from .gate import authorize

MODEL = ROOT / "backend/app/ml/artifacts/dhakanest_xgboost_v1/metadata/production_manifest.json"


class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.homes = read_json(SOURCE / "properties.json")
        cls.profiles = read_json(SOURCE / "tenant_profiles.json")
        cls.anchors = read_json(SOURCE / "destinations.json")
        cls.splits = read_json(SOURCE / "profile_splits.json")
        cls.model = sha(MODEL)

    def setUp(self):
        self.home = deepcopy(self.homes[0])
        self.profile = deepcopy(next(p for p in self.profiles if p["partition"] == "development"))

    def reject_number(self, field, value):
        self.home[field] = value
        with self.assertRaises(c.ContractError):
            c.property_record(self.home)

    def test_zero_rent(self): self.reject_number("asking_rent_bdt", 0)
    def test_negative_rent(self): self.reject_number("asking_rent_bdt", -1)
    def test_missing_rent(self):
        del self.home["asking_rent_bdt"]
        with self.assertRaises(c.ContractError): c.property_record(self.home)
    def test_nonfinite_rent(self):
        for v in (float("nan"), float("inf"), -float("inf")):
            with self.subTest(value=v): self.reject_number("asking_rent_bdt", v)
    def test_zero_area(self): self.reject_number("area_sqft", 0)
    def test_negative_area(self): self.reject_number("area_sqft", -1)
    def test_missing_area(self):
        del self.home["area_sqft"]
        with self.assertRaises(c.ContractError): c.property_record(self.home)
    def test_nonfinite_area(self):
        for v in (float("nan"), float("inf"), -float("inf")):
            with self.subTest(value=v): self.reject_number("area_sqft", v)
    def test_numeric_types(self):
        for key in ("asking_rent_bdt", "area_sqft", "bedrooms", "bathrooms"):
            for v in (True, "10000", None, [], {}):
                with self.subTest(field=key, value=v):
                    home = deepcopy(self.homes[0]); home[key] = v
                    with self.assertRaises(c.ContractError): c.property_record(home)
    def test_integer_rooms(self): self.reject_number("bedrooms", 1.5)
    def test_documented_maxima(self):
        for key, value in (("area_sqft", 20001), ("asking_rent_bdt", 10000001), ("bedrooms", 21), ("bathrooms", 21)):
            self.home = deepcopy(self.homes[0])
            with self.subTest(field=key): self.reject_number(key, value)
    def test_positive_boundary(self):
        self.home.update(area_sqft=.000001, asking_rent_bdt=.000001, bedrooms=1, bathrooms=1)
        self.assertIs(c.property_record(self.home), self.home)
    def test_malformed_identifiers(self):
        for value in (None, "", " ", "x\ny", " leading", 12, True, []):
            self.home["id"] = value
            with self.subTest(value=value), self.assertRaises(c.ContractError): c.property_record(self.home)
    def test_duplicate_listing_identifiers(self):
        with self.assertRaises(c.ContractError): c.unique([self.home, deepcopy(self.home)], "homes")
    def test_invalid_coordinates(self):
        for key, value in (("latitude", 91), ("longitude", 181), ("latitude", True), ("longitude", "90.4"), ("latitude", float("nan")), ("latitude", 90.4), ("latitude", None)):
            home = deepcopy(self.homes[0]); home[key] = value
            with self.subTest(key=key, value=value), self.assertRaises(c.ContractError): c.property_record(home)
    def test_canonical_fields(self):
        for key, value in (("property_type", "flat"), ("furnishing_status", "semi furnished"), ("amenities", ["Lift", "Lift"]), ("amenities", ["invented"]), ("is_available", 1), ("available_from", "not-date")):
            home = deepcopy(self.homes[0]); home[key] = value
            with self.subTest(key=key), self.assertRaises(c.ContractError): c.property_record(home)
    def test_invalid_destination(self):
        anchors = c.anchors_valid(self.anchors)
        for key in ("id", "latitude", "longitude", "destination", "preference"):
            raw = deepcopy(self.profile["request"]); del raw["important_destinations"][0][key]
            with self.subTest(key=key), self.assertRaises(c.ContractError): c.tenant_request(raw, anchors)
    def test_missing_destinations(self):
        for value in (None, [], {}, "home"):
            raw = deepcopy(self.profile["request"]); raw["important_destinations"] = value
            with self.subTest(value=value), self.assertRaises(c.ContractError): c.tenant_request(raw, c.anchors_valid(self.anchors))
    def test_duplicate_destinations(self):
        raw = deepcopy(self.profile["request"]); raw["important_destinations"] = [raw["important_destinations"][0]] * 2
        with self.assertRaises(c.ContractError): c.tenant_request(raw, c.anchors_valid(self.anchors))
    def test_destination_reference(self):
        raw = deepcopy(self.profile["request"]); raw["important_destinations"][0]["latitude"] += .001
        with self.assertRaises(c.ContractError): c.tenant_request(raw, c.anchors_valid(self.anchors))
    def test_request_coercions_ranges(self):
        for key, value in (("over_budget_percent", True), ("minimum_bedrooms", 1.), ("maximum_rent_bdt", float("inf")), ("maximum_rent_bdt", "10000"), ("minimum_area_sqft", -1)):
            raw = deepcopy(self.profile["request"]); raw[key] = value
            with self.subTest(key=key), self.assertRaises(c.ContractError): c.tenant_request(raw, c.anchors_valid(self.anchors))
    def test_optional_fields_remain_absent(self):
        raw = deepcopy(self.profile["request"])
        for key in ("household_size", "minimum_rent_bdt", "minimum_area_sqft", "maximum_area_sqft", "desired_move_in_date", "furnishing_statuses", "nice_to_have_amenities", "must_have_amenities", "preferred_area_sqft"):
            raw.pop(key, None)
        before = digest(raw)
        self.assertIs(c.tenant_request(raw, c.anchors_valid(self.anchors)), raw)
        self.assertEqual(before, digest(raw))
    def test_assessment_integrity(self):
        for key in ("assessment_sha256", "input_snapshot_sha256", "model_manifest_sha256"):
            home = deepcopy(self.home); home["assessment_provenance"][key] = "0" * 64
            with self.subTest(key=key), self.assertRaises(c.ContractError): c.property_record(home, frozen=True, model_manifest_sha256=self.model)
    def test_stale_assessment(self):
        self.home["asking_rent_bdt"] += 1
        with self.assertRaises(c.ContractError): c.property_record(self.home, frozen=True, model_manifest_sha256=self.model)
    def test_all_frozen_records_and_preservation(self):
        before = digest([self.homes, self.profiles, self.anchors, self.splits])
        result = c.population(self.homes, self.profiles, self.anchors, self.splits, self.model)
        self.assertEqual(result["properties"], 2500)
        self.assertEqual(result["profiles"], 200)
        self.assertEqual(before, digest([self.homes, self.profiles, self.anchors, self.splits]))
    def test_original_five_unchanged(self):
        proof = reproduce()
        self.assertEqual(proof["original_suite"]["failed"], 5)
        self.assertEqual(proof["raw_contract_rejected"], 5)
    def test_independent_valid_filter_oracle(self):
        proof = valid_filter_cases()
        self.assertEqual(proof["total"], 27)
        self.assertEqual(proof["failed"], 0)
    def test_rejection_before_production(self):
        from research.ors_integration.adapter import service
        for field, value in (("asking_rent_bdt", 0), ("asking_rent_bdt", -1), ("area_sqft", None), ("area_sqft", -1), ("area_sqft", float("inf"))):
            home = deepcopy(self.home); home[field] = value
            kernel = Mock()
            with patch.object(service, "filter_recommendation_candidates") as predicate:
                with self.subTest(field=field, value=value), self.assertRaises(c.ContractError):
                    prepare(self.profile, [home], {}, set(self.splits["development"]), self.anchors, self.model, kernel=kernel)
                predicate.assert_not_called(); kernel.assert_not_called()
    def test_valid_adapter_preserves_objects(self):
        kernel = Mock(return_value="sentinel")
        routes = {(self.home["id"], d["id"]): {"quality_status": "REVIEW_REQUIRED", "distance_meters": 0., "duration_seconds": 0.}
                  for d in self.profile["request"]["important_destinations"]}
        result = prepare(self.profile, [self.home], routes, set(self.splits["development"]), self.anchors, self.model, kernel=kernel)
        self.assertEqual(result, "sentinel")
        self.assertIs(kernel.call_args.args[0], self.profile)
        self.assertIs(kernel.call_args.args[1][0], self.home)
    def test_route_reference_rejected_before_kernel(self):
        kernel = Mock()
        with self.assertRaises(c.ContractError):
            prepare(self.profile, [self.home], {}, set(self.splits["development"]), self.anchors, self.model, kernel=kernel)
        kernel.assert_not_called()
    def test_heldout_adapter_locked(self):
        p = next(p for p in self.profiles if p["partition"] == "final_held_out")
        kernel = Mock()
        with self.assertRaises(c.ContractError): prepare(p, [self.home], {}, set(self.splits["development"]), self.anchors, self.model, kernel=kernel)
        kernel.assert_not_called()
    def test_split_leakage(self):
        split = deepcopy(self.splits); split["final_held_out"].append(split["development"][0])
        with self.assertRaises(c.ContractError): c.population(self.homes, self.profiles, self.anchors, split, self.model)


class GateTests(unittest.TestCase):
    def test_not_technically_ready(self):
        with self.assertRaises(PermissionError): authorize({"technical_ready": False})

    def test_authorization_and_hash_binding(self):
        # These are TEST-ONLY approvals in a disposable folder, not research evidence.
        with TemporaryDirectory(dir=Path(__file__).parent) as temporary:
            root = Path(temporary)
            (root / "tests.json").write_text(json.dumps({"failed": 0, "executed": 1}))
            (root / "validation.json").write_text(json.dumps({"invalid_records": 0, "held_out_rankings": 0}))
            bundle = {"technical_ready": True, "root": str(root), "tests_path": "tests.json", "validation_path": "validation.json",
                      "evidence": {p.name: sha(p) for p in root.iterdir()},
                      **{key: "TEST_ONLY_HASH" for key in ("experiment_sha256", "policy_sha256", "contract_sha256", "split_sha256")}}
            record = {"user_authorized": True, "user_authorization_reference": "TEST_ONLY", "supervisor_approved": True,
                      "supervisor_approval_reference": "TEST_ONLY", "qc_policy": "B_METADATA_AWARE",
                      **{k: bundle[k] for k in ("experiment_sha256", "policy_sha256", "contract_sha256", "split_sha256")}}
            self.assertTrue(authorize(bundle, record))
            for key, value in (("user_authorized", False), ("supervisor_approved", False), ("experiment_sha256", "drift"), ("policy_sha256", "drift"), ("contract_sha256", "drift"), ("split_sha256", "drift"), ("qc_policy", "Z_MODELED_ZERO")):
                bad = {**record, key: value}
                with self.subTest(key=key), self.assertRaises(PermissionError): authorize(bundle, bad)
            with self.assertRaises(PermissionError): authorize(bundle)
            (root / "validation.json").write_text("{}")
            with self.assertRaises(PermissionError): authorize(bundle, record)


class OfflineHarnessTests(unittest.TestCase):
    def test_windows_internal_pair_and_asyncio(self):
        import asyncio
        import socket
        from .offline import offline
        async def fixture():
            return "OFFLINE_SOFTWARE_TEST"
        with offline():
            left, right = socket.socketpair()
            try:
                left.send(b"x")
                self.assertEqual(right.recv(1), b"x")
            finally:
                left.close(); right.close()
            self.assertEqual(asyncio.run(fixture()), "OFFLINE_SOFTWARE_TEST")

    def test_external_and_local_services_blocked(self):
        import socket
        from .offline import offline
        with offline(), socket.socket() as connection:
            for address in (("127.0.0.1", 27017), ("127.0.0.1", 8000), ("192.0.2.1", 443)):
                with self.subTest(address=address), self.assertRaises(RuntimeError):
                    connection.connect(address)
            with self.assertRaises(RuntimeError): connection.connect_ex(("127.0.0.1", 27017))


if __name__ == "__main__":
    unittest.main()
