"""Windows-native Stage C preparation; no map/network/routing acquisition."""

from dataclasses import replace
import unittest

from ..integrity import DATA, RESEARCH, read_json
from ..safety import GIB, ResourceStop, memory
from ..stage_c_job import Budget, Job, entry_gate, supervise_fixture
from ..stage_c_sample import frozen_sample, select


class StageCTests(unittest.TestCase):
    def test_entry_requires_three_gib_physical_available(self):
        with self.assertRaises(ResourceStop):
            entry_gate({"available_bytes": 3 * GIB - 1, "working_bytes": 0})
        entry_gate({"available_bytes": 3 * GIB})

    def test_budget_cannot_be_expanded_or_floor_weakened(self):
        for budget in (replace(Budget(), committed_bytes=3 * GIB), replace(Budget(), available_floor_bytes=1),
                       replace(Budget(), entry_available_bytes=GIB)):
            with self.assertRaises(ValueError):
                budget.validate()

    def test_floor_blocks_before_worker_start(self):
        result = supervise_fixture("success", probe=lambda: {"available_bytes": 128 * 1024 ** 2 - 1})
        self.assertEqual(result["status"], "BLOCKED_RESOURCE")
        self.assertFalse(result["worker_started"])

    def test_kernel_job_memory_limit_readback(self):
        job = Job(replace(Budget(), committed_bytes=64 * 1024 ** 2))
        try:
            self.assertEqual(job.limits().job_memory, 64 * 1024 ** 2)
            self.assertEqual(job.limits().basic.flags, 0x2200)
        finally:
            job.close()

    def test_worker_success_in_verified_kernel_job(self):
        result = supervise_fixture("success", budget=replace(Budget(), committed_bytes=64 * 1024 ** 2))
        self.assertEqual(result["status"], "SUCCESS", result)
        self.assertEqual(result["kernel_job_memory_limit_verified"], 64 * 1024 ** 2)
        self.assertTrue(result["tree_cleanup_verified"])

    def test_kernel_rejects_allocation_over_budget(self):
        result = supervise_fixture("allocation", budget=replace(Budget(), committed_bytes=64 * 1024 ** 2))
        self.assertEqual(result["status"], "BLOCKED_RESOURCE", result)
        self.assertEqual(result["exit_code"], 73, result)
        self.assertLessEqual(result["peak_tree_private_bytes_sampled"], 64 * 1024 ** 2)
        self.assertTrue(result["tree_cleanup_verified"])

    def test_descendant_is_in_same_job(self):
        result = supervise_fixture("tree", budget=replace(Budget(), committed_bytes=96 * 1024 ** 2))
        self.assertEqual(result["status"], "SUCCESS", result)
        self.assertGreaterEqual(result["max_processes"], 2, result)
        self.assertTrue(result["tree_cleanup_verified"])

    def test_watchdog_terminates_on_floor_drop(self):
        calls = []
        def probe():
            calls.append(1)
            return {"available_bytes": 2 * GIB if len(calls) < 5 else 128 * 1024 ** 2 - 1}
        result = supervise_fixture("sleep", probe=probe)
        self.assertTrue(result["worker_started"])
        self.assertEqual(result["status"], "BLOCKED_RESOURCE", result)

    def test_timeout_kills_worker(self):
        result = supervise_fixture("sleep", budget=replace(Budget(), seconds=0.3, committed_bytes=64 * 1024 ** 2))
        self.assertEqual(result["status"], "BLOCKED_RESOURCE", result)

    def test_worker_errors_are_not_no_path(self):
        result = supervise_fixture("error")
        self.assertEqual(result["status"], "PROCESSING_ERROR", result)

    def test_arbitrary_worker_rejected(self):
        with self.assertRaises(ValueError):
            supervise_fixture("real_map")

    def test_frozen_sample_exact_keys_and_strata(self):
        sample = frozen_sample()
        self.assertEqual(len(sample["physical_pairs"]), 120)
        self.assertEqual(len(sample["logical_pairs"]), 120)
        self.assertEqual(len(set(sample["origin_ids"])), 10)
        self.assertTrue(all(s["population"] == 250 for s in sample["strata"]))
        self.assertFalse(sample["routing_outcomes_inspected"])

    def test_sample_stable_against_input_order(self):
        sample = frozen_sample()
        parent = RESEARCH / read_json(DATA / "dataset_manifest.json")["parent_dataset"]
        import json
        def rows(name):
            return [json.loads(s) for s in (DATA / "routing" / name).read_text().splitlines()]
        origins = read_json(parent / "properties.json")
        first = select(origins, rows("logical_route_pairs.jsonl"), rows("unique_physical_routes.jsonl"))
        second = select(origins[::-1], rows("logical_route_pairs.jsonl")[::-1], rows("unique_physical_routes.jsonl")[::-1])
        self.assertEqual(first, second)
        self.assertEqual(first["origin_ids"], sample["origin_ids"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
