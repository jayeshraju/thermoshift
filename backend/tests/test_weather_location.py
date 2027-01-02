"""Unit tests for Phase 2 Location & Weather Intelligence."""
from __future__ import annotations

import unittest
from unittest.mock import patch

from app import assess_shift, dispatch
from src.services.open_meteo import OpenMeteoProvider, compute_wind_chill_c
from src.services.shift_slicer import select_shift_hours
from src.services.weather_provider import WeatherProviderError


class WindChillTests(unittest.TestCase):
    def test_valid_wind_chill(self):
        wc = compute_wind_chill_c(-5.0, 20.0)
        self.assertIsNotNone(wc)
        self.assertLess(wc, -5.0)

    def test_outside_temperature_range_returns_none(self):
        self.assertIsNone(compute_wind_chill_c(12.0, 25.0))

    def test_calm_wind_returns_none(self):
        self.assertIsNone(compute_wind_chill_c(-2.0, 4.0))

    def test_missing_inputs_return_none(self):
        self.assertIsNone(compute_wind_chill_c(None, 20.0))
        self.assertIsNone(compute_wind_chill_c(-2.0, None))


class OpenMeteoProviderTests(unittest.TestCase):
    @patch("src.services.open_meteo._fetch_json")
    def test_search_locations_returns_multiple_ambiguous_results(self, mock_fetch):
        mock_fetch.return_value = {
            "results": [
                {
                    "id": 1,
                    "name": "Springfield",
                    "admin1": "Illinois",
                    "country": "United States",
                    "country_code": "US",
                    "latitude": 39.8017,
                    "longitude": -89.6436,
                    "timezone": "America/Chicago",
                    "elevation": 182,
                },
                {
                    "id": 2,
                    "name": "Springfield",
                    "admin1": "Massachusetts",
                    "country": "United States",
                    "country_code": "US",
                    "latitude": 42.1015,
                    "longitude": -72.5898,
                    "timezone": "America/New_York",
                    "elevation": 21,
                },
            ]
        }
        provider = OpenMeteoProvider()
        results = provider.search_locations("Springfield")
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0].label, "Springfield, Illinois, United States")
        self.assertEqual(results[1].label, "Springfield, Massachusetts, United States")

    def test_search_locations_rejects_overlong_query(self):
        provider = OpenMeteoProvider()
        with self.assertRaises(ValueError):
            provider.search_locations("a" * 101)

    @patch("src.services.open_meteo._fetch_json")
    def test_get_weather_rejects_non_finite_coordinates_without_request(self, mock_fetch):
        provider = OpenMeteoProvider()
        invalid_coordinates = (
            (float("nan"), 0.0),
            (float("inf"), 0.0),
            (float("-inf"), 0.0),
            (0.0, float("nan")),
            (0.0, float("inf")),
            (0.0, float("-inf")),
        )

        for latitude, longitude in invalid_coordinates:
            with self.subTest(latitude=latitude, longitude=longitude):
                with self.assertRaises(ValueError):
                    provider.get_weather(latitude, longitude, "Invalid")

        mock_fetch.assert_not_called()

    @patch("src.services.open_meteo._fetch_json")
    def test_get_weather_preserves_missing_values_and_distinguishes_observed(self, mock_fetch):
        mock_fetch.return_value = {
            "timezone": "Asia/Kolkata",
            "timezone_abbreviation": "IST",
            "utc_offset_seconds": 19800,
            "current": {
                "time": "2026-12-18T10:00",
                "temperature_2m": 4.0,
                "apparent_temperature": 1.0,
                "relative_humidity_2m": 70,
                "precipitation": 0.0,
                "rain": 0.0,
                "snowfall": 0.0,
                "weather_code": 2,
                "wind_speed_10m": 18.0,
                "wind_gusts_10m": 28.0,
                "visibility": 8000,
                "is_day": 1,
            },
            "hourly": {
                "time": ["2026-12-18T09:00", "2026-12-18T10:00", "2026-12-18T11:00"],
                "temperature_2m": [3.0, 4.0, None],
                "apparent_temperature": [0.0, 1.0, None],
                "relative_humidity_2m": [72, 70, 68],
                "precipitation": [0.0, 0.0, 0.5],
                "rain": [0.0, 0.0, 0.5],
                "snowfall": [0.0, 0.0, 0.0],
                "weather_code": [2, 2, 61],
                "wind_speed_10m": [15.0, 18.0, 22.0],
                "wind_gusts_10m": [24.0, 28.0, None],
                "visibility": [9000, 8000, 5000],
                "is_day": [1, 1, 1],
            },
        }
        provider = OpenMeteoProvider()
        weather = provider.get_weather(31.1048, 77.1734, "Shimla")
        self.assertEqual(weather["hourly"][0]["dataType"], "observed")
        self.assertEqual(weather["hourly"][1]["dataType"], "observed")
        self.assertEqual(weather["hourly"][2]["dataType"], "forecast")
        self.assertIsNone(weather["hourly"][2]["temperature_2m"])
        self.assertIn("temperature_2m", weather["hourly"][2]["missingFields"])
        self.assertIn("wind_gusts_10m", weather["hourly"][2]["missingFields"])
        self.assertIsNotNone(weather["fetchedAt"])
        self.assertIsNotNone(weather["windChillC"])

    @patch("src.services.open_meteo._fetch_json")
    def test_get_weather_date_filter_and_validation(self, mock_fetch):
        mock_fetch.return_value = {
            "timezone": "UTC",
            "utc_offset_seconds": 0,
            "current": {"time": "2026-12-18T10:00", "temperature_2m": 0.0, "wind_speed_10m": 10.0},
            "hourly": {
                "time": ["2026-12-18T23:00", "2026-12-19T00:00"],
                "temperature_2m": [-1.0, -2.0],
            },
        }
        provider = OpenMeteoProvider()
        filtered = provider.get_weather(0.0, 0.0, "Equator", target_date="2026-12-19")
        self.assertEqual(len(filtered["hourly"]), 1)
        self.assertEqual(filtered["hourly"][0]["time"], "2026-12-19T00:00")

        with self.assertRaises(ValueError):
            provider.get_weather(95.0, 0.0, "Invalid")
        with self.assertRaises(ValueError):
            provider.get_weather(0.0, 0.0, "Invalid Date", target_date="19-12-2026")


