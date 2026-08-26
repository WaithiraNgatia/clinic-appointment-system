"""
Single source of truth for the clinic's operating timezone.

Every appointment date/time stored in the database is Africa/Nairobi civil
time (naive — no tzinfo attached to the stored value), because the clinic
only operates in one timezone and we don't need the complexity of storing
UTC + converting on every read. This module is the *only* place that
should ever construct or interpret those values against a timezone.

If a request ever includes explicit timezone info (a tz-aware datetime),
`to_nairobi_local` converts it correctly. If it's naive, we assume the
client already means Nairobi local time — which is the common case for a
single-city clinic's own patients.
"""

from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo

NAIROBI_TZ = ZoneInfo("Africa/Nairobi")


def to_nairobi_local(dt: datetime) -> datetime:
    """
    Normalize any datetime (naive or tz-aware, any zone) into a naive
    datetime representing Africa/Nairobi civil time.
    """
    if dt.tzinfo is None:
        # Naive input is assumed to already be Nairobi local time.
        return dt
    return dt.astimezone(NAIROBI_TZ).replace(tzinfo=None)


def split_date_time(dt: datetime) -> tuple[date, time]:
    """Convenience: normalize to Nairobi, then split into (date, time)."""
    local = to_nairobi_local(dt)
    return local.date(), local.time().replace(microsecond=0)


def now_nairobi() -> datetime:
    """The current moment, as a naive Nairobi-local datetime — use this,
    never `datetime.now()` or `datetime.utcnow()`, when comparing against
    stored appointment_date/start_time values."""
    return datetime.now(timezone.utc).astimezone(NAIROBI_TZ).replace(tzinfo=None)


def utc_now() -> datetime:
    """For metadata timestamps (created_at/updated_at), which stay UTC
    regardless of clinic timezone — this is the modern replacement for the
    deprecated `datetime.utcnow()`."""
    return datetime.now(timezone.utc)