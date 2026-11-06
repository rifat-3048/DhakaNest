"""Protect local evidence and extract notebook code/output without executing cells."""

import csv
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "research/results/supervisor_documents_v1"


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=True, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


def notebook(path):
    nb = read(path)
    cells = []
    for i, cell in enumerate(nb.get("cells", [])):
        outputs = []
        for output in cell.get("outputs", []):
            text = output.get("text", output.get("data", {}).get("text/plain", []))
            if text:
                outputs.append("".join(text) if isinstance(text, list) else text)
        cells.append({"index": i, "type": cell["cell_type"], "source": "".join(cell.get("source", [])),
                      "execution_count": cell.get("execution_count"), "text_outputs": outputs})
    return {"file": str(path), "sha256": sha(path), "cells": cells, "executed_for_documentation": False}


def begin():
    if (OUT / "source_protection_before.json").exists():
        raise FileExistsError("Preserve the existing document source checkpoint")
    protected = read(ROOT / "research/results/nohuman_stage21_contract_v2/protected_inputs.json")
    for group in (ROOT / "ml", ROOT / "research/protocols", ROOT / "research/literature",
                  ROOT / "research/results/nohuman_stage21_contract_v1", ROOT / "research/results/nohuman_stage21_contract_v2",
                  ROOT / "research/results/nohuman_stage21_contract_delivery_v1"):
        for path in group.rglob("*"):
            if path.is_file() and "__pycache__" not in path.parts:
                protected[path.relative_to(ROOT).as_posix()] = sha(path)
    for name, expected in protected.items():
        if sha(ROOT / name) != expected:
            raise ValueError("Existing frozen source drift: " + name)
    save(OUT / "source_protection_before.json", protected)
    save(OUT / "local_notebook_extraction.json", {p.name: notebook(p) for p in sorted((ROOT / "ml/notebooks").glob("*.ipynb"))})
    git = {}
    for label, args in (("head", ["rev-parse", "HEAD"]), ("diff", ["diff", "--name-only"]), ("staged", ["diff", "--cached", "--name-only"])):
        git[label] = subprocess.run(["git", "-c", "safe.directory=" + ROOT.as_posix(), *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout
    save(OUT / "git_before.json", git)
    print(f"Protected {len(protected)} files; extracted notebook cells without execution")


if __name__ == "__main__":
    begin()
