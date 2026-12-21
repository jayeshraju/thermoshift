"""Context-aware recommendation, warm-up, and check-in schedule generator."""
from __future__ import annotations

from typing import Any


def generate_recommendations(
    hourly: list[dict[str, Any]],
    shift_hours: float,
    outdoor_percent: int,
    has_shelter: bool,
    overall_score: int,
    clothing_level: str = "standard",
) -> dict[str, Any]:
    """Generate explainable, non-repetitive precautions and schedules.

    Recommendations are strictly decision-support guidance for workers and
    supervisors. Supervisors remain responsible for operational decisions.
    """
    recommendations: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    def add_rec(
        rec_id: str,
        category: str,
        priority: str,
        title: str,
        detail: str,
        linked_factor: str,
        rationale: str,
    ) -> None:
        if rec_id in seen_ids:
            return
        seen_ids.add(rec_id)
        recommendations.append(
            {
                "id": rec_id,
                "category": category,
                "priority": priority,
                "title": title,
                "detail": detail,
                "linkedFactor": linked_factor,
                "rationale": rationale,
            }
        )

    cold_hours = [h for h in hourly if h.get("feelsLikeC") is not None and h["feelsLikeC"] <= 5.0]
    very_cold_hours = [h for h in hourly if h.get("feelsLikeC") is not None and h["feelsLikeC"] <= -5.0]
    windy_hours = [
        h
        for h in hourly
        if (h.get("windKmh") is not None and h["windKmh"] >= 25.0)
        or (h.get("windGustKmh") is not None and h["windGustKmh"] >= 40.0)
    ]
    wet_hours = [
        h
        for h in hourly
        if (h.get("precipitationMm") is not None and h["precipitationMm"] > 0.0)
        or (h.get("snowfallCm") is not None and h["snowfallCm"] > 0.0)
    ]

    if outdoor_percent > 0 and cold_hours:
        min_feels = min(h["feelsLikeC"] for h in cold_hours)
        if clothing_level == "standard" or very_cold_hours:
            add_rec(
                "insulated-layers",
                "Clothing",
                "Important",
                "Prepare insulated layers",
                "Prioritise suitable insulated layers, gloves and footwear during the colder forecast hours.",
                "Apparent temperature",
                f"Forecast apparent temperature drops to {min_feels}°C during {len(cold_hours)} shift hour(s).",
            )

    if outdoor_percent > 0 and windy_hours:
        max_wind = max((h.get("windKmh") or 0.0) for h in windy_hours)
        add_rec(
            "wind-exposure",
            "Work area",
            "Important",
            "Review wind exposure",
            "Use sheltered work areas where practical during windier periods and secure loose materials.",
            "Sustained wind / Wind gusts",
            f"Sustained wind reaches {max_wind} km/h or gusts ≥ 40 km/h across {len(windy_hours)} hour(s).",
        )

    if outdoor_percent > 0 and wet_hours:
        add_rec(
            "wet-weather",
            "Wet weather",
            "Important",
            "Keep clothing and footwear dry",
            "Prepare for forecast rain or snow and check walking surfaces for wet or slippery conditions.",
            "Wet-weather exposure",
            f"Precipitation or snowfall is forecast in {len(wet_hours)} hour(s) of the shift.",
        )

    if outdoor_percent > 0 and has_shelter:
        add_rec(
            "use-warmup-space",
            "Warm-up",
            "Suggested" if overall_score < 65 else "Important",
            "Use the available warm-up space",
            "Agree practical warm-up opportunities with the supervisor, especially around the more challenging forecast hours.",
            "Warm-up access",
            "Outdoor work is planned with sheltered warm-up access available.",
        )

    if outdoor_percent > 0 and not has_shelter:
        add_rec(
            "identify-shelter",
            "Warm-up",
            "Important",
            "Identify a sheltered location",
            "Identify an accessible sheltered warm-up location before the shift starts.",
            "Warm-up access",
            "Outdoor work is planned without a designated warm-up shelter.",
        )

    if outdoor_percent > 0 and overall_score >= 65:
        add_rec(
            "modify-outdoor-periods",
            "Scheduling",
            "Important",
            "Consider modifying outdoor work periods",
            "Where operationally feasible, schedule heavier outdoor tasks outside the coldest or windiest peak hours.",
            "Overall planning indicator",
            f"Shift planning indicator is High ({overall_score}/100).",
        )

    if outdoor_percent > 0 and shift_hours >= 4:
        add_rec(
            "team-checkins",
            "Monitoring",
            "Suggested",
            "Schedule team check-ins",
            "Agree periodic check-ins and reassess conditions if weather changes or workers report discomfort.",
            "Exposure duration",
            f"Shift duration is {shift_hours:g} hours with {outdoor_percent}% outdoor exposure.",
        )

    if not recommendations:
        add_rec(
            "recheck-forecast",
            "Monitoring",
            "Routine",
            "Recheck before the shift",
            "Conditions look comparatively mild; follow normal workplace procedures and recheck the forecast before work begins.",
            "Baseline monitoring",
            "No elevated cold, wind, or precipitation triggers were exceeded.",
        )

    # Warm-up & supervisor check-in schedules (planning guidance only)
    if outdoor_percent == 0 or overall_score < 20:
        warmup_interval_min = None
        warmup_note = "Standard break schedule; no cold-weather warm-up interval triggered."
        checkin_interval_min = 240 if shift_hours >= 4 else None
    elif overall_score >= 65:
        warmup_interval_min = 45 if has_shelter else 30
        warmup_note = f"Consider {warmup_interval_min}-minute rotation/warm-up opportunities during peak exposure hours."
        checkin_interval_min = 60
    elif overall_score >= 40:
        warmup_interval_min = 60 if has_shelter else 45
        warmup_note = f"Plan a warm-up break roughly every {warmup_interval_min} minutes during colder/windier hours."
        checkin_interval_min = 90
    else:
        warmup_interval_min = 90
        warmup_note = "Plan a warm-up opportunity roughly every 90 minutes if workers feel chilled."
        checkin_interval_min = 120

    return {
        "recommendations": recommendations,
        "warmUpSchedule": {
            "recommendedIntervalMinutes": warmup_interval_min,
            "guidance": warmup_note,
        },
        "checkInSchedule": {
            "recommendedIntervalMinutes": checkin_interval_min,
            "guidance": (
                f"Supervisor check-in recommended every {checkin_interval_min} minutes."
                if checkin_interval_min
                else "Normal shift supervision."
            ),
        },
    }
