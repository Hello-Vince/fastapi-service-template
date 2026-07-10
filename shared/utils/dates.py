"""Date utility functions."""

from datetime import UTC, datetime


def utcnow() -> datetime:
    """Return the current UTC datetime (timezone-aware)."""
    return datetime.now(tz=UTC)


def to_utc(dt: datetime) -> datetime:
    """Convert a datetime to UTC. Assumes UTC if no timezone info."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def serialize_utc_iso(dt: datetime) -> str:
    """Render a datetime as unambiguous UTC ISO-8601 with the ``Z`` suffix."""
    utc = to_utc(dt)
    return utc.strftime("%Y-%m-%dT%H:%M:%S.") + f"{utc.microsecond:06d}Z"