class ShiftSlicerTests(unittest.TestCase):
    def test_midnight_crossing_shift(self):
        hourly = [
            {"time": "2026-12-18T22:00"},
            {"time": "2026-12-18T23:00"},
            {"time": "2026-12-19T00:00"},
            {"time": "2026-12-19T01:00"},
            {"time": "2026-12-19T02:00"},
        ]
        res = select_shift_hours(hourly, "2026-12-18T23:00", 3, tz_name="UTC")
        self.assertEqual([h["time"] for h in res["selected"]], [
            "2026-12-18T23:00",
            "2026-12-19T00:00",
            "2026-12-19T01:00",
        ])
        self.assertFalse(res["hasPartialCoverage"])

    def test_dst_fall_back_repeated_hour(self):
        # America/New_York falls back on 2026-11-01 at 02:00 -> 01:00 occurs twice
        hourly = [
            {"time": "2026-11-01T00:00"},
            {"time": "2026-11-01T01:00"},
            {"time": "2026-11-01T01:00"},
            {"time": "2026-11-01T02:00"},
        ]
        res = select_shift_hours(hourly, "2026-11-01T00:00", 4, tz_name="America/New_York", utc_offset_seconds=-18000)
        self.assertEqual(len(res["selected"]), 4)


class DispatchWeatherRouteTests(unittest.TestCase):
    def test_weather_route_requires_coordinates(self):
        status, data = dispatch("GET", "/weather", {}, None, False)
        self.assertEqual(status, 400)
        self.assertIn("error", data)

    @patch("app.WEATHER_PROVIDER.search_locations")
    def test_locations_route_hides_internal_exception_details(self, mock_search):
        mock_search.side_effect = WeatherProviderError("secret upstream host 10.0.0.1 failed")
        status, data = dispatch("GET", "/locations", {"query": ["Shimla"]}, None, False)
        self.assertEqual(status, 502)
        self.assertNotIn("detail", data)
        self.assertNotIn("10.0.0.1", data["error"])


if __name__ == "__main__":
    unittest.main()
