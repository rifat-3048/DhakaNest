"""Usability fixture QC; no recruitment, human import or effectiveness analysis."""

from collections import defaultdict

from research.noncommute.annotation import validate_responses


def empty_presentation_responses(public):
    return [{"presentation_id": r["presentation_id"], "assessor_slot": slot, "assessor_id": None,
             "rating": None, "cannot_judge": None, "rationale": "", "missing_information": "",
             "submitted_at": None, "rubric_version": "NR_dwelling_rubric_v1",
             "source_type": "EMPTY_TEMPLATE_NOT_A_JUDGMENT"} for slot in range(1, 4) for r in public]


def fixture_qc(rows, mapping, expected_assessor_ids):
    """Exercise duplicate, missing and repeated-item handling with test data only."""
    index = {r["presentation_id"]: r for r in mapping}
    if len(index) != len(mapping) or len(expected_assessor_ids) != len(set(expected_assessor_ids)):
        raise ValueError("Duplicate mapping/assessor allocation")
    seen, initial, repeats = set(), [], []
    for row in rows:
        if row.get("source_type") != "synthetic_fixture":
            raise PermissionError("Only clearly marked synthetic software responses accepted")
        if row.get("presentation_id") not in index or row.get("assessor_id") not in expected_assessor_ids:
            raise ValueError("Unknown presentation or assessor")
        key = row["presentation_id"], row["assessor_id"]
        if key in seen:
            raise ValueError("Duplicate submission; never count it as a second rating")
        seen.add(key)
        meta = index[row["presentation_id"]]
        translated = {k: v for k, v in row.items() if k != "presentation_id"}
        translated["pair_id"] = meta["pair_id"]
        validate_responses([translated], {meta["pair_id"]})
        (repeats if meta["is_repeat_INTERNAL"] else initial).append(translated)
    validate_responses(initial, {m["pair_id"] for m in mapping})
    base = {(r["pair_id"], r["assessor_id"]): r for r in initial}
    differences, incomparable = [], 0
    for r in repeats:
        other = base.get((r["pair_id"], r["assessor_id"]))
        if other is None or other["cannot_judge"] or r["cannot_judge"]:
            incomparable += 1
        else:
            differences.append(abs(r["rating"] - other["rating"]))
    return {"source_type": "synthetic_fixture", "initial_independent_responses": len(initial),
            "repeat_responses_excluded_from_agreement": len(repeats),
            "missing_presentation_responses": len(mapping) * len(expected_assessor_ids) - len(seen),
            "repeat_absolute_differences": differences, "repeat_incomparable": incomparable,
            "human_agreement_estimated": False}
