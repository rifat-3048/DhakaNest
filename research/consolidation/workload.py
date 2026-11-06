"""Exact development accounting and explicit unknown held-out pool sizes."""

import math


def option(identifier, dev_ids, held_ids, counts):
    """The 86-item bound applies only to the declared eight-condition panel."""
    development_pairs = sum(counts[i] for i in dev_ids)
    held_bound = 86 * len(held_ids)
    total_bound = development_pairs + held_bound
    base_upper = 3 * total_bound
    repeat_upper = math.ceil(.05 * base_upper)
    adjudication_upper = math.ceil(.10 * total_bound)
    # Assumptions, not measured timing, observed disagreements or statistical power.
    hours = {str(minutes): round(((base_upper + repeat_upper) * minutes + 5 * adjudication_upper) / 60 + 6, 2)
             for minutes in (1, 2, 3)}
    return {"id": identifier, "status": "PROPOSED_NOT_APPROVED", "development_profile_ids": sorted(dev_ids),
        "held_out_profile_ids_input_only": sorted(held_ids), "profiles": len(dev_ids) + len(held_ids),
        "development_pairs_exact": development_pairs, "development_base_judgments_exact": 3 * development_pairs,
        "held_out_pairs_exact": None, "total_pairs_exact": None, "held_out_pairs_upper_bound": held_bound,
        "total_pairs_upper_bound": total_bound, "total_pairs_expression": f"{development_pairs} + H; H is unknown, 0 <= H <= {held_bound}",
        "base_three_assessor_judgments_expression": f"{3 * development_pairs} + 3*H",
        "base_judgments_upper_bound": base_upper, "planning_repeat_rate": .05,
        "planning_repeat_judgments_at_bound": repeat_upper, "planning_adjudication_fraction": .10,
        "planning_extra_adjudicator_decisions_at_bound": adjudication_upper,
        "all_decisions_planning_budget_at_bound": base_upper + repeat_upper + adjudication_upper,
        "aggregate_person_hours_at_bound_by_minutes_per_initial_or_repeat": hours,
        "time_assumptions": "1/2/3 minutes initial or repeat; 5 minutes per adjudication; 2 hours training x 3 assessors. Unmeasured, not elapsed study time.",
        "overhead_assumptions": "5% repeat judgments and 10% pairs needing one extra adjudicator decision are budgeting assumptions, NOT expected empirical rates or guarantees. Actual rates require a pilot.",
        "bound_scope": "Eight current fixed engineering conditions: union Top10 + at most four random eligible and two resolved hard negatives. No silent nomination cap.",
        "full_original_panel_caveat": "Missing registered ablations and 1000 inventory-random trials are NOT covered by the 86-item bound; adding them requires a new budget/pool.",
        "deduplication": "Within (tenant profile, listing) across methods only; never merge different profile contexts",
        "held_out_ranks_executed": 0, "human_labels_created": 0, "actual_overhead": None, "power_demonstrated": False}


def build_options(profiles, sample20, sample10, counts):
    all_dev = [p["id"] for p in profiles if p["partition"] == "development"]
    all_held = [p["id"] for p in profiles if p["partition"] == "final_held_out"]
    flatten = lambda sample, part: [i for ids in sample[part].values() for i in ids]
    return [option("A_FULL_200_CURRENT_PANEL", all_dev, all_held, counts),
            option("B_BALANCED_20_CURRENT_PANEL", flatten(sample20, "development"), flatten(sample20, "final_held_out"), counts),
            option("C_PILOT_10_CURRENT_PANEL", flatten(sample10, "development"), flatten(sample10, "final_held_out"), counts)]
