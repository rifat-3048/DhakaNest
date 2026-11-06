"""Sequential, checksum-bound master pre-human workflow. Collection stays disabled."""

import argparse
from collections import Counter, defaultdict
import importlib.metadata
import json
from pathlib import Path
import platform
import re
import shutil
from statistics import mean, median
import subprocess
import sys
import time
import zipfile

from research.benchmark.common import ROOT, RESEARCH, read, write_once, digest, verify_prior_manifests
from research.routing.windows_native.integrity import sha, verify_inputs
from research.noncommute.resources import Monitor
from research.noncommute.adapter import METHODS
from research.noncommute.annotation import export, merge, assert_blind
from research.noncommute.pilot_review.verify import verify_phase4a, SOURCE
from .methods import rank
from .experiments import diagnostic, characterize, rule_cases
from .storage import Checkpoints
from .annotation_workflow import present_profile
from .paper import render

HERE = Path(__file__).resolve().parent


def history():
    original = verify_phase4a()["preserved_files"]
    directory = RESEARCH / "results/phase_4a1_review_v1"
    for name, expected in read(directory / "evidence_checksums.json").items():
        if sha(directory / name) != expected:
            raise ValueError("Phase 4A.1 evidence changed")
    for name, expected in read(directory / "source_checksums.json").items():
        if sha(ROOT / name) != expected:
            raise ValueError("Phase 4A.1 source changed")
        original[name] = expected
    for path in directory.iterdir():
        if path.is_file():
            original[path.relative_to(ROOT).as_posix()] = sha(path)
    for path in (RESEARCH / "literature/paper_registry.json", RESEARCH / "literature/references.bib"):
        original[path.relative_to(ROOT).as_posix()] = sha(path)
    return original


