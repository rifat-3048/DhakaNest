"""Targeted revision invariants, mathematics, citations and document-opening QA."""

import ast
import json
import re
from pathlib import Path
import unittest
import zipfile
from lxml import etree as X
from docx import Document
from PIL import Image, ImageStat
import pymupdf

from .common import ROOT, OLD, OUT, read, sha
from .equations import Equation
from .render import NAMES
from research.document_authoring.manuscripts import REFERENCES

DOCS=OUT/"documents/revised"
M="http://schemas.openxmlformats.org/officeDocument/2006/math"


def compact(value): return re.sub(r"\s+","",value)


def body_lines(page):
    for block in page.get_text("dict")["blocks"]:
        if block["type"]!=0: continue
        for line in block["lines"]:
            if line["bbox"][1]>40 and line["bbox"][3]<page.rect.height-40:
                yield line


class RevisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.books={name:read(OUT/"sources"/(name+".content.json")) for name in NAMES}
        cls.equations=read(OUT/"equation_specifications_v2.json")["formulas"]
        cls.figures=read(OUT/"figure_registry.json")

    def test_original_delivery_and_production_unchanged(self):
        for path,expected in read(OUT/"protected_before.json").items():
            with self.subTest(path=path):self.assertEqual(sha(ROOT/path),expected)

    def test_original_archive_preserved(self):
        self.assertEqual(sha(OLD/"DhakaNest_Supervisor_Review_Package.zip"),read(OUT/"revision_basis.json")["original_archive_sha256"])

    def test_all_empirical_tables_retained(self):
        for name,book in self.books.items():
            old=[b for b in read(OLD/"sources/v4"/(name+".content.json"))["blocks"] if b["type"]=="table"]
            new=[b for b in book["blocks"] if b["type"]=="table" and not b["caption"].startswith("Notation")]
            self.assertEqual(new,old)

    def test_all_original_embedded_figures_retained_in_order(self):
        for name,book in self.books.items():
            old=[b["key"] for b in read(OLD/"sources/v4"/(name+".content.json"))["blocks"] if b["type"]=="figure"]
            self.assertEqual([b["key"] for b in book["blocks"] if b["type"]=="figure"],old)

    def test_every_figure_original_bytes_and_visual_content(self):
        self.assertEqual(len(self.figures),29)
        for key,item in self.figures.items():
            with self.subTest(figure=key):
                self.assertEqual(sha(OUT/item["png"]),sha(OLD/item["png"]))
                with Image.open(OUT/item["png"]) as image:
                    self.assertGreater(min(image.size),300)
                    self.assertGreater(ImageStat.Stat(image.convert("L")).stddev[0],4)

    def test_numerical_tables_and_claims_not_changed(self):
        for name in ("verified_tables.json","claim_to_evidence.json","source_to_claim_index.json"):
            self.assertEqual(sha(OLD/name),sha(OUT/name))

    def test_inputs_relevant_to_equations_unchanged(self):
        for equation in self.equations:
            self.assertTrue(equation["implementation_sha256"])
            for path,expected in equation["implementation_sha256"].items():self.assertEqual(sha(ROOT/path),expected)

    def test_all_equations_structured_and_legible(self):
        self.assertEqual(len(self.equations),12)
        for i,equation in enumerate(self.equations,1):
            xml=X.fromstring(equation["omml_xml"].encode())
            self.assertEqual(xml.tag,"{"+M+"}oMath")
            self.assertGreater(len(xml.xpath(".//m:sSub | .//m:sSubSup | .//m:f",namespaces={"m":M})),0)
            self.assertGreaterEqual(Equation(equation,i).scale*11.4,9.4)

    def test_equation_order_and_original_semantics_preserved(self):
        for name,book in self.books.items():
            old=[b["text"] for b in read(OLD/"sources/v4"/(name+".content.json"))["blocks"] if b["type"]=="equation"]
            new=[b for b in book["blocks"] if b["type"]=="equation"]
            self.assertEqual([b["text"] for b in new],old)
            self.assertEqual([b["equation_id"] for b in new],[s["id"] for s in self.equations])

    def test_identification_placeholders_are_explicit(self):
        for book in self.books.values():
            self.assertEqual(len(book["identification"]),5)
            self.assertTrue(all(value.startswith("[") and value.endswith("]") for label,value in book["identification"]))

    def test_reference_tokens_exact_and_numbered(self):
        for book in self.books.values():
            refs=[b["text"] for b in book["blocks"] if b["type"]=="paragraph" and re.match(r"^\[\d+\] ",b["text"])]
            self.assertEqual(refs,[f"[{i}] {citation} {url}" for i,(citation,url) in enumerate(REFERENCES,1)])
            text=" ".join(refs)
            self.assertIn("10.3390/app11167502",text)
            self.assertIn("10.1109/WI-IAT59888.2023.00018",text)
            self.assertNotIn("doi:10.3390/app ",text)

    def test_citation_and_evidence_ranges_exist(self):
        for book in self.books.values():
            text=" ".join(b.get("text","") for b in book["blocks"])
            for citation in re.findall(r"\[([\d, -]+)\]",text):
                for number in re.findall(r"\d+",citation):self.assertIn(int(number),range(1,11))
            self.assertTrue(set(re.findall(r"\bE\d{2}\b",text))<=set(read(OUT/"source_to_claim_index.json")))

    def test_live_Drive_and_notebook_provenance(self):
        proof=read(OUT/"ML_provenance_recheck.json")
        self.assertTrue(all(r["matches_local"] for r in proof["live_manifest_rechecks"]))
        self.assertTrue(proof["original_figure_bytes_unchanged"])

    def test_heldout_and_policy_approval_not_inferred(self):
        value=read(OUT/"verified_tables.json")["readiness"]
        self.assertFalse(value["heldout_enabled"])
        self.assertEqual(value["held_out_rankings"],0)
        for book in self.books.values():
            text=" ".join(b.get("text","") for b in book["blocks"])
            self.assertIn("140",text)
            self.assertIn("pending",text.lower())
            self.assertRegex(text,r"not (?:a completed )?OSRM")

    def test_existing_report_coverage_retained(self):
        old=read(OLD/"sources/v4/report.content.json")
        self.assertEqual([b["text"] for b in self.books["report"]["blocks"] if b["type"]=="heading"],[b["text"] for b in old["blocks"] if b["type"]=="heading"])

    def test_revision_is_targeted_not_a_new_manuscript(self):
        changes=read(OUT/"revision_changes.json")
        self.assertTrue(any(r["document"]=="paper" and r["type"]=="insertion" for r in changes))
        old=read(OLD/"sources/v4/report.content.json")["blocks"]
        kept=sum(b in self.books["report"]["blocks"] for b in old)
        self.assertGreater(kept/len(old),.65)

    def test_DOCX_open_and_editable_objects(self):
        manifest=read(OUT/"render_manifest_final.json")
        for name,base in NAMES.items():
            document=Document(DOCS/(base+".docx"))
            self.assertEqual(len(document.tables),manifest[name]["docx"]["tables"]+1)
            self.assertEqual(len(document.inline_shapes),manifest[name]["docx"]["figures"])
            text="\n".join(p.text for p in document.paragraphs)
            for b in self.books[name]["blocks"]:
                if b["type"] in {"heading","paragraph"}:self.assertIn(b["text"],text)
            with zipfile.ZipFile(DOCS/(base+".docx")) as z:
                self.assertIsNone(z.testzip())
                tree=X.fromstring(z.read("word/document.xml"))
                self.assertEqual(len(tree.findall(".//{"+M+"}oMath")),12)
                expected=sum(len(X.fromstring(s["omml_xml"].encode()).findall(".//{"+M+"}f")) for s in self.equations)
                self.assertEqual(len(tree.findall(".//{"+M+"}f")),expected)
                self.assertGreater(expected,0)
                self.assertIn(b"AUTHOR FULL NAME",z.read("word/document.xml"))

    def test_PDF_all_narrative_and_placeholders(self):
        for name,base in NAMES.items():
            with pymupdf.open(DOCS/(base+".pdf")) as pdf:
                text=compact("\n".join(block[4] for page in pdf for block in page.get_text("blocks") if block[6]==0 and block[1]>40 and block[3]<page.rect.height-40))
                for b in self.books[name]["blocks"]:
                    if b["type"] in {"heading","paragraph"}:
                        with self.subTest(document=name,start=b["text"][:60]):self.assertTrue(compact(b["text"]) in text)
                self.assertIn(compact("[AUTHOR FULL NAME]"),text)

    def test_PDF_no_empty_pages_clipping_or_unknown_glyphs(self):
        for name,base in NAMES.items():
            with pymupdf.open(DOCS/(base+".pdf")) as pdf:
                for i,page in enumerate(pdf):
                    self.assertGreater(len(page.get_text()),100)
                    self.assertNotIn(chr(65533),page.get_text())
                    for line in body_lines(page):
                        x0,y0,x1,y1=line["bbox"]
                        with self.subTest(document=name,page=i+1):
                            self.assertGreaterEqual(x0,40);self.assertLessEqual(x1,page.rect.width-40)
                            self.assertGreaterEqual(y0,40);self.assertLessEqual(y1,page.rect.height-40)

    def test_PDF_body_text_does_not_overlap(self):
        for name,base in NAMES.items():
            with pymupdf.open(DOCS/(base+".pdf")) as pdf:
                for i,page in enumerate(pdf):
                    lines=[l for l in body_lines(page) if all("STIX" not in s["font"] for s in l["spans"])]
                    for j,a in enumerate(lines):
                        for b in lines[j+1:]:
                            overlap=pymupdf.Rect(a["bbox"])&pymupdf.Rect(b["bbox"])
                            with self.subTest(document=name,page=i+1):self.assertFalse(overlap.width>1 and overlap.height>1)

    def test_PDF_figures_do_not_overlap_body_text(self):
        for name,base in NAMES.items():
            with pymupdf.open(DOCS/(base+".pdf")) as pdf:
                for i,page in enumerate(pdf):
                    for image in page.get_image_info():
                        for line in body_lines(page):
                            overlap=pymupdf.Rect(image["bbox"])&pymupdf.Rect(line["bbox"])
                            with self.subTest(document=name,page=i+1):self.assertFalse(overlap.width>1 and overlap.height>1)

    def test_no_new_experiment_calls_in_revision(self):
        prohibited={"fit","load_model","rank_knn_candidates","select_property_neighbors","rank_development","get_route_matrix"}
        for path in Path(__file__).parent.glob("*.py"):
            if path.name=="tests.py":continue
            tree=ast.parse(path.read_text(encoding="utf-8"))
            calls={n.func.attr if isinstance(n.func,ast.Attribute) else n.func.id if isinstance(n.func,ast.Name) else "" for n in ast.walk(tree) if isinstance(n,ast.Call)}
            self.assertFalse(calls&prohibited,path.name)


if __name__=="__main__":unittest.main()
