"""Create the workbook's default demo athlete without seeding fake workout logs.

Run once with: python -m app.seed
"""

import logging

from sqlalchemy.orm import Session

from app.database import Base, SessionLocal, engine
from app.models import User

logger = logging.getLogger("gym.seed")


def seed_demo_user(db: Session) -> User:
    """Create the default profile if it does not already exist."""
    existing = db.query(User).filter(User.name == "Squek").first()
    if existing is not None:
        return existing

    user = User(
        name="Squek",
        age=25,
        squat_1rm=210,
        bench_1rm=90,
        deadlift_1rm=240,
        body_weight=74,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    logger.info("demo_user_seeded user_id=%s", user.id)
    return user


def main() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        user = seed_demo_user(db)
        logger.info("demo_profile_ready user_id=%s name=%s", user.id, user.name)
    finally:
        db.close()


if __name__ == "__main__":
    main()
