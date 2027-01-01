import pandas as pd
import pytest

from app.data_pipeline import normalize_exercise_rows
from app.domain import LiftFamily


def test_normalize_rows_to_domain_objects():
    frame = pd.DataFrame(
        [
            {
                "week": 1,
                "day": 1,
                "variant": "Squat",
                "sets": 3,
                "reps": 5,
                "weight": 147,
                "planned_rpe": 7,
            }
        ]
    )
    result = normalize_exercise_rows(frame)
    assert result[0].family == LiftFamily.SQUAT
    assert result[0].volume == 2205.0


def test_normalize_rows_rejects_missing_columns():
    with pytest.raises(ValueError, match="Missing required columns"):
        normalize_exercise_rows(pd.DataFrame([{"week": 1}]))


def test_normalize_rows_skips_blank_variant_rows():
    frame = pd.DataFrame(
        [{"week": 1, "day": 1, "variant": None, "sets": 1, "reps": 1, "weight": 1}]
    )
    assert normalize_exercise_rows(frame) == []


def test_normalize_rows_rejects_invalid_rpe():
    frame = pd.DataFrame(
        [
            {
                "week": 1, "day": 1, "variant": "Squat",
                "sets": 1, "reps": 1, "weight": 1, "planned_rpe": 11,
            }
        ]
    )
    with pytest.raises(ValueError, match="planned_rpe"):
        normalize_exercise_rows(frame)


def test_parse_excel_reads_a_normalized_sheet(tmp_path):
    from app.data_pipeline import parse_excel

    source = tmp_path / "normalized_plan.xlsx"
    pd.DataFrame(
        [
            {
                "week": 1,
                "day": 1,
                "variant": "Squat",
                "sets": 3,
                "reps": 5,
                "weight": 147,
            }
        ]
    ).to_excel(source, index=False, sheet_name="Your Program (%)")
    parsed = parse_excel(source)
    assert len(parsed) == 1
    assert parsed[0].volume == 2205.0


def test_parse_excel_rejects_missing_source(tmp_path):
    from app.data_pipeline import parse_excel

    with pytest.raises(FileNotFoundError):
        parse_excel(tmp_path / "missing.xlsx")


def test_accessory_defaults_from_inferred_family():
    frame = pd.DataFrame(
        [
            {
                "week": 1,
                "day": 1,
                "variant": "Leg Extensions",
                "sets": 3,
                "reps": 10,
                "weight": 0,
            }
        ]
    )
    parsed = normalize_exercise_rows(frame)
    assert parsed[0].is_accessory is True
