"""Regression tests for assessment request validation."""

from __future__ import annotations

import unittest
from unittest.mock import patch

from app import assess_shift


class AssessmentInputValidationTests(unittest.TestCase):
    def test_location_requires_coordinates(self):
        with self.assertRaisesRegex(ValueError, "Choose a location"):
            assess_shift({"label": "Missing coordinates"}, "2027-01-02T08:00", 8, 60, True)

    def test_shift_duration_below_minimum_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "between 1 and 12 hours"):
            assess_shift({"latitude": 12.9, "longitude": 77.6}, "2027-01-02T08:00", 0.5, 60, True)

    def test_shift_duration_above_maximum_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "between 1 and 12 hours"):
            assess_shift({"latitude": 12.9, "longitude": 77.6}, "2027-01-02T08:00", 13, 60, True)

    def test_outdoor_percentage_below_zero_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "between 0 and 100 percent"):
            assess_shift({"latitude": 12.9, "longitude": 77.6}, "2027-01-02T08:00", 8, -1, True)

    def test_outdoor_percentage_above_100_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "between 0 and 100 percent"):
            assess_shift({"latitude": 12.9, "longitude": 77.6}, "2027-01-02T08:00", 8, 101, True)

    @patch("app.get_weather")
    def test_invalid_inputs_are_rejected_before_weather_lookup(self, get_weather):
        with self.assertRaises(ValueError):
            assess_shift({"latitude": 12.9, "longitude": 77.6}, "2027-01-02T08:00", 0, 60, True)

        get_weather.assert_not_called()


if __name__ == "__main__":
    unittest.main()
