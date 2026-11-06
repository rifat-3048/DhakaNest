"""Directed road segments, deterministic edge snapping and source-level semantics."""

from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field, replace
import math
import os

os.environ["PROJ_NETWORK"] = "OFF"
from pyproj import Geod, Transformer, network
from shapely.geometry import LineString, Point, box
from shapely.strtree import STRtree

from .integrity import digest

FORWARD = Transformer.from_crs(4326, 32646, always_xy=True)
BACKWARD = Transformer.from_crs(32646, 4326, always_xy=True)
GEOD = Geod(ellps="WGS84")
network.set_network_enabled(False)
DENIED = {"no", "private", "agricultural", "forestry", "delivery", "destination", "customers"}
ALLOWED = {"yes", "permissive", "designated", "official"}


@dataclass(frozen=True)
class Policy:
    bounds: tuple = (90.0, 23.0, 91.0, 25.0)  # lon/lat; fixture bounds, not Stage C crop approval.
    snap_max_m: float = 150.0
    objective: str = "fastest_time"
    speeds_kph: dict = field(default_factory=lambda: {"motorway": 70, "trunk": 50, "primary": 35,
        "secondary": 30, "tertiary": 25, "unclassified": 25, "residential": 20,
        "living_street": 10, "service": 10})

    def validate(self):
        if self.objective not in {"fastest_time", "shortest_distance"} or not math.isfinite(self.snap_max_m) or self.snap_max_m <= 0:
            raise ValueError("Invalid routing/snap policy")
        a, b, c, d = self.bounds
        if not all(math.isfinite(v) for v in self.bounds) or not -180 <= a < c <= 180 or not -90 <= b < d <= 90:
            raise ValueError("Invalid geographic bounds")
        if not self.speeds_kph or any(not math.isfinite(v) or v <= 0 or v > 130 for v in self.speeds_kph.values()):
            raise ValueError("Speeds must be explicit positive modeled assumptions <=130 km/h")


@dataclass(frozen=True)
class Edge:
    u: int
    v: int
    way: int
    segment: tuple
    length_m: float
    time_s: float
    boundary: bool = False


@dataclass(frozen=True)
class Restriction:
    from_way: int
    to_way: int
    via: int
    kind: str


@dataclass
class Graph:
    nodes: dict
    edges: list
    restrictions: list
    barriers: set
    segments: dict
    issues: list
    exclusions: dict
    coverage_uncertain: bool
    policy: Policy
    source_sha256: str
    snaps: dict = field(default_factory=dict)

    @property
    def fingerprint(self):
        return digest({"nodes": sorted(self.nodes.items()), "edges": [asdict(e) for e in self.edges],
            "restrictions": [asdict(r) for r in self.restrictions], "barriers": sorted(self.barriers),
            "issues": sorted(self.issues), "coverage_uncertain": self.coverage_uncertain,
            "policy": asdict(self.policy), "source_sha256": self.source_sha256, "snaps": self.snaps})


def access(tags):
    for name in ("motorcar", "motor_vehicle", "vehicle", "access"):
        if name in tags:
            if tags[name] in DENIED:
                return False
            if tags[name] in ALLOWED:
                return True
            return None
    return True


def direction(tags):
    value = next((tags[k] for k in ("oneway:motorcar", "oneway:motor_vehicle", "oneway") if k in tags), None)
    if value in {"yes", "1", "true"}:
        return (1,)
    if value in {"-1", "reverse"}:
        return (-1,)
    if value in {"no", "0", "false"}:
        return (1, -1)
    if value is not None:
        return ()
    return (1,) if tags.get("junction") == "roundabout" or tags.get("highway") in {"motorway", "motorway_link"} else (1, -1)


def modeled_speed(tags, orientation, policy, exclusions):
    road = tags["highway"]
    default = policy.speeds_kph.get(road, policy.speeds_kph.get(road.removesuffix("_link")))
    value = tags.get("maxspeed:forward" if orientation == 1 else "maxspeed:backward", tags.get("maxspeed"))
    speed = default
    if value:
        import re
        match = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(mph|km/h|kph)?\s*", value)
        if match and float(match[1]) > 0:
            limit = float(match[1]) * (1.609344 if match[2] == "mph" else 1)
            speed = min(default, limit)
        else:
            exclusions["speed_tag_fallback_to_draft_prior"] += 1
    return speed / 3.6


