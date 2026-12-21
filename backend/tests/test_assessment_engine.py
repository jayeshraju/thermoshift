"""Unit tests for Phase 3 Assessment Engine & Recommendation Engine."""
from __future__ import annotations

import unittest

from src.services.assessment_engine import (
    AssessmentConfig,
    evaluate_shift_hours,
    score_hour,
)
from src.services.recommendation_engine import generate_recommendations


class AssessmentEngineTests(unittest.TestCase):
    def test_configurable_thresholds_change_score(self):
        hour = {
            "apparent_temperature": 2.0,
            "wind_speed_10m": 10.0,
            "wind_gusts_10m": 15.0,
            "precipitation": 0.0,
            "snowfall": 0.0,
        }
        default_pts, _ = score_hour(hour)
        strict_cfg = AssessmentConfig(temp_bands=((5.0, 45, "Strict cold threshold"),))
        strict_pts, _ = score_hour(hour, config=strict_cfg)
        self.assertGreater(strict_pts, default_pts)

    def test_missing_values_reported_as_limitations_not_zeros(self):
        hours = [
            {
                "time": "2026-12-18T10:00",
                "apparent_temperature": None,
                "wind_speed_10m": None,
                "wind_gusts_10m": None,
                "precipitation": None,
                "snowfall": None,
                "missingFields": ["apparent_temperature", "wind_speed_10m"],
            }
        ]
        result = evaluate_shift_hours(hours, outdoor_percent=100, has_shelter=False)
        self.assertEqual(result["rawWeatherScore"], 0)
        self.assertTrue(any("unavailable" in lim.lower() for lim in result["methodology"]["limitations"]))

    def test_zero_outdoor_exposure_yields_zero_score(self):
        hours = [
            {
                "time": "2026-12-18T10:00",
                "apparent_temperature": -12.0,
                "wind_speed_10m": 45.0,
                "wind_gusts_10m": 60.0,
                "precipitation": 3.0,
                "snowfall": 2.0,
            }
        ]
        result = evaluate_shift_hours(hours, outdoor_percent=0, has_shelter=True)
        self.assertEqual(result["score"], 0)
        self.assertGreater(result["rawWeatherScore"], 80)

    def test_clothing_and_intensity_adjust_contextual_score(self):
        hours = [
            {
                "time": "2026-12-18T10:00",
                "apparent_temperature": -6.0,
                "wind_speed_10m": 30.0,
                "wind_gusts_10m": 42.0,
                "precipitation": 0.0,
                "snowfall": 0.0,
            }
        ]
        std = evaluate_shift_hours(hours, outdoor_percent=100, has_shelter=False, clothing_level="standard")
        arctic = evaluate_shift_hours(hours, outdoor_percent=100, has_shelter=False, clothing_level="arctic_ppe")
        self.assertLess(arctic["score"], std["score"])
        self.assertEqual(std["rawWeatherScore"], arctic["rawWeatherScore"])

    def test_invalid_intensity_raises_value_error(self):
        with self.assertRaises(ValueError):
            evaluate_shift_hours([], outdoor_percent=50, has_shelter=True, work_intensity="extreme")


class RecommendationEngineTests(unittest.TestCase):
    def test_mild_conditions_avoid_unnecessary_warnings(self):
        hourly = [{"feelsLikeC": 18.0, "windKmh": 8.0, "windGustKmh": 12.0, "precipitationMm": 0.0, "snowfallCm": 0.0}]
        bundle = generate_recommendations(hourly, shift_hours=2, outdoor_percent=50, has_shelter=True, overall_score=0)
        self.assertEqual(len(bundle["recommendations"]), 1)  # only suggested warm-up space; no cold/wind/wet warnings
        self.assertTrue(all(r["priority"] != "Important" for r in bundle["recommendations"]))
        self.assertIsNone(bundle["warmUpSchedule"]["recommendedIntervalMinutes"])

    def test_high_exposure_without_shelter_triggers_important_actions_and_schedules(self):
        hourly = [
            {"feelsLikeC": -8.0, "windKmh": 38.0, "windGustKmh": 55.0, "precipitationMm": 0.0, "snowfallCm": 1.5},
        ]
        bundle = generate_recommendations(hourly, shift_hours=8, outdoor_percent=100, has_shelter=False, overall_score=75)
        ids = [r["id"] for r in bundle["recommendations"]]
        self.assertEqual(len(ids), len(set(ids)))  # no duplicates
        self.assertIn("identify-shelter", ids)
        self.assertIn("modify-outdoor-periods", ids)
        self.assertIn("wet-weather", ids)
        self.assertEqual(bundle["warmUpSchedule"]["recommendedIntervalMinutes"], 30)
        self.assertEqual(bundle["checkInSchedule"]["recommendedIntervalMinutes"], 60)
        for rec in bundle["recommendations"]:
            self.assertTrue(rec["linkedFactor"])
            self.assertTrue(rec["rationale"])


if __name__ == "__main__":
    unittest.main()
