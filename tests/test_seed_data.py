import pytest

from app.domain import LiftFamily
from app.seed_data import (
    PLANNED_WEEKLY_VOLUME,
    PROGRAM_VARIANTS,
    build_planned_exercises,
    infer_family,
    weekly_planned_volume,
)


def test_weekly_volume_reference_totals_are_present_for_12_weeks():
    assert len(PLANNED_WEEKLY_VOLUME["squat"]) == 12
    assert PLANNED_WEEKLY_VOLUME["squat"][1] == 10159
    assert PLANNED_WEEKLY_VOLUME["bench"][12] == 306
    assert PLANNED_WEEKLY_VOLUME["deadlift"][9] == 390


def test_week_one_seed_excludes_accessories_from_main_lift_aggregation():
    exercises = build_planned_exercises()
    assert len(exercises) == 17
    assert weekly_planned_volume(exercises, LiftFamily.SQUAT)[1] == 9526.0
    assert all(
        not item.is_accessory
        for item in exercises
        if item.family == LiftFamily.SQUAT
    )


def test_week_one_detail_and_family_totals_are_not_silently_reconciled():
    # The detailed rows and family totals are not consistent in the workbook.
    detailed = weekly_planned_volume(build_planned_exercises(), LiftFamily.SQUAT)[1]
    bench_detail = weekly_planned_volume(build_planned_exercises(), LiftFamily.BENCH)[1]
    deadlift_detail = weekly_planned_volume(
        build_planned_exercises(), LiftFamily.DEADLIFT
    )[1]
    assert PLANNED_WEEKLY_VOLUME["squat"][1] - detailed == 633.0
    assert PLANNED_WEEKLY_VOLUME["bench"][1] - bench_detail == 2909.0
    assert PLANNED_WEEKLY_VOLUME["deadlift"][1] - deadlift_detail == 1251.0


def test_other_week_details_are_not_fabricated():
    with pytest.raises(ValueError, match="Only Week 1"):
        build_planned_exercises(week=2)


def test_variant_family_mapping():
    assert infer_family("Close Grip Feet Up Bench Press") == LiftFamily.BENCH
    assert infer_family("Tempo Deadlift") == LiftFamily.DEADLIFT
    assert infer_family("Leg Extensions") == LiftFamily.ACCESSORY
    assert infer_family("Overhead Press") == LiftFamily.ACCESSORY
    assert len(PROGRAM_VARIANTS["bench"]) == 4
