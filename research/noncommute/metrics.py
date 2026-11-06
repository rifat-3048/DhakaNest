"""Fixture-tested metrics; missing judgments never become relevance zero."""

from collections import Counter
import math
import random
from statistics import mean


def _label(value):
    if type(value) is not int or value not in range(4):
        raise ValueError("Relevance must be an integer from zero through three")
    return value


def ranking(ranked, labels, universe, k=10):
    if k not in {5, 10} or len(ranked) != len(set(ranked)) or len(universe) != len(set(universe)):
        raise ValueError("Invalid cutoff or duplicate candidates")
    if not set(ranked) <= set(universe) or not set(labels) <= set(universe):
        raise ValueError("Rankings/judgments must belong to the frozen comparison universe")
    labels = {i: _label(v) for i, v in labels.items()}
    top = ranked[:k]
    unjudged = [i for i in top if i not in labels]
    complete = set(labels) == set(universe)
    result = {"k": k, "judgment_coverage": len(labels) / len(universe) if universe else None,
              "unjudged_returned": len(unjudged), "unjudged_returned_rate": len(unjudged) / len(top) if top else 0,
              "empty_result": not top, "ndcg": None, "precision": None, "recall_pool": None,
              "zero_relevant": None, "metric_status": "INCOMPLETE_JUDGMENTS"}
    # IDCG requires the complete declared judged universe, not just returned items.
    if not complete:
        return result
    relevant = sum(v >= 2 for v in labels.values())
    result.update(precision=sum(labels[i] >= 2 for i in top) / k, zero_relevant=relevant == 0,
                  metric_status="ZERO_RELEVANT" if not relevant else "OK")
    if relevant:
        def dcg(values):
            return math.fsum((2 ** v - 1) / math.log2(n + 2) for n, v in enumerate(values))
        ideal = dcg(sorted(labels.values(), reverse=True)[:k])
        result["ndcg"] = dcg([labels[i] for i in top]) / ideal
        result["recall_pool"] = sum(labels[i] >= 2 for i in top) / relevant
    return result


def retention(selected, eligible, relevant=None):
    if len(selected) != len(set(selected)) or not set(selected) <= set(eligible):
        raise ValueError("Candidate selection must be a unique eligible subset")
    result = {"selected": len(selected), "eligible": len(eligible),
              "selection_fraction": len(selected) / len(eligible) if eligible else None,
              "relevant_retention": None}
    if relevant is not None:
        if not set(relevant) <= set(eligible):
            raise ValueError("Relevant candidates not in eligible universe")
        result["relevant_retention"] = len(set(selected) & set(relevant)) / len(set(relevant)) if relevant else None
    return result


def ordinal_alpha(units):
    """Krippendorff alpha with ordinal cumulative-marginal distance.

    Units are initial independent ratings, never adjudicated medians. Missing
    ratings may be None. A unit with <2 valid ratings has no coincidence pairs.
    """
    units = [[_label(v) for v in values if v is not None] for values in units]
    usable = [u for u in units if len(u) >= 2]
    marginal = Counter(v for u in usable for v in u)
    n = sum(marginal.values())
    if n < 2 or len(marginal) < 2:
        return {"alpha": None, "status": "UNDEFINED_NO_VARIATION_OR_PAIRS", "units": len(usable)}
    def distance(a, b):
        if a == b:
            return 0
        a, b = sorted((a, b))
        return (sum(marginal[v] for v in range(a, b + 1)) - (marginal[a] + marginal[b]) / 2) ** 2
    observed = math.fsum(distance(a, b) / (len(u) - 1) for u in usable for i, a in enumerate(u) for j, b in enumerate(u) if i != j) / n
    expected = math.fsum(marginal[a] * marginal[b] * distance(a, b) for a in marginal for b in marginal) / (n * (n - 1))
    return {"alpha": 1 - observed / expected, "status": "OK", "units": len(usable)}


def holm(p_values):
    if any(not math.isfinite(p) or not 0 <= p <= 1 for p in p_values.values()):
        raise ValueError("Invalid p-value")
    result, running = {}, 0
    ordered = sorted(p_values, key=lambda i: (p_values[i], i))
    for j, name in enumerate(ordered):
        running = max(running, min(1.0, (len(ordered) - j) * p_values[name]))
        result[name] = running
    return result


def paired_family_summary(rows, *, resamples=10000, seed=42):
    """Descriptive family-balanced differences; small-family inference is fragile."""
    if not 100 <= resamples <= 10000 or not rows or len({r["profile_id"] for r in rows}) != len(rows):
        raise ValueError("Invalid paired differences or resample count")
    grouped = {}
    for r in rows:
        if not math.isfinite(r["difference"]):
            raise ValueError("Nonfinite paired difference")
        grouped.setdefault(r["family"], []).append(r["difference"])
    values = [mean(grouped[k]) for k in sorted(grouped)]
    result = {"profile_macro_difference": mean(r["difference"] for r in rows), "family_balanced_difference": mean(values),
              "families": len(values), "profiles": len(rows), "cluster_bootstrap_95": None,
              "inference": "DESCRIPTIVE_SENSITIVITY_NOT_POPULATION_CONFIRMATION", "p_value": None}
    if len(values) >= 2:
        rng = random.Random(seed)
        samples = sorted(mean(rng.choices(values, k=len(values))) for _ in range(resamples))
        result["cluster_bootstrap_95"] = [samples[int(0.025 * (resamples - 1))], samples[int(0.975 * (resamples - 1))]]
    return result
