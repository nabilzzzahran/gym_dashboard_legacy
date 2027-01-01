"""Deterministic seed data parsed from the supplied 12-week workbook.

The workbook contains detailed session rows for Week 1 and family-level planned
volume totals for Weeks 1–12. It does not contain all 12 weeks of detailed rows;
this module deliberately does not invent the missing sessions.
"""

from app.domain import LiftFamily, PlannedExercise

# Weekly volume totals (sets × reps × kg) copied from the workbook's Dataset tab.
PLANNED_WEEKLY_VOLUME: dict[str, dict[int, float]] = {
    "squat": {
        1: 10159, 2: 10937, 3: 10605, 4: 10700, 5: 10832, 6: 7465,
        7: 9883, 8: 10127, 9: 9675, 10: 8659, 11: 8851, 12: 4461,
    },
    "bench": {
        1: 6599, 2: 7160, 3: 6928, 4: 5448, 5: 5882, 6: 5162,
        7: 4560, 8: 4574, 9: 4275, 10: 3336, 11: 3147, 12: 306,
    },
    "deadlift": {
        1: 6007, 2: 6346, 3: 7162, 4: 6777, 5: 3536, 6: 4970,
        7: 6178, 8: 6487, 9: 390, 10: 6606, 11: 5607, 12: 1858,
    },
}

# All interchangeable variants listed in the workbook's Start-sheet dropdowns.
VARIANT_POOLS: dict[str, tuple[str, ...]] = {
    "squat": (
        "High Bar Squat", "Paused Squat", "Pin Squat", "SSB Squat",
        "Tempo Squat", "Front Squat", "SSB Front Squat",
    ),
    "bench": (
        "Larsen Press", "Close Grip Bench Press", "Spoto Press", "Floor Press",
        "Board Press", "Tempo Bench Press", "Close Grip Feet Up Bench Press",
        "Incline Bench Press",
    ),
    "deadlift": (
        "Deadlift", "Deficit Deadlift", "Block Pull", "2-Position Paused Deadlift",
        "Paused Deadlift", "Stiff-Legged Sumo", "Romanian Deadlift", "Tempo Deadlift",
    ),
}

# The eight variants that actually appear in the workbook's 12-week program.
PROGRAM_VARIANTS: dict[str, tuple[str, ...]] = {
    "squat": ("Squat", "Paused Squat"),
    "bench": (
        "Bench Press", "Close Grip Feet Up Bench Press",
        "Bench Press (Varied Grip)", "Tempo Bench Press",
    ),
    "deadlift": ("Deadlift", "Tempo Deadlift"),
}

# Canonical mapping first; keyword fallback below supports user-entered variants.
_VARIANT_TO_FAMILY: dict[str, LiftFamily] = {
    "squat": LiftFamily.SQUAT,
    "high bar squat": LiftFamily.SQUAT,
    "paused squat": LiftFamily.SQUAT,
    "pin squat": LiftFamily.SQUAT,
    "ssb squat": LiftFamily.SQUAT,
    "tempo squat": LiftFamily.SQUAT,
    "front squat": LiftFamily.SQUAT,
    "ssb front squat": LiftFamily.SQUAT,
    "bench press": LiftFamily.BENCH,
    "close grip feet up bench press": LiftFamily.BENCH,
    "close grip feet up bench": LiftFamily.BENCH,
    "close grip bench press": LiftFamily.BENCH,
    "bench press (varied grip)": LiftFamily.BENCH,
    "tempo bench press": LiftFamily.BENCH,
    "larsen press": LiftFamily.BENCH,
    "spoto press": LiftFamily.BENCH,
    "floor press": LiftFamily.BENCH,
    "board press": LiftFamily.BENCH,
    "incline bench press": LiftFamily.BENCH,
    "deadlift": LiftFamily.DEADLIFT,
    "tempo deadlift": LiftFamily.DEADLIFT,
    "deficit deadlift": LiftFamily.DEADLIFT,
    "block pull": LiftFamily.DEADLIFT,
    "2-position paused deadlift": LiftFamily.DEADLIFT,
    "paused deadlift": LiftFamily.DEADLIFT,
    "stiff-legged sumo": LiftFamily.DEADLIFT,
    "romanian deadlift": LiftFamily.DEADLIFT,
}


