"""Reconcile original Drive notebook bytes and evidence with local read-only sources."""

import base64
import csv
import hashlib
import io
import json
from .prepare import ROOT, OUT, read, save, sha


def reconcile():
    records = []
    for path in sorted((OUT / "drive_snapshots").glob("*.json")):
        item = read(path)
        if path.name.startswith("listing_"):
            continue
        raw = base64.b64decode(item["payload_base64"], validate=True) if item.get("payload_base64") else item.get("content", "").encode("utf-8")
        name = item["title"]
        candidates = list((ROOT / "ml").rglob(name))
        if name.endswith(".ipynb"):
            target = ROOT / "ml/notebooks" / name
        elif path.name.startswith("manifests__"):
            target = ROOT / "ml/evidence/manifests" / name
        elif path.name.startswith("metrics__"):
            target = ROOT / "ml/evidence/metrics" / name
        elif path.name.startswith("reports__"):
            target = ROOT / "ml/evidence/reports" / name
        else:
            target = candidates[0] if candidates else None
        decoded = raw.decode("utf-8-sig")
        match = None
        mode = "missing_local_copy"
        if target and target.exists():
            local = target.read_text(encoding="utf-8-sig")
            if name.endswith((".json", ".ipynb")):
                match, mode = json.loads(decoded) == json.loads(local), "parsed_JSON_semantic_comparison"
            elif name.endswith(".csv"):
                match = list(csv.reader(io.StringIO(decoded))) == list(csv.reader(io.StringIO(local)))
                mode = "parsed_CSV_cell_comparison"
            else:
                match, mode = decoded.replace("\r\n", "\n") == local.replace("\r\n", "\n"), "line_ending_normalized_text"
        records.append({"title": name, "drive_url": item["source_url"], "snapshot": path.relative_to(ROOT).as_posix(),
                        "drive_raw_sha256": hashlib.sha256(raw).hexdigest(),
                        "local_path": target.relative_to(ROOT).as_posix() if target and target.exists() else None,
                        "local_sha256": sha(target) if target and target.exists() else None,
                        "comparison": mode, "matches": match, "original_bytes_available": bool(item.get("payload_base64"))})
        # Retain a clean, readable derivative, not a rewritten original artifact.
        if name.endswith(".ipynb"):
            nb = json.loads(decoded)
            cells = [{"index": i, "type": c["cell_type"], "source": "".join(c.get("source", [])),
                      "text_outputs": ["".join(o.get("text", o.get("data", {}).get("text/plain", [])))
                                       for o in c.get("outputs", []) if o.get("text") or o.get("data", {}).get("text/plain")]}
                     for i, c in enumerate(nb.get("cells", []))]
            save(OUT / "readable_drive" / (name + ".json"), cells)
        elif decoded:
            save(OUT / "readable_drive" / (name + ".json"), {"content": decoded, "source_url": item["source_url"]})
    mismatches = [r for r in records if r["matches"] is False]
    summary = {"sources": records, "semantic_matches": sum(r["matches"] is True for r in records),
               "differences": mismatches, "new_useful_sources": [r for r in records if r["matches"] is None],
               "policy": "No favorable-metric substitution; Drive and local histories preserved; exact byte hashes separate from semantic equality; notebook cells not executed"}
    save(OUT / "source_reconciliation.json", summary)
    print(json.dumps({"semantic_matches": summary["semantic_matches"], "differences": [r["title"] for r in mismatches],
                      "new_useful_sources": [r["title"] for r in summary["new_useful_sources"]]}, indent=2))


if __name__ == "__main__":
    reconcile()
