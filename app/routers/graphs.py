"""Analytics endpoints for family summaries and exact lift variants."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import calculations, crud, schemas
from app.database import get_db
from app.domain import LiftFamily
from app.seed_data import PLANNED_WEEKLY_VOLUME, infer_family

router = APIRouter(prefix="/users/{user_id}/graphs", tags=["graphs"])


@router.get("/summary", response_model=dict[str, schemas.FamilyGraphOut])
def family_summary(user_id: int, db: Session = Depends(get_db)):
    """Compare workbook family-level plan with family-level logged volume."""
    sets = crud.get_user_sets(db, user_id)
    summary: dict[str, schemas.FamilyGraphOut] = {}
    for family in (LiftFamily.SQUAT, LiftFamily.BENCH, LiftFamily.DEADLIFT):
        actual = calculations.family_weekly_volume(sets, family.value)
        planned = PLANNED_WEEKLY_VOLUME[family.value]
        summary[family.value] = schemas.FamilyGraphOut(
            family=family.value,
            volume=calculations.planned_vs_actual(planned, actual),
            cumulative_actual=calculations.cumulative(actual),
        )
    return summary


@router.get("/{variant}", response_model=schemas.VariantGraphOut)
def variant_graph(user_id: int, variant: str, db: Session = Depends(get_db)):
    """Return variant-specific actuals and RPE variance.

    No variant-level planned weekly series exists in the supplied workbook, so
    this endpoint intentionally does not reuse family totals as a false variant
    baseline. Family-level planned-vs-actual comparisons live at /summary.
    """
    sets = crud.get_user_sets(db, user_id)
    family = infer_family(variant).value
    actual = calculations.actual_weekly_volume(sets, variant)
    volume_points = [
        schemas.VolumePoint(week=week, planned=None, actual=actual.get(week, 0.0))
        for week in range(1, 13)
    ]
    return schemas.VariantGraphOut(
        variant=variant,
        family=family,
        planned_available=False,
        volume=volume_points,
        actual_cumulative=calculations.cumulative(actual),
        rpe_variance=calculations.rpe_variance(sets, variant),
    )
