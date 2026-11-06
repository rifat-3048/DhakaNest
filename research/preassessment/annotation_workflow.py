"""Private consent state, immutable audit events and blind presentation helpers.

No collection endpoint is provided. DPAPI protects private state for the current
Windows user, not against that user's administrator or malicious local code.
"""

import ctypes as c
from ctypes import wintypes as w
import json
from pathlib import Path
import re
import secrets

from research.benchmark.common import digest, encode
from research.noncommute.annotation import assert_blind, validate_responses


def crypt(data, decrypt=False):
    if __import__("os").name != "nt":
        raise OSError("Windows DPAPI required; no plaintext fallback")
    class Blob(c.Structure):
        _fields_ = [("size", w.DWORD), ("data", c.POINTER(c.c_ubyte))]
    dll = c.WinDLL("crypt32", use_last_error=True)
    kernel = c.WinDLL("kernel32", use_last_error=True)
    kernel.LocalFree.argtypes, kernel.LocalFree.restype = [c.c_void_p], c.c_void_p
    buffer = c.create_string_buffer(data)
    source = Blob(len(data), c.cast(buffer, c.POINTER(c.c_ubyte)))
    target = Blob()
    if decrypt:
        fn = dll.CryptUnprotectData
        fn.argtypes = [c.POINTER(Blob), c.c_void_p, c.c_void_p, c.c_void_p, c.c_void_p, w.DWORD, c.POINTER(Blob)]
        ok = fn(c.byref(source), None, None, None, None, 1, c.byref(target))
    else:
        fn = dll.CryptProtectData
        fn.argtypes = [c.POINTER(Blob), w.LPCWSTR, c.c_void_p, c.c_void_p, c.c_void_p, w.DWORD, c.POINTER(Blob)]
        ok = fn(c.byref(source), "DhakaNest private research state", None, None, None, 1, c.byref(target))
    if not ok:
        raise c.WinError(c.get_last_error())
    try:
        return c.string_at(target.data, target.size)
    finally:
        kernel.LocalFree(target.data)


def write_private(path, value):
    with Path(path).open("xb") as stream:
        stream.write(crypt(encode(value).encode()))


def read_private(path):
    return json.loads(crypt(Path(path).read_bytes(), decrypt=True))


def new_opaque_id():
    return "assessor-" + secrets.token_hex(16)


class AuditHistory:
    """New encrypted event per revision; deterministic idempotency on resume."""
    def __init__(self, directory):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.events = []
        previous = None
        for path in sorted(self.directory.glob("*.dpapi")):
            event = read_private(path)
            content = {k: v for k, v in event.items() if k != "sha256"}
            if event["sha256"] != digest(content) or event["previous"] != previous or event["sequence"] != len(self.events):
                raise ValueError("Broken encrypted audit history")
            if path.name != f"{len(self.events):06}.dpapi":
                raise ValueError("Missing or reordered audit event")
            self.events.append(event)
            previous = event["sha256"]

    def append(self, kind, payload, key):
        if kind not in {"consent", "withdrawal", "response_import", "correction", "adjudication"}:
            raise ValueError("Unknown audit action")
        prior = next((e for e in self.events if e["key"] == key), None)
        if prior:
            if prior["kind"] != kind or prior["payload"] != payload:
                raise ValueError("Conflicting resume/correction requires a new key")
            return prior
        event = {"sequence": len(self.events), "kind": kind, "payload": payload, "key": key,
                 "previous": self.events[-1]["sha256"] if self.events else None}
        event["sha256"] = digest(event)
        write_private(self.directory / f"{len(self.events):06}.dpapi", event)
        self.events.append(event)
        return event


def consent_active(registry, assessor, pair_id):
    r = registry.get("assessors", {}).get(assessor)
    return bool(r and r.get("status") == "active" and r.get("adult") is True
                and r.get("independent") is True and r.get("consent_reference")
                and pair_id in r.get("assigned_pairs", []) and pair_id not in r.get("conflicted_pairs", []))


def withdrawn_copy(registry, assessor):
    value = json.loads(json.dumps(registry))
    if assessor not in value["assessors"]:
        raise ValueError("Unknown assessor")
    value["assessors"][assessor]["status"] = "withdrawn"
    return value


def present_profile(records, order_key):
    import random
    if len(records) < 24 or len({r["pair_id"] for r in records}) != len(records):
        raise ValueError("Main-study presentation requires >=24 unique pairs; usability uses its existing schedule")
    rows = sorted(records, key=lambda r: r["pair_id"])
    random.Random(order_key).shuffle(rows)
    repeat = min(rows[:len(rows) // 2], key=lambda r: digest([order_key, r["pair_id"]]))
    public, mapping = [], []
    for j, row in enumerate(rows + [repeat]):
        identifier = "presentation-" + digest([order_key, row["pair_id"], j])[:24]
        public.append({"presentation_id": identifier, **{k: v for k, v in row.items() if k not in {"pair_id", "profile_id", "listing_id"}}})
        mapping.append({"presentation_id": identifier, "pair_id": row["pair_id"], "repeat": j == len(rows)})
    assert_blind(public)
    return public, mapping


def decode_presentations(rows, mapping, registry, *, source_type):
    index = {r["presentation_id"]: r for r in mapping}
    if len(index) != len(mapping):
        raise ValueError("Duplicate mapping")
    first, repeat, seen = [], [], set()
    for row in rows:
        pid, aid = row.get("presentation_id"), row.get("assessor_id")
        if pid not in index or (pid, aid) in seen:
            raise ValueError("Duplicate or unknown submission")
        seen.add((pid, aid))
        r = {k: v for k, v in row.items() if k != "presentation_id"}
        r["pair_id"] = index[pid]["pair_id"]
        if r.get("source_type") != source_type:
            raise ValueError("Response source mismatch")
        validate_responses([r], {r["pair_id"]}, synthetic_only=source_type == "synthetic_fixture")
        if consent_active(registry, aid, r["pair_id"]):
            (repeat if index[pid]["repeat"] else first).append(r)
    validate_responses(first, {r["pair_id"] for r in mapping}, synthetic_only=source_type == "synthetic_fixture")
    return first, repeat
