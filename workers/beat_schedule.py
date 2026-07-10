"""Celery beat schedule builder."""

from typing import Any

from shared.config import Settings


def build_beat_schedule(settings: Settings) -> dict[str, dict[str, Any]]:
    """Build the beat schedule from Settings (env-tunable cadences)."""
    return {
        "sample-heartbeat": {
            "task": "workers.sample_tasks.sample_heartbeat",
            "schedule": settings.beat_sample_interval_seconds,
            "options": {"queue": "scheduler_queue"},
        },
    }
