"""Classify exact original/amended claims without relabeling engineering as relevance."""

from research.routing.windows_native.integrity import RESEARCH, read_json, sha

CATEGORIES = {"COMPLETED_WITH_VALID_EVIDENCE", "COMPUTATIONALLY_TESTABLE", "HUMAN_EVIDENCE_REQUIRED",
              "EXTERNAL_GROUND_TRUTH_REQUIRED", "APPROVAL_PENDING", "UNSUPPORTED_OR_DEFERRED"}


def question_matrix():
    sources = [
        (RESEARCH / "protocols/research_questions.json", "original_question", "research_questions"),
        (RESEARCH / "protocols/hypotheses.json", "original_hypothesis", "hypotheses"),
        (RESEARCH / "protocols/amendments/phase4_noroute_v1_2/amendment.json", "NR_question", "questions"),
        (RESEARCH / "consolidation/prospective_specification.json", "ORS_question", "questions"),
    ]
    result = []
    for path, kind, key in sources:
        for entry in read_json(path)[key]:
            variants = [(entry["id"], kind, entry.get("question", entry.get("null_hypothesis")))]
            if kind == "NR_question":
                variants.append((entry["id"] + "::embedded_hypothesis", "NR_embedded_hypothesis", entry["hypothesis"]))
            elif kind == "ORS_question" and "null" in entry:
                variants.append((entry["id"] + "::embedded_hypothesis", "ORS_embedded_hypothesis", entry["null"]))
            for identifier, row_kind, intended in variants:
                computational = entry["id"] in {"RQ5", "H5", "RQ6", "H6"}
                done = entry["id"] == "ORS_RQ4"
                if done:
                    status = "COMPLETED_WITH_VALID_EVIDENCE"
                    available = ["research/results/ors_qc_resolution_v1/qc_policy_comparison.json", "research/results/ors_qc_resolution_delivery_v1/postverification.json"]
                    test = "Existing six-scenario, sixty-development-profile feasibility/accessibility/rank sensitivity; no new execution needed to establish this bounded fact"
                    limit = "Only the declared development QC sensitivity is complete; no relevance improvement or all-profile robustness follows"
                elif computational:
                    status = "COMPUTATIONALLY_TESTABLE"
                    available = (["ml/evidence/metrics/xgboost_official_test_metrics.json", "ml/evidence/metrics/xgboost_official_test_predictions.csv", "ml/evidence/manifests/official_test_evaluation_manifest.json"]
                                 if entry["id"] in {"RQ6", "H6"} else ["research/results/ors_qc_resolution_v1/qc_policy_comparison.json", "research/protocols/hypotheses.json"])
                    test = ("Audit frozen official-test target/prediction alignment and historical error; prospectively define subgroup boundaries before any H6 test; no training or new inference"
                            if entry["id"] in {"RQ6", "H6"} else "Freeze bounded perturbations/chance reference, measure overlap and constraints; H5's chance-reference hypothesis is NOT satisfied by descriptive overlap alone")
                    limit = ("Historical asking-rent test error is not current production-refit performance, present market value, demographic fairness or external calibration"
                             if entry["id"] in {"RQ6", "H6"} else "Do not infer relevance, real-world robustness, significance or support for H5 from self-defined scores/overlap")
                else:
                    status = "HUMAN_EVIDENCE_REQUIRED"
                    available = ["research/results/ors_scientific_validation_v1_1/final_report.json", "research/results/prehuman_v1/readiness_report.json"]
                    test = "Constraint, feature, score and rank invariants; retention/runtime/overlap as separately named computational observations, not tests of this relevance claim"
                    if entry["id"] in {"RQ3", "H3"}:
                        test = "No valid replacement for consented workflow/decision-quality evidence; UI functionality tests do not test user benefit"
                    limit = "No independent relevance, usefulness, satisfaction, NDCG superiority or human decision-quality claim can be established without appropriate human evidence"
                flags = ["APPROVAL_PENDING"]
                if entry["id"] in {"RQ6", "H6"}:
                    flags.append("EXTERNAL_GROUND_TRUTH_REQUIRED")
                if entry["id"] in {"RQ3", "H3"}:
                    flags.append("UNSUPPORTED_OR_DEFERRED")
                result.append({"audit_id": identifier, "source_id": entry["id"], "kind": row_kind,
                    "source_path": path.relative_to(RESEARCH.parent).as_posix(), "source_sha256": sha(path),
                    "embedded_id_note": "::embedded_hypothesis is an audit locator, NOT a newly registered hypothesis" if "::" in identifier else None,
                    "original_intended_claim": intended, "classification": status, "additional_conditions": flags,
                    "available_evidence": available, "evaluatable_without_humans": done or computational,
                    "valid_computational_work": test, "cannot_claim": limit,
                    "final_paper_treatment": "Retain bounded technical finding" if done else "Retain as explicit unanswered historical aim; exclude as a tested relevance claim" if status == "HUMAN_EVIDENCE_REQUIRED" else "Retain only evidence-backed historical audit and separately defined computational tests",
                    "supervisor_decision": "Approve provider/QC/no-human scope and any revised test, subgroup/perturbation definitions; retain ORS held-out lock until separately authorized",
                    "original_hypothesis_satisfied": False})
    return result
