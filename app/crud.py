"""Database operations kept separate from HTTP route functions."""

import logging
from typing import Any

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app import models, schemas
from app.domain import LiftFamily

logger = logging.getLogger("gym.crud")


def get_user(db: Session, user_id: int) -> models.User:
    user = db.get(models.User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="user not found")
    return user


def list_users(db: Session) -> list[models.User]:
    return db.query(models.User).order_by(models.User.id).all()


def create_user(db: Session, data: schemas.UserCreate) -> models.User:
    user = models.User(**data.model_dump())
    db.add(user)
    db.commit()
    db.refresh(user)
    logger.info("user_created user_id=%s name=%s", user.id, user.name)
    return user


def create_logged_set(
    db: Session,
    user_id: int,
    data: schemas.LoggedSetCreate,
    family: LiftFamily,
) -> models.LoggedSet:
    get_user(db, user_id)
    # Compute this value server-side. Never accept a client-supplied volume.
    calculated_volume = float(data.sets * data.reps * data.weight)
    row = models.LoggedSet(
        user_id=user_id,
        week=data.week,
        day=data.day,
        variant=data.variant,
        family=family.value,
        sets=data.sets,
        reps=data.reps,
        weight=data.weight,
        volume=calculated_volume,
        planned_rpe=data.planned_rpe,
        actual_rpe=data.actual_rpe,
        note=data.note,
        is_accessory=(family == LiftFamily.ACCESSORY),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    logger.info(
        "set_logged user_id=%s set_id=%s variant=%s volume=%.1f",
        user_id,
        row.id,
        row.variant,
        row.volume,
    )
    return row


def get_user_sets(db: Session, user_id: int) -> list[models.LoggedSet]:
    get_user(db, user_id)
    return (
        db.query(models.LoggedSet)
        .filter(models.LoggedSet.user_id == user_id)
        .order_by(models.LoggedSet.week, models.LoggedSet.day, models.LoggedSet.id)
        .all()
    )


def create_prediction_log(
    db: Session,
    *,
    user_id: int,
    variant: str,
    predicted_weight: float,
    latency_ms: float,
    model_version: str,
    features: dict[str, float],
    drift: dict[str, Any],
) -> models.PredictionLog:
    row = models.PredictionLog(
        user_id=user_id,
        variant=variant,
        predicted_weight=predicted_weight,
        latency_ms=latency_ms,
        model_version=model_version,
        features=features,
        drift=drift,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row
