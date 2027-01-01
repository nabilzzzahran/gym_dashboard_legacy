"""Pure analytics functions shared by the API and ML feature pipeline."""

from collections import defaultdict
from collections.abc import Iterable, Mapping
from typing import Protocol


class SetLike(Protocol):
    week: int
    variant: str
    family: str
    volume: float
    actual_rpe: float | None
    planned_rpe: float | None
    is_accessory: bool


def actual_weekly_volume(
    sets: Iterable[SetLike], variant: str
) -> dict[int, float]:
    """Aggregate logged volume for one exact variant, excluding accessories."""
    totals: dict[int, float] = defaultdict(float)
    for logged_set in sets:
        if logged_set.variant == variant and not logged_set.is_accessory:
            totals[logged_set.week] += logged_set.volume
    return dict(totals)


def family_weekly_volume(
    sets: Iterable[SetLike], family: str
) -> dict[int, float]:
    """Aggregate all non-accessory variants in one Big-3 family."""
    totals: dict[int, float] = defaultdict(float)
    for logged_set in sets:
        if logged_set.family == family and not logged_set.is_accessory:
            totals[logged_set.week] += logged_set.volume
    return dict(totals)


def cumulative(series: Mapping[int, float], weeks: int = 12) -> dict[int, float]:
    """Return a dense cumulative series for weeks 1..N (missing weeks = zero)."""
    running_total = 0.0
    result: dict[int, float] = {}
    for week in range(1, weeks + 1):
        running_total += float(series.get(week, 0.0))
        result[week] = round(running_total, 2)
    return result


def planned_vs_actual(
    planned: Mapping[int, float], actual: Mapping[int, float], weeks: int = 12
) -> list[dict[str, float | int]]:
    """Build chart points; variance is actual minus planned."""
    rows: list[dict[str, float | int]] = []
    for week in range(1, weeks + 1):
        plan = float(planned.get(week, 0.0))
        done = float(actual.get(week, 0.0))
        rows.append(
            {
                "week": week,
                "planned": plan,
                "actual": done,
                "variance": round(done - plan, 1),
            }
        )
    return rows


def rpe_variance(sets: Iterable[SetLike], variant: str) -> dict[int, float]:
    """Average actual-RPE minus planned-RPE per week for one exact variant."""
    deviations: dict[int, list[float]] = defaultdict(list)
    for logged_set in sets:
        if (
            logged_set.variant == variant
            and logged_set.actual_rpe is not None
            and logged_set.planned_rpe is not None
            and not logged_set.is_accessory
        ):
            deviations[logged_set.week].append(
                logged_set.actual_rpe - logged_set.planned_rpe
            )
    return {
        week: round(sum(values) / len(values), 2)
        for week, values in sorted(deviations.items())
    }
