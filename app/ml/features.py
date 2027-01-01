"""Shared feature engineering for model training and inference."""

from collections import defaultdict
from collections.abc import Iterable
from typing import Any

# Subset of the supplied RPE → %1RM table. Keys are rounded RPE values.
PCT: dict[int, dict[int, float]] = {
    10: {1: 100.0, 2: 95.5, 3: 92.2, 4: 89.2, 5: 86.3, 6: 83.7, 7: 81.1, 8: 78.6},
    9: {1: 95.5, 2: 92.2, 3: 89.2, 4: 86.3, 5: 83.7, 6: 81.1, 7: 78.6, 8: 76.2},
    8: {1: 92.2, 2: 89.2, 3: 86.3, 4: 83.7, 5: 81.1, 6: 78.6, 7: 76.2, 8: 73.9},
    7: {1: 89.2, 2: 86.3, 3: 83.7, 4: 81.1, 5: 78.6, 6: 76.2, 7: 73.9, 8: 70.7},
    6: {1: 86.3, 2: 83.7, 3: 81.1, 4: 78.6, 5: 76.2, 6: 73.9, 7: 70.7, 8: 68.0},
}

FEATURES = ["week", "last_weight", "avg_rpe", "prev_volume", "est_1rm"]


def estimate_1rm(weight: float, reps: int, rpe: float) -> float:
    """Estimate 1RM from the closest available RPE row and rep column."""
    rpe_key = min(PCT, key=lambda key: abs(key - round(rpe)))
    reps_key = min(max(int(reps), 1), max(PCT[rpe_key]))
    percentage = PCT[rpe_key].get(reps_key)
    if percentage is None or percentage <= 0:
        raise ValueError("No RPE percentage is available for this rep count")
    return round(float(weight) / (percentage / 100.0), 1)


def build_weekly_features(sets: Iterable[Any], variant: str) -> list[dict[str, float]]:
    """Build one feature row per week, retaining the latest week for serving."""
    weekly: dict[int, list[Any]] = defaultdict(list)
    for logged_set in sets:
        if logged_set.variant == variant and not logged_set.is_accessory:
            weekly[logged_set.week].append(logged_set)

    rows: list[dict[str, float]] = []
    for week in sorted(weekly):
        week_sets = weekly[week]
        top_set = max(week_sets, key=lambda item: item.weight)
        rpes = [item.actual_rpe for item in week_sets if item.actual_rpe is not None]
        average_rpe = sum(rpes) / len(rpes) if rpes else 7.0
        total_volume = sum(float(item.volume) for item in week_sets)
        rows.append(
            {
                "week": float(week),
                "last_weight": float(top_set.weight),
                "avg_rpe": round(float(average_rpe), 2),
                "prev_volume": round(float(total_volume), 2),
                "est_1rm": estimate_1rm(
                    float(top_set.weight), int(top_set.reps), float(average_rpe)
                ),
            }
        )
    return rows


def build_features(sets: Iterable[Any], variant: str) -> list[dict[str, float]]:
    """Build supervised rows; Week N predicts the top weight in Week N+1."""
    rows = build_weekly_features(sets, variant)
    supervised: list[dict[str, float]] = []
    for current, following in zip(rows, rows[1:]):
        # Do not treat Week N+2 as the next week when Week N+1 has no logs.
        if int(following["week"]) != int(current["week"]) + 1:
            continue
        row = dict(current)
        row["target_next_weight"] = following["last_weight"]
        supervised.append(row)
    return supervised
