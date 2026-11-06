"""All responses here are synthetic mocks, not genuine route measurements."""

from copy import deepcopy
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from research.routing.windows_native.integrity import physical_key, digest, verify_inputs
from research.routing.windows_native.safety import memory
from . import ENDPOINT
from .matrix import batch, parse, validate_request, load_benchmark
from .security import Secret, SafeFailure
from .acquire import Evidence, Client, retry_after
from .run import store_payload, memory_gate, prior_integrity


def example():
    return batch([{"id": "fixture-origin-1", "latitude": 23.8, "longitude": 90.4}, {"id": "fixture-origin-2", "latitude": 23.81, "longitude": 90.41}],
                 [{"id": "fixture-dest-1", "latitude": 23.82, "longitude": 90.42}, {"id": "fixture-dest-2", "latitude": 23.83, "longitude": 90.43}], "fixture")


def response(b):
    n, m = len(b["origins"]), len(b["targets"])
    return {"distances": [[1000.0 + 10 * i + j for j in range(m)] for i in range(n)], "durations": [[100.0 + 10 * i + j for j in range(m)] for i in range(n)],
            "sources": [{"location": [o["longitude"], o["latitude"]], "snapped_distance": 1.0} for o in b["origins"]],
            "destinations": [{"location": [o["longitude"], o["latitude"]], "snapped_distance": 2.0} for o in b["targets"]],
            "metadata": {"service": "matrix", "query": {**b["request"], "profile": "driving-car"}, "engine": {"version": "SOFTWARE_FIXTURE", "graph_date": "NOT_REAL"}}}


class MatrixTests(unittest.TestCase):
    def test_explicit_indices_lon_lat_not_all_to_all(self):
        b = example(); r = b["request"]
        self.assertEqual(r["locations"][0], [90.4, 23.8])
        self.assertEqual(r["sources"], ["0", "1"])
        self.assertEqual(r["destinations"], ["2", "3"])
        self.assertEqual(r["metrics"], ["distance", "duration"])
        self.assertEqual(r["units"], "m")

    def test_every_response_cell_exact_direction_key(self):
        b = example(); rows = parse(b, response(b))
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[1]["physical_key"], physical_key(b["origins"][0], b["targets"][1]))
        self.assertNotEqual(rows[1]["physical_key"], physical_key(b["targets"][1], b["origins"][0]))
        self.assertEqual(rows[1]["distance_meters"], 1001)
        self.assertEqual(rows[2]["duration_seconds"], 110)

    def test_coordinate_precision_retained(self):
        b = example(); b["origins"][0]["latitude"] = 23.800000123456
        b = batch(b["origins"], b["targets"], "fixture")
        self.assertEqual(b["request"]["locations"][0][1].hex(), float(23.800000123456).hex())

    def test_shape_mismatch_and_non_object(self):
        b = example(); r = response(b); r["distances"].pop()
        for value in (r, []):
            with self.assertRaises(SafeFailure): parse(b, value)

    def test_negative_nan_inf_and_boolean_rejected(self):
        b = example()
        for v in (-1, float("nan"), float("inf"), True):
            r = response(b); r["durations"][0][0] = v
            with self.assertRaises(SafeFailure): parse(b, r)

    def test_paired_null_is_uncertain_not_success_or_impossibility(self):
        b = example(); r = response(b); r["durations"][0][0] = r["distances"][0][0] = None
        self.assertEqual(parse(b, r)[0]["status"], "PROVIDER_NO_ROUTE")
        r["distances"][0][0] = 1
        with self.assertRaises(SafeFailure): parse(b, r)

    def test_snap_failure_and_large_offset_warning(self):
        b = example(); r = response(b); r["sources"][0] = None
        self.assertEqual(parse(b, r)[0]["status"], "SNAP_FAILURE")
        r = response(b); r["sources"][0]["snapped_distance"] = 200
        self.assertTrue(parse(b, r)[0]["warnings"])

    def test_profile_units_and_echo_validation(self):
        b = example()
        for field, v in (("units", "km"), ("profile", "foot-walking"), ("sources", [1, 0])):
            r = response(b); r["metadata"]["query"][field] = v
            with self.assertRaises(SafeFailure): parse(b, r)

    def test_invalid_request_index_and_endpoint_blocked(self):
        for mutate in (lambda b: b["request"].pop("sources"), lambda b: b.update(endpoint="https://example.com")):
            b = example(); mutate(b)
            with self.assertRaises(SafeFailure): validate_request(b)

    def test_real_frozen_key_mapping_read_only(self):
        origins, targets, proof = load_benchmark()
        self.assertEqual((len(origins), len(targets), proof["physical_routes"]), (2500, 12, 30000))


class ClientTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "results"
        self.secret = Secret("SOFTWARE_TEST_SECRET_CANARY_DO_NOT_USE")
        self.e = Evidence(self.root, self.secret)
        self.time = [1000000.0]
        self.sleeps = []

    def sleep(self, seconds):
        self.sleeps.append(seconds); self.time[0] += seconds

    def client(self, sender):
        return Client(self.e, sender=sender, sleep=self.sleep, clock=lambda: self.time[0])

    def reply(self, body, status=200, headers=None):
        return {"http_status": status, "headers": headers or {"x-ratelimit-limit": "500", "x-ratelimit-remaining": "499"}, "body": json.dumps(body).encode(), "request_sent": True}

    def test_success_checkpoint_resume_never_repeats_verified_call(self):
        b = example(); calls = []
        c = self.client(lambda req, key: calls.append(1) or self.reply(response(b)))
        a = c.get(b); again = self.client(lambda *_: self.fail("No second live call"))
        self.assertEqual(a, again.get(b)); self.assertEqual(len(calls), 1)

    def test_durable_response_recovers_interruption_before_commit(self):
        b = example(); c = self.client(lambda *_: self.reply(response(b)))
        original = c.commit
        c.commit = lambda *_: (_ for _ in ()).throw(SafeFailure("INTERRUPTED_FIXTURE"))
        with self.assertRaises(SafeFailure): c.get(b)
        new = self.client(lambda *_: self.fail("Durable response must be reused"))
        self.assertEqual(len(new.get(b)["rows"]), 4)

    def test_corrupt_checkpoint_rejected(self):
        b = example(); c = self.client(lambda *_: self.reply(response(b))); c.get(b)
        p = self.root / "batches" / (b["batch_id"] + ".json")
        v = json.loads(p.read_text()); v["payload"]["rows"][0]["distance_meters"] = 999
        p.write_text(json.dumps(v))
        with self.assertRaises(SafeFailure): self.e.completed(b)

    def test_secret_redacted_in_response_headers_body_and_repr(self):
        b = example(); r = response(b); r["metadata"]["query"]["api_key"] = self.secret.header()
        r["metadata"]["note"] = "echo " + self.secret.header()
        c = self.client(lambda *_: self.reply(r, headers={"date": self.secret.header()})); c.get(b)
        self.assertNotIn(self.secret.header(), repr(self.secret))
        for p in self.root.rglob("*.json"):
            self.assertNotIn(self.secret.header(), p.read_text())

    def test_auth_403_stops_without_retry(self):
        calls = []; c = self.client(lambda *_: calls.append(1) or self.reply({"error": "fixture denied"}, 403))
        with self.assertRaises(SafeFailure): c.get(example())
        self.assertEqual(len(calls), 1)

    def test_429_retry_after_is_respected(self):
        b = example(); replies = [self.reply({}, 429, {"retry-after": "10"}), self.reply(response(b))]
        c = self.client(lambda *_: replies.pop(0)); c.get(b)
        self.assertIn(10, self.sleeps)

    def test_429_without_guidance_stops(self):
        c = self.client(lambda *_: self.reply({}, 429))
        with self.assertRaises(SafeFailure): c.get(example())
        self.assertEqual(c.calls, 1)

    def test_5xx_bounded_three_attempts(self):
        c = self.client(lambda *_: self.reply({}, 503))
        with self.assertRaises(SafeFailure): c.get(example())
        self.assertEqual(c.calls, 3)

    def test_redirect_never_followed(self):
        c = self.client(lambda *_: self.reply({}, 302))
        with self.assertRaises(SafeFailure) as caught: c.get(example())
        self.assertEqual(caught.exception.code, "HTTP_REDIRECT_BLOCKED")

    def test_remaining_zero_blocks_next_attempt(self):
        b = example(); c = self.client(lambda *_: self.reply(response(b), headers={"x-ratelimit-remaining": "0"})); c.get(b)
        with self.assertRaises(SafeFailure): c.get(batch(b["origins"][:1], b["targets"], "new-fixture"))

    def test_size_error_classified_not_blindly_retried(self):
        c = self.client(lambda *_: self.reply({"error": {"code": 6004}}, 400))
        with self.assertRaises(SafeFailure) as e: c.get(example())
        self.assertEqual(e.exception.code, "LEGITIMATE_BATCH_SIZE_REDUCTION")
        self.assertEqual(c.calls, 1)

    def test_graph_change_stops_mixed_snapshot(self):
        b = example(); c = self.client(lambda *_: self.reply(response(b))); c.get(b)
        other = batch(b["origins"][:1], b["targets"], "new-fixture")
        r = response(other); r["metadata"]["engine"]["graph_date"] = "CHANGED_FIXTURE"
        c.sender = lambda *_: self.reply(r)
        with self.assertRaises(SafeFailure): c.get(other)

    def test_sqlite_duplicate_prevention(self):
        b = example(); c = self.client(lambda *_: self.reply(response(b))); payload = c.get(b)
        db = sqlite3.connect(":memory:"); self.addCleanup(db.close)
        db.execute("CREATE TABLE results (physical_key TEXT PRIMARY KEY, record TEXT NOT NULL)")
        store_payload(db, payload); store_payload(db, payload)
        self.assertEqual(db.execute("SELECT COUNT(*) FROM results").fetchone()[0], 4)
        changed = deepcopy(payload); changed["rows"][0]["distance_meters"] = 1
        with self.assertRaises(SafeFailure): store_payload(db, changed)

    def test_retry_after_date_and_invalid(self):
        self.assertEqual(retry_after("10"), 10)
        self.assertIsNone(retry_after("invalid"))


def tearDownModule():
    print("ORS_MOCK_TEST_MEMORY=" + json.dumps(memory(), sort_keys=True))


if __name__ == "__main__":
    unittest.main(verbosity=2)
