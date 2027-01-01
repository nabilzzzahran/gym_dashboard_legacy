def test_health_and_dashboard(client):
    assert client.get("/health").json() == {"status": "ok"}
    dashboard = client.get("/")
    assert dashboard.status_code == 200
    assert "Gym Progress Dashboard" in dashboard.text


def test_create_user_and_list_users(client, sample_user):
    assert sample_user["name"] == "Squek"
    response = client.get("/users")
    assert response.status_code == 200
    assert [user["id"] for user in response.json()] == [sample_user["id"]]


def test_create_user_rejects_invalid_profile(client):
    response = client.post(
        "/users",
        json={
            "name": " ",
            "age": 25,
            "squat_1rm": -1,
            "bench_1rm": 90,
            "deadlift_1rm": 240,
            "body_weight": 74,
        },
    )
    assert response.status_code == 422


def test_log_set_computes_volume_server_side(client, sample_user):
    user_id = sample_user["id"]
    response = client.post(
        f"/users/{user_id}/sessions",
        json={
            "week": 1,
            "day": 1,
            "variant": "Squat",
            "sets": 3,
            "reps": 5,
            "weight": 147,
            "actual_rpe": 8,
            "planned_rpe": 7,
        },
    )
    assert response.status_code == 201
    assert response.json()["volume"] == 2205.0
    assert response.json()["family"] == "squat"


def test_list_sets_and_graphs(client, sample_user):
    user_id = sample_user["id"]
    client.post(
        f"/users/{user_id}/sessions",
        json={
            "week": 1,
            "day": 1,
            "variant": "Squat",
            "sets": 3,
            "reps": 5,
            "weight": 147,
            "actual_rpe": 8,
            "planned_rpe": 7,
        },
    )
    assert len(client.get(f"/users/{user_id}/sets").json()) == 1

    summary = client.get(f"/users/{user_id}/graphs/summary").json()
    assert summary["squat"]["volume"][0] == {
        "week": 1,
        "planned": 10159.0,
        "actual": 2205.0,
        "variance": -7954.0,
    }

    variant = client.get(f"/users/{user_id}/graphs/Squat").json()
    assert variant["planned_available"] is False
    assert variant["volume"][0]["actual"] == 2205.0
    assert variant["rpe_variance"] == {"1": 1.0}


def test_missing_user_returns_404(client):
    assert client.get("/users/999").status_code == 404
    response = client.post(
        "/users/999/sessions",
        json={
            "week": 1,
            "day": 1,
            "variant": "Squat",
            "sets": 1,
            "reps": 1,
            "weight": 10,
        },
    )
    assert response.status_code == 404


def test_prediction_endpoint_returns_503_without_model(client, sample_user):
    response = client.post(f"/users/{sample_user['id']}/predict/Squat")
    assert response.status_code == 503
    assert response.json()["detail"] == "model not trained yet"


def test_prediction_endpoint_records_prediction_log(
    client, sample_user, db_session, monkeypatch
):
    from app.models import PredictionLog
    from app.routers import ml as ml_router

    def fake_prediction(_sets, variant):
        return {
            "predicted_weight": 102.5,
            "model_trained_at": "20261225T000000Z",
            "model_mae": 2.1,
            "model_version": "test-model-v1",
            "latency_ms": 0.5,
            "features": {"week": 3.0, "last_weight": 100.0},
            "drift": {},
        }

    monkeypatch.setattr(ml_router, "predict_next_weight", fake_prediction)
    response = client.post(f"/users/{sample_user['id']}/predict/Squat")

    assert response.status_code == 200
    assert response.json()["predicted_weight"] == 102.5
    saved = db_session.query(PredictionLog).one()
    assert saved.variant == "Squat"
    assert saved.model_version == "test-model-v1"
    assert saved.features["last_weight"] == 100.0
