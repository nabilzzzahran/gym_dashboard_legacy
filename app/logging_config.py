"""Application logging configuration."""

import logging
import os


def setup_logging(level: str | int | None = None) -> logging.Logger:
    configured_level = level or os.getenv("LOG_LEVEL", "INFO")
    logging.basicConfig(
        level=configured_level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    return logging.getLogger("gym")
