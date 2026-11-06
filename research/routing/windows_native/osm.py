"""Streaming PyOsmium ingestion into disk-backed SQLite, Stage B fixtures only."""

from dataclasses import dataclass
import json
import math
from pathlib import Path
import sqlite3

import osmium

from .graph import Restriction, build_graph
from .integrity import sha


@dataclass(frozen=True)
class FixturePermit:
    sha256: str
    source_type: str = "synthetic_fixture"


def ingest(path, database, policy, guard, permit):
    path, database = Path(path), Path(database)
    guard.check()
    if not guard.synthetic or permit.source_type != "synthetic_fixture" or permit.sha256 != sha(path):
        raise PermissionError("Only checksum-bound declared synthetic fixtures are authorized")
    if path.stat().st_size > guard.limits.max_source_bytes:
        raise ValueError("Fixture source exceeds Stage B byte cap")
    if database.exists():
        raise FileExistsError("Never reuse a partially constructed graph database")
    database.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(database)
    con.executescript("CREATE TABLE nodes(id INTEGER PRIMARY KEY,lat REAL,lon REAL,tags TEXT);"
                      "CREATE TABLE ways(id INTEGER PRIMARY KEY,refs TEXT,tags TEXT);"
                      "CREATE TABLE relations(id INTEGER PRIMARY KEY,members TEXT,tags TEXT);"
                      "CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);")
    counts = {"node": 0, "way": 0, "relation": 0}
    class Handler(osmium.SimpleHandler):
        def node(self, node):
            guard.check()
            counts["node"] += 1
            if counts["node"] > guard.limits.max_nodes:
                raise ValueError("Node cap exceeded before graph allocation")
            if node.id <= 0 or not node.location.valid():
                raise ValueError("Missing/unsupported node location or identifier")
            lat, lon = node.location.lat, node.location.lon
            if not math.isfinite(lat) or not math.isfinite(lon) or not -90 <= lat <= 90 or not -180 <= lon <= 180:
                raise ValueError("Invalid node coordinates")
            con.execute("INSERT INTO nodes VALUES(?,?,?,?)", (node.id, lat, lon, json.dumps(dict(node.tags), sort_keys=True)))
        def way(self, way):
            guard.check()
            counts["way"] += 1
            if counts["way"] > guard.limits.max_edges or len(way.nodes) > guard.limits.max_nodes:
                raise ValueError("Way allocation cap exceeded")
            refs = [n.ref for n in way.nodes]
            con.execute("INSERT INTO ways VALUES(?,?,?)", (way.id, json.dumps(refs), json.dumps(dict(way.tags), sort_keys=True)))
        def relation(self, relation):
            guard.check()
            counts["relation"] += 1
            if counts["relation"] > guard.limits.max_edges or len(relation.members) > guard.limits.max_nodes:
                raise ValueError("Relation cap exceeded")
            con.execute("INSERT INTO relations VALUES(?,?,?)", (relation.id,
                        json.dumps([(m.type, m.ref, m.role) for m in relation.members]), json.dumps(dict(relation.tags), sort_keys=True)))
    try:
        Handler().apply_file(str(path))  # No all-country node location cache; IDs persist on disk.
        nodes = {identifier: dict(json.loads(tags), lat=lat, lon=lon) for identifier, lat, lon, tags in con.execute("SELECT * FROM nodes ORDER BY id")}
        ways = [{"id": identifier, "nodes": json.loads(refs), "tags": json.loads(tags)} for identifier, refs, tags in con.execute("SELECT * FROM ways ORDER BY id")]
        restrictions, issues = [], []
        for _, members_text, tags_text in con.execute("SELECT * FROM relations ORDER BY id"):
            tags = json.loads(tags_text)
            if tags.get("type") != "restriction":
                continue
            if {"motorcar", "motor_vehicle", "vehicle"} & set(tags.get("except", "").split(";")):
                continue
            members = json.loads(members_text)
            grouped = {role: [(kind, ref) for kind, ref, r in members if r == role] for role in ("from", "to", "via")}
            kind = tags.get("restriction:motorcar", tags.get("restriction:motor_vehicle", tags.get("restriction", "")))
            if any("conditional" in key for key in tags) or any(len(v) != 1 for v in grouped.values()) or grouped["from"][0][0] != "w" or grouped["to"][0][0] != "w" or grouped["via"][0][0] != "n":
                issues.append("unsupported_conditional_via_way_or_malformed_restriction")
                continue
            restrictions.append(Restriction(grouped["from"][0][1], grouped["to"][0][1], grouped["via"][0][1], kind))
        graph = build_graph(nodes, ways, restrictions, issues, policy, guard, permit.sha256)
        metadata = {"source_type": permit.source_type, "source_sha256": permit.sha256,
                    "source_bytes": path.stat().st_size, "format": path.suffix, "counts": counts,
                    "exclusions": graph.exclusions, "unsupported": graph.issues,
                    "coverage_uncertain": graph.coverage_uncertain, "complete": True}
        con.execute("INSERT INTO metadata VALUES('provenance',?)", (json.dumps(metadata, sort_keys=True),))
        con.commit()
        return graph, metadata
    except BaseException:
        con.rollback()  # Failed database remains evidence; never silently reused.
        raise
    finally:
        con.close()
