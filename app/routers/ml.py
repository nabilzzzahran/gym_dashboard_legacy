"""Model inference endpoint."""

import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import crud, schemas
from app.database import get_db
from app.ml.predict import predict_next_weight

logger = logging.getLogger("gym.ml_api")
router = APIRouter(prefix="/users/{user_id}/predict", tags=["ml"])


@router.post("/{variant}", response_model=schemas.PredictionOut)
def predict(user_id: int, variant: str, db: Session = Depends(get_db)):
    sets = crud.get_user_sets(db, user_id)
    try:
        result = predict_next_weight(sets, variant)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail="model not trained yet") from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    crud.create_prediction_log(
        db,
        user_id=user_id,
        variant=variant,
        predicted_weight=result["predicted_weight"],
        latency_ms=result["latency_ms"],
        model_version=result["model_version"],
        features=result["features"],
        drift=result["drift"],
    )
    logger.info(
        "prediction_saved user_id=%s variant=%s model_version=%s",
        user_id,
        variant,
        result["model_version"],
    )
    return result
