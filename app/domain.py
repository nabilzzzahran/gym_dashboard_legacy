"""Typed, framework-independent domain objects."""

from dataclasses import dataclass
from enum import Enum


class LiftFamily(str, Enum):
    SQUAT = "squat"
    BENCH = "bench"
    DEADLIFT = "deadlift"
    ACCESSORY = "accessory"


@dataclass(frozen=True, slots=True)
class PlannedExercise:
    week: int
    day: int
    variant: str
    family: LiftFamily
    sets: int
    reps: int
    weight: float
    planned_rpe: float | None = None
    is_accessory: bool = False

    @property
    def volume(self) -> float:
        return float(self.sets * self.reps * self.weight)


def volume(sets: int, reps: int, weight: float) -> float:
    """Return training volume as sets × reps × weight."""
    return float(sets * reps * weight)
