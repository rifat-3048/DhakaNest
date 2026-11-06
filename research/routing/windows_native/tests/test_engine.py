"""Executed synthetic validation; these are never OSRM or benchmark measurements."""

from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest

import networkx as nx

from ..checkpoints import Store, run_fixture
from ..graph import Policy, Restriction, build_graph, snap_coordinates
from ..integrity import DATA, read_json, sha, validate_pairs, verify_inputs
from ..osm import FixturePermit, ingest
from ..routing import Router
from ..safety import Guard, GIB, Limits, ResourceStop, memory
from .fixtures import coordinate, node, prepared, way, workload, write_osm


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.guard = Guard(synthetic=True).__enter__()
        self.addCleanup(self.guard.__exit__, None, None, None)

    def route(self, graph, origin="1", target="3"):
        return Router(graph, self.guard).destination(target).route(origin)

    def test_two_way_both_directions(self):
        graph = prepared(self.guard)
        self.assertEqual(self.route(graph)["status"], "success")
        self.assertEqual(self.route(graph, "3", "1")["status"], "success")

    def test_oneway_forward(self):
        graph = prepared(self.guard, ways=[way(1, [1, 2, 3], oneway="yes")])
        self.assertEqual(self.route(graph)["status"], "success")
        self.assertEqual(self.route(graph, "3", "1")["status"], "no_route_in_modeled_network")

    def test_oneway_reverse(self):
        graph = prepared(self.guard, ways=[way(1, [1, 2, 3], oneway="-1")])
        self.assertEqual(self.route(graph)["status"], "no_route_in_modeled_network")
        self.assertEqual(self.route(graph, "3", "1")["status"], "success")

    def test_vehicle_specific_oneway_override(self):
        graph = prepared(self.guard, ways=[way(1, [1, 2, 3], **{"oneway": "yes", "oneway:motorcar": "no"})])
        self.assertEqual(self.route(graph, "3", "1")["status"], "success")

    def test_roundabout_implied_direction(self):
        graph = prepared(self.guard, ways=[way(1, [1, 2, 3], junction="roundabout")])
        self.assertEqual(self.route(graph, "3", "1")["status"], "no_route_in_modeled_network")

    def test_no_turn_restriction(self):
        graph = prepared(self.guard, ways=[way(1, [1, 2], oneway="yes"), way(2, [2, 3], oneway="yes")],
                         restrictions=[Restriction(1, 2, 2, "no_right_turn")])
        self.assertEqual(self.route(graph)["status"], "no_route_in_modeled_network")

    def test_only_turn_restriction(self):
        nodes = {1: node(0), 2: node(100), 3: node(200), 4: node(100, 100)}
        graph = prepared(self.guard, nodes, [way(1, [1, 2], oneway="yes"), way(2, [2, 3], oneway="yes"), way(3, [2, 4], oneway="yes")],
                         restrictions=[Restriction(1, 3, 2, "only_right_turn")])
        self.assertEqual(self.route(graph)["status"], "no_route_in_modeled_network")
        self.assertEqual(self.route(graph, "1", "4")["status"], "success")

    def test_no_u_turn_does_not_block_forward_continuation(self):
        graph = prepared(self.guard, restrictions=[Restriction(1, 1, 2, "no_u_turn")])
        self.assertEqual(self.route(graph)["status"], "success")
        from ..routing import legal_turn
        incoming = next(e for e in graph.edges if e.u == 1 and e.v == 2)
        reverse = next(e for e in graph.edges if e.u == 2 and e.v == 1)
        self.assertFalse(legal_turn(graph, incoming, reverse))

    def test_ambiguous_via_node_is_not_claimed_supported(self):
        graph = prepared(self.guard, ways=[way(1, [1, 2, 3]), way(2, [2, 3])],
                         restrictions=[Restriction(1, 2, 2, "no_left_turn")])
        self.assertEqual(self.route(graph)["status"], "unsupported_routing_semantics")

    def test_parallel_ways_are_not_summed_or_collapsed(self):
        graph = prepared(self.guard, ways=[way(1, [1, 2, 3], maxspeed="5"), way(2, [1, 2, 3])])
        result = self.route(graph)
        self.assertEqual({graph.edges[i].way for i in result["path_edge_ids"]}, {2})

    def test_access_precedence(self):
        allowed = prepared(self.guard, ways=[way(1, [1, 2, 3], access="no", motorcar="yes")])
        denied = prepared(self.guard, ways=[way(1, [1, 2, 3], access="yes", motor_vehicle="no")])
        self.assertEqual(self.route(allowed)["status"], "success")
        self.assertEqual(self.route(denied)["status"], "unsnappable_coordinate")

    def test_destination_only_access_excluded_by_draft_public_policy(self):
        graph = prepared(self.guard, ways=[way(1, [1, 2, 3], access="destination")])
        self.assertEqual(graph.exclusions["access_denied_public_car_policy"], 1)

    def test_supported_barrier_blocks_through_route(self):
        graph = prepared(self.guard, nodes={1: node(0), 2: node(100, barrier="bollard"), 3: node(200)})
        self.assertEqual(self.route(graph)["status"], "no_route_in_modeled_network")

    def test_explicit_car_permission_at_gate(self):
        graph = prepared(self.guard, nodes={1: node(0), 2: node(100, barrier="gate", motorcar="yes"), 3: node(200)})
        self.assertEqual(self.route(graph)["status"], "success")

    def test_projected_and_geodesic_lengths(self):
        result = self.route(prepared(self.guard))
        self.assertAlmostEqual(result["distance_meters"], 200, delta=1)
        self.assertAlmostEqual(result["duration_seconds"], result["distance_meters"] / (20 / 3.6), places=8)

    def test_segment_virtual_snapping_not_nearest_node(self):
        coordinates = [coordinate("a", node(25)), coordinate("b", node(75))]
        graph = prepared(self.guard, nodes={1: node(0), 2: node(100)}, ways=[way(1, [1, 2])], coordinates=coordinates)
        result = self.route(graph, "a", "b")
        self.assertAlmostEqual(result["distance_meters"], 50, delta=1)
        self.assertLess(graph.snaps["a"]["node"], 0)

    def test_virtual_points_preserve_oneway(self):
        coordinates = [coordinate("a", node(25)), coordinate("b", node(75))]
        graph = prepared(self.guard, nodes={1: node(0), 2: node(100)}, ways=[way(1, [1, 2], oneway="yes")], coordinates=coordinates)
        self.assertEqual(self.route(graph, "b", "a")["status"], "no_route_in_modeled_network")

    def test_snap_threshold_and_original_precision(self):
        c = coordinate("off", node(50, 100))
        graph = prepared(self.guard, coordinates=[c], policy=Policy(snap_max_m=20))
        self.assertEqual(graph.snaps["off"]["status"], "unsnappable_coordinate")
        self.assertEqual(graph.snaps["off"]["latitude"], c["latitude"])
        self.assertAlmostEqual(graph.snaps["off"]["snap_distance_m"], 100, delta=1)

    def test_same_snapped_point_zero_is_real_network_identity(self):
        graph = prepared(self.guard)
        result = self.route(graph, "1", "1")
        self.assertEqual(result["distance_meters"], 0)
        self.assertEqual(result["path_edge_ids"], [])

    def test_optimization_policies_are_distinct_and_metrics_paired(self):
        nodes = {1: node(0), 2: node(100), 3: node(200), 4: node(100, 150)}
        ways = [way(1, [1, 2, 3], maxspeed="5"), way(2, [1, 4, 3], highway="primary")]
        fastest = prepared(self.guard, nodes, ways)
        shortest = prepared(self.guard, nodes, ways, policy=Policy(objective="shortest_distance"))
        a, b = self.route(fastest), self.route(shortest)
        self.assertGreater(a["distance_meters"], b["distance_meters"])
        self.assertLess(a["duration_seconds"], b["duration_seconds"])
        for graph, result in ((fastest, a), (shortest, b)):
            self.assertAlmostEqual(result["distance_meters"], sum(graph.edges[i].length_m for i in result["path_edge_ids"]))
            self.assertAlmostEqual(result["duration_seconds"], sum(graph.edges[i].time_s for i in result["path_edge_ids"]))

    def test_reverse_sparse_search_matches_networkx_edge_state_reference(self):
        for objective in ("fastest_time", "shortest_distance"):
            graph = prepared(self.guard, policy=Policy(objective=objective))
            router = Router(graph, self.guard)
            search = router.destination("3")
            reference = nx.DiGraph()
            for e, f in router.transitions:
                reference.add_edge(e, f, weight=router.cost[f])
            for e in router.incoming[graph.snaps["3"]["node"]]:
                reference.add_edge(e, "end", weight=0)
            for origin in ("1", "2"):
                copy = reference.copy()
                for e in router.outgoing[graph.snaps[origin]["node"]]:
                    copy.add_edge("start", e, weight=router.cost[e])
                expected = nx.shortest_path_length(copy, "start", "end", weight="weight")
                result = search.route(origin)
                self.assertAlmostEqual(expected, result["duration_seconds"] if objective == "fastest_time" else result["distance_meters"], places=8)

    def test_disconnected_network_has_distinct_status(self):
        graph = prepared(self.guard, nodes={1: node(0), 2: node(100), 3: node(300), 4: node(400)}, ways=[way(1, [1, 2]), way(2, [3, 4])])
        result = self.route(graph)
        self.assertEqual(result["status"], "no_route_in_modeled_network")
        self.assertIsNone(result["distance_meters"])

    def test_missing_node_is_coverage_uncertainty_not_unreachable(self):
        graph = prepared(self.guard, ways=[way(1, [1, 2]), way(2, [3, 999])])
        self.assertTrue(graph.coverage_uncertain)
        self.assertEqual(graph.exclusions["missing_or_incomplete_way_geometry"], 1)

    def test_grade_crossings_do_not_create_false_junctions(self):
        nodes = {1: node(-100), 2: node(100), 3: node(0, -100), 4: node(0, 100)}
        graph = prepared(self.guard, nodes, [way(1, [1, 2]), way(2, [3, 4], bridge="yes")])
        self.assertEqual(self.route(graph, "1", "4")["status"], "no_route_in_modeled_network")

    def test_unknown_conditional_semantics_fail_closed(self):
        graph = prepared(self.guard, ways=[way(1, [1, 2, 3], **{"access:conditional": "no @ (Mo-Fr)"})])
        self.assertEqual(self.route(graph)["status"], "unsupported_routing_semantics")

    def test_unknown_oneway_fail_closed(self):
        graph = prepared(self.guard, ways=[way(1, [1, 2, 3], oneway="reversible")])
        self.assertIn("unknown_oneway_semantics", graph.issues)

    def test_deterministic_graph_and_snap_order(self):
        nodes = {1: node(0), 2: node(100), 3: node(200)}
        ways = [way(2, [2, 3]), way(1, [1, 2])]
        coordinates = [coordinate(str(i), n) for i, n in nodes.items()]
        a = prepared(self.guard, nodes, ways, coordinates=coordinates)
        # Source checksum is intentionally the same for this permutation comparison.
        b = build_graph(dict(reversed(list(nodes.items()))), list(reversed(ways)), [], [], Policy(), self.guard, a.source_sha256)
        b = snap_coordinates(b, list(reversed(coordinates)), self.guard)
        self.assertEqual(a.fingerprint, b.fingerprint)

    def test_empty_road_network_not_fake_distance(self):
        graph = prepared(self.guard, ways=[])
        self.assertEqual(self.route(graph)["status"], "unsnappable_coordinate")

    def test_outside_bounds_separate_from_snap_failure(self):
        graph = prepared(self.guard, coordinates=[coordinate("far", node(1e6))])
        self.assertEqual(graph.snaps["far"]["status"], "insufficient_map_coverage")

    def test_boundary_path_is_insufficient_coverage(self):
        a, b = node(50), node(150)
        bounds = (min(a["lon"], b["lon"]), 23.79, max(a["lon"], b["lon"]), 23.81)
        graph = prepared(self.guard, policy=Policy(bounds=bounds),
                         coordinates=[coordinate("a", node(75)), coordinate("b", node(125))],
                         ways=[way(1, [1, 3])])
        self.assertEqual(self.route(graph, "a", "b")["status"], "insufficient_map_coverage")

    def test_mph_limit_and_nonnumeric_speed_fallback(self):
        graph = prepared(self.guard, ways=[way(1, [1, 2, 3], maxspeed="5 mph")])
        result = self.route(graph)
        self.assertAlmostEqual(result["duration_seconds"], result["distance_meters"] / (5 * 1.609344 / 3.6))
        graph = prepared(self.guard, ways=[way(1, [1, 2, 3], maxspeed="signals")])
        self.assertIn("speed_tag_fallback_to_draft_prior", graph.exclusions)

    def test_unknown_barrier_is_explicitly_unsupported(self):
        graph = prepared(self.guard, nodes={1: node(0), 2: node(100, barrier="unknown"), 3: node(200)})
        self.assertEqual(self.route(graph)["status"], "unsupported_routing_semantics")

    def test_bad_policy_and_edge_weight_rejected(self):
        with self.assertRaises(ValueError):
            prepared(self.guard, policy=Policy(objective="guess"))
        graph = prepared(self.guard)
        graph.edges[0] = replace(graph.edges[0], length_m=-1)
        with self.assertRaises(ValueError):
            Router(graph, self.guard)

    def test_xml_and_pbf_streaming_actual_packages(self):
        for suffix, pbf in ((".osm", False), (".osm.pbf", True)):
            path = write_osm(self.root / ("fixture" + suffix), {1: node(0), 2: node(100)}, [way(1, [1, 2])], pbf=pbf)
            graph, provenance = ingest(path, self.root / ("graph" + suffix + ".sqlite"), Policy(), self.guard, FixturePermit(sha(path)))
            self.assertEqual(provenance["source_type"], "synthetic_fixture")
            self.assertTrue(provenance["complete"])
            graph = snap_coordinates(graph, [coordinate(str(i), n) for i, n in graph.nodes.items()], self.guard)
            self.assertEqual(self.route(graph, "1", "2")["status"], "success")

    def test_streamed_turn_relation_and_unsupported_via_way(self):
        nodes, ways = {1: node(0), 2: node(100), 3: node(200)}, [way(1, [1, 2], oneway="yes"), way(2, [2, 3], oneway="yes")]
        for via_type in ("n", "w"):
            relation = (1, [("w", 1, "from"), ("w", 2, "to"), (via_type, 2, "via")], {"type": "restriction", "restriction": "no_right_turn"})
            path = write_osm(self.root / (via_type + ".osm"), nodes, ways, [relation])
            graph, _ = ingest(path, self.root / (via_type + ".sqlite"), Policy(), self.guard, FixturePermit(sha(path)))
            graph = snap_coordinates(graph, [coordinate(str(i), n) for i, n in graph.nodes.items()], self.guard)
            self.assertEqual(self.route(graph)["status"], "no_route_in_modeled_network" if via_type == "n" else "unsupported_routing_semantics")

    def test_source_hash_and_partial_database_rejected(self):
        path = write_osm(self.root / "test.osm", {1: node(0), 2: node(100)}, [way(1, [1, 2])])
        with self.assertRaises(PermissionError):
            ingest(path, self.root / "bad.sqlite", Policy(), self.guard, FixturePermit("0" * 64))
        database = self.root / "partial.sqlite"
        database.write_bytes(b"interrupted")
        with self.assertRaises(FileExistsError):
            ingest(path, database, Policy(), self.guard, FixturePermit(sha(path)))

    def test_fixture_source_size_and_graph_count_limits(self):
        path = write_osm(self.root / "large.osm", {1: node(0), 2: node(100)}, [way(1, [1, 2])])
        guard = Guard(synthetic=True, limits=replace(Limits(), max_source_bytes=1))
        with self.assertRaises(ValueError):
            ingest(path, self.root / "large.sqlite", Policy(), guard, FixturePermit(sha(path)))
        with self.assertRaises(ValueError):
            prepared(Guard(synthetic=True, limits=replace(Limits(), max_edges=1)))

    def test_memory_failure_and_nonfixture_gate(self):
        snapshot = {"working_bytes": 1, "peak_working_bytes": 1, "available_bytes": 1, "total_bytes": 8 * GIB}
        with self.assertRaises(ResourceStop):
            Guard(synthetic=True, probe=lambda: snapshot).check()
        snapshot["available_bytes"] = 4 * GIB
        with self.assertRaises(PermissionError):
            Guard(synthetic=False, probe=lambda: snapshot).check()
        with self.assertRaises(ResourceStop):
            Guard(synthetic=True, limits=replace(Limits(), max_nodes=50000))

    def test_monitor_failure_is_not_unreachable(self):
        guard = Guard(synthetic=True)
        guard.failure = "memory exhaustion"
        with self.assertRaises(ResourceStop):
            guard.check()

    def test_transition_budget(self):
        graph = prepared(self.guard)
        with self.assertRaises(ValueError):
            Router(graph, Guard(synthetic=True, limits=replace(Limits(), max_transitions=1)))

    def test_destination_checkpoint_interruption_and_resume(self):
        graph = prepared(self.guard)
        physical, logical = workload(graph, [("1", "3"), ("3", "1")])
        root = self.root / "capture"
        def interrupt(destination):
            raise InterruptedError("simulated process interruption after atomic checkpoint")
        with self.assertRaises(InterruptedError):
            run_fixture(graph, physical, logical, root, self.guard, after_checkpoint=interrupt)
        result = run_fixture(graph, physical, logical, root, self.guard)
        again = run_fixture(graph, physical, logical, root, self.guard)
        self.assertEqual(result, again)
        self.assertEqual(result["logical"], logical)
        self.assertEqual({r["physical_key"] for r in result["physical"]}, {r["physical_key"] for r in physical})

    def test_corrupt_checkpoint_and_incomplete_write_rejected(self):
        graph = prepared(self.guard)
        physical, logical = workload(graph, [("1", "3")])
        root = self.root / "capture"
        run_fixture(graph, physical, logical, root, self.guard)
        checkpoint = next(root.glob("*.checkpoint.json"))
        value = json.loads(checkpoint.read_text())
        value["rows"][0]["distance_meters"] = 123456
        checkpoint.write_text(json.dumps(value))
        with self.assertRaises(ValueError):
            run_fixture(graph, physical, logical, root, self.guard)
        other = self.root / "partial_capture"
        other.mkdir()
        (other / "binding.json.part").write_text("incomplete")
        with self.assertRaises(RuntimeError):
            run_fixture(graph, physical, logical, other, self.guard)

    def test_changed_policy_rejects_resume_and_frozen_output_path(self):
        graph = prepared(self.guard)
        physical, logical = workload(graph, [("1", "3")])
        root = self.root / "capture"
        run_fixture(graph, physical, logical, root, self.guard)
        graph.policy = replace(graph.policy, objective="shortest_distance")
        with self.assertRaises(ValueError):
            run_fixture(graph, physical, logical, root, self.guard)
        with self.assertRaises(PermissionError):
            Store(DATA, {})

    def test_checkpoint_without_commit_marker_is_incomplete(self):
        graph = prepared(self.guard)
        physical, logical = workload(graph, [("1", "3")])
        root = self.root / "capture"
        run_fixture(graph, physical, logical, root, self.guard)
        marker = next(root.glob("*.checkpoint.json.commit.json"))
        marker.rename(root / "retained-incomplete-marker.json")
        with self.assertRaises(ValueError):
            run_fixture(graph, physical, logical, root, self.guard)

    def test_actual_resource_probe_and_projected_allocation_limit(self):
        snapshot = memory()
        self.assertGreater(snapshot["total_bytes"], 0)
        self.assertGreater(snapshot["working_bytes"], 0)
        with self.assertRaises(ResourceStop):
            self.guard.check(projected_bytes=GIB)

    def test_full_workload_never_authorized_in_stage_b(self):
        graph = prepared(self.guard)
        physical, logical = workload(graph, [("1", "3")])
        with self.assertRaises(PermissionError):
            run_fixture(graph, physical * 30000, logical, self.root, self.guard)

    def test_processing_exception_has_failure_record_not_unreachable(self):
        from unittest.mock import patch
        graph = prepared(self.guard)
        physical, logical = workload(graph, [("1", "3")])
        root = self.root / "failure"
        with patch.object(Router, "destination", side_effect=RuntimeError("injected processing error")):
            with self.assertRaises(RuntimeError):
                run_fixture(graph, physical, logical, root, self.guard)
        failure = json.loads(next(root.glob("*.failure.json")).read_text())
        self.assertEqual(failure["status"], "processing_error")
        self.assertFalse(list(root.glob("*.checkpoint.json")))


class FrozenIntegrityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.logical = [json.loads(line) for line in (DATA / "routing/logical_route_pairs.jsonl").read_text().splitlines()]
        cls.physical = [json.loads(line) for line in (DATA / "routing/unique_physical_routes.jsonl").read_text().splitlines()]
        parent = DATA.parent / "benchmark_v1_1"
        cls.properties = read_json(parent / "properties.json")
        cls.destinations = read_json(parent / "destinations.json")

    def validate(self, logical=None, physical=None):
        return validate_pairs(logical if logical is not None else self.logical, physical if physical is not None else self.physical, self.properties, self.destinations)

    def test_actual_frozen_hashes_parent_references_and_counts(self):
        result = verify_inputs()
        self.assertEqual((result["physical_routes"], result["logical_pairs"], result["coordinates"]), (30000, 30000, 2512))

    def test_missing_and_duplicate_physical_rows(self):
        with self.assertRaises(ValueError):
            self.validate(physical=self.physical[:-1])
        with self.assertRaises(ValueError):
            self.validate(physical=[self.physical[0]] + self.physical[:-1])

    def test_duplicate_logical_pair_and_conflicting_identifier(self):
        with self.assertRaises(ValueError):
            self.validate(logical=[self.logical[0]] + self.logical[:-1])
        with self.assertRaises(ValueError):
            self.validate(logical=[dict(self.logical[0], logical_pair_id="changed")] + self.logical[1:])

    def test_invalid_physical_hash_rejected(self):
        with self.assertRaises(ValueError):
            self.validate(physical=[dict(self.physical[0], physical_key="bad")] + self.physical[1:])

    def test_conflicting_coordinate_relationship_rejected(self):
        with self.assertRaises(ValueError):
            self.validate(logical=[dict(self.logical[0], physical_key=self.physical[0]["physical_key"])] + self.logical[1:])

    def test_corrupt_file_checksum_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "source.json").write_text("{}")
            (root / "dataset_manifest.json").write_text(json.dumps({"files": {"source.json": "0" * 64}}))
            with self.assertRaises(ValueError):
                verify_inputs(root)


if __name__ == "__main__":
    unittest.main()