def build_graph(nodes, ways, restrictions, issues, policy, guard, source_sha256):
    policy.validate()
    guard.check()
    if len(nodes) > guard.limits.max_nodes:
        raise ValueError("Node cap reached")
    edges, segments, exclusions = [], {}, Counter()
    problems = list(issues)
    coverage = False
    barriers = set()
    for identifier, node in sorted(nodes.items()):
        if node.get("barrier") in {"bollard", "block", "cycle_barrier", "stile", "gate", "lift_gate"}:
            if not any(node.get(k) in ALLOWED for k in ("motorcar", "motor_vehicle")):
                barriers.add(identifier)
        elif node.get("barrier") and node["barrier"] not in {"entrance", "no"}:
            problems.append("unsupported_barrier_semantics")
    roi = box(*policy.bounds)
    for way in sorted(ways, key=lambda value: value["id"]):
        guard.check()
        tags, refs = way["tags"], way["nodes"]
        road = tags.get("highway", "")
        if road not in policy.speeds_kph and road.removesuffix("_link") not in policy.speeds_kph:
            exclusions["unsupported_or_noncar_road_class"] += 1
            continue
        if tags.get("area") == "yes" or tags.get("route") == "ferry":
            problems.append("car_area_or_ferry_semantics_unsupported")
            continue
        permission = access(tags)
        if permission is False:
            exclusions["access_denied_public_car_policy"] += 1
            continue
        if permission is None or any(":" in key and ("conditional" in key or key.startswith("restriction")) for key in tags):
            problems.append("unknown_or_conditional_access")
            continue
        if len(refs) < 2 or any(ref not in nodes for ref in refs):
            coverage = True
            exclusions["missing_or_incomplete_way_geometry"] += 1
            continue
        line = LineString([(nodes[n]["lon"], nodes[n]["lat"]) for n in refs])
        if not line.intersects(roi):
            coverage = True
            exclusions["outside_geographic_bounds"] += 1
            continue
        boundary = not roi.covers(line)
        coverage |= boundary
        orientations = direction(tags)
        if not orientations:
            problems.append("unknown_oneway_semantics")
            continue
        for index, (u, v) in enumerate(zip(refs, refs[1:])):
            a, b = nodes[u], nodes[v]
            length = abs(GEOD.inv(a["lon"], a["lat"], b["lon"], b["lat"])[2])
            if length <= 1e-8:
                exclusions["zero_length_segment"] += 1
                continue
            key = (way["id"], index)
            segments[key] = (u, v)
            for orientation in orientations:
                speed = modeled_speed(tags, orientation, policy, exclusions)
                edges.append(Edge(u if orientation == 1 else v, v if orientation == 1 else u,
                                  way["id"], key, length, length / speed, boundary))
                if len(edges) > guard.limits.max_edges:
                    raise ValueError("Directed edge cap reached")
    retained = {e.way for e in edges}
    relevant = [r for r in restrictions if r.from_way in retained and r.to_way in retained]
    known = {"no_left_turn", "no_right_turn", "no_straight_on", "no_u_turn", "only_left_turn", "only_right_turn", "only_straight_on", "only_u_turn"}
    for r in relevant:
        options = [e for e in edges if e.u == r.via and e.way == r.to_way]
        approaches = [e for e in edges if e.v == r.via and e.way == r.from_way]
        if r.kind not in known or (not r.kind.endswith("u_turn") and (len(options) != 1 or len(approaches) != 1)):
            problems.append("unknown_or_ambiguous_turn_restriction")
    return Graph(dict(nodes), sorted(edges, key=lambda e: (e.way, e.segment, e.u, e.v)),
                 sorted(relevant, key=lambda r: (r.via, r.from_way, r.to_way, r.kind)), barriers,
                 segments, sorted(set(problems)), dict(sorted(exclusions.items())), coverage, policy, source_sha256)


