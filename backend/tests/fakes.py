"""Sample API responses for tests and offline demos. These are NOT real weather."""
from datetime import date, datetime, timedelta


def fake_http_json(url, params):
    if "geocoding" in url:
        return {"results": [{"name": "Bihta", "admin1": "Bihar", "admin2": "Patna", "latitude": 25.56, "longitude": 84.87}]}
    if "open-meteo" in url:
        days = [(date.today() + timedelta(days=i)).isoformat() for i in range(7)]
        times = [f"{d}T{h:02d}:00" for d in days for h in range(24)]
        return {"current": {"time": datetime.now().strftime("%Y-%m-%dT%H:00"), "temperature_2m": 17.4, "relative_humidity_2m": 84, "wind_speed_10m": 7.2, "wind_direction_10m": 290, "precipitation": 0},
                "daily": {"time": days, "temperature_2m_max": [23, 24, 22, 20, 21, 23, 24], "temperature_2m_min": [9, 8, 7, 9, 10, 9, 8],
                          "precipitation_sum": [0, 0, 1.2, 14, 3, 0, 0], "precipitation_probability_max": [5, 10, 35, 80, 45, 10, 5], "wind_speed_10m_max": [11, 13, 18, 24, 16, 12, 10]},
                "hourly": {"time": times, "soil_moisture_0_to_1cm": [0.19 + (i // 24) * 0.008 for i in range(168)],
                           "soil_moisture_3_to_9cm": [0.165 + (i // 24) * 0.006 for i in range(168)], "relative_humidity_2m": [84 - (i % 24) for i in range(168)]}}
    start = datetime.strptime(params["start"], "%Y%m%d")
    keys = [(start + timedelta(days=i)).strftime("%Y%m%d") for i in range(90)]
    old = start.year < date.today().year - 1
    return {"properties": {"parameter": {
        "GWETTOP": {k: round(0.66 - i * 0.0028 + (0.04 if old else 0), 3) for i, k in enumerate(keys)},
        "GWETROOT": {k: round(0.7 - i * 0.0022 + (0.03 if old else 0), 3) for i, k in enumerate(keys)},
        "PRECTOTCORR": {k: (round(3 + i % 5, 1) if i % 11 == 0 else 0) for i, k in enumerate(keys)},
        "T2M": {k: round(29 - i * 0.12, 1) for i, k in enumerate(keys)}}}}
