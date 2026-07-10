"""Shared response-schema building blocks."""

from datetime import datetime
from typing import Annotated

from pydantic import PlainSerializer

from shared.utils.dates import serialize_utc_iso

UtcDatetime = Annotated[
    datetime,
    PlainSerializer(serialize_utc_iso, return_type=str, when_used="json"),
]
"""Drop-in replacement for ``datetime`` on response-schema fields.

Renders as unambiguous UTC ISO-8601 with the ``Z`` suffix on JSON serialization.
Use ``UtcDatetime | None`` for optional fields. Response-side only.
"""
