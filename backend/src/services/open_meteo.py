"""Open-Meteo geocoding and weather forecast provider."""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .weather_provider import (
    HourlyWeatherPoint,
    LocationResult,
    WeatherProvider,
    WeatherProviderError,
)

HOURLY_FIELDS = [
    "temperature_2m",
    "apparent_temperature",
    "relative_humidity_2m",
    "precipitation",
    "rain",
    "snowfall",
    "weather_code",
    "wind_speed_10m",
    "wind_gusts_10m",
    "visibility",
    "is_day",
]

CURRENT_FIELDS = [
    "temperature_2m",
    "apparent_temperature",
    "relative_humidity_2m",
    "precipitation",
    "rain",
    "snowfall",
    "weather_code",
    "wind_speed_10m",
    "wind_gusts_10m",
    "visibility",
    "is_day",
]


def opt_number(value: Any, decimals: int = 1) -> float | None:
    """Round a numeric value if present and finite; preserve None if missing."""
    if value is None:
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(num):
        return None
    return round(num, decimals)


def opt_int(value: Any) -> int | None:
    """Convert to int if present; preserve None if missing."""
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def compute_wind_chill_c(temp_c: float | None, wind_kmh: float | None) -> float | None:
    """Compute Environment Canada / NWS wind chill (°C).

    Defined only for air temperatures <= 10.0°C and wind speeds > 4.8 km/h.
    Returns None outside the valid formula domain or when inputs are missing.
    """
    if temp_c is None or wind_kmh is None:
        return None
    if temp_c > 10.0 or wind_kmh <= 4.8:
        return None
    v16 = wind_kmh ** 0.16
    wc = 13.12 + 0.6215 * temp_c - 11.37 * v16 + 0.3965 * temp_c * v16
    return round(wc, 1)


def _fetch_json(url: str, timeout_seconds: float = 12.0) -> dict[str, Any]:
    request = Request(url, headers={"User-Agent": "ThermoShift/1.0"})
    try:
        with urlopen(request, timeout=timeout_seconds) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        raise WeatherProviderError(f"Weather provider returned HTTP {exc.code}.") from exc
    except URLError as exc:
        raise WeatherProviderError("Unable to reach the weather provider.") from exc
    except TimeoutError as exc:
        raise WeatherProviderError("Weather provider request timed out.") from exc
    except json.JSONDecodeError as exc:
        raise WeatherProviderError("Weather provider returned invalid JSON.") from exc


