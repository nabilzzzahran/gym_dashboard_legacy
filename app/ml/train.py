"""CLI training pipeline with a timestamped joblib artifact and stable pointer.

Run: python -m app.ml.train --user-id 1 --variant "Squat"
Optional MLflow tracking: python -m app.ml.train --user-id 1 --variant "Squat" --mlflow
"""

import argparse
import logging
import statistics
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error

from app import crud
from app.database import SessionLocal
from app.logging_config import setup_logging
from app.ml.features import FEATURES, build_features

setup_logging()
logger = logging.getLogger("gym.train")


def train_model(
    rows: list[dict[str, float]],
    variant: str,
    artifact_dir: str | Path = "models",
    use_mlflow: bool = False,
) -> dict[str, Any]:
    """Fit a baseline regressor, evaluate chronologically, and save artifacts."""
    if len(rows) < 3:
        raise ValueError(
            "Not enough history to train (need at least 3 supervised weeks)."
        )

    x_all = [[row[name] for name in FEATURES] for row in rows]
    y_all = [row["target_next_weight"] for row in rows]

    # Chronological holdout provides a less optimistic metric than scoring only
    # the same rows used to fit. Tiny datasets use the first rows for training.
    if len(rows) >= 5:
        holdout_size = max(1, round(len(rows) * 0.2))
        split_at = len(rows) - holdout_size
        evaluation_model = LinearRegression().fit(x_all[:split_at], y_all[:split_at])
        holdout_predictions = evaluation_model.predict(x_all[split_at:])
        evaluation_mae = float(
            mean_absolute_error(y_all[split_at:], holdout_predictions)
        )
        metric_name = "chronological_holdout_mae"
    else:
        evaluation_model = LinearRegression().fit(x_all, y_all)
        evaluation_mae = float(
            mean_absolute_error(y_all, evaluation_model.predict(x_all))
        )
        metric_name = "training_mae_small_sample"

    # Refit on all available supervised rows for the serving artifact.
    model = LinearRegression().fit(x_all, y_all)
    training_means = {
        name: float(statistics.mean(row[name] for row in rows)) for name in FEATURES
    }
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    bundle: dict[str, Any] = {
        "model": model,
        "features": FEATURES.copy(),
        "trained_at": timestamp,
        "mae": round(evaluation_mae, 3),
        "metric_name": metric_name,
        "variant": variant,
        "model_version": timestamp,
        "n_rows": len(rows),
        "train_means": training_means,
    }

    output_dir = Path(artifact_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    versioned_path = output_dir / f"next_weight_{timestamp}.joblib"
    latest_path = output_dir / "latest.joblib"
    joblib.dump(bundle, versioned_path)
    joblib.dump(bundle, latest_path)

    if use_mlflow:
        try:
            import mlflow
            import mlflow.sklearn
        except ImportError as exc:
            raise RuntimeError(
                "MLflow is optional. Install it with `pip install -e .[mlflow]`."
            ) from exc
        with mlflow.start_run(run_name=f"next_weight_{variant}"):
            mlflow.log_param("variant", variant)
            mlflow.log_param("n_rows", len(rows))
            mlflow.log_metric(metric_name, evaluation_mae)
            mlflow.sklearn.log_model(model, "model")
            mlflow.log_artifact(str(versioned_path))

    logger.info(
        "model_trained variant=%s rows=%d %s=%.3f artifact=%s",
        variant,
        len(rows),
        metric_name,
        evaluation_mae,
        versioned_path,
    )
    return {
        "versioned_path": str(versioned_path),
        "latest_path": str(latest_path),
        "mae": round(evaluation_mae, 3),
        "metric_name": metric_name,
        "model_version": timestamp,
        "n_rows": len(rows),
    }


def main(
    user_id: int,
    variant: str,
    use_mlflow: bool = False,
    artifact_dir: str | Path = "models",
) -> dict[str, Any]:
    db = SessionLocal()
    try:
        sets = crud.get_user_sets(db, user_id)
        rows = build_features(sets, variant)
        result = train_model(rows, variant, artifact_dir, use_mlflow)
        logger.info("training_finished user_id=%s result=%s", user_id, result)
        return result
    finally:
        db.close()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Train the next-session weight baseline."
    )
    parser.add_argument("--user-id", type=int, required=True)
    parser.add_argument("--variant", required=True)
    parser.add_argument("--mlflow", action="store_true", help="Log the run to MLflow.")
    parser.add_argument("--artifact-dir", default="models")
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    main(args.user_id, args.variant, args.mlflow, args.artifact_dir)
