"""Independent saved-output checks and tie-matched descriptive diagnostics.

No new scoring/inference/routing or held-out execution. Supplemental ordering is
derived from saved DEVELOPMENT scalar scores only, and changes no sealed result.
"""

from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import re

from research.routing.windows_native.integrity import ROOT, RESEARCH, read_json, sha
from research.benchmark.common import write_once
from research.ors_integration.verify import verify_manifest, require, SOURCE
from .run import OUTPUT

DELIVERY = RESEARCH / "results/nohuman_stage2_development_delivery_v1"


def execute():
    require(not DELIVERY.exists(), "Preserve existing verification")
    members = verify_manifest(OUTPUT)
    config = read_json(OUTPUT / "experiment_configuration.json")
    require(all(sha(ROOT/k) == v for k,v in config["source"].items()), "Frozen Stage2 source changed")
    profiles = {p["id"]: p for p in read_json(SOURCE / "tenant_profiles.json")}
    ids = set(config["development_ids"])
    require(len(ids) == 60 and all(profiles[i]["partition"] == "development" for i in ids), "Whitelist mismatch")
    rows = {p.stem: read_json(p) for p in (OUTPUT/"per_profile").glob("*.json")}
    require(set(rows) == ids, "Missing or held-out result")
    qc = {}
    for path in (OUTPUT/"qc_sensitivity").glob("*.json"):
        data = read_json(path)
        require({r["profile_id"] for r in data} == ids, "QC profile leakage")
        require(all(r["hard_candidates"] == r["verified_feasible"] + r["uncertain"] + r["confirmed_violation"] for r in data), "Tri-state counts do not reconcile")
        qc[path.stem] = {r["profile_id"]:r for r in data}
    with (RESEARCH/"results/ors_commute_acquisition_v2/logical_route_mapping_results.jsonl").open() as stream:
        duration = {(r["listing_id"],r["destination_id"]):r["duration_seconds"] for line in stream for r in [json.loads(line)]}
    require(len(duration)==30000, "Route-key cardinality changed")
    tie_audit, component_count = [], 0
    for identifier, row in rows.items():
        require(row["partition"] == "development" and row["human_relevance_computed"] is False, "Scope mismatch")
        feasible = set(qc["B_METADATA_AWARE"][identifier]["verified_ids"])
        require(row["feasible_candidates"] == len(feasible), "B candidate count mismatch")
        for method,result in row["baseline_results"].items():
            require(len(result["ids"]) == len(set(result["ids"])) == min(10,len(feasible)) and set(result["ids"]) <= feasible, "Baseline output invalid")
        with (OUTPUT/"WSM_components"/(identifier+".jsonl")).open() as stream:
            components = {r["listing_id"]:r for line in stream for r in [json.loads(line)]}
        require(set(components)==feasible, "Missing WSM scalar record")
        for values in components.values():
            require(all(math.isfinite(values[k]) and 0<=values[k]<=1 for k in ("location","budget","space","amenities","rent_fairness")), "Score bounds")
        request = profiles[identifier]["request"]
        total = sum(d["preference"] for d in request["important_destinations"])
        expected_location = {i:0. for i in feasible}
        for d in request["important_destinations"]:
            times = [duration[(i,d["id"])] for i in feasible]
            low,high = min(times),max(times)
            for i in feasible:
                value=duration[(i,d["id"])]
                require(d.get("max_commute_minutes") is None or value<=d["max_commute_minutes"]*60,"Commute violation")
                expected_location[i] += (1 if low==high else 1-(value-low)/(high-low))*d["preference"]/total
        require(all(abs(components[i]["location"]-round(expected_location[i],4))<1e-9 for i in feasible),"Independent raw-duration Location replay differs")
        weights=row["WSM"]["normalized_weights"]
        require(abs(sum(weights.values())-1)<1e-12,"Weights")
        chosen=row["baseline_results"]["KNN_MATCHED_SHORTLIST"]["ids"]
        similarities=row["baseline_results"]["KNN_MATCHED_SHORTLIST"]["scores"]
        positions={i:p for p,i in enumerate(chosen)}
        full_scores={i:sum(weights[k]*components[i][k] for k in weights) for i in chosen}
        expected=sorted(chosen,key=lambda i:(-full_scores[i],-similarities[i],positions[i]))
        require(expected==row["baseline_results"]["HYBRID_V4"]["ids"],"Independent weighted order")
        require(all(round(full_scores[i],4)==row["baseline_results"]["HYBRID_V4"]["scores"][i] for i in chosen),"Weighted scalar score")
        # Full-reference and comparator ties differ by declaration. Isolate
        # criterion changes with a no-removal control using the SAME ID tie rule.
        id_reference=sorted(chosen,key=lambda i:(-full_scores[i],i))
        for name,arm in row["ablations"].items():
            if not name.startswith("CONTROLLED_DROP_"):
                continue
            removed=name.removeprefix("CONTROLLED_DROP_").lower()
            keep=sum(v for k,v in weights.items() if k!=removed)
            independent={i:sum(weights[k]*components[i][k]/keep for k in weights if k!=removed) for i in chosen}
            require(set(arm["ids"])==set(chosen),"Controlled candidate set changed")
            require(all(abs(arm["scores"][i]-independent[i])<1e-12 for i in chosen),"Criterion ablation arithmetic")
            require(arm["ids"]==sorted(chosen,key=lambda i:(-arm["scores"][i],i)),"Ablation declared ID tie mismatch")
            tie_audit.append({"profile_id":identifier,"condition":name,"candidate_count":len(chosen),
                "full_reference_vs_no_removal_ID_tie_order_differs":expected!=id_reference,
                "ablation_vs_tie_matched_no_removal_order_differs":arm["ids"]!=id_reference,
                "ablation_vs_full_production_order_differs":arm["ids"]!=expected,
                "membership_invariant_by_fixed_shortlist_design":True,
                "interpretation":"Post-run consistency diagnostic using saved scores; no optimization or relevance hypothesis"})
        planned=config["planned_robustness_conditions_by_profile"][identifier]
        require([r["condition"] for r in row["perturbations"]]==planned,"Missing prespecified perturbation")
        for r in row["perturbations"]:
            allowed=(feasible|set(r.get("gained_eligible",[])))-set(r.get("lost_eligible",[]))
            require(set(r["result"]["ids"])<=allowed,"Robustness output outside its declared eligible universe")
        component_count+=len(components)
    timing=[json.loads(l) for l in (OUTPUT/"runtime_memory_measurements.jsonl").open()]
    counts=Counter((r["profile_id"],r["method"]) for r in timing)
    require(len(timing)==1260 and len(counts)==420 and all(n==3 for n in counts.values()),"Timing coverage/repetitions")
    require(all(math.isfinite(r["seconds"]) and r["seconds"]>=0 for r in timing),"Invalid elapsed time")
    tests=[read_json(p) for p in sorted((OUTPUT/"tests").glob("*.json"))]
    require(all(t["returncode"]==0 for t in tests),"Regression failure")
    test_count=sum(int(re.search(r"Ran (\d+) tests",t["stderr"]).group(1)) for t in tests)
    hard=read_json(OUTPUT/"hard_filter_validation.json")
    require(hard["total"]==hard["passed"]+hard["failed"],"Hidden literal-case failures")
    report=read_json(OUTPUT/"final_stage2_report.json")
    require(report["verdict"]==("PARTIAL" if hard["failed"] else "PASS"),"Verdict hides readiness defects")
    DELIVERY.mkdir()
    write_once(DELIVERY/"controlled_ablation_tie_diagnostic.json",tie_audit)
    efficiency=read_json(OUTPUT/"efficiency_summary.json")
    knn=read_json(OUTPUT/"KNN_summary.json")
    aggregates={name:sum(r["ablation_vs_tie_matched_no_removal_order_differs"] for r in tie_audit if r["condition"]==name) for name in sorted({r["condition"] for r in tie_audit})}
    ablations=read_json(OUTPUT/"ablation_results.json")
    ablation_changes={name:sum(not r["change"]["same_order"] for r in ablations if r["condition"]==name) for name in sorted({r["condition"] for r in ablations})}
    robustness=read_json(OUTPUT/"weight_and_robustness_results.json")
    robustness_changes={name:sum(not r["change"]["same_order"] for r in robustness if r["condition"]==name) for name in sorted({r["condition"] for r in robustness})}
    qctable={name:{"feasible_total":sum(r["verified_feasible"] for r in data.values()),"uncertain_total":sum(r["uncertain"] for r in data.values()),
                  "confirmed_violating_total":sum(r["confirmed_violation"] for r in data.values()),"zero_verified_profiles":sum(r["verified_feasible"]==0 for r in data.values())} for name,data in qc.items()}
    post={"verification_verdict":"PASS","stage2_scientific_verdict":report["verdict"],"sealed_members_verified":members,
        "development_profiles":60,"heldout_rankings":0,"independent_Location_cells_and_component_rows_checked":component_count,
        "weighted_order_profiles_checked":60,"controlled_ablation_checks":len(tie_audit),"timing_records":len(timing),"tests_passed":test_count,"tests_failed":0,
        "literal_expected_input_readiness_failures":hard["failed"],"QC":qctable,
        "controlled_order_changes_vs_tie_matched_no_removal":aggregates,"all_ablation_order_changes_vs_full_production":ablation_changes,
        "robustness_order_changes":robustness_changes,
        "fair_timing_limits":["Prepared warm kernel, no cold start/IO/routing/DB", "Production hybrid includes response/reason/affordability construction; WSM-all uses pure scalar scoring", "KNN-ID adapter includes raw Dwelling projections whereas matched/full kernels reuse prepared Pydantic views", "Different codepath costs are observed, not isolated complexity or scalability proofs", "NR full-adapter timings have a separate non-route universe", "Working-set highwater is cumulative process memory, not method allocation"],
        "ablation_tie_limit":"Main controlled arms use registered ID ties while full production uses similarity/input ties; supplemental ID-tie no-removal control separates this confound. No sealed main output changed.",
        "main_runtime_seconds":report["runtime_seconds"],"main_peak_bytes":report["memory"]["peak_working_bytes"],
        "main_manifest_sha256":sha(OUTPUT/"checksums.json"),"postcheck_source_sha256":sha(Path(__file__))}
    write_once(DELIVERY/"independent_verification.json",post)
    table=["# Stage2 compact computational summary (not final supervisor documents)","",f"Verdict: {report['verdict']}. Independent output consistency: PASS. Tests: {test_count} passed.",
        f"Literal readiness cases: {hard['passed']}/{hard['total']} pass; {hard['failed']} failures retained. These concern malformed raw records, not an evaluated public API path.",
        "Frozen valid domain: 60 development profiles; 140 held-out remain locked. B remains provisional.",
        "", "|QC scenario|Verified candidate pairs|Uncertain pairs|Confirmed violations|Zero verified profiles|", "|---|---:|---:|---:|---:|"]
    table += [f"|{k}|{v['feasible_total']}|{v['uncertain_total']}|{v['confirmed_violating_total']}|{v['zero_verified_profiles']}|" for k,v in sorted(qctable.items())]
    table += ["",f"KNN median reduction: {knn['reduction_percent']['median']:.4f}%; shortlist10 for all60. Relevant-property retention is unknown.",
        "", "|Method|Warm prepared-kernel median ms|p90 ms|Measured runs|", "|---|---:|---:|---:|"]
    table += [f"|{m}|{v['ranking_kernel_seconds']['median']*1000:.4f}|{v['ranking_kernel_seconds']['p90']*1000:.4f}|{v['runs']}|" for m,v in efficiency.items() if m!="definitions"]
    table += ["", "These are implementation-path timings, not latency/scalability/relevance claims. KNN reduction does not prove faster execution: WSM-all was faster than full hybrid on these warm prepared inputs. See fair_timing_limits in independent_verification.json.",
        "", "|Controlled removed criterion|Profiles with order change vs tie-matched no-removal control|", "|---|---:|"]
    table += [f"|{k}|{v}|" for k,v in aggregates.items()]
    table += ["", "Controlled Top10 membership is invariant because the same ten-item shortlist is retained; this is not proof a criterion is irrelevant. Normalized four-criterion score meanings differ from five-criterion scores.",
        "", f"Executed {len(ablations)} ablation and {len(robustness)} robustness records. All operators were frozen; no tuning or human-grounded effectiveness metrics.",
        "", "Remaining: review raw readiness gaps or explicitly freeze a valid-record preflight contract; freeze methods/ties/QC/analysis and measurement limits; separately authorize held-out computation. Production fixes and final supervisor documents are not authorized by this stage."]
    with (DELIVERY/"SUMMARY.md").open("x",encoding="utf-8") as stream:
        stream.write("\n".join(table)+"\n")
    inventory={p.relative_to(ROOT).as_posix():sha(p) for directory in (OUTPUT,Path(__file__).parent) for p in sorted(directory.rglob("*")) if p.is_file() and "__pycache__" not in p.parts}
    write_once(DELIVERY/"file_inventory_sha256.json",inventory)
    write_once(DELIVERY/"checksums.json",{p.name:sha(p) for p in sorted(DELIVERY.iterdir()) if p.is_file()})
    print(json.dumps({"verification":"PASS","stage2_verdict":report["verdict"],"tests_passed":test_count,"scalar_rows_checked":component_count,
        "ablation_tie_matched_order_changes":aggregates,"ablation_changes":ablation_changes,"robustness_changes":robustness_changes,
        "QC":qctable,"main_sha256":sha(OUTPUT/"checksums.json"),"delivery_sha256":sha(DELIVERY/"checksums.json")},indent=2))


if __name__=="__main__":
    execute()
