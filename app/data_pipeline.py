"""Small, testable Excel ingestion helpers.

The supplied workbook uses a presentation-oriented layout. The workbook export
provided alongside this project contains a cleaned Week-1 seed and 12-week
family totals. This parser accepts a normalized tabular sheet; adapting the
original merged-cell layout requires the original XLSX file and should be done
as a separate extraction step rather than guessed here.
"""

import math
from pathlib import Path
from typing import Any

import pandas as pd

from app.domain import LiftFamily, PlannedExercise
from app.seed_data import infer_family

_REQUIRED_COLUMNS = {"week", "day", "variant", "sets", "reps", "weight"}


def normalize_exercise_rows(frame: pd.DataFrame) -> list[PlannedExercise]:
    """Convert a normalized DataFrame into validated domain objects."""
    missing = _REQUIRED_COLUMNS.difference(frame.columns)
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")

    rows: list[PlannedExercise] = []
    for record in frame.to_dict(orient="records"):
        variant_value = record.get("variant")
        if pd.isna(variant_value) or not str(variant_value).strip():
            continue
        variant = str(variant_value).strip()
        family_value = record.get("family")
        family = (
            LiftFamily(str(family_value).lower())
            if family_value is not None and not pd.isna(family_value)
            else infer_family(variant)
        )
        planned_rpe_value = record.get("planned_rpe")
        planned_rpe = (
            None
            if planned_rpe_value is None or pd.isna(planned_rpe_value)
            else float(planned_rpe_value)
        )
        accessory_value: Any = record.get("is_accessory")
        if accessory_value is None or pd.isna(accessory_value):
            is_accessory = family == LiftFamily.ACCESSORY
        else:
            is_accessory = bool(accessory_value)
        exercise = PlannedExercise(
            week=int(record["week"]),
            day=int(record["day"]),
            variant=variant,
            family=family,
            sets=int(record["sets"]),
            reps=int(record["reps"]),
            weight=float(record["weight"]),
            planned_rpe=planned_rpe,
            is_accessory=is_accessory,
        )
        if not (1 <= exercise.week <= 12 and 1 <= exercise.day <= 4):
            raise ValueError("week must be 1–12 and day must be 1–4")
        if (
            exercise.sets < 1
            or exercise.reps < 1
            or not math.isfinite(exercise.weight)
            or exercise.weight < 0
        ):
            raise ValueError(
                "sets/reps must be positive and weight must be finite and non-negative"
            )
        if exercise.planned_rpe is not None and (
            not math.isfinite(exercise.planned_rpe)
            or not 1 <= exercise.planned_rpe <= 10
        ):
            raise ValueError("planned_rpe must be between 1 and 10")
        rows.append(exercise)
    return rows


def parse_excel(
    path: str | Path, sheet_name: str = "Your Program (%)"
) -> list[PlannedExercise]:
    """Read a normalized Excel sheet and convert it to PlannedExercise rows."""
    source = Path(path)
    if not source.exists():
        raise FileNotFoundError(source)
    frame = pd.read_excel(source, sheet_name=sheet_name)
    return normalize_exercise_rows(frame)
