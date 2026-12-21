import unittest
from unittest.mock import patch
from app import dispatch, _hour_points, assess_shift

class ThermoShiftTests(unittest.TestCase):
    def test_health(self):
        status,data=dispatch("GET","/health",{},None,False)
        self.assertEqual(status,200); self.assertEqual(data["status"],"ok")

    def test_location_query_short_returns_empty(self):
        status,data=dispatch("GET","/locations",{"query":["S"]},None,False)
        self.assertEqual(status,200); self.assertEqual(data["locations"],[])

    def test_assessment_requires_selected_location(self):
        status,data=dispatch("POST","/assessment",{}, {"location":None,"shiftStart":"2026-12-18T18:00","shiftHours":8,"outdoorPercent":70,"hasShelter":True},False)
        self.assertEqual(status,400)

    def test_hour_points_cold_windy_wet(self):
        points,factors=_hour_points({"apparent_temperature":-2,"wind_speed_10m":30,"wind_gusts_10m":20,"precipitation":1,"snowfall":0})
        self.assertEqual(points,59)
        self.assertEqual(len(factors),4)

    def test_hour_points_mild(self):
        points,_=_hour_points({"apparent_temperature":20,"wind_speed_10m":5,"wind_gusts_10m":8,"precipitation":0,"snowfall":0})
        self.assertEqual(points,0)

    @patch("app.get_weather")
    def test_assessment_uses_selected_shift_hours(self,mock_weather):
        mock_weather.return_value={"city":"Test City","latitude":1,"longitude":2,"timezone":"Asia/Kolkata","temperatureC":10,"feelsLikeC":8,"windKmh":10,"windGustKmh":15,"precipitationMm":0,"rainMm":0,"snowfallCm":0,"humidityPercent":60,"weatherCode":1,"observedAt":"2026-12-18T10:00","hourly":[
            {"time":"2026-12-18T10:00","temperature_2m":10,"apparent_temperature":8,"wind_speed_10m":10,"wind_gusts_10m":15,"precipitation":0,"snowfall":0,"relative_humidity_2m":60,"weather_code":1},
            {"time":"2026-12-18T11:00","temperature_2m":8,"apparent_temperature":3,"wind_speed_10m":30,"wind_gusts_10m":42,"precipitation":0.2,"snowfall":0,"relative_humidity_2m":65,"weather_code":2},
            {"time":"2026-12-18T12:00","temperature_2m":7,"apparent_temperature":2,"wind_speed_10m":35,"wind_gusts_10m":45,"precipitation":1,"snowfall":0,"relative_humidity_2m":70,"weather_code":3},
        ]}
        plan=assess_shift({"latitude":1,"longitude":2,"label":"Test City"},"2026-12-18T11:00",2,100,False)
        self.assertEqual(len(plan["hourly"]),2)
        self.assertEqual(plan["hourly"][0]["time"],"2026-12-18T11:00")
        self.assertEqual(plan["score"],round((plan["hourly"][0]["hourScore"]+plan["hourly"][1]["hourScore"])/2))
        self.assertTrue(plan["recommendations"])
        self.assertEqual(plan["hourly"][0]["conditions"],"Elevated")

if __name__=="__main__": unittest.main()