def summarize(rows):
    runtime = {}
    for method in METHODS:
        values = [t for r in rows for t in r["methods"][method]["seconds"]]
        runtime[method] = {"median_seconds": median(values), "mean_seconds": mean(values), "measured_runs": len(values)}
    counts = [r["methods"][METHODS[0]]["eligible"] for r in rows]
    variants = defaultdict(list)
    perturb = defaultdict(list)
    for r in rows:
        for a in r["ablations"]:
            variants[a["variant"]].append(a["order_changed"])
        for v in r["perturbations"]:
            if "top10_jaccard" in v:
                perturb[f"{v['kind']}:{v.get('factor', v.get('k'))}"].append(v["top10_jaccard"])
    return {"profiles": len(rows), "partition": "development_only", "runtime": runtime,
            "eligible_min_median_max": [min(counts), median(counts), max(counts)],
            "mean_knn_reduction_fraction": mean(r["knn_reduction_fraction"] for r in rows if r["knn_reduction_fraction"] is not None),
            "repeatable_method_profiles": len(rows) * len(METHODS),
            "ablation_order_changes": {k: sum(v) for k, v in variants.items()},
            "perturbation_mean_jaccard": {k: mean(v) for k, v in perturb.items()},
            "effectiveness_metrics": "NOT_COMPUTED_NO_HUMAN_LABELS"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--result-id", default="prehuman_v1")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"prehuman_[A-Za-z0-9_-]+", args.result_id):
        raise ValueError("New simple prehuman version required")
    output = RESEARCH / "results" / args.result_id
    if output.exists() and not args.resume:
        raise FileExistsError("Review evidence; explicit --resume required, no automatic retry")
    output.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    def publish(name, value):
        path = output / name
        if path.exists():
            if read(path) != value:
                raise ValueError("Conflicting immutable output: " + name)
        else:
            write_once(path, value)
    def text(name, value):
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            if path.read_text(encoding="utf-8") != value:
                raise ValueError("Conflicting document")
        else:
            with path.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(value)
    source_hashes = {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(HERE.rglob("*")) if p.is_file() and not {"private_runtime", "__pycache__"}.intersection(p.parts)}
    freeze = read(HERE / "freeze_proposal.json")
    with Monitor() as monitor:
        prior = history()
        binding = {"sources": source_hashes, "history": prior, "freeze": freeze}
        cache = Checkpoints(output / "checkpoints", binding)
        if (output / "checksums.json").exists():
            if any(sha(output / n) != h for n, h in read(output / "checksums.json").items()):
                raise ValueError("Completed output changed; do not overwrite")
            print(json.dumps({"verdict": "PRE-HUMAN READY", "resume": "Verified existing completed artifacts; no experiment repeated", "report": str(output / "readiness_report.json")}), flush=True)
            return
        publish("source_checksums.json", source_hashes)
        publish("freeze_proposal.json", freeze)
        publish("historical_inventory.json", prior)
        def tests(name, modules, cwd=ROOT):
            monitor.check()
            path = output / (name + ".json")
            if path.exists():
                record = read(path)
                if record["exit_code"]:
                    raise ValueError("Prior failed test evidence requires a fresh reviewed result version")
                return record
            cmd = [sys.executable, "-B", "-m", "unittest"] + modules + ["-v"]
            result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=240)
            record = {"command": cmd, "exit_code": result.returncode, "stdout": result.stdout, "stderr": result.stderr,
                      "count": int(re.search(r"Ran (\d+) tests", result.stderr)[1]) if re.search(r"Ran (\d+) tests", result.stderr) else 0}
            publish(name + ".json", record)
            monitor.check()
            if result.returncode:
                raise RuntimeError("Scientific/software validation failed; preserve logs")
            return record
        # Stage 1: inventory and technical lock BEFORE held-out preparation.
        tests("stage1_tests", ["research.preassessment.tests.IntegrityTests"])
        data = RESEARCH / "datasets/benchmark_v1_1"
        profiles, homes, pool = [read(data / n) for n in ("tenant_profiles.json", "properties.json", "annotation_pool.json")]
        splits = read(data / "profile_splits.json")
        for partition in ("development", "final_held_out"):
            if {p["id"] for p in profiles if p["partition"] == partition} != set(splits[partition]):
                raise ValueError("Profile/split mismatch")
        families = {s: sorted({p["family"] for p in profiles if p["partition"] == s}) for s in splits}
        if set(families["development"]) & set(families["final_held_out"]):
            raise ValueError("Family leakage")
        publish("stage1_inventory.json", {"status": "TECHNICAL_PASS_APPROVAL_PENDING", "families": families,
            "frozen_pair_integrity": verify_inputs(), "phase0_2_outputs_verified": verify_prior_manifests(),
            "risks": ["Shared inventory is not held-out-property generalization", "Seven held-out families limit inference", "Proposed human workload may be large",
                      "Stored rent model is not relevance truth", "Existing rubric/pools require human approval", "Original commute experiment incomplete"],
            "source_booleans_hardened": "New input wrapper rejects boolean numeric measurements; frozen source valid records unchanged"})
        print("STAGE 1 PASS: inventory/configuration lock; approval remains pending", flush=True)
        # Stage 2: parity, safety, baseline independence and ablation semantics.
        tests("stage2_tests", ["research.preassessment.tests.MethodTests"])
        publish("stage2_methods.json", {"status": "PASS", "methods": list(METHODS), "component_ablations": freeze["ablations"],
            "heldout_purpose": "New overlay retains original partition; old rank guard unchanged", "production_modified": False})
        print("STAGE 2 PASS: method and ablation parity", flush=True)
        # Stage 3: no human labels, only development computational outcomes.
        tests("stage3_tests", ["research.preassessment.tests.ExperimentTests"])
        rules = rule_cases()
        if rules["passed"] != rules["total"]:
            raise ValueError("Independent rule validation failed")
        publish("eligibility_contract_results.json", rules)
        dataset = characterize(profiles, homes)
        publish("dataset_characterization.json", dataset)
        diagnostics = []
        for i, p in enumerate(sorted((p for p in profiles if p["partition"] == "development"), key=lambda p: p["id"])):
            monitor.check()
            key = "diagnostic_" + p["id"]
            result = cache.get(key)
            if result is None:
                result = diagnostic(p, homes, monitor)
                cache.put(key, result)
            diagnostics.append(result)
            if (i + 1) % 10 == 0:
                print(f"Development diagnostics {i + 1}/60", flush=True)
        summary = summarize(diagnostics)
        publish("computational_summary.json", summary)
        print("STAGE 3 PASS: annotation-independent diagnostics", flush=True)
        # Stage 4: new proposed main pools; no human IDs, labels or final approval.
        tests("stage4_tests", ["research.preassessment.tests.AnnotationTests"])
        (output / "main").mkdir(exist_ok=True)
        pool_totals, heldout_bundles = [], []
        for i, p in enumerate(sorted(profiles, key=lambda p: p["id"])):
            monitor.check()
            key = "pool_" + p["id"]
            saved = cache.get(key)
            if saved is None:
                start_pool = [r for r in pool if r["profile_id"] == p["id"]]
                nominations, inventory = [], {}
                for method in METHODS:
                    r = rank(p, homes, method, purpose="nomination_preparation")
                    inventory[method] = r["ranked_ids"]
                    nominations.extend({"profile_id": p["id"], "listing_id": h} for h in r["ranked_ids"])
                # Existing criterion removals use the same KNN membership, no arbitrary baselines.
                for method, omit in (("NR_NO_RENT_FAIRNESS_v1", ("rent_fairness",)), ("NR_NO_AMENITIES_v1", ("amenities",))):
                    r = rank(p, homes, "NR_HYBRID_v1", purpose="nomination_preparation", omit=omit)
                    inventory[method] = r["ranked_ids"]
                    nominations.extend({"profile_id": p["id"], "listing_id": h} for h in r["ranked_ids"])
                expanded = merge(start_pool, nominations)
                records = export(expanded, [p], homes)
                ids = {r["listing_id"] for r in expanded}
                narrow = [h for h in homes if h["id"] in ids]
                controlled = {}
                eligible = None
                for method in METHODS:
                    r = rank(p, narrow, method, purpose="controlled_preparation", pool_ids=ids)
                    controlled[method] = r["ranked_ids"]
                    eligible = r["eligible_ids"] if eligible is None else eligible
                    if eligible != r["eligible_ids"]:
                        raise ValueError("Unfair controlled eligibility")
                for method, omit in (("NR_NO_RENT_FAIRNESS_v1", ("rent_fairness",)), ("NR_NO_AMENITIES_v1", ("amenities",))):
                    controlled[method] = rank(p, narrow, "NR_HYBRID_v1", purpose="controlled_preparation", pool_ids=ids, omit=omit)["ranked_ids"]
                public, mapping = present_profile(records, "UNASSIGNED_PREVIEW:" + p["id"])
                saved = {"profile_id": p["id"], "family": p["family"], "partition": p["partition"], "records": records,
                    "eligible_pool_ids": eligible, "listing_to_pair": {r["listing_id"]: r["pair_id"] for r in expanded},
                    "controlled_rankings_INTERNAL": controlled, "inventory_nominations_INTERNAL": inventory,
                    "presentation_preview": public, "presentation_mapping_INTERNAL": mapping,
                    "approval_pending": True, "human_labels": None, "nominations_complete": all(set(v) <= ids for v in inventory.values())}
                cache.put(key, saved)
            name = f"main/{p['id']}.json"
            publish(name, saved)
            assert_blind(saved["presentation_preview"])
            # A separate public-only handout contains no internal nomination data.
            publish(f"main/{p['id']}_BLINDED.json", saved["presentation_preview"])
            if p["partition"] == "final_held_out":
                heldout_bundles.append(name)
            pool_totals.append({"profile_id": p["id"], "partition": p["partition"], "pairs": len(saved["records"]),
                                "eligible_pairs": len(saved["eligible_pool_ids"]), "nominations_complete": saved["nominations_complete"]})
            if (i + 1) % 25 == 0:
                print(f"Proposed main pools {i + 1}/200 (no labels/effectiveness)", flush=True)
        main_pool = {"total_pairs": sum(r["pairs"] for r in pool_totals), "profiles": pool_totals, "approval_pending": True,
            "by_partition": {s: sum(r["pairs"] for r in pool_totals if r["partition"] == s) for s in splits},
            "all_method_nominations_covered": all(r["nominations_complete"] for r in pool_totals), "human_labels": 0}
        publish("main_pool_summary.json", main_pool)
        publish("approval_template.json", {"status": "DRAFT_NOT_APPROVED", "bundle_sha256": None,
            **{k: {"decision": "PENDING", "authority": None, "reference": None, "date": None} for k in ("supervisor", "ethics", "collection", "analysis")},
            "exchangeability_attested": False})
        publish("private_registry_structure_TEMPLATE.json", {"status": "EMPTY_NOT_REAL_PEOPLE", "assessors": {},
            "required_private_fields": ["status active/withdrawn", "adult", "independent", "consent_reference", "assigned_pairs", "conflicted_pairs"],
            "storage": "DPAPI current Windows user; private_runtime ignored; separate consent identity key never in Git"})
        print("STAGE 4 PASS: approval-pending main pool and private workflow", flush=True)
        # Stage 5: statistics/effectiveness functions verified only with software fixtures.
        tests("stage5_tests", ["research.preassessment.tests.EvaluationTests"])
        publish("effectiveness_table_template.json", {"status": "PENDING REAL HUMAN ASSESSMENT", "rows": [
            {"method": m, "NDCG@10": None, "NDCG@5": None, "Precision@5": None, "Precision@10": None,
             "ordinal_alpha": None, "paired_effect": None, "holm_adjusted_p": None} for m in METHODS]})
        print("STAGE 5 PASS: gated final analysis, reference fixtures", flush=True)
        # Stage 6: relevant pure research/backend regressions; no routing/build suites.
        tests("preassessment_tests", ["research.preassessment.tests"])
        tests("noncommute_tests", ["research.noncommute.tests"])
        tests("usability_tests", ["research.noncommute.pilot_review.tests"])
        tests("research_regressions", ["research.tests.test_annotation_pool", "research.tests.test_protocol_validation", "research.tests.test_manifest"])
        tests("backend_regressions", ["tests.test_recommendation_part1", "tests.test_recommendation_part5", "tests.test_recommendation_part7"], ROOT / "backend")
        if history() != prior:
            raise ValueError("Historical inputs changed")
        for n, expected in source_hashes.items():
            if sha(ROOT / n) != expected:
                raise ValueError("Source changed during freeze")
        diff = subprocess.run(["git", "-c", "safe.directory=" + ROOT.as_posix(), "diff", "--name-only"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
        if diff.strip():
            raise ValueError("Tracked changes require review")
        publish("stage6_verification.json", {"status": "PASS", "historical_files_verified": len(prior), "source_files_verified": len(source_hashes),
            "all_200_pools_complete": len(pool_totals) == 200, "all_60_diagnostics_complete": len(diagnostics) == 60,
            "production_changed": False, "routing_suites_excluded": True, "tracked_diff": "empty"})
        print("STAGE 6 PASS: regressions/integrity", flush=True)
        # Stage 7: paper only after computational validation, no invented results.
        manuscript, citations = render(dataset, summary, rules, main_pool)
        text("manuscript/paper_draft.md", manuscript)
        publish("manuscript/citation_provenance.json", citations)
        text("manuscript/results_table_template.md", "# Effectiveness results\n\nPENDING REAL HUMAN ASSESSMENT\n\n|Method|NDCG@10|Precision@10|\n|---|---|---|\n" + "\n".join(f"|{m}|PENDING|PENDING|" for m in METHODS) + "\n")
        print("STAGE 7 PASS: evidence-bound paper draft; human sections pending", flush=True)
        # Stage 8: handoff overlay includes copies of prior pilot/review materials.
        for directory, names in ((RESEARCH / "results/phase_4a_noroute_v1", ("pilot_export_draft.json", "pilot_empty_response_template.json")),
                                 (RESEARCH / "results/phase_4a1_review_v1", ("small_pilot_blinded_export.json", "empty_assessor_response_template.json", "supervisor_review_package.md", "approval_decision_checklist.json", "assessor_QC_addendum_DRAFT.md"))):
            for name in names:
                path = output / "prior_materials" / directory.name / name
                path.parent.mkdir(parents=True, exist_ok=True)
                if not path.exists():
                    with path.open("xb") as stream:
                        stream.write((directory / name).read_bytes())
                if sha(path) != sha(directory / name):
                    raise ValueError("Pilot/review material copy changed")
        for path in (RESEARCH / "noncommute/materials").iterdir():
            if path.is_file():
                destination = output / "prior_materials" / path.name
                if not destination.exists():
                    with destination.open("xb") as stream:
                        stream.write(path.read_bytes())
        text("HANDOFF.md", HANDOFF)
        test_counts = {p.stem: read(p)["count"] for p in output.glob("*tests.json")}
        for n in ("research_regressions", "backend_regressions"):
            test_counts[n] = read(output / (n + ".json"))["count"]
        readiness = {"verdict": "PRE-HUMAN READY", "meaning": "Technical overlay ready for human review, NOT approved or empirically complete",
            "stages_completed": list(range(1, 9)), "configuration_approved": False, "collection_enabled": False,
            "human_labels_generated": 0, "human_effectiveness_or_agreement_results": None,
            "development_diagnostics": len(diagnostics), "heldout_preparation_profiles": len(heldout_bundles), "main_pool_pairs_proposed": main_pool["total_pairs"],
            "nominal_main_judgments_before_repeats": main_pool["total_pairs"] * 3,
            "test_execution_counts": test_counts, "failed_tests": 0, "tracked_diff": "empty", "preserved_files": len(prior),
            "parent_memory": monitor.report(), "elapsed_seconds_before_packaging": time.monotonic() - started,
            "environment": {"python": sys.version, "platform": platform.platform(), "processor_architecture": platform.machine(),
                "dependencies": {n: importlib.metadata.version(n) for n in ("numpy", "scipy", "scikit-learn", "pydantic")}},
            "source_files": source_hashes, "manuscript_status": "COMPLETE_PREHUMAN_DRAFT_WITH_EXPLICIT_HUMAN_RESULT_GAPS",
            "limitations": ["Synthetic fixed inventory, not observed rentals", "Only seven held-out families; shared properties across splits", "Pool-relative effectiveness only after independent labels",
                "Large proposed judging workload needs review", "No actual pilot comprehension, timing, agreement or labels", "DPAPI/approval structure does not independently prove identity or ethics legitimacy", "Original commute experiment remains incomplete"],
            "approval_requirements": ["Supervisor signs new preparation scope and any pending protocol refinements", "Institutional ethics approval/exemption, consent and identity/access/retention/withdrawal procedures",
                "Approve pilot QC thresholds, repeat policy, compensation and feasible main workload", "Approve family-inference assumptions/comparisons and final material versions", "Separate recruitment/collection/analysis authorization"],
            "human_dependent": ["Rubric comprehension and measured annotation time", "Independent suitability ratings and cannot-judge rates", "Pre-adjudication agreement and adjudication", "NDCG/precision/retention effect estimates and statistics", "Evidence-based effectiveness interpretation and final manuscript conclusion"]}
        if (output / "readiness_report.json").exists():
            readiness = read(output / "readiness_report.json")
        else:
            publish("readiness_report.json", readiness)
        files = {p.relative_to(output).as_posix(): sha(p) for p in sorted(output.rglob("*")) if p.is_file() and p.suffix != ".zip" and p.name not in {"handoff_manifest.json", "checksums.json", "packaging_report.json"}}
        publish("handoff_manifest.json", {"status": "APPROVAL_PENDING_PREHUMAN_OVERLAY", "files": files, "heldout_bundles": heldout_bundles,
            "configuration_sha256": sha(output / "freeze_proposal.json"), "dataset_lineage": "Unchanged benchmark_v1_1, original v1/v1_2/v1_3 referenced via historical_inventory.json",
            "required_repository": "Checksum-matching existing DhakaNest repository; not a standalone production distribution"})
        archive = output / "prehuman_handoff.zip"
        if not archive.exists():
            with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as z:
                for path in sorted(output.rglob("*")):
                    if path.is_file() and path != archive and path.name not in {"checksums.json", "packaging_report.json"}:
                        z.write(path, "research/results/" + output.name + "/" + path.relative_to(output).as_posix())
                for rel in source_hashes:
                    z.write(ROOT / rel, rel)
        with zipfile.ZipFile(archive) as z:
            if z.testzip() is not None:
                raise ValueError("Handoff ZIP corrupt")
        monitor.check()
        if (output / "packaging_report.json").exists():
            if read(output / "packaging_report.json")["archive_sha256"] != sha(archive):
                raise ValueError("Archive differs from preserved packaging evidence")
        else:
            publish("packaging_report.json", {"archive_sha256": sha(archive), "archive_bytes": archive.stat().st_size,
                "zip_integrity": "PASS", "resource_measurement": monitor.report(), "total_seconds": time.monotonic() - started,
                "collection_or_final_effectiveness_executed": False})
        publish("checksums.json", {p.relative_to(output).as_posix(): sha(p) for p in sorted(output.rglob("*")) if p.is_file() and p.name != "checksums.json"})
        print(json.dumps({"verdict": readiness["verdict"], "report": str(output / "readiness_report.json"), "computational_summary": summary,
            "proposed_pairs": main_pool["total_pairs"], "test_execution_counts": test_counts, "memory": monitor.report(), "archive_sha256": sha(archive)}, indent=2), flush=True)


HANDOFF = """# Pre-human handoff

TECHNICAL OVERLAY ONLY - SUPERVISOR / ETHICS APPROVAL PENDING.

A. Completed: verified immutable inputs; six methods and defined ablations;
development-only computational diagnostics; proposed common pools; fixture-tested
consent/withdrawal, blinded presentation, import, adjudication and analysis code;
paper draft grounded in those diagnostics. No real judgments or effectiveness.
B. Proposed: protocol refinements, main-pool workload, actual allocations and
quality thresholds await responsible-human approval. Configuration checksums are
not institutional approval. The original small/large pilot drafts remain unchanged.
C. Human-dependent: observed usability, duration, relevance, agreement, adjudication,
effectiveness tables, significance interpretation and final scientific conclusion.
D. Deferred: all original commute-aware claims and unmeasured routes.

Reproduction (existing checksum-matching repository, Windows Python 3.12):
  backend\\.venv\\Scripts\\python.exe -B -m research.preassessment.run
Use a new --result-id or reviewed --resume; no automatic retry. Checkpoint binding
rejects changed sources/inputs. Partial writes are retained and rejected.
No installs, server, road tools or database access are needed.

Only *_BLINDED.json and approved public assessor views may be handed to assessors.
The main/*.json bundles, checkpoints, maps, nominations and QC source categories
are INTERNAL. Generated preview order keys are NOT recruited assessor identities.
After approval generate actual independent assessor-specific orders with
annotation_workflow.present_profile; maintain map and encrypted consent state
privately. Translate submissions with decode_presentations, retaining repeats
separately; import only initial independent ratings into the final response file.

Approval sequence: supervisor reviews protocol/claims/splits, nomination parity,
workload and QC; institution records ethics approval/exemption; finalize consent,
compensation, repeat disclosure/debrief, privacy and withdrawal; fix the approved
materials/allocations in a new signed-off version; obtain collection permission.
Do not treat a blank template or a manually invented approval as genuine authority.
DPAPI protects local private state for the Windows user, not administrators. Keep
private_runtime, consent identity links and actual participant data out of Git.

Human assessment is the final DATA-COLLECTION activity, followed necessarily by
already-defined automated analysis and interpretation. No valid scientific design
can precompute human-dependent conclusions. A usability finding requiring a
substantive design revision must produce a transparent amendment, not be ignored
to maintain a claim that all pre-human work was final.

After valid actual judgments and approvals ONLY:
  backend\\.venv\\Scripts\\python.exe -B -m research.preassessment.evaluate --bundle
    research/results/prehuman_v1/handoff_manifest.json --approvals <approved.json>
    --annotations <verified-human.json> --private-registry <private.dpapi>
    --output research/results/human_evaluation_v1
The command checks approvals, hashes, active independent consent, assignments,
conflicts, complete ratings and adjudication. It refuses drafts, fabricated test
sources, missing pools and disputed labels. Final tables are not produced until
requirements pass. Actual authority/identity authenticity still requires human
governance. Immutable checkpoints bind annotations, approvals, private-state and
code hashes. Repeated execution reuses only verified matching results.

The response package has source_type human, exact bundle_sha256, responses in the
existing canonical response schema and optional blinded senior adjudications.
Each adjudication has pair_id, integer label, reviewer_id, blinded=true and a
rationale; senior independence/active consent and assignment are required.
Private registry assessor entries require status, adult, independent,
consent_reference, assigned_pairs and conflicted_pairs. Withdrawals invalidate
active use; missing reassessments remain missing, not zero.

No pool-relative recall is called market recall. No manuscript conclusion may
claim recommendation superiority before labels and valid analysis. Use generated
results_tables.md after approved analysis to populate the pending paper section;
interpret effect sizes, uncertainty and null/adverse results with the supervisor.
"""


if __name__ == "__main__":
    main()
