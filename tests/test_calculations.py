from types import SimpleNamespace

from app.calculations import (
    actual_weekly_volume,
    cumulative,
    family_weekly_volume,
    planned_vs_actual,
    rpe_variance,
)


def make_set(
    week, variant="Squat", family="squat", volume=100.0,
    actual_rpe=8.0, planned_rpe=7.0, is_accessory=False,
):
    return SimpleNamespace(
        week=week,
        variant=variant,
        family=family,
        volume=volume,
        actual_rpe=actual_rpe,
        planned_rpe=planned_rpe,
        is_accessory=is_accessory,
    )


def test_actual_volume_is_variant_specific_and_excludes_accessories():
    sets = [
        make_set(1, volume=100),
        make_set(1, variant="Paused Squat", volume=50),
        make_set(2, volume=75),
        make_set(2, volume=999, is_accessory=True),
    ]
    assert actual_weekly_volume(sets, "Squat") == {1: 100.0, 2: 75.0}


def test_family_volume_aggregates_variants():
    sets = [make_set(1, volume=100), make_set(1, variant="Paused Squat", volume=50)]
    assert family_weekly_volume(sets, "squat") == {1: 150.0}


def test_cumulative_fills_missing_weeks_with_zero():
    assert cumulative({1: 100, 3: 25}, weeks=3) == {1: 100.0, 2: 100.0, 3: 125.0}


def test_planned_actual_variance_sign():
    rows = planned_vs_actual({1: 100}, {1: 80}, weeks=1)
    assert rows == [{"week": 1, "planned": 100.0, "actual": 80.0, "variance": -20.0}]


def test_rpe_variance_averages_only_rows_with_both_values():
    sets = [
        make_set(1, actual_rpe=8, planned_rpe=7),
        make_set(1, actual_rpe=9, planned_rpe=7),
        make_set(1, actual_rpe=None, planned_rpe=7),
        make_set(2, actual_rpe=8, planned_rpe=None),
    ]
    assert rpe_variance(sets, "Squat") == {1: 1.5}
