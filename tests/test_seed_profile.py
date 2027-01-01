from app.seed import seed_demo_user


def test_demo_profile_seed_is_idempotent(db_session):
    first = seed_demo_user(db_session)
    second = seed_demo_user(db_session)
    assert first.id == second.id
    assert first.name == "Squek"
    assert first.squat_1rm == 210
    assert first.bench_1rm == 90
    assert first.deadlift_1rm == 240
    assert first.body_weight == 74
