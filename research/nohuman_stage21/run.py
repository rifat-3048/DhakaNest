"""Append-only Stage2.1 evidence. No held-out ranking, network or model inference."""

from collections import Counter
import json
from pathlib import Path
import platform
import re
import subprocess
import sys
import time

from research.benchmark.common import write_once, digest
from research.routing.windows_native.integrity import ROOT, RESEARCH, read_json, sha
from research.routing.windows_native.safety import memory
from research.nohuman_stage2.run import checkpoint_proof
from research.nohuman_stage2 import engine
from research.ors_integration.verify import SOURCE, independently_verify, verify_manifest
from research.ors_qc_resolution.policies import POLICY_SPECIFICATION, SCENARIOS
from .adapter import prepare
from .contract import population, require
from .checks import reproduce, valid_filter_cases
from .gate import authorize
from .offline import offline

HERE = Path(__file__).resolve().parent
OUTPUT = RESEARCH / "results/nohuman_stage21_contract_v2"
PREVIOUS = RESEARCH / "results/nohuman_stage21_contract_v1"
OLD = RESEARCH / "results/nohuman_stage2_development_v1"
DELIVERY = RESEARCH / "results/nohuman_stage2_development_delivery_v1"
QC = RESEARCH / "results/ors_qc_resolution_v1"
MODEL = ROOT / "backend/app/ml/artifacts/dhakanest_xgboost_v1/metadata/production_manifest.json"


def git_state():
    result = {}
    for key, args in (("head", ["rev-parse", "HEAD"]), ("tracked_diff", ["diff", "--name-only"]),
                      ("staged_diff", ["diff", "--cached", "--name-only"]), ("status", ["status", "--short"])):
        result[key] = subprocess.run(["git", "-c", "safe.directory=" + ROOT.as_posix(), *args], cwd=ROOT,
                                     check=True, capture_output=True, text=True).stdout
    return result


def seal(name, value):
    fingerprint = digest(value)
    path = OUTPUT / "freezes" / (name + "-" + fingerprint + ".json")
    write_once(path, value)
    require(sha(path) == fingerprint, "freeze", "canonical bytes/hash mismatch")
    return path, fingerprint


def test_suites():
    suites = [
        (ROOT, ["research.nohuman_stage21.tests", "research.nohuman_stage2.tests", "research.nohuman_stage1.tests",
                "research.ors_qc_resolution.tests", "research.ors_integration.comparator_tests"]),
        (ROOT, ["research.tests.test_candidate_construction", "research.tests.test_protocol_validation", "research.tests.test_offline_fixture"]),
        (ROOT, ["research.ors_integration.tests", "research.noncommute.tests", "research.consolidation.tests",
                "research.preassessment.tests", "research.noncommute.pilot_review.tests"]),
        (ROOT / "backend", ["tests.test_recommendation_part1", "tests.test_recommendation_part2",
                            "tests.test_recommendation_part3", "tests.test_recommendation_part4",
                            "tests.test_recommendation_part5", "tests.test_recommendation_part7"]),
    ]
    results = []
    code = ("import sys,unittest,json; sys.path.insert(0," + repr(str(ROOT)) + "); "
            "from research.nohuman_stage21.offline import offline; "
            "from research.routing.windows_native.safety import memory; "
            "suite=unittest.defaultTestLoader.loadTestsFromNames(sys.argv[1:]); "
            "guard=offline(); guard.__enter__(); "
            "r=unittest.TextTestRunner(verbosity=1).run(suite); "
            "print('STAGE21_MEMORY '+json.dumps(memory())); guard.__exit__(None,None,None); sys.exit(not r.wasSuccessful())")
    for i, (cwd, modules) in enumerate(suites, 1):
        started = time.monotonic()
        result = subprocess.run([sys.executable, "-B", "-c", code, *modules], cwd=cwd,
                                capture_output=True, text=True, timeout=300)
        match = re.search(r"Ran (\d+) tests?", result.stderr)
        memory_match = re.search(r"STAGE21_MEMORY (\{[^\n]+\})", result.stdout)
        row = {"modules": modules, "returncode": result.returncode, "tests": int(match[1]) if match else 0,
               "stdout": result.stdout, "stderr": result.stderr, "seconds": time.monotonic() - started,
               "child_memory": json.loads(memory_match[1]) if memory_match else None}
        write_once(OUTPUT / f"tests/suite_{i}.json", row)
        results.append(row)
        require(result.returncode == 0 and row["tests"] > 0, "tests", "regression failure; preserve evidence")
        print(f"Regression suite {i}: {row['tests']} passed", flush=True)
    return {"executed": sum(r["tests"] for r in results), "failed": 0,
            "suites": [{k: r[k] for k in ("modules", "returncode", "tests", "seconds", "child_memory")} for r in results],
            "scope": "New contract + Stage2 207-test baseline + additional ORS/noncommute/preassessment/consolidation regressions; unrelated Colab/native-build tests not rerun"}


