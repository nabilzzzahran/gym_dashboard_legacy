"""Pydantic request and response contracts for the HTTP API."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator


class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    age: int = Field(ge=10, le=100)
    squat_1rm: float = Field(gt=0)
    bench_1rm: float = Field(gt=0)
    deadlift_1rm: float = Field(gt=0)
    body_weight: float = Field(gt=0)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("name must contain a non-space character")
        return value


class UserOut(UserCreate):
    id: int
    created_at: datetime | None = None
    model_config = ConfigDict(from_attributes=True)


class LoggedSetCreate(BaseModel):
    week: int = Field(ge=1, le=12)
    day: int = Field(ge=1, le=4)
    variant: str = Field(min_length=1, max_length=60)
    sets: int = Field(ge=1, le=100)
    reps: int = Field(ge=1, le=100)
    weight: float = Field(ge=0, le=1500)
    planned_rpe: float | None = Field(default=None, ge=1, le=10)
    actual_rpe: float | None = Field(default=None, ge=1, le=10)
    note: str | None = Field(default=None, max_length=500)

    @field_validator("variant")
    @classmethod
    def strip_variant(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("variant must not be blank")
        return value

    @computed_field
    @property
    def volume(self) -> float:
        """Derived volume; the server recomputes it before persisting."""
        return float(self.sets * self.reps * self.weight)


class LoggedSetOut(BaseModel):
    id: int
    user_id: int
    week: int
    day: int
    variant: str
    family: str
    sets: int
    reps: int
    weight: float
    volume: float
    planned_rpe: float | None
    actual_rpe: float | None
    note: str | None
    is_accessory: bool
    logged_at: datetime | None = None
    model_config = ConfigDict(from_attributes=True)


class VolumePoint(BaseModel):
    week: int
    planned: float | None = None
    actual: float
    variance: float | None = None


class FamilyGraphOut(BaseModel):
    family: str
    volume: list[VolumePoint]
    cumulative_actual: dict[int, float]


class VariantGraphOut(BaseModel):
    variant: str
    family: str
    planned_available: bool
    volume: list[VolumePoint]
    actual_cumulative: dict[int, float]
    rpe_variance: dict[int, float]


class PredictionOut(BaseModel):
    predicted_weight: float
    model_trained_at: str
    model_mae: float
    model_version: str
    latency_ms: float
    drift: dict[str, Any]
