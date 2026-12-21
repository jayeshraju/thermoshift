"""Timezone-aware, DST-safe shift hour selection."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone, tzinfo
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def resolve_timezone(tz_name: str | None, utc_offset_seconds: int = 0) -> tzinfo:
    """Resolve an IANA timezone name, falling back to fixed UTC offset if unavailable."""
    if tz_name:
        try:
            return ZoneInfo(tz_name)
        except ZoneInfoNotFoundError:
            pass
    return timezone(timedelta(seconds=utc_offset_seconds or 0))


def _parse_local_iso(stamp: str, tz: tzinfo) -> datetime:
    """Parse an ISO timestamp string into a timezone-aware datetime in ``tz``."""
    dt = datetime.fromisoformat(stamp)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=tz)
    return dt.astimezone(tz)


def select_shift_hours(
    hourly: list[dict[str, Any]],
    shift_start_iso: str,
    shift_hours: float,
    tz_name: str | None = None,
    utc_offset_seconds: int = 0,
) -> dict[str, Any]:
    """Select forecast hours overlapping [shift_start, shift_start + shift_hours).

    Uses timezone-aware datetime comparison so shifts crossing midnight and
    daylight-saving transitions are handled accurately.
    """
    tz = resolve_timezone(tz_name, utc_offset_seconds)
    try:
        start_dt = _parse_local_iso(shift_start_iso, tz)
    except (TypeError, ValueError) as exc:
        raise ValueError("Choose a valid shift start date and time.") from exc

    end_dt = start_dt + timedelta(hours=shift_hours)
    start_utc = start_dt.astimezone(timezone.utc)
    end_utc = end_dt.astimezone(timezone.utc)

    selected: list[dict[str, Any]] = []
    seen_utc_stamps: set[datetime] = set()

    for idx, point in enumerate(hourly):
        raw_time = point.get("time")
        if not raw_time:
            continue
        try:
            point_local = _parse_local_iso(str(raw_time), tz)
        except ValueError:
            continue

        # Disambiguate DST fall-back repeated local hours using sequence order.
        point_utc = point_local.astimezone(timezone.utc)
        if point_utc in seen_utc_stamps:
            candidate = point_local.replace(fold=1).astimezone(timezone.utc)
            if candidate not in seen_utc_stamps:
                point_utc = candidate
        seen_utc_stamps.add(point_utc)

        hour_end_utc = point_utc + timedelta(hours=1)
        if point_utc < end_utc and hour_end_utc > start_utc:
            selected.append(point)

    expected_hours = max(1, int(-(-shift_hours // 1)))  # ceil(shift_hours)
    missing_coverage_hours = max(0, expected_hours - len(selected))

    return {
        "shiftStart": start_dt.isoformat(),
        "shiftEnd": end_dt.isoformat(),
        "selected": selected,
        "expectedHours": expected_hours,
        "coveredHours": len(selected),
        "missingCoverageHours": missing_coverage_hours,
        "hasPartialCoverage": 0 < len(selected) < expected_hours,
    }
