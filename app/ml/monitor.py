"""Lightweight prediction logging and feature-drift checks."""

import json
import logging
from typing import Any

logger = logging.getLogger("gym.monitor")


def log_prediction(
    features: dict[str, float],
    prediction: float,
    latency_ms: float,
    model_version: str,
) -> None:
    """Emit a structured prediction event to the application log."""
    logger.info(
        json.dumps(
            {
                "event": "prediction",
                "model_version": model_version,
                "latency_ms": round(latency_ms, 2),
                "prediction": round(prediction, 2),
                "features": features,
            },
            sort_keys=True,
        )
    )


def check_drift(
    recent_features: dict[str, float],
    training_means: dict[str, float],
    tol: float = 0.25,
) -> dict[str, dict[str, float]]:
    """Flag features whose relative mean change exceeds ``tol``.

    A zero training mean is skipped because relative percentage change is
    undefined. The function returns an empty dict when no drift is detected.
    """
    if tol < 0:
        raise ValueError("tol must be non-negative")
    drift: dict[str, dict[str, float]] = {}
    for name, train_value in training_means.items():
        if name not in recent_features or train_value == 0:
            continue
        recent_value = float(recent_features[name])
        relative_change = abs(recent_value - train_value) / abs(train_value)
        if relative_change > tol:
            drift[name] = {
                "recent": round(recent_value, 3),
                "train": round(float(train_value), 3),
                "rel_change": round(relative_change, 3),
            }
    return drift
