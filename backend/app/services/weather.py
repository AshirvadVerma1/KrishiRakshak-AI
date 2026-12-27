"""Open-Meteo (forecast + modelled soil moisture) and NASA POWER (history). Both are grid estimates, not field sensors."""
from datetime import date, datetime, timedelta, timezone

import httpx
from sqlalchemy import select

from ..models.models import Snapshot, now

GEO = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST = "https://api.open-meteo.com/v1/forecast"
POWER = "https://power.larc.nasa.gov/api/temporal/daily/point"


def http_json(url, params):
    r = httpx.get(url, params=params, timeout=12)
    r.raise_for_status()
    return r.json()


def geocode(place: str):
    res = http_json(GEO, {"name": place, "count": 5, "countryCode": "IN"}).get("results") or []
    return [{"place": x["name"], "district": x.get("admin2"), "state": x.get("admin1"), "lat": x["latitude"], "lon": x["longitude"]} for x in res]


def fetch_forecast(lat, lon):
    d = http_json(FORECAST, {
        "latitude": lat, "longitude": lon, "timezone": "auto", "forecast_days": 7,
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m,precipitation",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max,wind_speed_10m_max",
        "hourly": "soil_moisture_0_to_1cm,soil_moisture_3_to_9cm,relative_humidity_2m",
    })
    hourly = d["hourly"]

    def daily_mean(key, day):
        vals = [v for t, v in zip(hourly["time"], hourly[key]) if t.startswith(day) and v is not None]
        return round(sum(vals) / len(vals), 3) if vals else None

    dd = d["daily"]
    days = [{"date": day, "tmax": dd["temperature_2m_max"][i], "tmin": dd["temperature_2m_min"][i],
             "rain": dd["precipitation_sum"][i] or 0, "rain_prob": dd["precipitation_probability_max"][i],
             "wind_max": dd["wind_speed_10m_max"][i], "humidity": daily_mean("relative_humidity_2m", day),
             "soil_top": daily_mean("soil_moisture_0_to_1cm", day), "soil_root": daily_mean("soil_moisture_3_to_9cm", day)}
            for i, day in enumerate(dd["time"])]
    c = d["current"]
    return {"current": {"time": c["time"], "temp": c["temperature_2m"], "humidity": c["relative_humidity_2m"],
                        "wind": c["wind_speed_10m"], "wind_dir": c["wind_direction_10m"], "rain": c["precipitation"]},
            "days": days, "source": "Open-Meteo forecast (weather model)", "resolution": "about 2-25 km grid, model dependent"}


def fetch_history(lat, lon):
    """Last 90 days, and the same window one year earlier for comparison."""
    out = {"source": "NASA POWER (satellite and reanalysis model)", "resolution": "about 0.5 x 0.625 degree (roughly 50-70 km)", "series": []}
    end = date.today() - timedelta(days=4)
    for label, shift in (("this", 0), ("last", 365)):
        e = end - timedelta(days=shift)
        d = http_json(POWER, {"parameters": "GWETTOP,GWETROOT,PRECTOTCORR,T2M", "community": "AG", "latitude": lat, "longitude": lon,
                              "start": (e - timedelta(days=89)).strftime("%Y%m%d"), "end": e.strftime("%Y%m%d"), "format": "JSON"})
        p = d["properties"]["parameter"]

        def val(k, day):
            v = p[k].get(day)
            return None if v is None or v <= -900 else v

        for i, day in enumerate(sorted(p["T2M"])):
            if label == "this":
                out["series"].append({"date": f"{day[:4]}-{day[4:6]}-{day[6:]}", "soil_top": val("GWETTOP", day),
                                      "soil_root": val("GWETROOT", day), "rain": val("PRECTOTCORR", day), "temp": val("T2M", day)})
            elif i < len(out["series"]):
                out["series"][i].update(soil_root_last=val("GWETROOT", day), rain_last=val("PRECTOTCORR", day))
    return out


def snapshot(db, farm, kind, max_age_hours, refresh=False):
    """Cached data with an honest freshness flag. Returns None when nothing was ever fetched."""
    last = db.scalars(select(Snapshot).where(Snapshot.farm_id == farm.id, Snapshot.kind == kind).order_by(Snapshot.id.desc())).first()
    fresh = last and now() - last.fetched_at < timedelta(hours=max_age_hours)
    error = None
    if (refresh or not fresh) and farm.lat is not None:
        try:
            data = (fetch_forecast if kind == "forecast" else fetch_history)(farm.lat, farm.lon)
            last = Snapshot(farm_id=farm.id, kind=kind, data=data)
            db.add(last)
            db.commit()
        except Exception as exc:  # network or format failure: fall back to the last saved copy
            error = type(exc).__name__
    if not last:
        return None
    age = (now() - last.fetched_at).total_seconds() / 3600
    return {**last.data, "fetched_at": last.fetched_at.isoformat(timespec="seconds") + "Z",
            "age_hours": round(age, 1), "stale": age > max_age_hours, "error": error}
