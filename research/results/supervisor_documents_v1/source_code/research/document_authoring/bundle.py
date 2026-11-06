"""Freeze the reviewed documents, their source/claim index and supporting assets."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

from .prepare import ROOT, OUT, read, save, sha
from .render import NAMES


def package():
    d=read(OUT/"verified_tables.json")
    qa=read(OUT/"qa/final/verification_report.json")
    claims=[
        ("C01","ML data accounting",{"raw":28800,"removed_copies":13541,"quarantined":11,"processed":15248},["E01","E02","E03"],"Duplicate-group members and removed copies are different counts"),
        ("C02","Grouped ML partitions",{"train":10668,"validation":2289,"test":2291},["E02","E03","E29"],"Distribution-balanced grouped split, not temporal external validation"),
        ("C03","Candidate validation accuracy",{k:v["recomputed_validation"] for k,v in d["candidates"].items()},["E04","E05","E06","E07"],"Common validation population; no invented between-model significance"),
        ("C04","Tested XGBoost candidate",d["official"],["E08","E09","E29"],"Candidate identity is NOT the production-refit identity"),
        ("C05","Production refit",{"rows":12957,"test_rows_used":0,"estimators":468},["E10"],"Recorded artifact verification; no new inference or refit"),
        ("C06","Genuine ORS acquisition",{"physical_routes":30000,"logical_routes":30000,"HTTP_responses":27,"response_cells_including_probes":30004,"engine":"9.10.0"},["E12"],"Not OSRM or observed traffic"),
        ("C07","PolicyB route QC",{"accepted":27283,"caveated":2481,"review":236,"long_snap":228,"zero":8},["E13","E14","E22"],"Candidate policy; approval false"),
        ("C08","Destination03 offset",{"provider_offset":None,"derived_separation_m":0.0325244238820218},["E14"],"Derived coordinate separation kept distinct from absent provider field"),
        ("C09","Development feasibility",d["verification"]["QC"],["E13","E16"],"Unknowns not recoded as infeasible; profile-listing counts not unique routes"),
        ("C10","KNN candidate reduction",d["knn"],["E17","E25"],"Relevant-property retention unknown; no speedup implied"),
        ("C11","Controlled criterion ablations",d["verification"]["controlled_order_changes_vs_tie_matched_no_removal"],["E16","E20"],"Fixed shortlist; ID-tie-matched no-removal control"),
        ("C12","Robustness",d["robustness"],["E19"],"1080 executed applicable trials; descriptive only"),
        ("C13","Warm timing",d["timing"],["E15","E16","E18"],"1260 kernel measurements; different code-path overhead; no universal speed/scalability claim"),
        ("C14","Original raw counterexamples",{"original_pass":49,"original_total":54,"new_boundary_rejected":5},["E21","E33","E34"],"Historical failures preserved; production predicates not repaired"),
        ("C15","Strict frozen-input validation",d["stage21"]["validation"],["E21"],"Input integrity inspection of all200 does not unlock140 held-out rankings"),
        ("C16","Authorization state",d["readiness"],["E22","E27"],"Document authoring does not imply protocol or heldout approval"),
        ("C17","Official-test heterogeneity",{"rent":d["rent_segments"],"area":d["area_segments"],"support":d["support_segments"],"replay_checks":d["subgroup_checks"]},["E09","E23"],"All seven partitions replayed; descriptive results, not H6 inference"),
        ("C18","Drive/local reconciliation",{"semantic_matches":20,"new_useful_sources":8,"content_disagreements":0},["E11"],"Lifecycle-version and older README limitations separately documented"),
        ("C19","Scoring semantics",{"budget":"clip(1-rent/max_rent,0,1)","fairness":"clip(1-abs(stored_difference_percent)/30,0,1)","criteria":5,"KNN_dimensions":20},["E24","E25","E30","E31"],"Transport advisory excluded from budget; symmetric fairness is not a calibrated uncertainty score"),
    ]
    save(OUT/"claim_to_evidence.json",[{"id":i,"claim":claim,"verified_values":value,"evidence_ids":refs,"qualification":qualification} for i,claim,value,refs,qualification in claims])
    save(OUT/"reconciliation_findings.json",{
        "byte_and_semantic_matching":"See source_reconciliation.json; exact notebook transports and raw hash identities preserved separately from JSON/text equivalence",
        "duplicate_count_reconciliation":"17878 all group members -4337 representatives =13541 removed copies; no metric conflict",
        "segment_boundary":"below_15000 export label includes15000 because pandas cut is right-closed; documents show <=15000 and preserve original records",
        "candidate_cards":"Earlier candidate-stage 'test untouched' cards remain historical; later winner/test/production manifests establish subsequent lifecycle stages",
        "README_scope_difference":"Root README includes older rent-plus-travel affordability wording and small manually labeled demonstration language; current WSMv4 code and current research manifests determine the presented formula/evidence scope",
        "no_metric_cherry_picking":"CatBoost median-error advantage, XGBoost raw-target RMSE tradeoff, expensive-property error tail and WSM-all timing advantage are all reported",
        "missing_evidence":"Original market sampling frame/dates, independent human relevance, final-heldout outcomes, production-refit independent test and calibrated rent uncertainty not fabricated"})
    save(OUT/"visual_review.json",{
        "PDF_review":"All-page contact sheets reviewed; selected full-size pages inspected for equations, sources, table wrapping, figure labels and axes",
        "report_pages":38,"paper_pages":17,"example_full_size_pages":["paper5: formulation and equations","report29: timing table/chart and caveats","paper13: original ML training curves"],
        "automated_checks":"All narrative present in both formats; editable DOCX tables/equations/pictures counted; PDF page bounds/glyphs/empty pages checked",
        "native_Word_render":"Did not complete; no native-render success claimed; stalled process stopped and draft backup retained",
        "final_DOCX":"Fresh shared-source builds, not the modified draft from the failed Word attempt; static section outline avoids reliance on TOC field refresh"})
    guide=(
        "DHAKANEST SUPERVISOR REVIEW PACKAGE\n\n"
        "FINAL DOCUMENTS\n"
        "documents/final/DhakaNest_Complete_Research_and_Development_Report.docx\n"
        "documents/final/DhakaNest_Complete_Research_and_Development_Report.pdf (38 pages)\n"
        "documents/final/DhakaNest_Academic_Research_Paper.docx\n"
        "documents/final/DhakaNest_Academic_Research_Paper.pdf (17 pages)\n\n"
        "The repository output folder also retains earlier authoring drafts for traceability. Only documents/final is the delivery edition.\n\n"
        "CONTENTS\n"
        "29 source-linked figure assets, including17 original ML figures and12 new charts/schematics. New charts include PDF/SVG and source-data JSON.\n"
        "sources/v4/*.content.json contains the final shared editable prose/table/equation source. DOCX paragraphs, tables and native equation objects are editable.\n"
        "source_to_claim_index.json, claim_to_evidence.json and source_reconciliation.json map claims to repository paths/hashes and Drive URLs.\n"
        "drive_snapshots and readable_drive retain inspected ML evidence without modifying originals.\n"
        "source_code contains the research-only authoring scripts. These do not run rankings or models.\n\n"
        "QA AND SCOPE\n"
        "22 authoring tests and50 backend scoring/explanation regressions passed. All1772 protected files match the pre-authoring checkpoint.\n"
        "PDFs were rendered and visually inspected. DOCX XML/content/objects were checked; native Microsoft Word rendering did not finish, so that layout verification is not claimed.\n"
        "The Word automation attempt and backup remain in the repository QA folder; it is not a required delivery/conversion step.\n"
        "Author/university/supervisor identities were not supplied; the documents use DhakaNest Project rather than invent personal or institutional details.\n"
        "All140 final-heldout recommendation profiles remain locked. Document creation grants no protocol, PolicyB or heldout approval.\n"
        "No new model inference, retraining, routing acquisition, fabricated judgments or statistical significance is included.\n\n"
        "REPRODUCTION\n"
        "See authoring_environment.json for exact isolated document-tool versions. Run source-integrity/numerical tests from the repository root with the recorded environment.\n"
        "The generators refuse to overwrite existing output versions; choose a new output version before a full regeneration.\n"
        "Frozen source datasets and provider receipts remain in the original repository; this package supplies locators rather than duplicating all large scientific inputs.\n")
    with (OUT/"PACKAGE_GUIDE.txt").open("x",encoding="utf-8",newline="\n") as f:f.write(guide)
    code_dir=OUT/"source_code/research/document_authoring"
    code_dir.mkdir(parents=True,exist_ok=True)
    for path in Path(__file__).parent.iterdir():
        if path.suffix in {".py",".ps1"}:
            target=code_dir/path.name
            if target.exists():raise FileExistsError(target)
            shutil.copy2(path,target)
    wanted=["documents/final","figures","sources/v4","source_code","drive_snapshots","readable_drive","qa/final"]
    files=[]
    for directory in wanted:
        files.extend(p for p in (OUT/directory).rglob("*") if p.is_file())
    names=["PACKAGE_GUIDE.txt","source_to_claim_index.json","claim_to_evidence.json","source_reconciliation.json","reconciliation_findings.json",
           "verified_tables.json","figure_registry.json","authoring_environment.json","citation_validation.json","visual_review.json","source_protection_before.json",
           "git_before.json","final_render_manifest_v2.json"]
    files.extend(OUT/name for name in names)
    inventory={p.relative_to(OUT).as_posix():sha(p) for p in sorted(files)}
    save(OUT/"package_inventory.json",inventory)
    files.append(OUT/"package_inventory.json")
    archive=OUT/"DhakaNest_Supervisor_Review_Package.zip"
    with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for path in sorted(files):z.write(path,path.relative_to(OUT).as_posix())
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None:raise ValueError("ZIP CRC failure")
        for name,expected in inventory.items():
            if hashlib.sha256(z.read(name)).hexdigest()!=expected:raise ValueError("Package checksum mismatch: "+name)
    save(OUT/"delivery_manifest.json",{"archive":archive.name,"archive_sha256":sha(archive),"archive_bytes":archive.stat().st_size,
         "final_documents":[(p.relative_to(OUT).as_posix()) for p in sorted((OUT/"documents/final").iterdir())],
         "files_in_archive":len(files),"source_revision":"v4","QA":qa["verdict"],"tests_passed":72,"protected_files":1772,
         "heldout_rankings":0,"methodology_approval_granted":False})
    save(OUT/"checksums.json",{p.relative_to(OUT).as_posix():sha(p) for p in sorted(OUT.rglob("*")) if p.is_file()})
    print(json.dumps(read(OUT/"delivery_manifest.json"),indent=2))


if __name__=="__main__":package()
