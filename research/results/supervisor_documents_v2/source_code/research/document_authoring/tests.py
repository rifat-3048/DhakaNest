"""Numerical, source-integrity and cross-format tests for the supervisor package."""

from collections import Counter
from pathlib import Path
import re
import unittest
import zipfile
import xml.etree.ElementTree as ET
from unittest.mock import patch

from docx import Document
import pymupdf

from .prepare import ROOT, OUT, read, sha
from .data import collect
from .manuscripts import typography
from .render import NAMES


class AuthoringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=read(OUT/"verified_tables.json")
        cls.registry=read(OUT/"figure_registry.json")
        cls.sources=read(OUT/"source_to_claim_index.json")
        cls.books={key:read(OUT/"sources/v4"/(key+".content.json")) for key in NAMES}

    def test_all_ML_error_metrics_replay(self):
        with patch("builtins.print"):
            self.assertEqual(collect(persist=False),self.data)

    def test_candidate_identity_is_not_production_identity(self):
        official=self.data["official"]
        production=read(ROOT/"ml/evidence/manifests/final_production_manifest.json")
        self.assertNotEqual(official["candidate_model_sha256"],production["checksums"]["primary_model"])
        self.assertEqual(production["production_test_rows_used"],0)
        self.assertEqual(production["production_training_rows"],12957)

    def test_dataset_accounting(self):
        d=self.data["preparation"]
        self.assertEqual(d["raw_rows"]-d["exact_duplicate_rows_removed"]-d["invalid_rows_quarantined"],d["final_processed_rows"])
        self.assertEqual(d["train_rows"]+d["validation_rows"]+d["test_rows"],15248)
        self.assertEqual(17878-4337,13541)

    def test_all_seven_segment_partitions_cover_test(self):
        self.assertEqual(len(self.data["subgroup_checks"]),7)
        self.assertTrue(all(r["records"]==2291 and r["status"]=="PASS" for r in self.data["subgroup_checks"]))

    def test_ORS_counts_and_QC_denominators(self):
        acquisition=read(ROOT/"research/results/ors_commute_acquisition_v2/acquisition_report.json")
        self.assertEqual(acquisition["unique_successful_frozen_pairs"],30000)
        self.assertEqual(acquisition["successful_http_requests"],27)
        self.assertFalse(acquisition["measurements_are_osrm"])
        for row in self.data["verification"]["QC"].values():
            self.assertEqual(row["feasible_total"]+row["uncertain_total"]+row["confirmed_violating_total"],31328)

    def test_uncertain_routes_not_hidden(self):
        self.assertEqual(self.data["verification"]["QC"]["B_METADATA_AWARE"]["uncertain_total"],223)
        for book in self.books.values():
            text=" ".join(b.get("text","") for b in book["blocks"])
            self.assertIn("unknown",text)
            self.assertIn("provisional",text.lower())

    def test_timing_adverse_result_retained(self):
        t=self.data["timing"]
        self.assertGreater(t["HYBRID_V4"]["ranking_kernel_seconds"]["median"],t["WSM_ALL_V4"]["ranking_kernel_seconds"]["median"])
        self.assertEqual(sum(v.get("runs",0) for v in t.values() if isinstance(v,dict)),1260)

    def test_robustness_denominators(self):
        self.assertEqual(sum(r["n"] for r in self.data["robustness"].values()),1080)
        self.assertTrue(all(0<=r["changed_order"]<=r["n"] for r in self.data["robustness"].values()))

    def test_original_raw_failures_visible(self):
        original=read(ROOT/"research/results/nohuman_stage2_development_v1/hard_filter_validation.json")
        self.assertEqual((original["passed"],original["total"],original["failed"]),(49,54,5))
        self.assertEqual(self.data["stage21"]["raw_counterexamples_rejected"],5)

    def test_heldout_locked(self):
        r=self.data["readiness"]
        self.assertFalse(r["heldout_enabled"])
        self.assertEqual(r["held_out_rankings"],0)
        self.assertEqual(r["status"],"TECHNICALLY_READY_APPROVAL_PENDING")

    def test_gate_requires_real_approval_record(self):
        from research.nohuman_stage21.gate import authorize
        with self.assertRaisesRegex(PermissionError,"authorization"):
            authorize(read(ROOT/"research/results/nohuman_stage21_contract_v2/heldout_gate_bundle.json"))

    def test_source_files_unchanged(self):
        for path,expected in read(OUT/"source_protection_before.json").items():
            with self.subTest(path=path): self.assertEqual(sha(ROOT/path),expected)

    def test_all_evidence_paths_and_hashes(self):
        self.assertEqual(len(self.sources),35)
        for key,item in self.sources.items():
            with self.subTest(id=key): self.assertEqual(sha(ROOT/item["path"]),item["sha256"])

    def test_figure_registry_integrity(self):
        self.assertEqual(len(self.registry),29)
        for key,item in self.registry.items():
            with self.subTest(figure=key):
                self.assertTrue(item["sources"])
                self.assertEqual(sha(OUT/item["png"]),item["png_sha256"])
                if item["kind"]=="original_ML_figure": self.assertEqual(sha(ROOT/item["sources"][0]["path"]),item["png_sha256"])
                elif item["kind"]!="schematic_not_measurements": self.assertTrue((OUT/"figures"/(key+".data.json")).exists())

    def test_manuscripts_have_valid_evidence_references(self):
        for book in self.books.values():
            text=str(book["blocks"])
            refs=set(re.findall(r"\bE\d{2}\b",text))
            self.assertTrue(refs<=set(self.sources))
            self.assertFalse(any(x in text.lower() for x in ("intentionally skipped","we abandoned the research","statistically significant improvement was demonstrated")))

    def test_paper_sections_complete(self):
        heads=[b["text"] for b in self.books["paper"]["blocks"] if b["type"]=="heading" and b["level"]==1]
        for number in range(1,11): self.assertEqual(sum(h.startswith(str(number)+".") for h in heads),1)

    def test_bibliography_urls_not_reformatted(self):
        value="https://www.stat.berkeley.edu/~breiman/randomforest2001.pdf"
        self.assertEqual(typography(value),value)
        self.assertEqual(typography("with468 trees and log1p"),"with 468 trees and log1p")
        self.assertEqual(typography("df6e3277 and e63b4c21"),"df6e3277 and e63b4c21")

    def test_DOCX_editable_objects_and_semantic_content(self):
        manifest=read(OUT/"final_render_manifest_v2.json")
        for name,base in NAMES.items():
            path=OUT/"documents/final"/(base+".docx")
            document=Document(path)
            self.assertEqual(len(document.tables),manifest[name]["docx"]["tables"])
            self.assertEqual(len(document.inline_shapes),manifest[name]["docx"]["figures"])
            paragraphs="\n".join(p.text for p in document.paragraphs)
            for b in self.books[name]["blocks"]:
                if b["type"] in {"heading","paragraph"}: self.assertIn(b["text"],paragraphs)
            with zipfile.ZipFile(path) as z:
                self.assertIsNone(z.testzip())
                tree=ET.fromstring(z.read("word/document.xml"))
                self.assertEqual(len(tree.findall(".//{http://schemas.openxmlformats.org/officeDocument/2006/math}oMath")),12)

    def test_PDF_contains_all_narrative(self):
        normalize=lambda x: re.sub(r"\s+","",x)
        for name,base in NAMES.items():
            with pymupdf.open(OUT/"documents/final"/(base+".pdf")) as pdf:
                # Furniture is drawn before the page body in the PDF stream;
                # strip it geometrically before comparing spanning paragraphs.
                text=normalize("\n".join(block[4] for page in pdf for block in page.get_text("blocks")
                                         if block[1]>40 and block[3]<page.rect.height-40 and block[6]==0))
                for b in self.books[name]["blocks"]:
                    if b["type"] in {"heading","paragraph"}:
                        with self.subTest(document=name,paragraph=b["text"][:60]):
                            self.assertTrue(normalize(b["text"]) in text,"Narrative mismatch: "+b["text"][:100])

    def test_PDF_no_empty_pages_or_replacement_glyphs(self):
        for name,base in NAMES.items():
            with pymupdf.open(OUT/"documents/final"/(base+".pdf")) as pdf:
                self.assertGreaterEqual(len(pdf),15)
                for i,page in enumerate(pdf):
                    with self.subTest(document=name,page=i+1):
                        self.assertGreater(len(page.get_text()),100)
                        self.assertNotIn(chr(65533),page.get_text())

    def test_PDF_text_stays_on_page(self):
        for name,base in NAMES.items():
            with pymupdf.open(OUT/"documents/final"/(base+".pdf")) as pdf:
                for i,page in enumerate(pdf):
                    for block in page.get_text("dict")["blocks"]:
                        if block["type"]!=0: continue
                        for line in block["lines"]:
                            x0,y0,x1,y1=line["bbox"]
                            with self.subTest(document=name,page=i+1,bbox=line["bbox"]):
                                self.assertGreaterEqual(x0,20);self.assertLessEqual(x1,page.rect.width-20)
                                self.assertGreaterEqual(y0,10);self.assertLessEqual(y1,page.rect.height-10)

    def test_no_runtime_ranking_or_model_execution_in_authoring(self):
        # Source imports/AST do not contain production ranking or model loading.
        import ast
        prohibited={"load_model","read_pickle","rank_knn_candidates","select_property_neighbors","rank_development","train","fit"}
        for path in Path(__file__).parent.glob("*.py"):
            if path.name=="tests.py": continue
            tree=ast.parse(path.read_text(encoding="utf-8"))
            calls={n.func.attr if isinstance(n.func,ast.Attribute) else n.func.id if isinstance(n.func,ast.Name) else "" for n in ast.walk(tree) if isinstance(n,ast.Call)}
            self.assertFalse(calls&prohibited,path.name)


if __name__=="__main__": unittest.main()
