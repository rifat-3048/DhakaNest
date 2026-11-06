"""Run authoring verification, render QA images, and preserve traceability evidence."""

from importlib.metadata import distributions
import json
import platform
import re
import subprocess
import sys
import time

from PIL import Image, ImageDraw
import pymupdf

from .prepare import ROOT, OUT, read, save, sha
from .render import NAMES


def execute():
    started=time.monotonic()
    qa=OUT/"qa/final"
    qa.mkdir(parents=True,exist_ok=True)
    test_runs=[]
    suites=[("authoring",[sys.executable,"-B","-m","unittest","research.document_authoring.tests"],ROOT),
            ("backend_scoring_explanations",[str(ROOT/"backend/.venv/Scripts/python.exe"),"-B","-m","unittest","tests.test_recommendation_part5","tests.test_recommendation_part7"],ROOT/"backend")]
    for name,cmd,cwd in suites:
        run=subprocess.run(cmd,cwd=cwd,capture_output=True,text=True,timeout=240)
        match=re.search(r"Ran (\d+) tests?",run.stderr)
        record={"command":cmd,"cwd":str(cwd),"returncode":run.returncode,"tests":int(match[1]) if match else 0,
                "stdout":run.stdout,"stderr":run.stderr}
        save(qa/(name+"_tests.json"),record)
        if run.returncode!=0: raise RuntimeError("QA regression failure: "+name)
        test_runs.append({"suite":name,"tests":record["tests"],"returncode":run.returncode})
    documents={}
    for name,base in NAMES.items():
        path=OUT/"documents/final"/(base+".pdf")
        with pymupdf.open(path) as pdf:
            width,height=210,305
            sheet=Image.new("RGB",(4*width,((len(pdf)+3)//4)*height),"#D4D9DA")
            draw=ImageDraw.Draw(sheet)
            for i,page in enumerate(pdf):
                pix=page.get_pixmap(matrix=pymupdf.Matrix(.32,.32),alpha=False)
                im=Image.frombytes("RGB",(pix.width,pix.height),pix.samples)
                im.thumbnail((width-10,height-23))
                x=(i%4)*width+5;y=(i//4)*height+18
                sheet.paste(im,(x,y));draw.text((x,y-14),str(i+1),fill="black")
            sheet.save(qa/(name+".contact.png"))
            selections=[0,4,10,12,19,20,21,28,37] if name=="report" else[1,4,5,9,12,16]
            for index in selections:
                if index<len(pdf):
                    pdf[index].get_pixmap(matrix=pymupdf.Matrix(1.5,1.5),alpha=False).save(qa/(name+f".page{index+1}.png"))
            documents[name]={"pdf_pages":len(pdf),"pdf_sha256":sha(path),"docx_sha256":sha(path.with_suffix(".docx")),
                             "rendered_pdf_QA":"all-page contact sheet plus selected full-resolution pages", "native_DOCX_visual_render":"NOT_COMPLETED"}
    protected=read(OUT/"source_protection_before.json")
    for path,expected in protected.items():
        if sha(ROOT/path)!=expected: raise ValueError("Protected evidence changed: "+path)
    before=read(OUT/"git_before.json")
    after={}
    for label,args in (("head",["rev-parse","HEAD"]),("diff",["diff","--name-only"]),("staged",["diff","--cached","--name-only"])):
        after[label]=subprocess.run(["git","-c","safe.directory="+ROOT.as_posix(),*args],cwd=ROOT,check=True,capture_output=True,text=True).stdout
    if after!=before: raise ValueError("Tracked repository state changed")
    environment={"python":sys.version,"platform":platform.platform(),"environment":"research/.venv-documents; isolated authoring tools, not the scientific backend environment",
                 "packages":{d.metadata["Name"]:d.version for d in distributions()}}
    save(OUT/"authoring_environment.json",environment)
    report={"verdict":"PASS_WITH_NATIVE_WORD_RENDER_LIMITATION","documents":documents,"tests":test_runs,
            "protected_files_reverified":len(protected),"git_before_equals_after":True,"git":after,
            "new_model_inference":0,"new_routing_requests":0,"heldout_rankings":0,"human_judgments_generated":0,
            "approval_inferred":False,"source_revision":"sources/v4","runtime_seconds":time.monotonic()-started,
            "native_Word_attempt":{"status":"Did not complete native PDF rendering; automation process stopped; no native-render success claimed",
                                   "draft_DOCX_changed_during_attempt":True,"backup":"qa/word_render/DhakaNest_Complete_Research_and_Development_Report.before_word.docx",
                                   "final_documents":"Freshly generated under documents/final, independent of the stalled attempt; DOCX semantic/XML/objects checked; PDF independently rendered with embedded fonts"}}
    save(qa/"verification_report.json",report)
    print(json.dumps(report,indent=2))


if __name__=="__main__": execute()
