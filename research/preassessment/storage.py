"""Bounded deterministic checkpoints: source binding, checksums, no overwrite."""

import os
from pathlib import Path
import re
from research.benchmark.common import digest, encode, read


class Checkpoints:
    def __init__(self, directory, binding):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.binding = digest(binding)
        path = self.directory / "binding.json"
        if path.exists():
            if read(path) != {"binding": self.binding}:
                raise ValueError("Checkpoint input/config binding changed")
        else:
            with path.open("x", encoding="utf-8") as stream:
                stream.write(encode({"binding": self.binding}))

    def path(self, key):
        if not re.fullmatch(r"[A-Za-z0-9_-]+", key):
            raise ValueError("Unsafe checkpoint key")
        return self.directory / (key + ".json")

    def get(self, key):
        path = self.path(key)
        if path.with_suffix(".part").exists():
            raise ValueError("Partial checkpoint retained for inspection")
        if not path.exists():
            return None
        value = read(path)
        if value["binding"] != self.binding or digest(value["payload"]) != value["payload_sha256"]:
            raise ValueError("Corrupt checkpoint")
        return value["payload"]

    def put(self, key, value):
        existing = self.get(key)
        if existing is not None:
            if existing != value:
                raise ValueError("Conflicting checkpoint publication")
            return existing
        path = self.path(key)
        part = path.with_suffix(".part")
        with part.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(encode({"binding": self.binding, "payload": value, "payload_sha256": digest(value)}))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(part, path)
        return value
