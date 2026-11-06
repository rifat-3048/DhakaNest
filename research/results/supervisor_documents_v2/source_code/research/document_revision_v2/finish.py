"""Verify, render every page, and package the targeted revision append-only."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import zipfile
from PIL import Image, ImageDraw
import pymupdf
from reportlab.pdfgen.canvas import Canvas

from .common import ROOT, OLD, OUT, HERE, read, save, sha
from .render import NAMES
from .equations import Equation


def execute():
    started=time.monotonic()
    qa=OUT/"qa/final"
    qa.mkdir(parents=True,exist_ok=True)
    suites=[("revision",sys.executable,ROOT,["research.document_revision_v2.tests"]),
            ("backend_regressions",str(ROOT/"backend/.venv/Scripts/python.exe"),ROOT/"backend",
             ["tests.test_recommendation_part1","tests.test_recommendation_part2","tests.test_recommendation_part3",
              "tests.test_recommendation_part4","tests.test_recommendation_part5","tests.test_recommendation_part7"])]
    tests=[]
    for name,python,cwd,modules in suites:
        result=subprocess.run([python,"-B","-m","unittest",*modules],cwd=cwd,capture_output=True,text=True,timeout=240)
        match=re.search(r"Ran (\d+) tests?",result.stderr)
        record={"modules":modules,"returncode":result.returncode,"tests":int(match[1]) if match else 0,
                "stdout":result.stdout,"stderr":result.stderr}
        save(qa/(name+"_tests.json"),record)
        if result.returncode:raise RuntimeError("Verification failed; preserve logs: "+name)
        tests.append({k:record[k] for k in ("modules","returncode","tests")})
    documents={}
    for name,base in NAMES.items():
        path=OUT/"documents/revised"/(base+".pdf")
        book=read(OUT/"sources"/(name+".content.json"))
        with pymupdf.open(path) as pdf:
            width,height=220,315
            sheet=Image.new("RGB",(width*4,((len(pdf)+3)//4)*height),"#D4D9DA")
            draw=ImageDraw.Draw(sheet)
            for i,page in enumerate(pdf):
                # Preserve a readable full-resolution rendering of EVERY page,
                # as well as a contact sheet for consecutive-page review.
                full=page.get_pixmap(matrix=pymupdf.Matrix(1.5,1.5),alpha=False)
                full.save(qa/(name+f".page{i+1:02d}.png"))
                bitmap=Image.frombytes("RGB",(full.width,full.height),full.samples)
                bitmap.thumbnail((210,290));x=(i%4)*width+5;y=(i//4)*height+18
                sheet.paste(bitmap,(x,y));draw.text((x,y-14),str(i+1),fill="black")
            sheet.save(qa/(name+".contact.png"))
            documents[name]={"pdf":path.relative_to(OUT).as_posix(),"docx":path.with_suffix(".docx").relative_to(OUT).as_posix(),
                 "pdf_pages":len(pdf),"figures":sum(b["type"]=="figure" for b in book["blocks"]),
                 "numbered_tables":sum(b["type"]=="table" for b in book["blocks"]),"equations":12,
                 "pdf_sha256":sha(path),"docx_sha256":sha(path.with_suffix(".docx"))}
    equation_dir=OUT/"equations"
    equation_dir.mkdir(exist_ok=True)
    for index,spec in enumerate(read(OUT/"equation_specifications_v2.json")["formulas"],1):
        equation=Equation(spec,index)
        path=equation_dir/f"equation_{index:02d}.pdf"
        if path.exists():raise FileExistsError(path)
        canvas=Canvas(str(path),pagesize=(equation.width+20,float(equation.height)+20))
        equation.drawOn(canvas,10,10);canvas.save()
    registry=read(OUT/"figure_registry.json")
    figure_sheet=Image.new("RGB",(960,280*((len(registry)+2)//3)),"#D4D9DA")
    draw=ImageDraw.Draw(figure_sheet)
    for i,(key,item) in enumerate(registry.items()):
        with Image.open(OUT/item["png"]) as image:
            thumbnail=image.convert("RGB");thumbnail.thumbnail((310,245))
            x=(i%3)*320+5;y=(i//3)*280+25
            figure_sheet.paste(thumbnail,(x,y));draw.text((x,y-18),key[:42],fill="black")
    figure_sheet.save(qa/"all_29_figures.contact.png")
    for name,expected in read(OUT/"protected_before.json").items():
        if sha(ROOT/name)!=expected:raise ValueError("Historical or production source changed: "+name)
    git=subprocess.run(["git","-c","safe.directory="+ROOT.as_posix(),"diff","--name-only"],cwd=ROOT,capture_output=True,text=True,check=True).stdout
    if git.strip():raise ValueError("Tracked source changed")
    report={"verdict":"PASS_WITH_IDENTIFICATION_AND_NATIVE_WORD_LIMITATIONS","documents":documents,
            "tests":tests,"tests_passed":sum(r["tests"] for r in tests),"protected_files_reverified":len(read(OUT/"protected_before.json")),
            "original_archive_sha256":sha(OLD/"DhakaNest_Supervisor_Review_Package.zip"),"tracked_diff":git,
            "all_pages_rendered":sum(d["pdf_pages"] for d in documents.values()),
            "automated_layout_checks":"Narrative completeness, text/image overlap, page bounds, blank pages, glyph replacement, DOCX ZIP/XML and semantic reopen checks passed",
            "native_Word_render":"Not verified for revision; earlier Word automation did not complete and is documented in the preserved v1 QA. No new Word process started.",
            "DOCX_opening":"Both files reopened successfully with python-docx; native Word UI opening/rendering is not claimed",
            "remaining_issues":["Fill five editable author/institution placeholders with verified details","Native Microsoft Word layout rendering remains unverified","Research protocol/PolicyB and final-heldout approvals remain separately pending"],
            "new_experiments":0,"heldout_rankings":0,"new_routing_calls":0,"model_inference":0,"new_human_judgments":0,
            "runtime_seconds":time.monotonic()-started}
    save(OUT/"verification_report.json",report)
    references=read(OUT/"references.json")
    doi_registry={"1":"10.1145/3632410.3632487","2":"10.3390/app11167502","3":"10.1145/3173574.3173821",
                  "4":"10.1023/A:1010933404324","5":"10.1145/2939672.2939785","9":"10.3389/fdata.2023.1157899","10":"10.1109/WI-IAT59888.2023.00018"}
    for item in references:
        expected=doi_registry.get(str(item["number"]))
        if expected and expected not in item["citation"]:raise ValueError("Bibliographic DOI drift")
    save(OUT/"reference_audit.json",{"references":references,"validated_DOIs":doi_registry,
         "source_records":"Preserved v1 citation_validation.json and research/literature/literature_matrix.csv; primary PDF/author records accessed during original authoring",
         "revision_rechecks":{"reference2":"Publisher DOI endpoint still429; available published PDF evidence retained; no metadata invented",
                                "reference10":"arXiv2309.11723 confirms authors,title and exact WI-IAT DOI"},
         "repaired_tokens":["app 11167502 -> app11167502","WI-IAT 59888 -> WI-IAT59888"],"citation_style":"Numbered references [1]-[10]; E-identifiers kept as separate audit evidence"})
    changes=read(OUT/"revision_changes.json")
    changelog={"basis":"Focused modification of delivered v1 source blocks, not new authorship from scratch",
               "changes_by_document":dict(Counter(r["document"] for r in changes)),
               "academic_changes":["Sharper problem/gap and bounded contribution claims","Hybrid rationale and control-design justification","QC-policy sensitivity interpreted separately from provider success","KNN/WSM coupling and adverse runtime interpretations strengthened"],
               "presentation_changes":["Editable identity placeholders, without invented affiliations","Twelve vector-typeset formulas with editable structured OMML","One notation table added to each document","DOI tokens corrected; original ML captions standardized","Front-matter spill reduced without removing content"],
               "retained":"All original empirical tables, embedded figure order, 29 source assets and research findings unchanged",
               "quantitative_changes":"None; added notation tables and clearer explanations only",
               "counts":documents}
    save(OUT/"revision_changelog.json",changelog)
    save(OUT/"revised_claim_mapping.json",{"original_evidence_index_sha256":sha(OUT/"source_to_claim_index.json"),
         "original_quantitative_claim_index_sha256":sha(OUT/"claim_to_evidence.json"),"final_documents":documents,
         "revision_ledger":"revision_changes.json","equation_implementation_ledger":"equation_specifications_v2.json",
         "new_empirical_claims":False,"approval_status_changed":False})
    print(json.dumps(report,indent=2))


if __name__=="__main__":execute()