def execute():
    started = time.monotonic()
    require(platform.system() == "Windows", "platform", "native Windows required")
    require(not OUTPUT.exists(), "output", "immutable evidence already exists; do not overwrite")
    before_git = git_state()
    protected, parents = checkpoint_proof()
    for directory in (OLD, DELIVERY, PREVIOUS):
        count = verify_manifest(directory)
        parents[directory.name] = {"sha256": sha(directory / "checksums.json"), "members": count}
        for name, expected in read_json(directory / "checksums.json").items():
            protected[(directory / name).relative_to(ROOT).as_posix()] = expected
        protected[(directory / "checksums.json").relative_to(ROOT).as_posix()] = sha(directory / "checksums.json")
    for name, expected in read_json(DELIVERY / "file_inventory_sha256.json").items():
        require(sha(ROOT / name) == expected, "Stage2", "source/output inventory drift")
        protected[name] = expected
    source = {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(HERE.iterdir()) if p.is_file()}
    OUTPUT.mkdir()
    write_once(OUTPUT / "protected_inputs.json", protected)
    write_once(OUTPUT / "source_manifest.json", source)
    reproduction = reproduce()
    require(digest(reproduction["original_suite"]) == digest(read_json(OLD / "hard_filter_validation.json")),
            "reproduction", "original54 observed cases differ from sealed report")
    write_once(OUTPUT / "original_five_reproduction.json", reproduction)
    valid_cases = valid_filter_cases()
    require(valid_cases["failed"] == 0, "hard-filter", "valid-input oracle mismatch")
    write_once(OUTPUT / "valid_input_hard_filter_cases.json", valid_cases)

    validation_started = time.monotonic()
    homes = read_json(SOURCE / "properties.json")
    profiles = read_json(SOURCE / "tenant_profiles.json")
    anchors = read_json(SOURCE / "destinations.json")
    splits = read_json(SOURCE / "profile_splits.json")
    before = {name: digest(value) for name, value in (("homes", homes), ("profiles", profiles), ("anchors", anchors), ("splits", splits))}
    report = population(homes, profiles, anchors, splits, sha(MODEL))
    require((len(homes), len(profiles), len(anchors)) == (2500, 200, 12), "population", "cardinality drift")
    index, proof = independently_verify()
    write_once(OUTPUT / "route_mapping_verification.json", proof)
    require(len(index) == 30000, "routes", "coverage incomplete")
    for name, value in (("homes", homes), ("profiles", profiles), ("anchors", anchors), ("splits", splits)):
        require(digest(value) == before[name], "input", "representation changed during validation")
    report.update(physical_routes=proof["physical_keys"], logical_mappings=proof["logical_pairs"],
                  input_canonical_sha256=before, validation_seconds=time.monotonic() - validation_started,
                  memory=memory(), partitions={k: len(v) for k, v in splits.items()},
                  limitation="Bounds/reference validation is not independent address verification; synthetic homes are not real-market evidence")
    write_once(OUTPUT / "frozen_input_validation.json", report)
    print("Full input contract and 30000 original route mappings verified", flush=True)

    # Reuse sealed evidence; replay ONLY the main development result once.
    policy_counts = Counter()
    seen = set()
    with (QC / "quality_overlays/B_METADATA_AWARE.jsonl").open() as stream:
        for line in stream:
            row = json.loads(line)
            key = row["listing_id"], row["destination_id"]
            require(key not in seen and key in index, "QC", "duplicate/unknown overlay key")
            seen.add(key)
            index[key].update({k: row[k] for k in ("quality_status", "reasons", "caveats")})
            policy_counts[row["quality_status"]] += 1
    require(seen == set(index), "QC", "overlay coverage mismatch")
    require(policy_counts == {"ACCEPTED": 27283, "ACCEPTED_WITH_CAVEAT": 2481, "REVIEW_REQUIRED": 236}, "QC", "PolicyB counts differ")
    replays = []
    development_ids = set(splits["development"])
    # The failed first attempt completed all60 replay checks before a harness
    # failure. Reuse its sealed results if the numerical adapter is unchanged.
    previous_source = read_json(PREVIOUS / "source_manifest.json")
    for name in ("contract.py", "adapter.py", "checks.py"):
        path = (HERE / name).relative_to(ROOT).as_posix()
        require(previous_source[path] == sha(ROOT / path), "reuse", "contract/numerical boundary changed")
    previous_impact = read_json(PREVIOUS / "stage2_impact.json")
    require(previous_impact["changed_development_outputs"] == 0, "reuse", "previous replay changed outputs")
    replay_by_id = {r["profile_id"]: r for r in previous_impact["results"]}
    from threadpoolctl import threadpool_limits
    with threadpool_limits(limits=1):
        for profile in profiles:
            if profile["partition"] != "development":
                continue
            state = memory()
            require(state["working_bytes"] < 600 * 1024**2 and state["available_bytes"] > 256 * 1024**2,
                    "resources", "stop and preserve partial results")
            require(time.monotonic() - started < 2700, "runtime", "time budget exceeded")
            original = read_json(OLD / "per_profile" / (profile["id"] + ".json"))["baseline_results"]["HYBRID_V4"]
            row = replay_by_id[profile["id"]]
            require(row["old_sha256"] == row["new_sha256"] == digest(original) and row["equal"], "reuse", "sealed replay differs")
            replays.append(row)
    require(len(replays) == 60, "replay", "development coverage incomplete")
    del index
    impact = {"inputs_changed": False, "old_reports_changed": False, "development_hybrid_replays": len(replays),
              "replay_evidence_reused_from": PREVIOUS.relative_to(ROOT).as_posix(),
              "new_ranking_executions_in_v2": 0,
              "harness_repair": "Allow only standard-library Windows internal socketpair; all arbitrary localhost/external connections still blocked; first attempt retained with source snapshot and failed-test logs",
              "held_out_rankings": 0, "changed_development_outputs": 0, "results": replays,
              "preserved_stage2_seals": {k: parents[k] for k in (OLD.name, DELIVERY.name)},
              "other_experiments": "No changed representations, production kernels or scores; sealed baselines/QC/ablations/perturbations and independent Stage2 postchecks retained, not needlessly rerun",
              "historical_verdict": "Original Stage2 PARTIAL and five raw counterexamples remain unchanged; research ingestion contract repaired prospectively"}
    write_once(OUTPUT / "stage2_impact.json", impact)
    tests = test_suites()
    write_once(OUTPUT / "test_summary.json", tests)

    contract_spec = {
        "id": "dhakanest-research-input-contract-v1", "source": source,
        "authorities": {"benchmark": "research/benchmark/validate_properties.py + validate_coordinates.py + generate_profiles.py",
                        "request": "backend/app/schemas/recommendation_schema.py:TenantRecommendationRequest",
                        "numeric_caps": "backend/app/schemas/listing_schema.py:ListingCreateRequest"},
        "raw_properties": {"required": ["id", "asking_rent_bdt", "area_sqft", "bedrooms", "bathrooms", "property_type", "furnishing_status", "status", "is_available", "amenities", "available_from", "latitude", "longitude", "broad_area", "model_micro_area"],
                           "numbers": "Finite, nonbool, strictly positive rent/area; positive integer bedrooms/bathrooms; caps10M/20k/20/20 from production listing schema",
                           "canonical": "Exact type/furnishing/status/amenity vocabulary, unique amenities; no coercion or silent default", "identity": "Clean nonempty string, unique per collection; no invented UUID requirement",
                           "coordinates": "Finite numeric, declared Dhaka study bounds lat23.5..24.1 lon90.15..90.65; not geocode proof"},
        "frozen_ranking_additions": "Approved + available inventory; stored current assessment snapshot, finite positive prediction, finite difference percentage within0.02 of arithmetic; assessment/snapshot/model provenance SHA; benchmark provenance and privacy validator",
        "tenant": "Strict raw numeric types, authoritative request ranges/extra-field rejection; canonical arrays; disjoint amenity groups; 1..3 unique anchored destinations, exact coordinates and names; no whitespace normalization",
        "genuinely_optional": {"minimum_rent/size_bounds": "None/absent disables that hard constraint, NOT raw property validation", "preferred_area": "None uses unchanged WSM fallback-size calculation", "desired_move_in": "None disables date hard filter; property available_from remains required", "furnishing/must/nice": "Absent invokes existing empty-list semantics without changing original raw dictionary", "household_size": "Descriptive only", "commute_limit": "Absent imposes no maximum; route QC uncertainty still retained", "travel_days": "Absent means no monthly travel estimate; no budget/rank substitution", "title/description/images": "Not required by numerical kernels; no values imputed"},
        "claims": ["Raw validity and valid-input hard-filter correctness reported separately", "Original raw production predicates are NOT repaired", "Structural software fixtures do not claim frozen assessment validity"],
        "routing": "Verified original physical/logical mapping and frozen ORS scalars; zero metrics permitted only as explicitly review-required uncertainty under Policy B",
        "mutations": "None; validators return original records; invalid inventory fails whole run before predicates, not silently dropped"}
    contract_path, contract_hash = seal("input-contract-v1", contract_spec)

    geometry = read_json(QC / "coordinate_offset_validation.json")
    destination03 = next(r for r in geometry["independent_ode_comparisons"] if r["id"] == "destination-03")
    policy = {"id": "dhakanest-ors-policy-B-candidate-v1", "approved": False, "status": "SUPERVISOR_APPROVAL_PENDING",
              "policy": "B_METADATA_AWARE", "counts": dict(policy_counts), "accepted_or_caveated": 29764, "review_required": 236,
              "review_causes": {"long_snap_pairs": 228, "provider_zero_pairs": 8},
              "classification": POLICY_SPECIFICATION, "scenarios": SCENARIOS,
              "source": {p.relative_to(ROOT).as_posix(): sha(p) for p in (QC / "checksums.json", QC / "policies.json", QC / "coordinate_offset_validation.json") if p.exists()},
              "overlays": {p.stem: sha(p) for p in sorted((QC / "quality_overlays").glob("*.jsonl"))},
              "ORS_manifest_sha256": parents["ors_commute_acquisition_v2"]["sha256"],
              "destination03": {"provider_snapped_distance": None, "derived_separation": destination03,
                                "treatment": "Derived WGS84 point separation with1m rounding guard, NOT a provider field; caveated if calibration passed and derived+1 <=150m"},
              "long_snap": "Provider offset >150m means REVIEW_REQUIRED;19 origins/228pairs; no invented access time",
              "zero_routes": "Eight provider-returned coincident snapped endpoints remain review-required, not fabricated positive times or real doorstep zeros",
              "feasibility": "Any review route -> REVIEW_REQUIRED before commute limit assessment; not infeasible and not silently a success; score/rank only resolved candidates",
              "sensitivity": "All six sealed alternatives, descriptive only; no selection from held-out outcomes; no substitution without amended approval",
              "exclusions": "Provider errors/unknown measures stop validation; uncertain candidates excluded from primary resolved ranking but reported with counts/IDs separately; modeled violations reported separately",
              "limits": "ORS road-model measurements, NOT OSRM or real-traffic/door-to-door ground truth"}
    policy_path, policy_hash = seal("ors-policy-B-v1", policy)

    original_config = read_json(OLD / "experiment_configuration.json")
    prospective = {
        "id": "dhakanest-nohuman-methods-candidate-v1", "approved": False, "status": "PROSPECTIVE_SUPERVISOR_APPROVAL_PENDING",
        "contract_sha256": contract_hash, "policy_sha256": policy_hash, "split_sha256": sha(SOURCE / "profile_splits.json"),
        "inputs": {p.relative_to(ROOT).as_posix(): sha(p) for p in (SOURCE / "properties.json", SOURCE / "tenant_profiles.json", SOURCE / "destinations.json", SOURCE / "dataset_manifest.json", SOURCE / "profile_splits.json")},
        "parents": parents, "unchanged_stage2_methods": original_config, "development_ids": splits["development"], "held_out_ids": splits["final_held_out"],
        "eligible_inventory": "Exact frozen 2500 approved/available validated records in original input order; request hard constraints -> tri-state QC/commute -> normalization -> KNN -> WSM",
        "comparator_revision": "research/ors_integration/comparator_revision.py: exact cosine then ID; do not confuse with production stable-input ties",
        "controls": "Seven declared Stage2 baselines; criterion ablations on fixed production shortlist with ID tie-matched no-removal control; structural mask/K5/15 and separate NR four-criterion arm explicitly named, never called unchanged five-criterion WSM",
        "planned_request_perturbations": {p["id"]: [{"id": n, "request_sha256": digest(r), "meaning": why} for n, r, why in engine.perturbations(p)] for p in profiles},
        "additional_conditions": ["K_5", "K_15", "STRUCTURAL_BLOCK_ZEROED", "NO_MAX_COMMUTE", "NR_FOUR_CRITERION"],
        "primary_endpoints": ["Valid-input literal oracle failures", "Returned constraint violations", "Deterministic component/order equality", "Feasible/uncertain/violation counts and zero-output coverage", "Candidate reduction"],
        "secondary_endpoints": ["Top10 Jaccard and positional displacement vs named control", "Component and priority sensitivity", "Warm prepared-kernel runtime and shared preparation separately", "Peak process working memory"],
        "statistical_rules": {"primary": "Exact counts and per-profile/family-stratified min/median/p90/max; all60dev and future140heldout results separated; no pooled IID-profile p-values",
                              "paired_comparison": "Report raw same-profile method differences, aggregate within family before across-family descriptive summaries; no confirmatory significance or chance-reference H5 inference without separately frozen approved model",
                              "timing": "One warmup/three repeats,seed42 counterbalanced method order; median repeats per profile before family summary; report every timing, no best-run selection; not end-to-end latency",
                              "human_metrics": "No independent labels: NDCG/Precision/MAP/Recall, human satisfaction, preference accuracy and relevance superiority unavailable",
                              "XGBoost": "Historical official-test replay only; synthetic model-derived asking rents cannot validate fairness; no model load/inference/retrain; no H6 subgroup claim"},
        "missing_and_uncertain": "No imputation; malformed record stops execution; unknown routes are tri-state; record denominator and exclusions, no successful-case-only metrics",
        "reporting": "Append-only per-profile all methods/conditions including empties, adverse/uncertain/missing results and failures; hashes, versions, seeds, split, raw timing and memory; no scientific success claim from algorithm output agreement",
        "tuning": "No parameter selection from held-out outcomes; frozen prospective schedules depend on inputs only; any protocol alteration needs a new candidate and renewed approvals",
        "held_out_execution_now": False, "supervisor_approval_now": False, "user_heldout_authorization_now": False}
    experiment_path, experiment_hash = seal("experiment-v1", prospective)

    paths = [contract_path, policy_path, experiment_path, SOURCE / "profile_splits.json", OUTPUT / "test_summary.json", OUTPUT / "frozen_input_validation.json", OUTPUT / "source_manifest.json"]
    bundle = {"technical_ready": True, "root": ROOT.as_posix(), "experiment_sha256": experiment_hash, "policy_sha256": policy_hash,
              "contract_sha256": contract_hash, "split_sha256": sha(SOURCE / "profile_splits.json"),
              "tests_path": (OUTPUT / "test_summary.json").relative_to(ROOT).as_posix(),
              "validation_path": (OUTPUT / "frozen_input_validation.json").relative_to(ROOT).as_posix(),
              "evidence": {p.relative_to(ROOT).as_posix(): sha(p) for p in paths} | source | protected,
              "candidate_paths": {"contract": contract_path.relative_to(ROOT).as_posix(), "policy": policy_path.relative_to(ROOT).as_posix(), "experiment": experiment_path.relative_to(ROOT).as_posix()}}
    try:
        authorize(bundle)
        raise AssertionError("Held-out execution unexpectedly authorized")
    except PermissionError as error:
        denied_reason = str(error)
    write_once(OUTPUT / "heldout_gate_bundle.json", bundle)
    readiness = {"status": "TECHNICALLY_READY_APPROVAL_PENDING", "technical_ready": True,
                 "heldout_enabled": False, "gate_without_approval": denied_reason, "held_out_rankings": 0,
                 "supervisor_protocol_approval": "PENDING_SEPARATE_RECORDED_APPROVAL",
                 "subsequent_user_authorization": "NOT_GRANTED_FOR_HELDOUT",
                 "required_approvals": ["Supervisor approval of no-human ORS/provider amendment, exact PolicyB and exact experimental candidate", "Explicit subsequent user authorization bound to contract, experiment, policy and preserved split hashes"],
                 "no_substitution": True, "freeze_hashes": {k: bundle[k] for k in ("contract_sha256", "policy_sha256", "experiment_sha256", "split_sha256")}}
    write_once(OUTPUT / "heldout_readiness.json", readiness)
    root_cause = {"production": {"passes_budget": "_number rejects nonnumeric/bool but not positivity; absent min means zero/negative <=max passes", "passes_area": "Both hard bounds None returns True before reading area; missing/negative/infinite survives", "input_assumptions": "Raw filter expects preselected validated storage records; RecommendationCandidate is permissive response schema, not complete ingestion contract"},
                  "entry": "research.nohuman_stage2.engine.prepare passed homes directly into pure filter after run-level positive-value assertion, not reusable schema boundary",
                  "repair": "New research.nohuman_stage21.adapter.prepare validates full inventory and request before invoking unchanged kernel; fails entire invocation instead of silently dropping records",
                  "raw_validity": "All five counterexamples now rejected at research boundary; historical production raw behavior retained",
                  "valid_input_correctness": valid_cases, "frozen_data_affected": False,
                  "historical_cases": "Original54 cases unchanged and still49/54 at production-raw level; full frozen-assessment provenance intentionally not asserted for software-only mutated fixtures"}
    write_once(OUTPUT / "root_cause_and_claims.json", root_cause)
    write_once(OUTPUT / "claim_to_evidence.json", {"raw_ingestion": "original_five_reproduction.json + tests/suite_1.json: prospective research rejection only",
              "valid_filter": "valid_input_hard_filter_cases.json:27 independent literal cases; no recommendation accuracy claim",
              "full_population": "frozen_input_validation.json + route_mapping_verification.json: structural/provenance integrity, not market or geocode truth",
              "unchanged_development": "stage2_impact.json:60 exact canonical output hashes + preserved full Stage2 seals; no timing rerun or heldout outcomes",
              "readiness": "heldout_readiness.json: technical only; policy and protocol are NOT approved"})
    for path, expected in protected.items():
        require(sha(ROOT / path) == expected, "integrity", "historical/production drift")
    for path, expected in source.items():
        require(sha(ROOT / path) == expected, "integrity", "new implementation changed during execution")
    after_git = git_state()
    require(all(before_git[k] == after_git[k] for k in ("head", "tracked_diff", "staged_diff")), "git", "tracked content changed")
    write_once(OUTPUT / "git_integrity.json", {"before": before_git, "after": after_git, "protected_files_verified_before_and_after": len(protected),
              "source_unchanged": True, "tracked_diff_unchanged": True, "scope": "Targeted relevant sealed parents/data/source/ML hashes; reuse prior full audit, not a new full26000file historical scan"})
    final = {"verdict": "PASS", "scope": "Stage2.1 technical repair; NOT supervisor approval or research completion", "validation": report,
             "raw_counterexamples_rejected": 5, "valid_filter_passed": valid_cases["passed"], "tests": tests,
             "development_findings_changed": False, "historical_stage2_verdict": "PARTIAL_PRESERVED", "protected_files": len(protected),
             "heldout": readiness, "new_api_calls": 0, "model_inference": 0, "final_documents": 0,
             "runtime_seconds": time.monotonic() - started, "memory": memory(), "memory_failures": 0,
             "memory_scope": "Main-process peak for validation/evidence; child suite peaks recorded separately in test_summary. First attempt replay memory recorded in frozen_input_validation; no concurrent child suites."}
    write_once(OUTPUT / "final_stage21_report.json", final)
    write_once(OUTPUT / "checksums.json", {p.relative_to(OUTPUT).as_posix(): sha(p) for p in sorted(OUTPUT.rglob("*")) if p.is_file()})
    verify_manifest(OUTPUT)
    print(json.dumps({k: final[k] for k in ("verdict", "raw_counterexamples_rejected", "valid_filter_passed", "protected_files", "runtime_seconds", "memory")}, indent=2))
    print(json.dumps(readiness, indent=2))


if __name__ == "__main__":
    with offline():
        execute()