def infer_family(variant: str) -> LiftFamily:
    """Classify a lift variant without trusting a client-supplied family."""
    normalized = " ".join(variant.casefold().split())
    exact = _VARIANT_TO_FAMILY.get(normalized)
    if exact is not None:
        return exact
    if "squat" in normalized:
        return LiftFamily.SQUAT
    if any(token in normalized for token in ("deadlift", "pull", "rdl", "sumo")):
        return LiftFamily.DEADLIFT
    if "bench" in normalized or any(
        token in normalized
        for token in ("larsen press", "spoto press", "floor press", "board press")
    ):
        return LiftFamily.BENCH
    return LiftFamily.ACCESSORY


# Week 1 detail: (day, variant, family, sets, reps, weight, RPE, accessory).
_WEEK1: tuple[tuple[int, str, LiftFamily, int, int, float, float | None, bool], ...] = (
    (1, "Squat", LiftFamily.SQUAT, 1, 3, 138, 6.5, False),
    (1, "Squat", LiftFamily.SQUAT, 1, 5, 160, 6.0, False),
    (1, "Squat", LiftFamily.SQUAT, 3, 5, 147, None, False),
    (1, "Close Grip Feet Up Bench Press", LiftFamily.BENCH, 1, 6, 51, 5.5, False),
    (1, "Close Grip Feet Up Bench Press", LiftFamily.BENCH, 3, 8, 46, None, False),
    (1, "Leg Extensions", LiftFamily.ACCESSORY, 3, 10, 0, None, True),
    (2, "Bench Press", LiftFamily.BENCH, 1, 4, 72, 6.5, False),
    (2, "Bench Press", LiftFamily.BENCH, 4, 6, 65, None, False),
    (2, "Tempo Deadlift", LiftFamily.DEADLIFT, 1, 2, 167, 6.0, False),
    (2, "Tempo Deadlift", LiftFamily.DEADLIFT, 1, 5, 150, 5.5, False),
    (2, "Tempo Deadlift", LiftFamily.DEADLIFT, 2, 6, 131, None, False),
    (3, "Paused Squat", LiftFamily.SQUAT, 1, 2, 142, 6.0, False),
    (3, "Paused Squat", LiftFamily.SQUAT, 3, 7, 115, None, False),
    (3, "Bench Press (Varied Grip)", LiftFamily.BENCH, 1, 6, 62, 5.5, False),
    (4, "Deadlift", LiftFamily.DEADLIFT, 4, 5, 105, None, False),
    (4, "Squat", LiftFamily.SQUAT, 4, 6, 142, None, False),
    (4, "Tempo Bench Press", LiftFamily.BENCH, 1, 1, 60, 6.0, False),
)


def build_planned_exercises(week: int = 1) -> list[PlannedExercise]:
    """Return the supplied Week-1 detail rows.

    Only Week 1 was included at session level in the workbook. Rejecting other
    weeks prevents these same rows being silently relabelled as fabricated data.
    """
    if week != 1:
        raise ValueError(
            "Only Week 1 detailed session rows are present in the supplied workbook."
        )
    return [
        PlannedExercise(week, day, variant, family, sets, reps, weight, rpe, accessory)
        for day, variant, family, sets, reps, weight, rpe, accessory in _WEEK1
    ]


def weekly_planned_volume(
    exercises: list[PlannedExercise], family: LiftFamily
) -> dict[int, float]:
    """Aggregate planned volume for a Big-3 family, excluding accessories."""
    totals: dict[int, float] = {}
    for exercise in exercises:
        if exercise.family == family and not exercise.is_accessory:
            totals[exercise.week] = totals.get(exercise.week, 0.0) + exercise.volume
    return totals
