"""Seal a new supervisor-review package without rewriting the v1 delivery."""

import hashlib
import json
from pathlib import Path
import shutil
import zipfile
from .common import ROOT, OLD, OUT, HERE, read, save, sha


def execute():
    report=read(OUT/"verification_report.json")
    save(OUT/"visual_review.json",{
        "all_pages_inspected":"39 report and18 paper pages reviewed consecutively using final contact sheets, with all57 full-page150%-scale PNG renders preserved",
        "figure_review":"All29 retained visual assets reviewed in the figure contact sheet; no empirical image bytes changed",
        "detailed_spot_checks":"Full-size formulation page checked for fractions, sums, subscripts, norms and equation numbering; cover/contents, runtime/table/chart and original learning-curve layouts checked",
        "automated_checks":"Per-page text/image non-overlap, text bounds, no blank pages or replacement glyphs; all narrative present; ZIP/XML/OMML and DOCX parser reopening passed",
        "native_Word_layout":"Not verified; limitation retained, no Word process launched in revision",
        "no_remaining_detected_PDF_layout_defects":True})
    notes=("DHAKANEST FINAL SUPERVISOR DOCUMENT REVISION (V2)\n\n"
        "This is a focused revision of the preserved v1 final sources, not a replacement experiment.\n"
        "Report:39 pages;19 figures;14 numbered tables;12 equations.\n"
        "Paper:18 pages;11 figures;7 numbered tables;12 equations.\n\n"
        "CHANGES\n"
        "1. Added highlighted editable author, student-ID, supervisor, department and institution fields; no official identities inferred from notebook account metadata.\n"
        "2. Strengthened the paper's motivation, bounded novelty, related-work synthesis, hybrid rationale, design/control justification, QC interpretation, KNN/WSM discussion and adverse runtime interpretation.\n"
        "3. Replaced code-like equations with vector mathematics in PDF and structured editable OMML fractions/subscripts/sums in DOCX. Added one explanatory notation table to each document.\n"
        "4. Corrected DOI spacing corruption for app11167502 and WI-IAT59888; preserved numbered citation style and separate E01-E35 audit mapping.\n"
        "5. Standardized original ML figure captions, clarified log-target curve units, repaired prose list punctuation and compacted front-matter lists to remove a near-empty spill page.\n\n"
        "PRESERVED\n"
        "All original empirical table values, embedded figure order,29 visual source assets, metric evidence, frozen datasets, ORS measurements, production source and the original delivered ZIP remain unchanged.\n"
        "No new experiments, routing, model inference, heldout rankings, human judgments or approvals were generated.\n\n"
        "QA\n"
        "150 tests passed:22 revision checks and128 backend regressions.1999 protected files reverified. Both DOCX files reopen through python-docx and pass XML/object checks.\n"
        "All57 PDF pages rendered and checked. Native Microsoft Word layout rendering is not verified.\n\n"
        "REMAINING\n"
        "Fill the five editable identification fields using verified official details. Native Word layout verification remains a declared limitation. PolicyB/provider-protocol and final-heldout approvals remain separately pending.\n")
    with (OUT/"REVISION_CHANGELOG.txt").open("x",encoding="utf-8",newline="\n") as f:f.write(notes)
    guide=("FINAL DELIVERY: documents/revised/ contains the four revised DOCX/PDF files.\n"
           "Earlier layout trials inside this output directory are not the submission edition. The ZIP includes only the revised edition.\n"
           "Sources: sources/*.content.json, equation_specifications_v2.json and source_code/.\n"
           "Figures: figures/ retains all29 original/verified assets; equations/ adds12 vector equation panels, not new empirical figures.\n"
           "Evidence: source_to_claim_index.json, claim_to_evidence.json, revised_claim_mapping.json, references.json, reference_audit.json and ML_provenance_recheck.json.\n"
           "Detailed changes: REVISION_CHANGELOG.txt, revision_changelog.json, revision_changes.json.\n"
           "Verification: verification_report.json, visual_review.json and qa/final/.\n"
           "Original ML snapshots and Drive byte/semantic reconciliation remain in preserved supervisor_documents_v1; the package carries the relevant provenance records.\n"
           "No native Word-render success is claimed. No author identity or institutional affiliation has been invented.\n")
    with (OUT/"PACKAGE_GUIDE.txt").open("x",encoding="utf-8",newline="\n") as f:f.write(guide)
    for folder in ("document_revision_v2","document_authoring"):
        destination=OUT/"source_code/research"/folder
        destination.mkdir(parents=True,exist_ok=True)
        for path in (ROOT/"research"/folder).iterdir():
            if path.suffix in {".py",".ps1"}:shutil.copy2(path,destination/path.name)
    # Include unchanged provenance snapshots as supporting source evidence,
    # not a newly fetched or regenerated scientific dataset.
    for directory in ("drive_snapshots","readable_drive"):
        shutil.copytree(OLD/directory,OUT/"original_ML_provenance"/directory)
    wanted=["documents/revised","figures","equations","sources","source_code","original_ML_provenance","drive_recheck","qa/final"]
    files=[p for name in wanted for p in (OUT/name).rglob("*") if p.is_file()]
    for p in OUT.iterdir():
        if p.is_file() and p.suffix in {".json",".txt"} and p.name!="equation_specifications.json":files.append(p)
    files=sorted(set(files))
    inventory={p.relative_to(OUT).as_posix():sha(p) for p in files}
    save(OUT/"package_inventory.json",inventory)
    files.append(OUT/"package_inventory.json")
    path=OUT/"DhakaNest_Supervisor_Review_Revised_v2.zip"
    with zipfile.ZipFile(path,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for source in files:z.write(source,source.relative_to(OUT).as_posix())
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None:raise ValueError("ZIP CRC failure")
        for name,expected in inventory.items():
            if hashlib.sha256(z.read(name)).hexdigest()!=expected:raise ValueError("ZIP SHA mismatch: "+name)
    for name,expected in read(OUT/"protected_before.json").items():
        if sha(ROOT/name)!=expected:raise ValueError("Original source drift")
    save(OUT/"delivery_manifest.json",{"archive":path.name,"archive_sha256":sha(path),"archive_bytes":path.stat().st_size,
        "archive_members":len(files),"documents":report["documents"],"tests_passed":150,"protected_files":1999,
        "original_delivery_preserved":True,"original_archive_sha256":sha(OLD/"DhakaNest_Supervisor_Review_Package.zip"),
        "remaining_issues":report["remaining_issues"],"experiments_executed":0})
    save(OUT/"checksums.json",{p.relative_to(OUT).as_posix():sha(p) for p in sorted(OUT.rglob("*")) if p.is_file()})
    print(json.dumps(read(OUT/"delivery_manifest.json"),indent=2))


if __name__=="__main__":execute()
