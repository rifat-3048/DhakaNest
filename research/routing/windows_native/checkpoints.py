"""Immutable destination checkpoints, atomic publication and explicit failure records."""

from contextlib import contextmanager
from dataclasses import asdict
import json
import os
from pathlib import Path
import tempfile

from .integrity import RESEARCH, digest, physical_key, read_json, sha
from .routing import Router

HERE = Path(__file__).resolve().parent


def publish(path, value):
    body = (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    if path.exists():
        if path.read_bytes() != body:
            raise ValueError("Immutable output conflict")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(path.suffix + ".part")
    if partial.exists():
        raise RuntimeError("Incomplete write detected; preserve and inspect before resumption")
    with partial.open("xb") as stream:
        stream.write(body)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(partial, path)


class Store:
    def __init__(self, root, binding):
        self.root = Path(root).resolve()
        allowed = self.root.is_relative_to(HERE / "runtime") or self.root.is_relative_to(Path(tempfile.gettempdir()).resolve())
        if not allowed or self.root.is_relative_to(RESEARCH / "datasets"):
            raise PermissionError("Checkpoints must be disposable research runtime/test storage, never frozen benchmarks")
        self.root.mkdir(parents=True, exist_ok=True)
        self.binding = binding
        self.binding_hash = digest(binding)

    @contextmanager
    def writer(self):
        import msvcrt
        with (self.root / "writer.lock").open("a+b") as stream:
            if stream.tell() == 0:
                stream.write(b"0")
                stream.flush()
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            try:
                if list(self.root.glob("*.part")):
                    raise RuntimeError("Incomplete checkpoint publication detected")
                publish(self.root / "binding.json", {"binding": self.binding, "sha256": self.binding_hash})
                yield
            finally:
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)

    def path(self, destination):
        return self.root / (digest(destination) + ".checkpoint.json")

    def load(self, destination, expected_keys):
        path = self.path(destination)
        if not path.exists():
            return None
        marker = path.with_name(path.name + ".commit.json")
        if not marker.is_file() or read_json(marker) != {"sha256": sha(path), "binding_sha256": self.binding_hash}:
            raise ValueError("Checkpoint commit checksum missing or corrupt; incomplete publication rejected")
        value = read_json(path)
        if value["binding_sha256"] != self.binding_hash or value["destination"] != destination or value["payload_sha256"] != digest(value["rows"]):
            raise ValueError("Corrupt or incompatible checkpoint")
        keys = [r["physical_key"] for r in value["rows"]]
        if len(set(keys)) != len(keys) or set(keys) != set(expected_keys):
            raise ValueError("Missing/duplicate/conflicting checkpoint measurements")
        return value["rows"]

    def save(self, destination, rows):
        path = self.path(destination)
        publish(path, {"destination": destination, "binding_sha256": self.binding_hash,
                "rows": rows, "payload_sha256": digest(rows)})
        publish(path.with_name(path.name + ".commit.json"), {"sha256": sha(path), "binding_sha256": self.binding_hash})


def run_fixture(graph, physical, logical, root, guard, *, after_checkpoint=None):
    """Stage B bounded fixture execution only. No real/frozen full-acquisition entrypoint."""
    if not guard.synthetic or len(physical) > guard.limits.max_pairs or len(logical) > guard.limits.max_pairs:
        raise PermissionError("Stage B synthetic pair ceiling; real acquisition not authorized")
    keys = [r["physical_key"] for r in physical]
    if len(set(keys)) != len(keys) or len({r["logical_pair_id"] for r in logical}) != len(logical) or any(r["physical_key"] not in keys for r in logical):
        raise ValueError("Workload identifiers are duplicated or unmapped")
    for row in physical:
        origin, target = graph.snaps[row["origin_id"]], graph.snaps[row["destination_id"]]
        if row["physical_key"] != physical_key(origin, target):
            raise ValueError("Original physical key differs from exact input coordinates")
    import importlib.metadata as metadata
    binding = {"graph_sha256": graph.fingerprint, "physical": physical, "logical": logical,
               "engine_source_sha256": digest({name: sha(HERE / name) for name in
                    ("__init__.py", "integrity.py", "safety.py", "graph.py", "osm.py", "routing.py", "checkpoints.py")}),
               "environment_lock_sha256": sha(HERE / "requirements-windows.lock.txt"),
               "source_sha256": graph.source_sha256, "policy": asdict(graph.policy), "snap_records": graph.snaps,
               "exclusions": graph.exclusions, "unsupported_semantics": graph.issues,
               "source_type": "synthetic_fixture", "methodology_approved": False,
               "versions": {name: metadata.version(name) for name in ("osmium", "numpy", "scipy", "pyproj", "shapely")}}
    store = Store(root, binding)
    groups = {}
    for row in physical:
        groups.setdefault(row["destination_id"], []).append(row)
    router = Router(graph, guard)
    all_rows = []
    with store.writer():
        for destination, pairs in sorted(groups.items()):
            expected = [r["physical_key"] for r in pairs]
            cached = store.load(destination, expected)
            if cached is not None:
                all_rows.extend(cached)
                continue
            try:
                search = router.destination(destination)
                rows = [dict(row, **search.route(row["origin_id"])) for row in sorted(pairs, key=lambda r: r["physical_key"])]
                guard.check()
            except Exception as error:
                publish(store.root / (digest(destination) + ".failure.json"), {
                    "status": "processing_error", "exception_type": type(error).__name__, "message": str(error),
                    "destination": destination, "binding_sha256": store.binding_hash})
                raise
            store.save(destination, rows)
            all_rows.extend(rows)
            if after_checkpoint:
                after_checkpoint(destination)
        if len(all_rows) != len(physical) or {r["physical_key"] for r in all_rows} != set(keys):
            raise ValueError("Final pair coverage differs")
        result = {"binding_sha256": store.binding_hash, "source_type": "synthetic_fixture",
                  "physical": sorted(all_rows, key=lambda r: r["physical_key"]), "logical": logical,
                  "checkpoint_sha256": {d: sha(store.path(d)) for d in sorted(groups)}}
        publish(store.root / "fixture-results.json", result)
        return result
