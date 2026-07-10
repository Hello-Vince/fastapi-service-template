"""Unit tests for beat schedule config."""

from shared.config import Settings
from workers.beat_schedule import build_beat_schedule

EXPECTED_SCHEDULE_KEYS = {"sample-heartbeat"}


def test_beat_schedule_keys() -> None:
    schedule = build_beat_schedule(Settings())
    assert set(schedule.keys()) == EXPECTED_SCHEDULE_KEYS
    assert schedule["sample-heartbeat"]["options"]["queue"] == "scheduler_queue"
