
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