class OpenMeteoProvider(WeatherProvider):
    """Open-Meteo Geocoding + Forecast API implementation."""

    GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
    FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

    def search_locations(self, query: str, limit: int = 8) -> list[LocationResult]:
        cleaned = " ".join(query.strip().split())
        if len(cleaned) < 2:
            return []
        if len(cleaned) > 100:
            raise ValueError("Location query must be 100 characters or fewer.")

        safe_limit = max(1, min(int(limit), 15))
        url = f"{self.GEOCODING_URL}?" + urlencode(
            {
                "name": cleaned,
                "count": safe_limit,
                "language": "en",
                "format": "json",
            }
        )
        data = _fetch_json(url)
        results: list[LocationResult] = []
        for place in data.get("results") or []:
            parts = [place.get("name"), place.get("admin1"), place.get("country")]
            label = ", ".join(dict.fromkeys(x for x in parts if x))
            lat = float(place["latitude"])
            lon = float(place["longitude"])
            results.append(
                LocationResult(
                    id=str(place.get("id", f"{lat}-{lon}")),
                    name=place.get("name", cleaned),
                    admin1=place.get("admin1"),
                    country=place.get("country"),
                    country_code=place.get("country_code"),
                    label=label,
                    latitude=lat,
                    longitude=lon,
                    timezone=place.get("timezone"),
                    elevation=opt_number(place.get("elevation")),
                )
            )
        return results

    def get_weather(
        self,
        latitude: float,
        longitude: float,
        city_label: str,
        target_date: str | None = None,
    ) -> dict[str, Any]:
        if not (-90.0 <= latitude <= 90.0) or not (-180.0 <= longitude <= 180.0):
            raise ValueError("Latitude must be between -90 and 90, and longitude between -180 and 180.")

        if target_date is not None:
            try:
                parsed_date = datetime.strptime(target_date, "%Y-%m-%d")
            except (TypeError, ValueError) as exc:
                raise ValueError("Date filter must be in YYYY-MM-DD format.") from exc
            if parsed_date.strftime("%Y-%m-%d") != target_date:
                raise ValueError("Date filter must be in YYYY-MM-DD format.")

        params = {
            "latitude": latitude,
            "longitude": longitude,
            "current": ",".join(CURRENT_FIELDS),
            "hourly": ",".join(HOURLY_FIELDS),
            "forecast_days": 7,
            "timezone": "auto",
        }
        data = _fetch_json(f"{self.FORECAST_URL}?" + urlencode(params))
        current = data.get("current") or {}
        hourly = data.get("hourly") or {}
        times = hourly.get("time") or []
        if not current or not times:
            raise WeatherProviderError("Hourly weather data is unavailable for this location.")

        observed_at = current.get("time")
        fetched_at = datetime.now(timezone.utc).isoformat()
        timeline: list[dict[str, Any]] = []

        for idx, stamp in enumerate(times):
            if target_date and not str(stamp).startswith(target_date):
                continue

            raw_values: dict[str, Any] = {}
            missing_fields: list[str] = []
            for key in HOURLY_FIELDS:
                series = hourly.get(key, [])
                val = series[idx] if idx < len(series) else None
                if key in ("weather_code", "is_day"):
                    parsed = opt_int(val)
                else:
                    parsed = opt_number(val)
                raw_values[key] = parsed
                if parsed is None:
                    missing_fields.append(key)

            temp_c = raw_values["temperature_2m"]
            wind_kmh = raw_values["wind_speed_10m"]
            wind_chill = compute_wind_chill_c(temp_c, wind_kmh)
            data_type = "observed" if (observed_at and str(stamp) <= str(observed_at)) else "forecast"

            point = HourlyWeatherPoint(
                time=stamp,
                temperature_2m=temp_c,
                apparent_temperature=raw_values["apparent_temperature"],
                relative_humidity_2m=raw_values["relative_humidity_2m"],
                precipitation=raw_values["precipitation"],
                rain=raw_values["rain"],
                snowfall=raw_values["snowfall"],
                weather_code=raw_values["weather_code"],
                wind_speed_10m=wind_kmh,
                wind_gusts_10m=raw_values["wind_gusts_10m"],
                visibility=raw_values["visibility"],
                is_day=raw_values["is_day"],
                wind_chill_c=wind_chill,
                data_type=data_type,
                missing_fields=missing_fields,
            )
            timeline.append(point.to_dict())

        current_temp = opt_number(current.get("temperature_2m"))
        current_wind = opt_number(current.get("wind_speed_10m"))

        return {
            "provider": "open-meteo",
            "city": city_label,
            "latitude": round(latitude, 5),
            "longitude": round(longitude, 5),
            "temperatureC": current_temp,
            "feelsLikeC": opt_number(current.get("apparent_temperature")),
            "windChillC": compute_wind_chill_c(current_temp, current_wind),
            "windKmh": current_wind,
            "windGustKmh": opt_number(current.get("wind_gusts_10m")),
            "precipitationMm": opt_number(current.get("precipitation")),
            "rainMm": opt_number(current.get("rain")),
            "snowfallCm": opt_number(current.get("snowfall")),
            "humidityPercent": opt_number(current.get("relative_humidity_2m")),
            "visibilityM": opt_number(current.get("visibility"), decimals=0),
            "weatherCode": opt_int(current.get("weather_code")),
            "isDay": opt_int(current.get("is_day")),
            "observedAt": observed_at,
            "fetchedAt": fetched_at,
            "timezone": data.get("timezone", "UTC"),
            "timezoneAbbreviation": data.get("timezone_abbreviation"),
            "utcOffsetSeconds": opt_int(data.get("utc_offset_seconds")) or 0,
            "targetDate": target_date,
            "hourly": timeline,
        }
