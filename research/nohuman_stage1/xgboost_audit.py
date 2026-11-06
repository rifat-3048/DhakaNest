"""Reconcile frozen test targets/predictions; never load or retrain a model."""

import csv
import math
import statistics

from research.routing.windows_native.integrity import ROOT, sha, read_json


def metrics(targets, predictions):
    if not targets or len(targets) != len(predictions) or any(not math.isfinite(v) for v in targets + predictions) or any(v <= 0 for v in targets):
        raise ValueError("Invalid independent-target evaluation inputs")
    errors = [abs(a - p) for a, p in zip(targets, predictions)]
    mean = statistics.mean(targets)
    ss = math.fsum((t - mean) ** 2 for t in targets)
    if ss == 0:
        raise ValueError("R2 undefined on constant targets")
    squared = math.fsum((t - p) ** 2 for t, p in zip(targets, predictions))
    sorted_errors = sorted(errors)
    position = .9 * (len(errors) - 1)
    lo = int(position)
    percentile = sorted_errors[lo] + (position - lo) * (sorted_errors[min(lo + 1, len(errors) - 1)] - sorted_errors[lo])
    return {"mae_bdt": statistics.mean(errors), "rmse_bdt": math.sqrt(squared / len(errors)), "r2": 1 - squared / ss,
            "mape_percent": 100 * statistics.mean(e / t for e, t in zip(errors, targets)),
            "median_absolute_error_bdt": statistics.median(errors), "p90_absolute_error_bdt": percentile}


def audit_frozen_test():
    manifest = read_json(ROOT / "ml/evidence/manifests/official_test_evaluation_manifest.json")
    recorded = read_json(ROOT / "ml/evidence/metrics/xgboost_official_test_metrics.json")
    production = read_json(ROOT / "ml/evidence/manifests/final_production_manifest.json")
    test = ROOT / "ml/data/splits/test.csv"
    predictions = ROOT / "ml/evidence/metrics/xgboost_official_test_predictions.csv"
    if sha(test) != manifest["test_file_sha256"]:
        raise ValueError("Official-test SHA mismatch")
    with test.open(newline="", encoding="utf-8-sig") as stream:
        original = list(csv.DictReader(stream))
    with predictions.open(newline="", encoding="utf-8-sig") as stream:
        frozen = list(csv.DictReader(stream))
    if len(original) != manifest["test_rows"] or len(original) != 2291 or len(frozen) != 2291:
        raise ValueError("Official-test row count mismatch")
    ids = [r["record_id"] for r in original]
    if len(set(ids)) != len(ids) or ids != [r["record_id"] for r in frozen]:
        raise ValueError("Test/prediction identity or ordering mismatch")
    for a, p in zip(original, frozen):
        for key, value in a.items():
            if key == "duplicate_group_id":
                continue  # Split metadata deliberately absent from prediction export.
            if key in {"base_rent_bdt", "area_sqft", "bedrooms", "bathrooms", "micro_area_support_count"}:
                if float(value) != float(p[key]):
                    raise ValueError("Frozen test feature/target differs from prediction record")
            elif value != p[key]:
                raise ValueError("Frozen test record differs")
    values = metrics([float(r["base_rent_bdt"]) for r in original], [float(r["predicted_rent_bdt"]) for r in frozen])
    for key, value in values.items():
        if not math.isclose(value, recorded["metrics"][key], abs_tol=1e-7, rel_tol=1e-10):
            raise ValueError("Frozen metric replay mismatch")
    candidate_hash = sha(ROOT / "ml/exports/candidates/xgboost/xgboost_model.json")
    if candidate_hash != recorded["candidate_model_sha256"]:
        raise ValueError("Evaluated candidate artifact differs")
    split_audit = {}
    test_groups = {r["duplicate_group_id"] for r in original}
    for name in ("train", "validation"):
        path = ROOT / "ml/data/splits" / (name + ".csv")
        with path.open(newline="", encoding="utf-8-sig") as stream:
            split = list(csv.DictReader(stream))
        overlaps = {r["record_id"] for r in split} & set(ids)
        groups = {r["duplicate_group_id"] for r in split} & test_groups
        split_audit[name] = {"rows": len(split), "test_record_id_overlap": len(overlaps), "test_duplicate_group_overlap": len(groups), "sha256": sha(path)}
        if overlaps or groups:
            raise ValueError("Recorded held-out test split has train/validation overlap")
    return {"verdict": "PASS", "records": len(original), "metrics_recomputed_from_frozen_predictions": values,
        "prediction_export_omitted_nonfeature_metadata": ["duplicate_group_id"], "split_separation": split_audit,
        "test_sha256": sha(test), "predictions_sha256": sha(predictions), "targets_independent_of_predictions_in_saved_records": True,
        "interpretation": "Historical held-out dataset asking-rent targets, NOT independently surveyed current market values",
        "recorded_test_use": {k: manifest[k] for k in ("official_evaluation_count", "test_used_for_model_selection", "test_used_for_hyperparameter_tuning")},
        "candidate_model_sha256": candidate_hash, "production_primary_model_sha256": production["checksums"]["primary_model"],
        "candidate_is_production_refit": candidate_hash == production["checksums"]["primary_model"],
        "production_refit_test_rows_used": production["production_test_rows_used"],
        "not_claimed": ["New model inference or test access for tuning", "Production-refit error equal to candidate error", "Current-market accuracy or fairness", "RQ6/H6 subgroup hypothesis tested"],
        "subgroup_analysis_executed": False, "new_inference": False, "model_loaded": False}
