"""Disposable OSM XML/PBF fixtures, never benchmark road measurements."""

from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, ElementTree

from ..graph import BACKWARD, FORWARD, Policy, build_graph, snap_coordinates
from ..integrity import digest, physical_key


def node(x, y=0, **tags):
    ox, oy = FORWARD.transform(90.4, 23.8)
    lon, lat = BACKWARD.transform(ox + x, oy + y)
    return dict(tags, lat=lat, lon=lon)


def way(identifier, refs, **tags):
    return {"id": identifier, "nodes": refs, "tags": {"highway": "residential", **tags}}


def coordinate(identifier, value):
    return {"id": identifier, "latitude": value["lat"], "longitude": value["lon"]}


def prepared(guard, nodes=None, ways=None, restrictions=(), issues=(), coordinates=None, policy=None):
    nodes = nodes or {1: node(0), 2: node(100), 3: node(200)}
    ways = ways if ways is not None else [way(1, [1, 2, 3])]
    coordinates = coordinates or [coordinate(str(i), value) for i, value in sorted(nodes.items())]
    graph = build_graph(nodes, ways, list(restrictions), list(issues), policy or Policy(), guard,
                        digest({"nodes": nodes, "ways": ways, "source_type": "synthetic_fixture"}))
    return snap_coordinates(graph, coordinates, guard)


def workload(graph, pairs):
    physical, logical = [], []
    for origin, target in pairs:
        key = physical_key(graph.snaps[origin], graph.snaps[target])
        physical.append({"physical_key": key, "origin_id": origin, "destination_id": target})
        logical.append({"logical_pair_id": "logical-" + digest([origin, target]), "physical_key": key,
                        "listing_id": origin, "destination_id": target})
    return physical, logical


def write_osm(path, nodes, ways, relations=(), *, pbf=False):
    path = Path(path)
    if pbf:
        import osmium
        with osmium.SimpleWriter(str(path)) as writer:
            for identifier, n in sorted(nodes.items()):
                writer.add_node(osmium.osm.mutable.Node(id=identifier, version=1, location=(n["lon"], n["lat"]),
                                tags={k: v for k, v in n.items() if k not in {"lat", "lon"}}))
            for w in ways:
                writer.add_way(osmium.osm.mutable.Way(id=w["id"], version=1, nodes=w["nodes"], tags=w["tags"]))
            for identifier, members, tags in relations:
                writer.add_relation(osmium.osm.mutable.Relation(id=identifier, version=1, members=members, tags=tags))
    else:
        root = Element("osm", version="0.6", generator="DhakaNest-StageB-synthetic-fixture")
        for identifier, n in sorted(nodes.items()):
            item = SubElement(root, "node", id=str(identifier), version="1", lat=str(n["lat"]), lon=str(n["lon"]))
            for k, v in sorted(n.items()):
                if k not in {"lat", "lon"}:
                    SubElement(item, "tag", k=k, v=v)
        for w in ways:
            item = SubElement(root, "way", id=str(w["id"]), version="1")
            for ref in w["nodes"]:
                SubElement(item, "nd", ref=str(ref))
            for k, v in sorted(w["tags"].items()):
                SubElement(item, "tag", k=k, v=v)
        for identifier, members, tags in relations:
            item = SubElement(root, "relation", id=str(identifier), version="1")
            for kind, ref, role in members:
                SubElement(item, "member", type={"n": "node", "w": "way"}[kind], ref=str(ref), role=role)
            for k, v in sorted(tags.items()):
                SubElement(item, "tag", k=k, v=v)
        ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)
    return path
