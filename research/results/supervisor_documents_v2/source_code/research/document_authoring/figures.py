"""Evidence-backed charts and explicitly schematic architecture diagrams."""

from collections import Counter
import math
import os
import shutil
from .prepare import ROOT, OUT, read, save, sha
os.environ.setdefault("MPLCONFIGDIR", str(OUT / "runtime/matplotlib"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch
import numpy as np
from .data import rows, ML, S2

FIG = OUT / "figures"
COLORS = ["#0072B2", "#009E73", "#D55E00", "#7A5195", "#555555"]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.titlesize": 12, "figure.dpi": 120,
                     "savefig.dpi": 300, "pdf.fonttype": 42, "svg.fonttype": "none"})
REGISTRY = {}


def finish(key, fig, caption, sources, values=None, kind="measured_or_derived"):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.tight_layout(pad=1.4)
    for extension in ("png", "pdf", "svg"):
        target = FIG / (key + "." + extension)
        if target.exists():
            raise FileExistsError(target)
        fig.savefig(target, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    REGISTRY[key] = {"caption": caption, "sources": sources, "kind": kind,
                     "png": "figures/" + key + ".png", "png_sha256": sha(FIG / (key + ".png"))}
    if values is not None:
        save(FIG / (key + ".data.json"), values)


def diagram(key, labels, caption, sources, *, vertical=False):
    fig, ax = plt.subplots(figsize=(9, 5.2 if vertical else 3.6))
    ax.set(xlim=(0, 10), ylim=(0, 6)); ax.axis("off")
    positions = [(0.25 + (i % 3) * 3.3, 4.25 - (i // 3) * 2.7) for i in range(len(labels))]
    for i, (label, (x, y)) in enumerate(zip(labels, positions)):
        ax.add_patch(Rectangle((x, y), 2.85, 1.35, facecolor="#F1F5F5", edgecolor=COLORS[i % 3], lw=1.4))
        ax.text(x + 1.425, y + .675, label, ha="center", va="center", fontsize=10, linespacing=1.5)
        if i and i % 3:
            px, py = positions[i-1]
            ax.add_patch(FancyArrowPatch((px + 2.85, py + .675), (x, y + .675), arrowstyle="->", mutation_scale=13))
        elif i:
            px, py = positions[i-1]
            ax.annotate("", xy=(x + 1.425, y + 1.35), xytext=(px + 1.425, py),
                        arrowprops={"arrowstyle": "->", "connectionstyle": "angle,angleA=-90,angleB=180,rad=8", "color": "#555555"})
    finish(key, fig, caption, sources, kind="schematic_not_measurements")


def create():
    d = read(OUT / "verified_tables.json")
    diagram("architecture", ["Next.js / TypeScript\nTenant, landlord, admin", "FastAPI / JWT\nValidated role-based APIs", "MongoDB + Cloudinary\nListings, images, history",
                             "Review-time XGBoost\nStored rent assessments", "Pure recommendation kernels\nFilters, cosine KNN, WSM v4", "Research-only frozen ORS\nQC, replay, evidence seals"],
            "System architecture. The offline research ORS adapter reuses pure recommendation kernels; it does not replace the production OSRM provider or write MongoDB. This is a schematic, not a performance measurement.", ["E10", "E24", "E25", "E31", "E35"])
    diagram("pipeline", ["Input contract\nApproved + available inventory", "Tenant hard constraints\nRent, type, rooms, size, etc.", "Frozen route QC + limits\nFeasible / violation / unknown",
                         "Destination score\nPer-destination normalization", "20-dimensional cosine KNN\nKeep up to 10 candidates", "Five-criterion WSM v4\nRank, explain, snapshot"],
            "Research recommendation pipeline. Unknown route quality is reported separately rather than recoded as infeasible. Location normalization precedes KNN; stored assessments are read without inference.", ["E15", "E24", "E25", "E31", "E34"])
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.5))
    labels, counts = ["Raw", "Removed\ncopies", "Quarantined", "Processed"], [28800, 13541, 11, 15248]
    axes[0].bar(labels, counts, color=[COLORS[0], "#999999", COLORS[2], COLORS[1]])
    axes[0].set_ylabel("Source records (count)")
    for i, value in enumerate(counts): axes[0].text(i, value + 500, f"{value:,}", ha="center", fontsize=8)
    splits = [10668, 2289, 2291]
    axes[1].bar(["Training", "Validation", "Official test"], splits, color=COLORS[:3])
    axes[1].set_ylabel("Retained records (count)")
    for i, value in enumerate(splits): axes[1].text(i, value + 180, f"{value:,}", ha="center", fontsize=9)
    finish("dataset", fig, "ML dataset accounting and grouped split counts. Removed copies and quarantined records are mutually exclusive steps; 28,800 - 13,541 - 11 = 15,248.", ["E01", "E02", "E03"], {"processing": dict(zip(labels, counts)), "splits": splits})
    fig, ax = plt.subplots(figsize=(7.7, 3.3))
    names = ["XGBoost", "CatBoost", "Random Forest"]
    values = [d["candidates"][n]["manifest"]["validation_metrics"]["mae_bdt"] for n in ("xgboost", "catboost", "random_forest")]
    ax.barh(names[::-1], values[::-1], color=COLORS[:3][::-1])
    ax.set_xlabel("Validation MAE (BDT/month; lower is better)")
    ax.set_xlim(0, 4400)
    for i, v in enumerate(values[::-1]): ax.text(v + 45, i, f"{v:,.2f}", va="center")
    finish("model_comparison", fig, "Validation MAE for the three selected log-target candidates on the same 2,289 records. These values determine model selection; they are not official-test results for all three models.", ["E04", "E05", "E06", "E07"], dict(zip(names, values)))
    prediction = rows(ML / "metrics/xgboost_official_test_predictions.csv")
    y = np.array([float(r["base_rent_bdt"]) for r in prediction]); pred = np.array([float(r["predicted_rent_bdt"]) for r in prediction])
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.7))
    axes[0].scatter(y, pred, s=9, alpha=.35, color=COLORS[0], rasterized=True)
    limits = [min(y.min(), pred.min()) * .9, max(y.max(), pred.max()) * 1.1]
    axes[0].plot(limits, limits, color="#555555", ls="--", lw=1)
    axes[0].set(xscale="log", yscale="log", xlim=limits, ylim=limits, xlabel="Advertised rent (BDT/month, log scale)", ylabel="Predicted rent (BDT/month, log scale)")
    axes[1].hist(y - pred, bins=70, color=COLORS[0], edgecolor="white", linewidth=.2)
    axes[1].axvline(0, color=COLORS[2], ls="--")
    axes[1].set(xlabel="Residual: advertised - predicted rent (BDT/month)", ylabel="Official-test records (count)")
    finish("official_test_errors", fig, "Frozen tested-candidate predictions for all 2,291 official-test records. Logarithmic scatter axes retain the complete value range; the residual histogram uses BDT/month. No model was loaded or refitted.", ["E08", "E09"], {"n": len(y), "metrics": d["official"]["metrics"]})
    importance = rows(ML / "metrics/xgboost_feature_importance.csv")[:10]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.barh([r["feature"].replace("categorical__", "").replace("numerical__", "") for r in importance][::-1], [float(r["importance"]) for r in importance][::-1], color=COLORS[0])
    ax.set_xlabel("Exported XGBoost feature importance (unitless; not causal)")
    finish("feature_importance", fig, "Top ten features from the stored XGBoost importance export. One-hot location features are individual columns, not an aggregated estimate of geographic causation; importance is not SHAP or an uncertainty interval.", ["E05"], importance)
    fig, ax = plt.subplots(figsize=(9, 3.5))
    qc_names = list(d["qc"])
    feasible = [d["qc"][n]["total_feasible_profile_listing_pairs"] for n in qc_names]
    uncertain = [d["qc"][n]["total_uncertain_profile_listing_pairs"] for n in qc_names]
    violated = [sum(x["confirmed_violating_total"] for k,x in d["verification"]["QC"].items() if k == n) for n in qc_names]
    x = np.arange(len(qc_names))
    ax.bar(x, feasible, label="Verified feasible", color=COLORS[1]); ax.bar(x, uncertain, bottom=feasible, label="Uncertain", color=COLORS[2])
    ax.bar(x, violated, bottom=np.array(feasible)+np.array(uncertain), label="Modeled violation", color="#999999")
    ax.set_xticks(x, [n.replace("_", "\n") for n in qc_names], fontsize=8)
    ax.set_ylabel("Development profile-listing pairs (count)"); ax.legend(loc="upper center", bbox_to_anchor=(.5, 1.18), ncol=3, frameon=False, fontsize=8)
    finish("qc_feasibility", fig, "Six provisional quality policies on the 60 development profiles. Each stacked total contains the same 31,328 hard-eligible profile-listing pairs. These are not counts of unique routes, and unknown is not infeasible.", ["E13", "E16"], {n: d["verification"]["QC"][n] for n in qc_names})
    summaries = read(S2 / "per_profile_summary.json")
    fig, ax = plt.subplots(figsize=(9, 3.4))
    ax.plot(range(1,61), [r["feasible"] for r in summaries], lw=1.5, color=COLORS[0], label="Before KNN")
    ax.plot(range(1,61), [r["KNN"]["shortlist"] for r in summaries], lw=1.5, color=COLORS[2], label="After KNN")
    ax.set(xlabel="Development profile index (frozen input order)", ylabel="Candidates (count)", ylim=(0,1350)); ax.legend(frameon=False)
    finish("candidate_reduction", fig, "KNN reduces each resolved candidate set to ten. Input counts range from 143 to 1,249 (median 424); median reduction is 97.6415%. Relevant-property retention is unmeasured.", ["E17"], summaries)
    counts = d["verification"]["controlled_order_changes_vs_tie_matched_no_removal"]
    fig, ax = plt.subplots(figsize=(8.5, 3.2))
    labels = [k.removeprefix("CONTROLLED_DROP_").replace("_", " ").title() for k in counts]
    ax.barh(labels[::-1], list(counts.values())[::-1], color=COLORS[0]); ax.set(xlabel="Profiles with Top-10 order change (out of 60)", xlim=(0,65))
    for i, v in enumerate(list(counts.values())[::-1]): ax.text(v + .7, i, str(v), va="center")
    finish("ablations", fig, "Criterion-removal effects against the tie-matched no-removal control. Each arm reranks the same ten-item shortlist; invariant membership follows by design and is not evidence of criterion irrelevance.", ["E16", "E20"], counts)
    selected = ["budget_x0.95", "budget_x1.05", "preferred_size_x0.95", "preferred_size_x1.05", "destination_equal", "destination_reverse", "K_5", "K_15", "STRUCTURAL_BLOCK_ZEROED"]
    fig, ax = plt.subplots(figsize=(9, 4.2))
    percent = [100 * d["robustness"][k]["changed_order"] / d["robustness"][k]["n"] for k in selected]
    ax.barh([k.replace("_", " ") for k in selected][::-1], percent[::-1], color=COLORS[1]); ax.set(xlabel="Executed applicable trials with order change (%)", xlim=(0,105))
    finish("robustness", fig, "Selected prespecified perturbations. Percentages use each condition's actual applicable denominator; absent size targets and clipped priority no-ops are not silently counted as trials. Changes are descriptive, not a relevance loss measure.", ["E16", "E19"], {k: d["robustness"][k] for k in selected})
    methods = ["RANDOM_TRIAL0", "FILTER", "AREA_FIRST", "WSM_ALL_V4", "KNN_MATCHED_SHORTLIST", "HYBRID_V4", "KNN_ID_TIE"]
    fig, ax = plt.subplots(figsize=(9, 3.6))
    medians = [d["timing"][m]["ranking_kernel_seconds"]["median"]*1000 for m in methods]
    p90 = [d["timing"][m]["ranking_kernel_seconds"]["p90"]*1000 for m in methods]
    ax.barh([m.replace("_", " ") for m in methods][::-1], medians[::-1], color=COLORS[0], label="Median")
    ax.plot(p90[::-1], range(len(methods)), "|", color=COLORS[2], markersize=13, label="p90")
    ax.set_xlabel("Warm prepared ranking-kernel time (milliseconds)"); ax.legend(frameon=False)
    finish("runtime", fig, "Warm prepared-kernel timing: 180 measured executions per method (one warmup and three measured repetitions per profile). Code paths have different response-construction costs; these are not isolated algorithmic complexity or end-to-end latency comparisons.", ["E15", "E16", "E18"], {m:d["timing"][m] for m in methods})
    segments = d["rent_segments"]
    fig, ax = plt.subplots(figsize=(8.5, 3.4))
    labels = {"below_15000": "<=15,000", "15000_to_30000": "(15,000,30,000]", "30001_to_60000": "(30,000,60,000]", "above_60000": ">60,000"}
    segments = list(reversed(segments))
    bars = ax.bar([labels[r["segment"]] for r in segments], [float(r["mae_bdt"]) for r in segments], color=COLORS[0])
    ax.set(xlabel="Advertised monthly rent segment (BDT)", ylabel="Official-test MAE (BDT/month)")
    for bar,r in zip(bars,segments): ax.text(bar.get_x()+bar.get_width()/2,bar.get_height()+400,"n="+r["record_count"],ha="center",fontsize=9)
    finish("test_segments", fig, "Official tested-candidate error by rent segment. The highest-rent group has 72 records and much greater absolute error. Source label below_15000 includes exactly15,000 under the notebook's right-closed bins; displayed bounds correct that ambiguity without changing data.", ["E09", "E23"], segments)
    # Original assets are copied unchanged; their SHA identifies the source.
    for category in (ML / "figures").iterdir():
        if not category.is_dir(): continue
        for path in category.glob("*.png"):
            key = "original_" + category.name + "_" + path.stem
            target = FIG / (key + ".png")
            if target.exists(): raise FileExistsError(target)
            shutil.copy2(path, target)
            assert sha(path) == sha(target)
            REGISTRY[key] = {"caption": "Original " + category.name.replace("_", " ") + " " + path.stem.replace("_", " ") + ". Reused unchanged from the historical ML workspace; figure units and training/validation labels are retained.",
                             "sources": [{"path": path.relative_to(ROOT).as_posix(), "sha256": sha(path)}],
                             "kind": "original_ML_figure", "png": "figures/" + target.name, "png_sha256": sha(target)}
    save(OUT / "figure_registry.json", REGISTRY)
    print(f"Created {len(REGISTRY)} evidence-linked figures, including original ML assets")


if __name__ == "__main__":
    create()
