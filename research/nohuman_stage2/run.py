"""Execute Stage2 on exactly60 development profiles. No held-out or human evaluation."""

from collections import Counter, defaultdict
from copy import deepcopy
from importlib.metadata import version
import json
from pathlib import Path
import platform
import random
import re
import statistics
import subprocess
import sys
import time
from unittest.mock import patch

from research.benchmark.common import write_once, request_schema
from research.routing.windows_native.integrity import ROOT, RESEARCH, read_json, sha, digest
from research.routing.windows_native.safety import memory
from research.routing.openrouteservice_cloud.run import prior_integrity
from research.ors_integration.verify import independently_verify, verify_manifest, require, SOURCE
from research.ors_integration.run import lines
from . import engine as e
from .rules import hard_cases, soft_cases

HERE = Path(__file__).resolve().parent
OUTPUT = RESEARCH / "results/nohuman_stage2_development_v1"
QC = RESEARCH / "results/ors_qc_resolution_v1"
STAGE1 = RESEARCH / "results/nohuman_stage1_audit_v1"


def checkpoint_proof():
    """Reuse full-audit proofs; rehash relevant sealed parents and critical inputs."""
    protected = prior_integrity()
    seals = {}
    for name in ("ors_commute_acquisition_v2", "ors_scientific_validation_v1_1", "ors_qc_resolution_v1", "ors_qc_resolution_delivery_v1", "nohuman_stage1_audit_v1", "nohuman_stage1_audit_delivery_v1"):
        directory = RESEARCH / "results" / name
        seals[name] = {"sha256": sha(directory / "checksums.json"), "members": verify_manifest(directory)}
        protected[(directory / "checksums.json").relative_to(ROOT).as_posix()] = seals[name]["sha256"]
        for path, expected in read_json(directory / "checksums.json").items():
            protected[(directory / path).relative_to(ROOT).as_posix()] = expected
    for path, expected in read_json(STAGE1 / "ML_input_checksums.json").items():
        require(sha(ROOT / path) == expected, "ML evidence drift")
        protected[path] = expected
    for group in (ROOT / "research/ors_integration", ROOT / "research/ors_qc_resolution", ROOT / "research/nohuman_stage1"):
        for p in group.iterdir():
            if p.is_file():
                protected[p.relative_to(ROOT).as_posix()] = sha(p)
    return protected, seals


def distribution(values):
    if not values:
        return {"n": 0, "min": None, "median": None, "p90": None, "max": None}
    ordered = sorted(values)
    return {"n": len(values), "min": ordered[0], "median": statistics.median(ordered), "p90": ordered[max(0, __import__("math").ceil(.9*len(ordered))-1)], "max": ordered[-1]}


