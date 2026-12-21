"""Abstract weather and geocoding provider interfaces."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class LocationResult:
    """Normalized geocoding result returned by a location provider."""

    id: str
    name: str
    admin1: str | None
    country: str | None
    country_code: str | None
    label: str
    latitude: float
    longitude: float
    timezone: str | None
    elevation: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "admin1": self.admin1,
            "country": self.country,
            "countryCode": self.country_code,
            "label": self.label,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "timezone": self.timezone,
            "elevation": self.elevation,
        }


@dataclass(frozen=True)
class HourlyWeatherPoint:
    """Normalized hourly weather observation or forecast point.

    Missing provider values remain ``None`` rather than being coerced to 0.
    """

    time: str
    temperature_2m: float | None = None
    apparent_temperature: float | None = None
    relative_humidity_2m: float | None = None
    precipitation: float | None = None
    rain: float | None = None
    snowfall: float | None = None
    weather_code: int | None = None
    wind_speed_10m: float | None = None
    wind_gusts_10m: float | None = None
    visibility: float | None = None
    is_day: int | None = None
    wind_chill_c: float | None = None
    data_type: str = "forecast"  # "observed" | "forecast"
    missing_fields: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "time": self.time,
            "temperature_2m": self.temperature_2m,
            "apparent_temperature": self.apparent_temperature,
            "relative_humidity_2m": self.relative_humidity_2m,
            "precipitation": self.precipitation,
            "rain": self.rain,
            "snowfall": self.snowfall,
            "weather_code": self.weather_code,
            "wind_speed_10m": self.wind_speed_10m,
            "wind_gusts_10m": self.wind_gusts_10m,
            "visibility": self.visibility,
            "is_day": self.is_day,
            "wind_chill_c": self.wind_chill_c,
            "dataType": self.data_type,
            "missingFields": self.missing_fields,
        }


class WeatherProviderError(RuntimeError):
    """Raised when an external weather or geocoding provider fails."""


class WeatherProvider(ABC):
    """Provider abstraction so Open-Meteo can be swapped or extended later."""

    @abstractmethod
    def search_locations(self, query: str, limit: int = 8) -> list[LocationResult]:
        """Search for matching geographic locations."""

    @abstractmethod
    def get_weather(
        self,
        latitude: float,
        longitude: float,
        city_label: str,
        target_date: str | None = None,
    ) -> dict[str, Any]:
        """Retrieve current conditions and hourly forecast for coordinates."""
