"""Phase 4A.1 review package; reuse prior nominations, never rerank real inputs."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys
import time

from research.benchmark.common import ROOT, RESEARCH, write_once
from research.noncommute.annotation import assert_blind, empty_responses
from research.noncommute.resources import Monitor
from research.routing.windows_native.integrity import sha
from .sampling import POLICY, select_small, schedule
from .verify import verify_phase4a, load_sources
from .quality import empty_presentation_responses
from .documents import DECISIONS, checklist, supervisor_package, ADDENDUM

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--result-id", default="phase_4a1_review_v1")
    args = parser.parse_args()
    if not re.fullmatch(r"phase_4a1_review_[A-Za-z0-9_-]+", args.result_id):
        raise ValueError("Use a new simple result identifier")
    started = time.monotonic()
    with Monitor() as monitor:
        verified = verify_phase4a()  # Material contradictions stop before new outputs.
        sources = load_sources()
        monitor.check()
        out = RESEARCH / "results" / args.result_id
        out.mkdir(parents=True, exist_ok=False)
        def save(name, value):
            write_once(out / name, value)
        def prose(name, value):
            with (out / name).open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(value)
        def run(name, cmd, cwd=ROOT):
            monitor.check()
            result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=180)
            save(name + ".json", {"command": cmd, "exit_code": result.returncode, "stdout": result.stdout, "stderr": result.stderr})
            monitor.check()
            if result.returncode:
                raise RuntimeError("Tests failed; retain evidence; do not infer approval or readiness")
            return result
        save("phase4a_verification.json", verified)
        save("small_pilot_sampling_specification.json", POLICY)
        small, evidence = select_small(*sources)
        save("selection_provenance_INTERNAL.json", evidence)
        save("small_pilot_blinded_export.json", small)
        save("base_empty_response_template_INTERNAL.json", empty_responses(small))
        assert_blind(small)
        mappings, templates = {}, []
        for slot, key in enumerate(("NONPARTICIPANT_PREVIEW_A", "NONPARTICIPANT_PREVIEW_B", "NONPARTICIPANT_PREVIEW_C"), start=1):
            public, mapping = schedule(small, key)
            assert_blind(public)
            save(f"assessor_blinded_preview_{slot}.json", public)
            mappings[key] = mapping
            templates.extend(r for r in empty_presentation_responses(public) if r["assessor_slot"] == slot)
        save("presentation_mappings_INTERNAL.json", mappings)
        save("empty_assessor_response_template.json", templates)
        save("approval_decision_checklist.json", checklist())
        prose("supervisor_review_package.md", supervisor_package(evidence, verified["source_pool_sha256"]))
        prose("approval_decision_checklist.md", "# Approval decisions requested\n\nDRAFT - NOT APPROVED. Complete a NEW dated review version, not this draft.\n\n" +
              "\n".join("- [ ] " + text for _, text in DECISIONS) +
              "\n\nReviewer / responsible authority: __________________\nDate / institutional reference: __________________\nConditions / revisions: __________________\n\nBlank fields are not consent, signatures or approval.\n")
        prose("assessor_QC_addendum_DRAFT.md", ADDENDUM)
        workload = {"unique_pairs": 48, "development_profiles": 6, "families": 3, "pairs_per_profile": 8,
            "independent_assessments_per_pair": 3, "base_assessments": 144, "hidden_repeats_per_assessor": 6,
            "presentations_per_assessor": 54, "planned_response_slots_including_repeats": 162,
            "repeat_responses_never_counted_as_independent_ratings": 18,
            "minimum_intervening_presentations_for_repeats": 12,
            "assumed_minutes_per_response": [1, 3], "empirically_measured": False,
            "base_person_hours_assumption_only": [2.4, 7.2], "repeat_inclusive_person_hours_assumption_only": [2.7, 8.1],
            "per_assessor_minutes_with_repeats_assumption_only": [54, 162],
            "practice_breaks_consent_adjudication_not_included": True,
            "suggested_sessions_for_review": "Two sessions of approximately 27 presentations plus approved breaks; not a measured schedule",
            "new_people_or_labels_created": 0}
        save("workload_estimate.json", workload)
        rules = Counter(k for p in evidence["profiles"] for k, count in p["first_conflict_rules"].items() for _ in range(count))
        qc = {"status": "TECHNICAL_AUDIT_PASS_HUMAN_VALIDATION_PENDING", "blinding_checks_passed": True,
            "public_previews_use_presentation_ids_only": True,
            "internal_files_never_assessor_handouts": ["phase4a_verification.json", "selection_provenance_INTERNAL.json", "presentation_mappings_INTERNAL.json", "base_empty_response_template_INTERNAL.json"],
            "rubric_scale": {"0": "Unsuitable", "1": "Weak suitability", "2": "Reasonable suitability", "3": "Strong suitability"},
            "dwelling_not_complete_rental_suitability": True, "no_route_or_model_information": True,
            "numerical_weight_omission_tradeoff_comprehension_requires_pilot": True,
            "boundary_rules_supplemented": ["inclusive budgets/flexibility/room and size bounds", "preferred size soft", "must-have vs nice-to-have", "household descriptive", "move-in date"],
            "mandatory_conflict_rule_counts_INTERNAL": dict(rules),
            "human_relevance_grade_distribution": "UNKNOWN_NOT_LABELED",
            "missing_information": "Cannot-judge remains null with explanation; unanswered records remain missing",
            "duplicate_submission": "Reject duplicate presentation/assessor submissions; corrections require a new audited version",
            "repeats": "One per profile; first/second mapping hidden. Second occurrences excluded from independent agreement/consensus; cannot-judge comparisons flagged incomparable",
            "agreement": "Ordinal alpha on first independent ratings BEFORE adjudication. No alpha calculated on real materials; no-variation undefined.",
            "adjudication": "Blinded senior review for spread >=2, mandatory-rule dispute, too few valid ratings or noninteger median; originals retained",
            "human_quality_gates": "Pending prospective supervisor decision; no arbitrary numeric alpha/comprehension thresholds invented",
            "limits": ["Only three mandatory-conflict rule types represented", "Not all methods' top ten nominations covered", "Two rent-boundary gaps are nonlocal (BDT 4000 and approximately 4500)",
                       "No known strong/weak relevance class coverage", "Six eligible examples/profile cannot support final Top-10 superiority claims"],
            "alternative_if_comprehensive_coverage_required": "Approve a separate rule-targeted development-only extension from the frozen inventory, with prospectively reviewed size (e.g. 60-72 pairs); the 48-pair subset alone cannot guarantee exhaustive coverage. Do not change this subset automatically.",
            "ethics_repeat_disclosure_or_debrief_requires_review": True}
        save("annotation_quality_control_report.json", qc)
        focused = run("focused_tests", [sys.executable, "-B", "-m", "unittest", "research.noncommute.pilot_review.tests", "-v"])
        previous = run("noncommute_regressions", [sys.executable, "-B", "-m", "unittest", "research.noncommute.tests", "-v"])
        research = run("research_regressions", [sys.executable, "-B", "-m", "unittest", "research.tests.test_annotation_pool", "research.tests.test_protocol_validation", "research.tests.test_manifest"])
        backend = run("backend_regressions", [sys.executable, "-B", "-m", "unittest", "tests.test_recommendation_part1", "tests.test_recommendation_part5", "tests.test_recommendation_part7"], ROOT / "backend")
        diff = run("tracked_diff", ["git", "-c", "safe.directory=" + ROOT.as_posix(), "diff", "--name-only"])
        if diff.stdout.strip():
            raise ValueError("Tracked changes need review")
        if verify_phase4a() != verified:
            raise ValueError("Historical evidence changed during preparation")
        # Repeat selection proves byte-identical subset content without new scoring.
        again, again_evidence = select_small(*sources)
        if again != small or again_evidence != evidence:
            raise ValueError("Non-repeatable sampling")
        counts = {k: int(re.search(r"Ran (\d+) tests", v.stderr)[1]) for k, v in
                  (("focused", focused), ("noncommute", previous), ("research", research), ("backend", backend))}
        child_memory = {name: json.loads(next(line.split("=", 1)[1] for line in value.stdout.splitlines() if line.startswith(prefix)))
                        for name, value, prefix in (("focused_tests", focused, "PHASE4A1_TEST_MEMORY="), ("noncommute_regressions", previous, "PHASE4A_TEST_MEMORY="))}
        monitor.check()
        save("source_checksums.json", {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(HERE.rglob("*")) if p.is_file() and "__pycache__" not in p.parts})
        readiness = {"phase_4a1_verdict": "PASS", "scope": "SUPERVISOR_REVIEW_AND_SMALL_USABILITY_PREPARATION_ONLY",
            "protocol_parent": "1.2.0-phase4-noroute DRAFT", "small_pilot_policy": POLICY["id"],
            "source397_unchanged": True, "preserved_files_verified": len(verified["preserved_files"]),
            "source397_sha256": verified["source_pool_sha256"], "small_export_sha256": sha(out / "small_pilot_blinded_export.json"),
            "small_pairs": len(small), "base_assessments": 144, "repeat_inclusive_slots": len(templates),
            "families": 3, "all_six_method_conditions_represented_per_profile": True,
            "all_top_ten_nominations_covered": False, "relevance_coverage_known": False,
            "collection_authorized": False, "supervisor_approved": False, "ethics_approved": False,
            "final_effectiveness_pool_frozen": False, "human_judgments_created": 0, "assessors_recruited": 0,
            "new_real_profile_rankings": 0, "held_out_evaluations": 0, "route_calculations": 0,
            "small_pilot_effectiveness_comparison_permitted": False,
            "single_primary_future_effectiveness_metric": "NDCG@10",
            "statistical_scope": "Usability descriptives and pre-adjudication agreement after approval, not superiority. Preserve family-aware limitations for later effectiveness.",
            "test_counts": counts, "test_failures": 0, "parent_memory": monitor.report(), "child_memory_separately_measured": child_memory,
            "other_regression_process_peaks": "Not separately measured; no aggregate process-tree peak claim",
            "elapsed_seconds": time.monotonic() - started, "tracked_git_diff": "empty", "production_changed": False,
            "ready_to_request_human_pilot_approval": True,
            "phase4b_blockers": ["Responsible supervisor reviews draft scope, methods, sampling limitations and material versions", "Institution determines and records ethics approval/exemption",
                "Finalize informed consent, compensation, access/retention/withdrawal and repeat disclosure/debrief", "Approve independent assessor allocation, prospective QC/agreement/missingness gates and workload",
                "Freeze the approved usability materials and actual assessor-specific order mapping in a new authorized version", "Separate explicit authorization for recruitment/collection; no automatic start"],
            "scientific_limitations": qc["limits"] + ["Synthetic data, not real market evidence", "Three development and seven held-out families", "Commute experiment remains incomplete"]}
        save("readiness_report.json", readiness)
        save("evidence_checksums.json", {p.name: sha(p) for p in sorted(out.iterdir()) if p.is_file()})
    print(json.dumps({"verdict": readiness["phase_4a1_verdict"], "report": str(out / "readiness_report.json"), "pairs": len(small),
                      "base_judgments": 144, "repeat_inclusive_response_slots": len(templates), "tests": counts,
                      "memory": readiness["parent_memory"]}, indent=2))


if __name__ == "__main__":
    main()
