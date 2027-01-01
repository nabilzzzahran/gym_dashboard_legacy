from pathlib import Path
from types import SimpleNamespace

import pytest

from app.ml.features import build_features, build_weekly_features, estimate_1rm
from app.ml.monitor import check_drift
from app.ml.predict import load_bundle, predict_next_weight
from app.ml.train import train_model


def make_set(week, weight, rpe=8.0, planned_rpe=7.0):
    return SimpleNamespace(
        week=week,
        variant="Squat",
        family="squat",
        sets=3,
        reps=5,
        weight=weight,
        volume=3 * 5 * weight,
        actual_rpe=rpe,
        planned_rpe=planned_rpe,
        is_accessory=False,
    )


def test_estimate_1rm_uses_rpe_table():
    assert estimate_1rm(147, 5, 8) == pytest.approx(181.3, abs=0.1)


def test_feature_builder_pairs_week_n_with_next_week_top_weight():
    sets = [make_set(1, 100), make_set(2, 102.5), make_set(3, 105)]
    all_rows = build_weekly_features(sets, "Squat")
    supervised = build_features(sets, "Squat")
    assert len(all_rows) == 3
    assert len(supervised) == 2
    assert supervised[0]["target_next_weight"] == 102.5
    assert supervised[-1]["target_next_weight"] == 105


def test_feature_builder_returns_empty_for_other_variant():
    assert build_features([make_set(1, 100)], "Bench Press") == []


def test_feature_builder_does_not_bridge_missing_training_weeks():
    sets = [make_set(1, 100), make_set(3, 105)]
    assert build_features(sets, "Squat") == []


def test_drift_check_flags_relative_change_and_skips_zero_baseline():
    result = check_drift(
        {"avg_rpe": 9.0, "prev_volume": 150.0, "zero_feature": 10.0},
        {"avg_rpe": 7.0, "prev_volume": 100.0, "zero_feature": 0.0},
        tol=0.25,
    )
    assert "avg_rpe" in result
    assert "prev_volume" in result
    assert "zero_feature" not in result
    assert check_drift({"a": 10.0}, {"a": 10.0}) == {}


def test_drift_check_rejects_negative_tolerance():
    with pytest.raises(ValueError, match="non-negative"):
        check_drift({"a": 1.0}, {"a": 1.0}, tol=-0.1)


def test_train_model_saves_versioned_and_latest_artifacts(tmp_path: Path):
    rows = []
    for week in range(1, 7):
        rows.append(
            {
                "week": float(week),
                "last_weight": 100.0 + week,
                "avg_rpe": 7.0,
                "prev_volume": 1500.0 + 15 * week,
                "est_1rm": 125.0 + week,
                "target_next_weight": 101.0 + week,
            }
        )
    result = train_model(rows, "Squat", tmp_path)
    assert Path(result["versioned_path"]).exists()
    assert Path(result["latest_path"]).exists()
    assert result["n_rows"] == 6
    assert result["metric_name"] == "chronological_holdout_mae"

    load_bundle.cache_clear()
    bundle = load_bundle(str(tmp_path / "latest.joblib"))
    assert bundle["variant"] == "Squat"
    assert "train_means" in bundle

    predictions = [make_set(week, 100 + week) for week in range(1, 4)]
    output = predict_next_weight(predictions, "Squat", str(tmp_path / "latest.joblib"))
    assert output["predicted_weight"] > 0
    assert output["model_version"]
    load_bundle.cache_clear()


def test_train_model_requires_enough_history(tmp_path: Path):
    with pytest.raises(ValueError, match="at least 3"):
        train_model([], "Squat", tmp_path)


def test_prediction_rejects_empty_variant_history(tmp_path: Path):
    rows = []
    for week in range(1, 6):
        rows.append(
            {
                "week": float(week),
                "last_weight": 100.0 + week,
                "avg_rpe": 7.0,
                "prev_volume": 1500.0 + week,
                "est_1rm": 125.0 + week,
                "target_next_weight": 101.0 + week,
            }
        )
    train_model(rows, "Squat", tmp_path)
    load_bundle.cache_clear()
    with pytest.raises(ValueError, match="no history"):
        predict_next_weight([], "Squat", str(tmp_path / "latest.joblib"))
    load_bundle.cache_clear()
