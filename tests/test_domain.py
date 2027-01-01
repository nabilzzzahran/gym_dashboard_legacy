from app.domain import LiftFamily, PlannedExercise, volume


def test_planned_exercise_volume_is_sets_times_reps_times_weight():
    exercise = PlannedExercise(
        1, 1, "Squat", LiftFamily.SQUAT, 3, 5, 147
    )
    assert exercise.volume == 2205.0
    assert volume(3, 5, 147) == 2205.0


def test_lift_family_is_string_enum():
    assert LiftFamily.SQUAT == "squat"
