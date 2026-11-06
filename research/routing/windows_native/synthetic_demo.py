"""Three-pair synthetic PBF -> SQLite -> snapped graph -> resumable routing check."""

import json
from pathlib import Path
import sys

from .checkpoints import publish, run_fixture
from .graph import Policy, snap_coordinates
from .integrity import sha
from .osm import FixturePermit, ingest
from .safety import Guard
from .tests.fixtures import coordinate, node, way, workload, write_osm


def main():
    root = Path(sys.argv[1]).resolve()
    allowed = Path(__file__).resolve().parent / "runtime"
    if not root.is_relative_to(allowed):
        raise PermissionError("Synthetic demo belongs in new disposable research runtime")
    root.mkdir(parents=True, exist_ok=False)
    nodes = {1: node(0), 2: node(100), 3: node(200), 4: node(100, 100)}
    ways = [way(1, [1, 2], oneway="yes"), way(2, [2, 3], oneway="yes"), way(3, [2, 4])]
    relation = (1, [("w", 1, "from"), ("w", 2, "to"), ("n", 2, "via")], {"type": "restriction", "restriction": "no_right_turn"})
    source = write_osm(root / "synthetic.osm.pbf", nodes, ways, [relation], pbf=True)
    with Guard(synthetic=True) as guard:
        graph, provenance = ingest(source, root / "synthetic.sqlite", Policy(), guard, FixturePermit(sha(source)))
        graph = snap_coordinates(graph, [coordinate(str(i), n) for i, n in graph.nodes.items()], guard)
        physical, logical = workload(graph, [("1", "3"), ("1", "4"), ("3", "1")])
        first = run_fixture(graph, physical, logical, root / "capture", guard)
        again = run_fixture(graph, physical, logical, root / "capture", guard)
        if first != again:
            raise ValueError("Destination resume is not deterministic")
        report = {"provenance": provenance, "physical_pairs": len(physical), "logical_pairs": len(logical),
                  "statuses": {r["physical_key"]: r["status"] for r in first["physical"]},
                  "resumption_identical": True, "memory": guard.report(), "graph_sha256": graph.fingerprint,
                  "source_sha256": sha(source), "result_sha256": sha(root / "capture/fixture-results.json"),
                  "real_benchmark_measurements_created": 0}
        publish(root / "demo-report.json", report)
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