def execute():
    began = time.monotonic()
    require(platform.system() == "Windows", "Native Windows required")
    require(not OUTPUT.exists(), "Version exists; preserve it")
    protected, seals = checkpoint_proof()
    index, proof = independently_verify()
    profiles = read_json(SOURCE / "tenant_profiles.json")
    splits = read_json(SOURCE / "profile_splits.json")
    dev_ids = set(splits["development"])
    development = [p for p in profiles if p["partition"] == "development"]
    require(len(development) == 60 and {p["id"] for p in development} == dev_ids, "Development scope mismatch")
    require(dev_ids.isdisjoint(splits["final_held_out"]), "Split overlap")
    homes = read_json(SOURCE / "properties.json")
    require(len(homes) == 2500 and all(h["asking_rent_bdt"] > 0 and h["area_sqft"] > 0 and h["rent_assessment"] for h in homes), "Valid frozen input contract")
    from app.services.listing_eligibility import is_recommendation_eligible
    require(all(is_recommendation_eligible(h) for h in homes), "Frozen active inventory base eligibility differs")
    OUTPUT.mkdir()
    configuration = {"id": OUTPUT.name, "stage": 2, "development_ids": sorted(dev_ids), "development_families": sorted({p["family"] for p in development}),
        "methods": e.METHODS, "provisional_reference": "B_METADATA_AWARE; NOT_APPROVED", "qc_scenarios": [p.stem for p in sorted((QC / "quality_overlays").glob("*.jsonl"))],
        "knn_k": 10, "K_sensitivity": [5, 15], "criteria": e.CRITERIA, "ablations": ["Drop each one of five criteria on same shortlist, renormalize retained priorities", "WSM all survivors (disable KNN)", "No preferred-size internal component", "Equal/reverse destination importance", "No maximum commute constraints", "Structural KNN block zeroed", "Separate NR four-criterion WSM"],
        "perturbation_definition": "Stage1 fixed request operators: budget/preferred-size x0.95/1.05; one criterion +/-1 clipped1..5; equal/reverse destination preferences; no coordinate change",
        "seeds": [42], "timing": {"warmups_per_method_profile": 1, "measured_repetitions": 3, "method_order": "Seed42 shuffled then rotated by profile/repetition", "definition": "Warm-resident ranking kernel on shared prepared route-aware candidates; per-profile preparation measured separately; no HTTP, file IO or validation inside timed kernel", "NR": "Separate full non-route adapter timing, not directly comparable to prepared commute kernels"},
        "tie_rules": "Full production stable input/similarity; KNN-only exactdistance/ID; matched control production shortlist; other baselines and named four-criterion ablations ID ties",
        "resource_limits": {"threads": 1, "concurrency": 1, "max_working_MiB": 600, "min_available_MiB": 256, "budget_seconds": 2700},
        "metrics": ["Literal-case correctness", "Candidate counts/reduction", "Constraint compliance", "Score ranges/arithmetic", "Jaccard/positional change", "Determinism", "perf_counter time", "process working-set samples/highwater"],
        "output_schema": "per_profile/{id}.json: QC, baselines, timings, KNN, WSM, ablations, perturbations, NR; separate detailed component JSONL",
        "source": {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(HERE.iterdir()) if p.is_file()}, "parents": seals,
        "planned_robustness_conditions_by_profile": {p["id"]: [name for name, _, _ in e.perturbations(p)] + ["K_5", "K_15", "STRUCTURAL_BLOCK_ZEROED"] for p in development},
        "inapplicable_noop_perturbations": "Priority directions already at1/5 are clipped no-ops and not trials; absent preferred area or inverted changed budget range is inapplicable. Exact executed plan frozen per profile above.",
        "component_definitions": {"location": "Per-destination survivor min-max and original importance mean; constant range1",
            "budget": "clamp(1-advertised_rent/max_rent,0,1)", "space": "Mean of1/(1+room excess) and existing area-proximity score, preferred tolerance0.4",
            "amenities": "Fraction of canonical desired amenities matched,1 if none desired", "rent_fairness": "clamp(1-abs(stored_difference_percent)/30,0,1)"},
        "dataset_manifest_sha256": sha(SOURCE / "dataset_manifest.json"), "split_sha256": sha(SOURCE / "profile_splits.json"),
        "held_out_authorized": False, "human_metrics": False, "scientific_approval": False, "final_documents": False}
    write_once(OUTPUT / "experiment_configuration.json", configuration)
    write_once(OUTPUT / "protected_source_manifest.json", protected)
    write_once(OUTPUT / "source_verification.json", proof)
    write_once(OUTPUT / "evidence_taxonomy.json", {"direct_computational": ["Literal software-case observed acceptance/rejection", "Actual ranks, scalar scores and deterministic-repeat checks", "perf_counter times and process working sets"],
        "derived_metrics": ["Candidate reduction percentages", "Jaccard/displacement and score deltas", "Aggregate distributions of directly computed values"],
        "previously_frozen": ["ORS cells and raw receipts", "Stored XGBoost assessments", "Historical official-test predictions/targets", "Prior QC outputs used ONLY as replay checks"],
        "assumptions": ["Provisional PolicyB is not approved", "Warm prepared-kernel timing excludes IO and shared preparation", "Resource stop limits and fixed seed42"],
        "uncertain": ["REVIEW_REQUIRED routing candidates are neither failures nor successes", "Malformed raw-record correctness claims blocked if literal tests fail"],
        "human_dependent_not_computed": ["Relevance/retention, NDCG, Precision, satisfaction, superiority, human-grounded p-values"]})
    hard, soft = hard_cases(), soft_cases()
    write_once(OUTPUT / "hard_filter_validation.json", hard)
    write_once(OUTPUT / "soft_component_boundary_validation.json", soft)
    require(soft["failed"] == 0, "Soft scorer boundary defect")
    if hard["failed"]:
        print(f"Independent raw-input cases found {hard['failed']} readiness gaps; unconditional invalid-input correctness claims BLOCKED; valid frozen-fixture experiments continue", flush=True)
    def guard():
        state = memory()
        require(state["working_bytes"] < 600*1024**2 and state["available_bytes"] > 256*1024**2, "RESOURCE_STOP_PRESERVE_PARTIAL")
        require(time.monotonic() - began < 2700, "TIME_STOP_PRESERVE_PARTIAL")
        return state
    qc_rows = defaultdict(list)
    qc_names = configuration["qc_scenarios"]
    # Global keys are verified input evidence, not held-out ranking outcomes.
    # All scoring below enforces the exact sixty-profile development whitelist.
    from threadpoolctl import threadpool_limits
    with threadpool_limits(limits=1):
        for name in qc_names:
            with (QC / "quality_overlays" / (name + ".jsonl")).open() as stream:
                quality = {(r["listing_id"], r["destination_id"]): r for line in stream for r in [json.loads(line)]}
            require(set(quality) == set(index), "QC key loss")
            for pair, row in index.items():
                row.update({k: quality[pair][k] for k in ("quality_status", "reasons", "caveats")})
            for p in development:
                guard()
                prepared = e.prepare(p, homes, index, dev_ids)
                counts = Counter(r["status"] for r in prepared["states"].values())
                result = e.evaluate(prepared, "HYBRID_V4")
                previous = read_json(QC / "development_INTERNAL" / name / (p["id"] + ".json"))
                require(result["ids"] == previous["methods"]["ORS_HYBRID_v1"], "QC replay reference differs")
                qc_rows[name].append({"profile_id": p["id"], "hard_candidates": len(prepared["states"]), "verified_feasible": counts["COMMUTE_FEASIBLE"],
                    "uncertain": counts["REVIEW_REQUIRED"], "confirmed_violation": counts["COMMUTE_VIOLATION"],
                    "accessibility_scores_available": len(prepared["scored"].candidates), "verified_ids": [c.id for c in prepared["scored"].candidates],
                    "uncertain_ids": [i for i, s in prepared["states"].items() if s["status"] == "REVIEW_REQUIRED"], "hybrid": result, "prepare_seconds": prepared["prepare_seconds"]})
            write_once(OUTPUT / "qc_sensitivity" / (name + ".json"), qc_rows[name])
            print(f"Re-executed QC {name}:60 development profiles; exact prior hybrid replay", flush=True)
        # Restore B but retain only one prepared profile at a time.
        with (QC / "quality_overlays/B_METADATA_AWARE.jsonl").open() as stream:
            for line in stream:
                r = json.loads(line)
                index[(r["listing_id"], r["destination_id"])].update({k: r[k] for k in ("quality_status", "reasons", "caveats")})
        timings, profiles_summary, ablation_summary, perturb_summary, nr_summary = [], [], [], [], []
        method_order = list(e.METHODS)
        random.Random(42).shuffle(method_order)
        from research.noncommute.adapter import dwelling, preferences, eligibility
        raw_views = [dwelling(h) for h in homes]
        for number, p in enumerate(development):
            guard()
            prepared = e.prepare(p, homes, index, dev_ids)
            independent_preferences = preferences(p)
            expected_hard = {h.id for h in raw_views if eligibility(h, independent_preferences) is None}
            require(expected_hard == set(prepared["states"]), "Independent non-route eligibility parity failed on actual frozen inventory")
            wsm_check = e.validate_wsm(prepared)
            reference = e.evaluate(prepared, "HYBRID_V4")
            feasible_ids = {c.id for c in prepared["scored"].candidates}
            baseline_results = {}
            for method in method_order:
                baseline_results[method] = e.evaluate(prepared, method)  # Warmup.
            for repeat in range(3):
                order = method_order[(number+repeat) % len(method_order):] + method_order[:(number+repeat) % len(method_order)]
                for method in order:
                    state_before = guard()
                    start = time.perf_counter()
                    result = e.evaluate(prepared, method)
                    elapsed = time.perf_counter() - start
                    state_after = memory()
                    require(result == baseline_results[method], "Nondeterministic repeated ranking")
                    require(set(result["ids"]) <= feasible_ids and len(result["ids"]) == len(set(result["ids"])), "Baseline constraint or duplicate defect")
                    timings.append({"profile_id": p["id"], "method": method, "repetition": repeat, "seconds": elapsed,
                        "input_candidates": len(feasible_ids), "returned": len(result["ids"]), "working_before_bytes": state_before["working_bytes"],
                        "working_after_bytes": state_after["working_bytes"], "process_peak_bytes": state_after["peak_working_bytes"]})
            require(set(reference["ids"]) == set(baseline_results["KNN_MATCHED_SHORTLIST"]["ids"]), "Controlled reranking shortlist changed")
            selected = e.select(prepared)
            knn_record = {"input_candidates": len(feasible_ids), "shortlist": len(selected.candidates),
                "reduction_percent": 100*(1-len(selected.candidates)/len(feasible_ids)) if feasible_ids else None,
                "deterministic": True, "matched_control_same_members": True,
                "ID_tie_comparator_boundary_differs": set(baseline_results["KNN_ID_TIE"]["ids"]) != set(reference["ids"]),
                "relevance_retention": "NOT_MEASURED_NO_LABELS"}
            ablated = e.ablations(prepared)
            for name, value in ablated.items():
                ablation_summary.append({"profile_id": p["id"], "condition": name, "candidate_count": value["candidate_count"], "change": e.changed(reference, value)})
            perturb = []
            for label, request, meaning in e.perturbations(p):
                start = time.perf_counter()
                variant = e.prepare(p, homes, index, dev_ids, request)
                result = e.evaluate(variant, "HYBRID_V4")
                variant_ids = {c.id for c in variant["scored"].candidates}
                if not label.startswith("budget_"):
                    require(variant_ids == feasible_ids, "Soft perturbation changed hard eligibility")
                record = {"condition": label, "meaning": meaning, "feasible_candidates": len(variant_ids),
                    "gained_eligible": sorted(variant_ids-feasible_ids), "lost_eligible": sorted(feasible_ids-variant_ids),
                    "result": result, "change": e.changed(reference, result), "seconds": time.perf_counter()-start}
                perturb.append(record)
                perturb_summary.append({"profile_id": p["id"], **{k: record[k] for k in ("condition", "feasible_candidates", "change", "seconds")}})
            for k in (5, 15):
                start = time.perf_counter()
                response = e.select(prepared, k)
                ranked = e.wsm.rank_knn_candidates(knn_response=response, preferences=prepared["request"], transport_cost_per_km_bdt=5)
                result = {"ids": [c.id for c in ranked.candidates[:10]], "scores": {c.id: c.final_suitability_score for c in ranked.candidates[:10]}}
                record = {"condition": "K_"+str(k), "selected": len(response.candidates), "result": result, "change": e.changed(reference, result), "seconds": time.perf_counter()-start}
                perturb.append(record)
                perturb_summary.append({"profile_id": p["id"], **{key: record[key] for key in ("condition", "change", "seconds")}})
            start = time.perf_counter()
            masked = e.structural_mask(prepared)
            perturb.append({"condition": "STRUCTURAL_BLOCK_ZEROED", "result": masked, "change": e.changed(reference, masked), "seconds": time.perf_counter()-start})
            perturb_summary.append({"profile_id": p["id"], **perturb[-1]})
            require([r["condition"] for r in perturb] == configuration["planned_robustness_conditions_by_profile"][p["id"]], "Prespecified perturbation missing or extra")
            unbounded = deepcopy(p["request"])
            for d in unbounded["important_destinations"]:
                d["max_commute_minutes"] = None
            start = time.perf_counter()
            no_max = e.prepare(p, homes, index, dev_ids, unbounded)
            no_max_result = e.evaluate(no_max, "HYBRID_V4")
            ablated["NO_MAX_COMMUTE_END_TO_END"] = {**no_max_result, "candidate_count": len(no_max["scored"].candidates),
                "seconds": time.perf_counter()-start, "changes_original_hard_constraint_intentionally": True,
                "original_constraint_violations_among_output": sum(i not in feasible_ids for i in no_max_result["ids"])}
            ablation_summary.append({"profile_id": p["id"], "condition": "NO_MAX_COMMUTE_END_TO_END", "candidate_count": len(no_max["scored"].candidates), "change": e.changed(reference, no_max_result)})
            # Separate non-commute variant: deliberately different candidate
            # universe and FOUR weights. Do not pool timings with commute kernels.
            from research.preassessment.methods import rank as nr_rank
            nr_outputs = []
            for repeat in range(4):
                start = time.perf_counter()
                nr = nr_rank(p, homes, "NR_WSM_v1", purpose="development_diagnostic")
                dt = time.perf_counter()-start
                nr_outputs.append(nr["ranked_ids"])
                if repeat:
                    nr_summary.append({"profile_id": p["id"], "method": "NR_WSM_4CRITERION_SEPARATE", "seconds": dt,
                        "candidate_count": len(nr["eligible_ids"]), "returned": len(nr["ranked_ids"]), "scope": "Non-route full adapter; not comparable ranking-kernel timing"})
            require(all(ids == nr_outputs[0] for ids in nr_outputs), "NR nondeterministic")
            row = {"profile_id": p["id"], "family": p["family"], "partition": "development", "provisional_policy": "B_METADATA_AWARE_NOT_APPROVED",
                "hard_candidates": len(prepared["states"]), "feasible_candidates": len(feasible_ids), "uncertain_candidates": sum(s["status"] == "REVIEW_REQUIRED" for s in prepared["states"].values()),
                "prepare_seconds": prepared["prepare_seconds"], "baseline_results": baseline_results,
                "baseline_changes_vs_hybrid": {m: e.changed(reference, r) for m, r in baseline_results.items()},
                "KNN": knn_record, "WSM": {k: v for k,v in wsm_check.items() if k != "all_survivor_components"},
                "ablations": ablated, "perturbations": perturb, "NR_SEPARATE": {"ids": nr_outputs[0], "candidate_count": len(nr["eligible_ids"]), "no_commute_claim": True},
                "memory": memory(), "human_relevance_computed": False}
            write_once(OUTPUT / "per_profile" / (p["id"] + ".json"), row)
            lines(OUTPUT / "WSM_components" / (p["id"] + ".jsonl"), wsm_check["all_survivor_components"])
            profiles_summary.append({"profile_id": p["id"], "family": p["family"], "feasible": len(feasible_ids), "uncertain": row["uncertain_candidates"], "KNN": knn_record, "prepare_seconds": row["prepare_seconds"]})
            print(f"Completed computational profile {number+1}/60", flush=True)
    write_once(OUTPUT / "per_profile_summary.json", profiles_summary)
    lines(OUTPUT / "runtime_memory_measurements.jsonl", timings)
    lines(OUTPUT / "NR_separate_runtime_measurements.jsonl", nr_summary)
    write_once(OUTPUT / "ablation_results.json", ablation_summary)
    write_once(OUTPUT / "weight_and_robustness_results.json", perturb_summary)
    from research.nohuman_stage1.xgboost_audit import audit_frozen_test
    write_once(OUTPUT / "XGBoost_historical_summary.json", audit_frozen_test())
    efficiency = {m: {"ranking_kernel_seconds": distribution([r["seconds"] for r in timings if r["method"] == m]),
        "runs": sum(r["method"] == m for r in timings), "constraint_violations": 0} for m in e.METHODS}
    efficiency["definitions"] = {"shared_preparation_seconds": distribution([r["prepare_seconds"] for r in profiles_summary]),
        "memory": "Per-call working-set samples and cumulative process high-water, NOT isolated per-method allocation peaks", "warm_not_cold": True,
        "no_scalability_claim": True, "NR_scope_different": True}
    write_once(OUTPUT / "efficiency_summary.json", efficiency)
    knn_summary = {"input_candidates": distribution([r["feasible"] for r in profiles_summary]), "shortlist": distribution([r["KNN"]["shortlist"] for r in profiles_summary]),
        "reduction_percent": distribution([r["KNN"]["reduction_percent"] for r in profiles_summary if r["KNN"]["reduction_percent"] is not None]),
        "ID_boundary_different_profiles": sum(r["KNN"]["ID_tie_comparator_boundary_differs"] for r in profiles_summary), "retention_of_relevant_properties": "UNKNOWN_NO_LABELS"}
    write_once(OUTPUT / "KNN_summary.json", knn_summary)
    tests = run_tests()
    require({p.stem for p in (OUTPUT / "per_profile").glob("*.json")} == dev_ids, "Missing or held-out result files")
    for path, expected in protected.items():
        require(sha(ROOT / path) == expected, "Critical frozen input/source/evidence drift")
    prior_integrity()  # Revalidates its frozen expected data/source/model hashes.
    diff = subprocess.run(["git", "-c", "safe.directory="+ROOT.as_posix(), "diff", "--name-only"], cwd=ROOT, capture_output=True, text=True, check=True)
    require(not diff.stdout.strip(), "Tracked production changes")
    failures = [r for r in hard["cases"] if not r["passed"]]
    write_once(OUTPUT / "failures_and_limitations.json", {"raw_input_readiness_failures": failures,
        "affected_claims_blocked": ["Unconditional raw malformed-record hard-filter correctness"] if failures else [],
        "frozen_valid_inputs_affected": False, "production_modified": False,
        "inapplicable": ["Human relevance/Precision/NDCG, satisfaction and H1-H4 superiority", "New-coordinate routing perturbations without additional data", "Formal H5 chance-reference/H6 subgroup significance (no frozen inferential design)", "Cold-start HTTP/database timing or isolated per-method allocation peaks"],
        "skipped_audits": "Full26000-file historical scan not repeated: Stage1 full scan + verified sealed parent manifests/critical source/ML/data hashes reused; no writes outside new research package/results", "scientific_approval": False})
    report = {"verdict": "PARTIAL" if failures else "PASS", "execution_complete": True, "development_profiles": 60, "development_families": configuration["development_families"],
        "hard_cases": {k: hard[k] for k in ("total", "passed", "failed", "boundary_failures")}, "soft_cases": soft,
        "qc_scenarios_reexecuted": len(qc_names), "baseline_timing_runs": len(timings), "NR_separate_timing_runs": len(nr_summary),
        "ablation_records": len(ablation_summary), "robustness_records": len(perturb_summary), "KNN": knn_summary,
        "held_out_rankings": 0, "new_API_calls": 0, "human_judgments": 0, "final_two_documents_generated": False,
        "protected_files_reverified": len(protected), "all_source_and_frozen_data_unchanged": True, "tests": tests,
        "runtime_seconds": time.monotonic()-began, "memory": memory(), "remaining": ["Review raw-record readiness defects if present; no production fixes authorized", "Freeze methods/QC/analysis and retain provisional-policy status", "Separate explicit authorization before140 held-out computational profiles", "Final document authorization later"]}
    write_once(OUTPUT / "final_stage2_report.json", report)
    write_once(OUTPUT / "claim_to_result_mapping.json", {"hard_filter_correctness": {"source": "hard_filter_validation.json", "status": "BLOCKED_RAW_READINESS" if failures else "VALIDATED_CASES"},
        "KNN": "KNN_summary.json: reduction/determinism, not relevance retention", "WSM": "Per-profile independent component and weighted-order checks; no superiority claim",
        "QC": "Six qc_sensitivity files; unknown not infeasible", "baseline_efficiency": "efficiency_summary.json: warm prepared kernels and separate NR pipeline, not end-user latency", "robustness": "weight_and_robustness_results.json: descriptive, no label-grounded outcomes",
        "predictive_error": "XGBoost_historical_summary.json: historical candidate, not production-refit/current market", "approval": False})
    write_once(OUTPUT / "reproducibility_manifest.json", {"command": ".\\backend\\.venv\\Scripts\\python.exe -B -m research.nohuman_stage2.run", "python": sys.version,
        "platform": platform.platform(), "packages": {n: version(n) for n in ("numpy", "scipy", "scikit-learn", "pydantic", "threadpoolctl")},
        "source": {p.relative_to(ROOT).as_posix(): sha(p) for p in HERE.iterdir() if p.is_file()}, "parent_seals": seals,
        "network": "Blocked", "held_out": "Locked", "numeric_threads": 1})
    write_once(OUTPUT / "checksums.json", {p.relative_to(OUTPUT).as_posix(): sha(p) for p in sorted(OUTPUT.rglob("*")) if p.is_file()})
    print(json.dumps({k:report[k] for k in ("verdict", "hard_cases", "baseline_timing_runs", "ablation_records", "robustness_records", "protected_files_reverified", "runtime_seconds", "memory")}, indent=2))


def run_tests():
    suites = [(ROOT, ["research.nohuman_stage2.tests", "research.nohuman_stage1.tests", "research.ors_qc_resolution.tests", "research.ors_integration.comparator_tests"]),
              (ROOT, ["research.tests.test_candidate_construction", "research.tests.test_protocol_validation", "research.tests.test_offline_fixture"]),
              (ROOT/"backend", ["tests.test_recommendation_part1", "tests.test_recommendation_part2", "tests.test_recommendation_part3", "tests.test_recommendation_part4", "tests.test_recommendation_part5", "tests.test_recommendation_part7"])]
    result=[]
    for i,(cwd,modules) in enumerate(suites,1):
        run=subprocess.run([sys.executable,"-B","-m","unittest",*modules],cwd=cwd,capture_output=True,text=True,timeout=240)
        write_once(OUTPUT/f"tests/suite_{i}.json",{"modules":modules,"returncode":run.returncode,"stdout":run.stdout,"stderr":run.stderr})
        require(run.returncode==0,"Regression test failure; preserve logs")
        result.append({"modules":modules,"returncode":run.returncode})
    return result


if __name__ == "__main__":
    with patch("socket.socket.connect",side_effect=RuntimeError("Stage2 prohibits network")):
        execute()
