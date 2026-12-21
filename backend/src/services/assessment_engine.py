"""Transparent, configurable cold-weather shift exposure assessment engine.

This module implements a deterministic planning heuristic informed by public
occupational cold-stress guidance (NIOSH / OSHA Cold Stress concepts). It is
NOT a validated medical diagnosis tool or certified regulatory index.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .open_meteo import opt_number


@dataclass(frozen=True)
class AssessmentConfig:
    """Configurable thresholds and weights for the 0-100 planning indicator."""

    scoring_version: str = "0.3.0"
    # Apparent temperature thresholds (°C) -> (threshold, points, label)
    temp_bands: tuple[tuple[float, int, str], ...] = (
        (-10.0, 50, "Very cold apparent temperature (≤ -10°C)"),
        (-5.0, 44, "Very cold apparent temperature (-9 to -5°C)"),
        (0.0, 36, "Cold apparent temperature (-4 to 0°C)"),
        (5.0, 28, "Chilly apparent temperature (1–5°C)"),
        (10.0, 18, "Cool apparent temperature (6–10°C)"),
        (15.0, 8, "Mild-cool apparent temperature (11–15°C)"),
    )
    wind_bands: tuple[tuple[float, int, str], ...] = (
        (50.0, 25, "Very strong sustained wind (≥ 50 km/h)"),
        (35.0, 20, "Strong sustained wind (35–49 km/h)"),
        (25.0, 14, "Moderate-high sustained wind (25–34 km/h)"),
        (15.0, 7, "Breezy conditions (15–24 km/h)"),
    )
    gust_high_kmh: float = 55.0
    gust_high_points: int = 10
    gust_mod_kmh: float = 40.0
    gust_mod_points: int = 6
    heavy_snow_cm: float = 1.0
    heavy_precip_mm: float = 2.0
    wet_heavy_points: int = 15
    wet_light_points: int = 9
    shelter_multiplier: float = 0.85
    intensity_multipliers: dict[str, float] = field(
        default_factory=lambda: {"light": 1.05, "moderate": 1.0, "heavy": 0.92}
    )
    clothing_multipliers: dict[str, float] = field(
        default_factory=lambda: {"standard": 1.0, "insulated": 0.88, "arctic_ppe": 0.78}
    )


DEFAULT_CONFIG = AssessmentConfig()

VALID_INTENSITIES = ("light", "moderate", "heavy")
VALID_CLOTHING = ("standard", "insulated", "arctic_ppe")


def risk_level(score: int) -> tuple[str, str]:
    """Map a 0-100 planning score to an attention level and supervisor summary."""
    if score >= 65:
        return (
            "High",
            "Review the shift plan and protective controls with the responsible supervisor before work begins.",
        )
    if score >= 40:
        return (
            "Elevated",
            "Plan additional controls and warm-up opportunities around the more challenging hours.",
        )
    if score >= 20:
        return (
            "Watch",
            "Some conditions may warrant comfort precautions and periodic reassessment.",
        )
    return (
        "Lower",
        "Forecast conditions are comparatively mild for the selected shift details. Continue normal workplace procedures.",
    )


def score_hour(
    hour: dict[str, Any],
    config: AssessmentConfig = DEFAULT_CONFIG,
) -> tuple[int, list[dict[str, Any]]]:
    """Compute raw 0-100 weather signal and explainable factor contributions for one hour."""
    feels = opt_number(hour.get("apparent_temperature"))
    wind = opt_number(hour.get("wind_speed_10m"))
    gust = opt_number(hour.get("wind_gusts_10m"))
    precip = opt_number(hour.get("precipitation"))
    snow = opt_number(hour.get("snowfall"))
    factors: list[dict[str, Any]] = []

    if feels is None:
        temp_points = 0
        temp_detail = "Apparent temperature unavailable in forecast"
    else:
        temp_points = 0
        temp_detail = "Apparent temperature above 15°C"
        for threshold, pts, label in config.temp_bands:
            if feels <= threshold:
                temp_points = pts
                temp_detail = label
                break
    factors.append(
        {
            "name": "Apparent temperature",
            "points": temp_points,
            "maxPoints": 50,
            "inputValue": feels,
            "unit": "°C",
            "detail": temp_detail,
        }
    )

    if wind is None:
        wind_points = 0
        wind_detail = "Sustained wind unavailable in forecast"
    else:
        wind_points = 0
        wind_detail = "Light sustained wind"
        for threshold, pts, label in config.wind_bands:
            if wind >= threshold:
                wind_points = pts
                wind_detail = label
                break
    factors.append(
        {
            "name": "Sustained wind",
            "points": wind_points,
            "maxPoints": 25,
            "inputValue": wind,
            "unit": "km/h",
            "detail": wind_detail,
        }
    )

    if gust is None:
        gust_points = 0
        gust_detail = "Wind gust data unavailable in forecast"
    else:
        if gust >= config.gust_high_kmh:
            gust_points = config.gust_high_points
        elif gust >= config.gust_mod_kmh:
            gust_points = config.gust_mod_points
        else:
            gust_points = 0
        gust_detail = (
            f"Peak gust forecast: {gust:g} km/h"
            if gust_points
            else "No high gust signal in this hour"
        )
    factors.append(
        {
            "name": "Wind gusts",
            "points": gust_points,
            "maxPoints": 10,
            "inputValue": gust,
            "unit": "km/h",
            "detail": gust_detail,
        }
    )

    if precip is None and snow is None:
        wet_points = 0
        wet_detail = "Precipitation data unavailable in forecast"
    else:
        snow_val = snow or 0.0
        precip_val = precip or 0.0
        if snow_val >= config.heavy_snow_cm or precip_val >= config.heavy_precip_mm:
            wet_points = config.wet_heavy_points
            wet_detail = "Snow or heavier precipitation forecast"
        elif snow_val > 0 or precip_val > 0:
            wet_points = config.wet_light_points
            wet_detail = "Some precipitation forecast"
        else:
            wet_points = 0
            wet_detail = "No precipitation forecast"
    factors.append(
        {
            "name": "Wet-weather exposure",
            "points": wet_points,
            "maxPoints": 15,
            "inputValue": snow if (snow is not None and snow > 0) else precip,
            "unit": "cm" if (snow is not None and snow > 0) else "mm",
            "detail": wet_detail,
        }
    )

    return min(100, sum(f["points"] for f in factors)), factors


def evaluate_shift_hours(
    selected_hours: list[dict[str, Any]],
    outdoor_percent: int,
    has_shelter: bool,
    work_intensity: str = "moderate",
    clothing_level: str = "standard",
    config: AssessmentConfig = DEFAULT_CONFIG,
) -> dict[str, Any]:
    """Evaluate raw weather and contextual adjustments across selected shift hours."""
    if work_intensity not in VALID_INTENSITIES:
        raise ValueError(f"Work intensity must be one of: {', '.join(VALID_INTENSITIES)}.")
    if clothing_level not in VALID_CLOTHING:
        raise ValueError(f"Clothing level must be one of: {', '.join(VALID_CLOTHING)}.")

    outdoor = outdoor_percent / 100.0
    shelter_mult = config.shelter_multiplier if has_shelter and outdoor > 0 else 1.0
    intensity_mult = config.intensity_multipliers[work_intensity] if outdoor > 0 else 1.0
    clothing_mult = config.clothing_multipliers[clothing_level] if outdoor > 0 else 1.0
    combined_context_mult = outdoor * shelter_mult * intensity_mult * clothing_mult

    hourly_results: list[dict[str, Any]] = []
    raw_scores: list[int] = []
    adjusted_scores: list[int] = []
    raw_factor_totals: dict[str, list[int]] = {
        "Apparent temperature": [],
        "Sustained wind": [],
        "Wind gusts": [],
        "Wet-weather exposure": [],
    }
    missing_fields_count = 0

    for h in selected_hours:
        raw, raw_factors = score_hour(h, config=config)
        adjusted = min(100, round(raw * combined_context_mult))
        raw_scores.append(raw)
        adjusted_scores.append(adjusted)
        for factor in raw_factors:
            raw_factor_totals[factor["name"]].append(factor["points"])

        missing_in_hour = h.get("missingFields") or []
        missing_fields_count += len(missing_in_hour)

        hourly_results.append(
            {
                "time": h["time"],
                "temperatureC": opt_number(h.get("temperature_2m")),
                "feelsLikeC": opt_number(h.get("apparent_temperature")),
                "windChillC": opt_number(h.get("wind_chill_c")),
                "windKmh": opt_number(h.get("wind_speed_10m")),
                "windGustKmh": opt_number(h.get("wind_gusts_10m")),
                "precipitationMm": opt_number(h.get("precipitation")),
                "snowfallCm": opt_number(h.get("snowfall")),
                "humidityPercent": opt_number(h.get("relative_humidity_2m")),
                "visibilityM": opt_number(h.get("visibility"), decimals=0),
                "weatherCode": h.get("weather_code"),
                "dataType": h.get("dataType", "forecast"),
                "missingFields": missing_in_hour,
                "rawWeatherScore": raw,
                "hourScore": adjusted,
                "conditions": risk_level(adjusted)[0],
            }
        )

    raw_average = min(100, round(sum(raw_scores) / max(len(raw_scores), 1)))
    overall_score = min(100, round(sum(adjusted_scores) / max(len(adjusted_scores), 1)))
    level, summary = risk_level(overall_score)
    peak_hour = max(hourly_results, key=lambda x: x["hourScore"])
    challenging_hours = [h for h in hourly_results if h["hourScore"] >= 40]

    factors: list[dict[str, Any]] = []
    for name, maximum in [
        ("Apparent temperature", 50),
        ("Sustained wind", 25),
        ("Wind gusts", 10),
        ("Wet-weather exposure", 15),
    ]:
        avg = round(sum(raw_factor_totals[name]) / max(len(raw_factor_totals[name]), 1))
        weighted_points = min(maximum, round(avg * combined_context_mult))
        factors.append(
            {
                "name": name,
                "points": weighted_points,
                "rawAveragePoints": avg,
                "maxPoints": maximum,
                "detail": (
                    f"Average raw weather contribution {avg}/{maximum}; "
                    f"scaled by {outdoor_percent}% outdoor share"
                    + (", warm-up shelter" if has_shelter else "")
                    + (f", {work_intensity} intensity" if work_intensity != "moderate" else "")
                    + (f", {clothing_level.replace('_', ' ')} gear." if clothing_level != "standard" else ".")
                ),
            }
        )

    factors.append(
        {
            "name": "Outdoor exposure adjustment",
            "points": outdoor_percent,
            "maxPoints": 100,
            "detail": f"{outdoor_percent}% of the shift is expected outdoors; weather contributions are scaled by this share.",
        }
    )
    factors.append(
        {
            "name": "Warm-up access",
            "points": 0 if has_shelter else (8 if outdoor_percent > 0 else 0),
            "maxPoints": 8,
            "detail": (
                "Sheltered warm-up access is available (0.85x contextual multiplier)."
                if has_shelter
                else "No sheltered warm-up access selected; plan an alternative if outdoor work is expected."
            ),
        }
    )

    limitations: list[str] = [
        "Planning heuristic only — not a validated medical assessment or certified occupational cold-stress standard (such as ISO 11079 IREQ).",
    ]
    if missing_fields_count > 0:
        limitations.append(
            f"{missing_fields_count} forecast field value(s) were unavailable from the weather provider and were not fabricated."
        )

    return {
        "scoringVersion": config.scoring_version,
        "rawWeatherScore": raw_average,
        "score": overall_score,
        "riskLevel": level,
        "summary": summary,
        "contextualAdjustments": {
            "outdoorPercent": outdoor_percent,
            "hasShelter": has_shelter,
            "workIntensity": work_intensity,
            "clothingLevel": clothing_level,
            "combinedMultiplier": round(combined_context_mult, 3),
        },
        "hourly": hourly_results,
        "peakHour": peak_hour,
        "challengingHours": challenging_hours,
        "factors": factors,
        "methodology": {
            "scoringVersion": config.scoring_version,
            "validationStatus": "Prototype planning heuristic — pending occupational health & safety expert validation",
            "references": [
                "NIOSH Cold Stress Topics (warm-up break and wind-chill awareness)",
                "OSHA Cold Stress Guide (layering, dry clothing, buddy/supervisor monitoring)",
            ],
            "limitations": limitations,
        },
    }
