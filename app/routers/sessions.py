"""Workout session/set logging endpoints."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app import crud, schemas
from app.database import get_db
from app.seed_data import infer_family

router = APIRouter(prefix="/users/{user_id}/sessions", tags=["sessions"])


@router.post(
    "", response_model=schemas.LoggedSetOut, status_code=status.HTTP_201_CREATED
)
def log_set(
    user_id: int,
    data: schemas.LoggedSetCreate,
    db: Session = Depends(get_db),
):
    family = infer_family(data.variant)
    return crud.create_logged_set(db, user_id, data, family)
