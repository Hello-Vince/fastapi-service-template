"""Celery application bootstrap."""

import os
import sys

from celery import Celery
from kombu import Queue

from shared.config import Settings
from shared.logging_setup import configure_logging
from workers.beat_schedule import build_beat_schedule

# Unconditional — survives Celery cwd_in_path cleanup.
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _PROJECT_ROOT)

_settings = Settings()
configure_logging(_settings.log_level)

celery_app = Celery(
    "fastapi_service_template",
    broker=_settings.rabbitmq_url,
    backend=_settings.redis_url,
    include=["workers.sample_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_routes={
        "workers.sample_tasks.ping_item": {"queue": "default_queue"},
        "workers.sample_tasks.sample_heartbeat": {"queue": "scheduler_queue"},
    },
    task_queues=(
        Queue("default_queue"),
        Queue("scheduler_queue"),
    ),
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    beat_schedule_filename="/tmp/celerybeat-schedule",
)

celery_app.conf.beat_schedule = build_beat_schedule(_settings)
