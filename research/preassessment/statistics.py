"""Exact clustered randomization; no individual-variant pseudoreplication."""

from itertools import product
import math
import random
from statistics import mean
from research.noncommute.metrics import holm


def family_inference(rows, resamples=10000, seed=42):
    if not rows or len({r["profile_id"] for r in rows}) != len(rows) or not 100 <= resamples <= 10000:
        raise ValueError("Invalid paired input")
    groups = {}
    for row in rows:
        if not math.isfinite(row["difference"]):
            raise ValueError("Nonfinite difference")
        groups.setdefault(row["family"], []).append(row["difference"])
    if len(groups) > 10:
        raise ValueError("This exact enumerator is bounded to benchmark scenario families")
    values = [groups[i] for i in sorted(groups)]
    n = len(rows)
    observed = mean(r["difference"] for r in rows)
    null = [sum(s * sum(v) for s, v in zip(signs, values)) / n for signs in product((-1, 1), repeat=len(values))]
    p = sum(abs(v) >= abs(observed) - 1e-12 for v in null) / len(null)
    rng = random.Random(seed)
    boot = []
    for _ in range(resamples):
        sample = rng.choices(values, k=len(values))
        boot.append(sum(sum(v) for v in sample) / sum(len(v) for v in sample))
    boot.sort()
    return {"mean_profile_paired_difference": observed, "family_balanced_difference": mean(mean(v) for v in values),
            "family_cluster_bootstrap_95": [boot[int(.025 * (resamples - 1))], boot[int(.975 * (resamples - 1))]] if len(values) >= 2 else None,
            "two_sided_family_permutation_p": p, "exact_permutations": len(null), "families": len(values), "profiles": n,
            "warning": "Few synthetic families; conditional descriptive evidence, not population/market confirmation"}
