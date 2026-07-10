"""Logging configuration.

Wires ``LOG_LEVEL`` from ``Settings`` into the stdlib logging root and structlog.
Called from ``main.py`` lifespan and ``workers/celery_app.py`` at module import.
"""

import logging

import structlog


def configure_logging(level: str) -> None:
    """Configure stdlib logging + structlog at the given level."""
    log_level = getattr(logging, level.upper(), logging.INFO)
    logging.basicConfig(level=log_level, format="%(message)s")
    logging.getLogger().setLevel(log_level)
    structlog.configure(
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        processors=[
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.JSONRenderer(),
        ],
    )
