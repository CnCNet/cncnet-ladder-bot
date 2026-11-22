"""Helpers for the rolling ?hours=N window returned by the ladder /today endpoints."""
from datetime import datetime, timedelta, timezone
from typing import Optional


def parse_window(data: dict) -> Optional[dict]:
    """
    Extract the rolling window from an API response (`hours`, `from`, `to`).

    Returns:
        {"hours", "from_ts", "to_ts", "clamped"} or None if the response has no
        window info (i.e. the API predates ?hours support).
        `clamped` is True when the window was cut short by the start of the month.
    """
    if not isinstance(data, dict):
        return None

    hours = data.get("hours")
    from_raw = data.get("from")
    if hours is None or not from_raw:
        return None

    try:
        hours = int(hours)
        from_dt = datetime.fromisoformat(from_raw)
        to_raw = data.get("to")
        to_dt = datetime.fromisoformat(to_raw) if to_raw else datetime.now(timezone.utc)
    except (TypeError, ValueError):
        return None

    # Allow a minute of slack for rounding between from/to
    clamped = (to_dt - from_dt) < timedelta(hours=hours) - timedelta(minutes=1)

    return {
        "hours": hours,
        "from_ts": int(from_dt.timestamp()),
        "to_ts": int(to_dt.timestamp()),
        "clamped": clamped,
    }


def fallback_window(hours: int) -> dict:
    """Window ending now, for when the API response doesn't include one."""
    now = datetime.now(timezone.utc)
    return {
        "hours": hours,
        "from_ts": int((now - timedelta(hours=hours)).timestamp()),
        "to_ts": int(now.timestamp()),
        "clamped": False,
    }


def describe_window(window: dict) -> str:
    """Italic one/two-line description like '*Since <t:..:f> (<t:..:R>)*'."""
    from_ts = window["from_ts"]
    text = f"*Since <t:{from_ts}:f> (<t:{from_ts}:R>)*"
    if window.get("clamped"):
        text += "\n*Window starts at the beginning of this month's ladder*"
    return text
