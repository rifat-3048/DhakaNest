"""Append-only revision paths and the preserved first-delivery checkpoint."""

from pathlib import Path
import shutil
from research.document_authoring.prepare import ROOT, read, save, sha

OLD = ROOT / "research/results/supervisor_documents_v1"
OUT = ROOT / "research/results/supervisor_documents_v2"
HERE = Path(__file__).resolve().parent


def begin():
    if OUT.exists():
        raise FileExistsError("Preserve an existing revision directory")
    protected = read(OLD / "source_protection_before.json")
    for relative, expected in read(OLD / "checksums.json").items():
        path = OLD / relative
        if sha(path) != expected:
            raise ValueError("Delivered version differs: " + relative)
        protected[path.relative_to(ROOT).as_posix()] = expected
    protected[(OLD / "checksums.json").relative_to(ROOT).as_posix()] = sha(OLD / "checksums.json")
    for p in (ROOT / "research/document_authoring").iterdir():
        if p.is_file(): protected[p.relative_to(ROOT).as_posix()] = sha(p)
    for name, expected in protected.items():
        if sha(ROOT / name) != expected: raise ValueError("Protected input drift: " + name)
    OUT.mkdir()
    save(OUT / "protected_before.json", protected)
    save(OUT / "revision_basis.json", {"original_delivery_manifest_sha256": sha(OLD / "delivery_manifest.json"),
         "original_archive_sha256": sha(OLD / "DhakaNest_Supervisor_Review_Package.zip"),
         "source": "supervisor_documents_v1/sources/v4", "mode": "targeted paragraph, equation and presentation revision", "no_experiments": True})
    shutil.copy2(Path("C:/Users/RIFAT/.codex/attachments/9192b5a5-41ed-4877-91dd-a668d969dde4/Pasted text.txt"), OUT / "revision_requirements.txt")
    for name in ("source_to_claim_index.json", "claim_to_evidence.json", "verified_tables.json", "source_reconciliation.json", "citation_validation.json", "reconciliation_findings.json"):
        shutil.copy2(OLD / name, OUT / name)
    # Original visual data and assets remain byte-identical. Captions are revised
    # separately, in the new figure registry, not inside historical images.
    shutil.copytree(OLD / "figures", OUT / "figures")
    print(f"Preserved first delivery and {len(protected)} protected source files")


if __name__ == "__main__": begin()
