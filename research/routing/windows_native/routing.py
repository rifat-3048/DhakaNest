"""Edge-state sparse reverse Dijkstra. Turn legality cannot be reduced to nodes."""

from collections import defaultdict
import math

import numpy as np
from scipy.sparse import coo_array
from scipy.sparse.csgraph import dijkstra

from . import PROVIDER


def legal_turn(graph, incoming, outgoing, rules=None):
    if incoming.v != outgoing.u or incoming.v in graph.barriers:
        return False
    reversal = incoming.segment == outgoing.segment and incoming.u == outgoing.v
    for rule in graph.restrictions if rules is None else rules:
        if rule.via != incoming.v or rule.from_way != incoming.way:
            continue
        match = outgoing.way == rule.to_way
        if rule.kind.endswith("u_turn"):
            match = match and reversal
        if rule.kind.startswith("no_") and match:
            return False
        if rule.kind.startswith("only_") and not match:
            return False
    return True


class Router:
    def __init__(self, graph, guard):
        self.graph, self.guard = graph, guard
        guard.check()
        if len(graph.edges) > guard.limits.max_edges:
            raise ValueError("Graph edge cap exceeded")
        self.outgoing, self.incoming = defaultdict(list), defaultdict(list)
        for index, edge in enumerate(graph.edges):
            if not all(math.isfinite(v) and v > 0 for v in (edge.length_m, edge.time_s)):
                raise ValueError("Nonpositive/nonfinite edge weight")
            self.outgoing[edge.u].append(index)
            self.incoming[edge.v].append(index)
        self.cost = np.array([e.time_s if graph.policy.objective == "fastest_time" else e.length_m for e in graph.edges])
        self.transitions = []
        rules = defaultdict(list)
        for rule in graph.restrictions:
            rules[rule.via, rule.from_way].append(rule)
        attempted = 0
        for node, before in sorted(self.incoming.items()):
            guard.check()
            for e in before:
                for f in self.outgoing[node]:
                    attempted += 1
                    if attempted % 1024 == 0:
                        guard.check()
                    if legal_turn(graph, graph.edges[e], graph.edges[f], rules[node, graph.edges[e].way]):
                        if len(self.transitions) >= guard.limits.max_transitions:
                            raise ValueError("Turn-expanded transition cap exceeded before sparse allocation")
                        self.transitions.append((e, f))
        guard.check(projected_bytes=128 * (len(self.transitions) + len(graph.edges) + 1))

    def destination(self, coordinate_id):
        self.guard.check()
        target = self.graph.snaps[coordinate_id]
        if target["status"] != "snapped" or self.graph.issues:
            return Destination(self, target, None, None)
        terminal = len(self.graph.edges)
        # Forward e->f costs traversal of f. Reverse searches preserve that cost.
        rows = [f for e, f in self.transitions]
        columns = [e for e, f in self.transitions]
        weights = [self.cost[f] for e, f in self.transitions]
        for edge in self.incoming[target["node"]]:
            rows.append(terminal)
            columns.append(edge)
            weights.append(0.0)
        self.guard.check(projected_bytes=128 * (len(rows) + terminal + 1))
        matrix = coo_array((np.asarray(weights, dtype=np.float64),
                            (np.asarray(rows, dtype=np.int32), np.asarray(columns, dtype=np.int32))),
                           shape=(terminal + 1, terminal + 1)).tocsr()
        matrix.sort_indices()
        costs, predecessors = dijkstra(matrix, directed=True, indices=terminal, return_predecessors=True)
        self.guard.check()
        return Destination(self, target, costs, predecessors)


class Destination:
    def __init__(self, router, target, costs, predecessors):
        self.router, self.target, self.costs, self.predecessors = router, target, costs, predecessors

    def route(self, origin_id):
        router, graph = self.router, self.router.graph
        router.guard.check()
        source = graph.snaps[origin_id]
        base = {"provider": PROVIDER, "optimization": graph.policy.objective,
                "distance_meters": None, "duration_seconds": None, "path_edge_ids": [],
                "unsupported_semantics": graph.issues, "modeled_time_not_observed": True}
        if graph.issues:
            return dict(base, status="unsupported_routing_semantics")
        for snap in (source, self.target):
            if snap["status"] != "snapped":
                return dict(base, status=snap["status"])
        if source["node"] == self.target["node"]:
            return dict(base, status="success", distance_meters=0.0, duration_seconds=0.0)
        candidates = [(router.cost[e] + self.costs[e], e) for e in router.outgoing[source["node"]] if math.isfinite(self.costs[e])]
        if not candidates:
            return dict(base, status="insufficient_map_coverage" if graph.coverage_uncertain else "no_route_in_modeled_network")
        _, edge = min(candidates)
        path, seen, terminal = [], set(), len(graph.edges)
        while edge != terminal:
            if edge < 0 or edge >= terminal or edge in seen:
                raise RuntimeError("Invalid predecessor trace; processing error, not unreachable")
            seen.add(edge)
            path.append(edge)
            edge = int(self.predecessors[edge])
        if any(graph.edges[e].boundary for e in path):
            return dict(base, status="insufficient_map_coverage")
        return dict(base, status="success", distance_meters=math.fsum(graph.edges[e].length_m for e in path),
                    duration_seconds=math.fsum(graph.edges[e].time_s for e in path), path_edge_ids=path)