def snap_coordinates(graph, coordinates, guard):
    """Snap to centerlines, then split BOTH directed representations at identical cuts."""
    if len(coordinates) > guard.limits.max_coordinates or len({c["id"] for c in coordinates}) != len(coordinates):
        raise ValueError("Coordinate cap or duplicate identity")
    keys = sorted(graph.segments)
    lines = [LineString([FORWARD.transform(graph.nodes[n]["lon"], graph.nodes[n]["lat"]) for n in graph.segments[k]]) for k in keys]
    geometries = dict(zip(keys, lines))
    tree = STRtree(lines)
    cuts, snaps = defaultdict(set), {}
    for c in sorted(coordinates, key=lambda value: value["id"]):
        guard.check()
        lat, lon = c["latitude"], c["longitude"]
        if not math.isfinite(lat) or not math.isfinite(lon) or not -90 <= lat <= 90 or not -180 <= lon <= 180:
            raise ValueError("Invalid original coordinates")
        original = {"id": c["id"], "latitude": lat, "longitude": lon}
        if not box(*graph.policy.bounds).covers(Point(lon, lat)):
            snaps[c["id"]] = dict(original, status="insufficient_map_coverage")
            continue
        if not lines:
            snaps[c["id"]] = dict(original, status="unsnappable_coordinate")
            continue
        point = Point(*FORWARD.transform(lon, lat))
        indices, distances = tree.query_nearest(point, all_matches=True, return_distance=True)
        index = min(zip(indices.tolist(), distances.tolist()), key=lambda row: (row[1], keys[row[0]]))[0]
        line, key = lines[index], keys[index]
        fraction = min(1.0, max(0.0, line.project(point, normalized=True)))
        position = line.interpolate(fraction, normalized=True)
        snapped_lon, snapped_lat = BACKWARD.transform(position.x, position.y)
        distance = abs(GEOD.inv(lon, lat, snapped_lon, snapped_lat)[2])
        if distance > graph.policy.snap_max_m:
            snaps[c["id"]] = dict(original, status="unsnappable_coordinate", snap_distance_m=distance)
            continue
        cuts[key].add(fraction)
        snaps[c["id"]] = dict(original, status="snapped", segment=list(key), fraction=fraction,
                              snap_distance_m=distance, snapped_longitude=snapped_lon, snapped_latitude=snapped_lat)
    nodes, positions, next_id = dict(graph.nodes), {}, -1
    for key in keys:
        u, v = graph.segments[key]
        for fraction in sorted(cuts[key] | {0.0, 1.0}):
            if fraction in {0.0, 1.0}:
                identifier = u if fraction == 0 else v
            else:
                identifier, next_id = next_id, next_id - 1
                p = geometries[key].interpolate(fraction, normalized=True)
                lon, lat = BACKWARD.transform(p.x, p.y)
                nodes[identifier] = {"lon": lon, "lat": lat}
            positions[key, fraction] = identifier
    if len(nodes) > guard.limits.max_nodes:
        raise ValueError("Virtual-node cap reached")
    edges = []
    for edge in graph.edges:
        fractions = sorted(cuts[edge.segment] | {0.0, 1.0})
        original_u, _ = graph.segments[edge.segment]
        if edge.u != original_u:
            fractions.reverse()
        for start, end in zip(fractions, fractions[1:]):
            ratio = abs(end - start)
            edges.append(replace(edge, u=positions[edge.segment, start], v=positions[edge.segment, end],
                                 length_m=edge.length_m * ratio, time_s=edge.time_s * ratio))
            if len(edges) > guard.limits.max_edges:
                raise ValueError("Split-edge cap reached")
    for snap in snaps.values():
        if snap["status"] == "snapped":
            snap["node"] = positions[tuple(snap["segment"]), snap["fraction"]]
    return replace(graph, nodes=nodes, edges=sorted(edges, key=lambda e: (e.way, e.segment, e.u, e.v)), snaps=snaps)
