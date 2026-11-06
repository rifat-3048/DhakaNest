"""Derive document tables from frozen CSV/JSON, never from new model inference."""

from collections import Counter, defaultdict
import csv
import io
import json
import math
import statistics
from .prepare import ROOT, OUT, read, save, sha

ML = ROOT / "ml/evidence"
S2 = ROOT / "research/results/nohuman_stage2_development_v1"
D2 = ROOT / "research/results/nohuman_stage2_development_delivery_v1"
S21 = ROOT / "research/results/nohuman_stage21_contract_v2"
QC = ROOT / "research/results/ors_qc_resolution_v1"

SOURCES = {
    "E01": ("Original ML dataset", "ml/evidence/manifests/raw_dataset_manifest.json"),
    "E02": ("Cleaning and frozen split", "ml/evidence/manifests/data_preparation_manifest.json"),
    "E03": ("Preprocessing notebook", "ml/notebooks/00_DhakaNest_Data_Preparation.ipynb"),
    "E04": ("Random Forest development", "ml/evidence/metrics/random_forest_metrics.json"),
    "E05": ("XGBoost development", "ml/evidence/metrics/xgboost_metrics.json"),
    "E06": ("CatBoost development", "ml/evidence/metrics/catboost_metrics.json"),
    "E07": ("Validation-based winner selection", "ml/evidence/manifests/winner_selection_manifest.json"),
    "E08": ("Official tested XGBoost candidate", "ml/evidence/metrics/xgboost_official_test_metrics.json"),
    "E09": ("Frozen official-test prediction rows", "ml/evidence/metrics/xgboost_official_test_predictions.csv"),
    "E10": ("Production refit/export", "ml/evidence/manifests/final_production_manifest.json"),
    "E11": ("Drive/local reconciliation", "research/results/supervisor_documents_v1/source_reconciliation.json"),
    "E12": ("ORS genuine acquisition", "research/results/ors_commute_acquisition_v2/acquisition_report.json"),
    "E13": ("Six QC-policy scenarios", "research/results/ors_qc_resolution_v1/qc_policy_comparison.json"),
    "E14": ("Independent snap-coordinate separation", "research/results/ors_qc_resolution_v1/coordinate_offset_validation.json"),
    "E15": ("Development experiment specification", "research/results/nohuman_stage2_development_v1/experiment_configuration.json"),
    "E16": ("Independent development-output verification", "research/results/nohuman_stage2_development_delivery_v1/independent_verification.json"),
    "E17": ("KNN measured candidate reduction", "research/results/nohuman_stage2_development_v1/KNN_summary.json"),
    "E18": ("Measured ranking-kernel times", "research/results/nohuman_stage2_development_v1/efficiency_summary.json"),
    "E19": ("Development robustness records", "research/results/nohuman_stage2_development_v1/weight_and_robustness_results.json"),
    "E20": ("Controlled ablation records", "research/results/nohuman_stage2_development_v1/ablation_results.json"),
    "E21": ("Stage2.1 contract/verification", "research/results/nohuman_stage21_contract_v2/final_stage21_report.json"),
    "E22": ("Held-out authorization and candidate freeze hashes", "research/results/nohuman_stage21_contract_v2/heldout_readiness.json"),
    "E23": ("Drive official-test rent subgroups", "research/results/supervisor_documents_v1/readable_drive/xgboost_test_by_rent_range.csv.json"),
    "E24": ("WSM implementation", "backend/app/services/wsm_service.py"),
    "E25": ("KNN feature/selection implementation", "backend/app/services/property_knn_service.py"),
    "E26": ("Synthetic benchmark provenance", "research/datasets/benchmark_v1_1/dataset_manifest.json"),
    "E27": ("Registered research questions", "research/protocols/research_questions.json"),
    "E28": ("Documented local-map validation blockers", "research/results/windows_native_stage_c_v1/stage_c_report.json"),
    "E29": ("Historical candidate test audit", "research/results/nohuman_stage1_audit_v1/xgboost_frozen_evidence_audit.json"),
    "E30": ("Stored admin rent assessment", "backend/app/services/rent_fairness_service.py"),
    "E31": ("Research commute adapter", "research/ors_integration/adapter.py"),
    "E32": ("Literature review matrix", "research/literature/literature_matrix.csv"),
    "E33": ("Raw-input regression counterexamples", "research/results/nohuman_stage2_development_v1/hard_filter_validation.json"),
    "E34": ("Prospective research boundary", "research/nohuman_stage21/adapter.py"),
    "E35": ("Backend architecture", "backend/app/main.py"),
}


