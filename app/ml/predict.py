"""Cached model loading and inference."""

import logging
import os
import time
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib

from app.ml.features import build_weekly_features
from app.ml.monitor import check_drift, log_prediction

logger = logging.getLogger("gym.predict")
DEFAULT_MODEL_PATH = os.getenv("MODEL_PATH", "models/latest.joblib")


@lru_cache(maxsize=4)
def load_bundle(path: str = DEFAULT_MODEL_PATH) -> dict[str, Any]:
    """Load an artifact once per process/path; clear cache after model promotion."""
    model_path = Path(path)
    if not model_path.exists():
        raise FileNotFoundError(model_path)
    bundle = joblib.load(model_path)
    if not isinstance(bundle, dict) or "model" not in bundle:
        raise ValueError("Model artifact has an invalid bundle format")
    required = {"features", "trained_at", "mae", "variant"}
    missing = required.difference(bundle)
    if missing:
        raise ValueError(f"Model artifact is missing metadata: {sorted(missing)}")
    return bundle


def predict_next_weight(
    sets: list[Any], variant: str, model_path: str = DEFAULT_MODEL_PATH
) -> dict[str, Any]:
    """Predict the next session's top-set weight from the latest completed week."""
    bundle = load_bundle(model_path)
    rows = build_weekly_features(sets, variant)
    if not rows:
        raise ValueError("no history for this variant")

    latest = rows[-1]
    feature_names = list(bundle["features"])
    missing = set(feature_names).difference(latest)
    if missing:
        raise ValueError(f"Live features are missing: {sorted(missing)}")
    feature_values = {name: float(latest[name]) for name in feature_names}
    model_input = [[feature_values[name] for name in feature_names]]

    started = time.perf_counter()
    prediction = float(bundle["model"].predict(model_input)[0])
    latency_ms = (time.perf_counter() - started) * 1000.0
    prediction = round(max(prediction, 0.0), 1)
    drift = check_drift(feature_values, bundle.get("train_means", {}), tol=0.25)
    model_version = str(bundle.get("model_version", bundle["trained_at"]))
    log_prediction(feature_values, prediction, latency_ms, model_version)

    logger.info(
        "prediction_completed variant=%s model_version=%s latency_ms=%.2f drifted=%d",
        variant,
        model_version,
        latency_ms,
        len(drift),
    )
    return {
        "predicted_weight": prediction,
        "model_trained_at": str(bundle["trained_at"]),
        "model_mae": float(bundle["mae"]),
        "model_version": model_version,
        "latency_ms": round(latency_ms, 2),
        "features": feature_values,
        "drift": drift,
    }