def rows(path):
    with open(path, encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def percentile(values, fraction):
    ordered = sorted(values)
    position = (len(ordered) - 1) * fraction
    low = math.floor(position)
    return ordered[low] + (ordered[min(low + 1, len(ordered) - 1)] - ordered[low]) * (position - low)


def metrics(predictions):
    y = [float(r["base_rent_bdt"]) for r in predictions]
    prediction = [float(r["predicted_rent_bdt"]) for r in predictions]
    errors = [abs(a - b) for a, b in zip(y, prediction)]
    squared = sum((a - b)**2 for a, b in zip(y, prediction))
    variance = sum((v - statistics.mean(y))**2 for v in y)
    return {"mae_bdt": statistics.mean(errors), "rmse_bdt": math.sqrt(squared / len(y)),
            "r2": 1 - squared / variance if variance else (1. if squared == 0 else 0.),
            "mape_percent": statistics.mean(e / a for e, a in zip(errors, y)) * 100,
            "median_absolute_error_bdt": statistics.median(errors), "p90_absolute_error_bdt": percentile(errors, .9)}


def close(actual, expected, label):
    if not math.isclose(actual, expected, rel_tol=1e-9, abs_tol=1e-6):
        raise ValueError(f"Numerical source disagreement: {label}: {actual} != {expected}")


def drive_csv(name):
    return list(csv.DictReader(io.StringIO(read(OUT / "readable_drive" / (name + ".json"))["content"])))


def collect(*, persist=True):
    candidate = {}
    checks = []
    for name in ("random_forest", "xgboost", "catboost"):
        record = read(ML / "metrics" / (name + "_metrics.json"))
        saved = read(ROOT / "ml/exports/candidates" / name / "model_manifest.json")
        predictions = rows(ML / "metrics" / (name + "_validation_predictions.csv"))
        recomputed = metrics(predictions)
        for key, value in recomputed.items():
            close(value, saved["validation_metrics"][key], name + "." + key)
        candidate[name] = {"metrics": record, "manifest": saved, "recomputed_validation": recomputed,
                           "parameters": read(ROOT / "ml/exports/candidates" / name / "best_parameters.json")}
        checks.append({"source": name, "prediction_rows": len(predictions), "six_error_metrics": "PASS"})
    official = read(ML / "metrics/xgboost_official_test_metrics.json")
    predictions = rows(ML / "metrics/xgboost_official_test_predictions.csv")
    for key, value in metrics(predictions).items():
        close(value, official["metrics"][key], "official." + key)
    checks.append({"source": "official_test", "prediction_rows": len(predictions), "six_error_metrics": "PASS"})
    rent_segments = drive_csv("xgboost_test_by_rent_range.csv")
    area_segments = drive_csv("xgboost_test_by_area_range.csv")
    support_segments = drive_csv("xgboost_test_by_micro_area_support.csv")
    # Verify subgroup exports against original prediction rows, including all
    # seven partitions. These are descriptive replays, not new hypothesis tests.
    group_keys = {
        "rent_range": lambda r: "below_15000" if float(r["base_rent_bdt"]) <= 15000 else "15000_to_30000" if float(r["base_rent_bdt"]) <= 30000 else "30001_to_60000" if float(r["base_rent_bdt"]) <= 60000 else "above_60000",
        "area_range": lambda r: "up_to_700" if float(r["area_sqft"]) <= 700 else "701_to_1000" if float(r["area_sqft"]) <= 1000 else "1001_to_1500" if float(r["area_sqft"]) <= 1500 else "1501_to_2500" if float(r["area_sqft"]) <= 2500 else "above_2500",
        "bedroom_count": lambda r: str(int(float(r["bedrooms"]))),
        "bathroom_count": lambda r: str(int(float(r["bathrooms"]))),
        "broad_area": lambda r: r["broad_area"], "model_micro_area": lambda r: r["model_micro_area"],
        "micro_area_support": lambda r: "low" if float(r["micro_area_support_count"]) < 30 else "normal" if float(r["micro_area_support_count"]) < 100 else "high",
    }
    subgroup_checks = []
    for kind, function in group_keys.items():
        groups = defaultdict(list)
        for row in predictions:
            groups[function(row)].append(row)
        exported = drive_csv("xgboost_test_by_" + kind + ".csv")
        if set(groups) != {r["segment"] for r in exported}:
            raise ValueError("Segment label mismatch: " + kind)
        for segment in exported:
            group = groups[segment["segment"]]
            if len(group) != int(segment["record_count"]):
                raise ValueError("Segment count mismatch: " + kind)
            if len(group) > 1:
                calculated = metrics(group)
                for key in calculated:
                    close(calculated[key], float(segment[key]), kind + "." + segment["segment"] + "." + key)
        subgroup_checks.append({"partition": kind, "groups": len(groups), "records": sum(map(len, groups.values())), "status": "PASS"})
    robustness = read(S2 / "weight_and_robustness_results.json")
    robust_groups = defaultdict(list)
    for row in robustness:
        robust_groups[row["condition"]].append(row)
    robust_summary = {name: {"n": len(items), "changed_order": sum(not r["change"]["same_order"] for r in items),
                             "changed_members": sum(not r["change"]["same_members"] for r in items),
                             "mean_jaccard": statistics.mean(r["change"]["top10_jaccard"] for r in items)} for name, items in robust_groups.items()}
    data = {"preparation": read(ML / "manifests/data_preparation_manifest.json"), "candidates": candidate,
            "official": official, "rent_segments": rent_segments, "area_segments": area_segments, "support_segments": support_segments,
            "qc": read(QC / "qc_policy_comparison.json"), "knn": read(S2 / "KNN_summary.json"),
            "timing": read(S2 / "efficiency_summary.json"), "verification": read(D2 / "independent_verification.json"),
            "robustness": robust_summary, "stage21": read(S21 / "final_stage21_report.json"),
            "readiness": read(S21 / "heldout_readiness.json"), "subgroup_checks": subgroup_checks,
            "ML_replay_checks": checks}
    if persist:
        save(OUT / "verified_tables.json", data)
        save(OUT / "source_to_claim_index.json", {key: {"label": label, "path": name, "sha256": sha(ROOT / name)} for key, (label, name) in SOURCES.items()})
    print(json.dumps({"ML_replays": checks, "subgroup_replays": subgroup_checks, "robustness_trials": len(robustness)}, indent=2))
    return data


if __name__ == "__main__":
    collect()
