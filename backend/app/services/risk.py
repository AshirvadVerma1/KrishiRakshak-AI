"""Documented rule-based risk engine. Levels: high | watch | ok | unknown. No invented percentages.
Keep docs/risk_rules.md in step with this file."""
from datetime import date

from ..models.models import Setting
from ..utils.text import L

DEFAULTS = {
    "rain_watch_mm": 20, "rain_high_mm": 60, "heat_watch_c": 35, "heat_high_c": 40, "cold_watch_c": 8, "cold_high_c": 4,
    "wind_watch_kmh": 30, "wind_high_kmh": 50, "humidity_watch_pct": 80, "soil_dry_m3": 0.18, "soil_wet_m3": 0.40,
    "irrigation_gap_days": 21, "soil_report_max_months": 24,
}


def thresholds(db) -> dict:
    out = dict(DEFAULTS)
    for s in db.query(Setting).all():
        if s.key in out:
            out[s.key] = s.value
    return out


def item(category, title, level, concern, observations=(), sources=(), missing=(), checks=(), uncertainty=None):
    return {"category": category, "title": title, "level": level, "concern": concern, "observations": list(observations),
            "sources": list(sources), "missing": list(missing), "checks": list(checks),
            "uncertainty": uncertainty or L("Low-resolution estimate; confirm in the field.", "यह मोटा अनुमान है; खेत में जाँचें।")}


def worst(levels):
    for lv in ("high", "watch", "ok"):
        if lv in levels:
            return lv
    return "unknown"


def facts(ctx):
    """Derived numbers shared by the risk and irrigation rules."""
    w = ctx["forecast"]
    if not w:
        return {}
    d3 = w["days"][:3]
    return {"rain3": round(sum(d["rain"] for d in d3), 1), "tmax": max(d["tmax"] for d in d3), "tmin": min(d["tmin"] for d in d3),
            "wind": max(d["wind_max"] for d in d3), "hum": d3[0]["humidity"], "moist": d3[0]["soil_root"]}


def weather_risk(ctx, t, f):
    title = L("Weather risk", "मौसम जोखिम")
    if not f:
        return item("weather", title, "unknown", L("No forecast available.", "मौसम का अनुमान उपलब्ध नहीं।"), missing=[L("Weather forecast", "मौसम अनुमान")],
                    checks=[L("Check the farm location, then refresh.", "खेत की location जाँचकर refresh करें।")])
    levels, obs, checks = ["ok"], [], []
    for val, watch, high, below, text, check in (
        (f["rain3"], "rain_watch_mm", "rain_high_mm", False, L(f"{f['rain3']} mm rain in 3 days", f"3 दिन में {f['rain3']} mm बारिश"), L("Check field drainage.", "खेत की जल निकासी जाँचें।")),
        (f["tmax"], "heat_watch_c", "heat_high_c", False, L(f"Maximum {f['tmax']}°C", f"अधिकतम {f['tmax']}°C"), L("Watch for wilting in the afternoon.", "दोपहर में मुरझाना देखें।")),
        (f["tmin"], "cold_watch_c", "cold_high_c", True, L(f"Minimum {f['tmin']}°C", f"न्यूनतम {f['tmin']}°C"), L("Check for cold or frost damage in the morning.", "सुबह पाले का नुकसान जाँचें।")),
        (f["wind"], "wind_watch_kmh", "wind_high_kmh", False, L(f"Wind up to {f['wind']} km/h", f"हवा {f['wind']} km/h तक"), L("Avoid spraying in strong wind.", "तेज़ हवा में छिड़काव न करें।")),
    ):
        hit = (lambda lim: val <= lim) if below else (lambda lim: val >= lim)
        lv = "high" if hit(t[high]) else "watch" if hit(t[watch]) else None
        if lv:
            levels.append(lv)
            obs.append(text)
            checks.append(check)
    concern = L("Weather needs attention in the next 3 days.", "अगले 3 दिन मौसम पर ध्यान दें।") if obs else L("No weather threshold crossed in the next 3 days.", "अगले 3 दिन कोई मौसम सीमा पार नहीं।")
    return item("weather", title, worst(levels), concern, obs, [ctx["forecast"]["source"]], checks=checks)


def water_risk(ctx, t, f):
    title = L("Water risk", "पानी जोखिम")
    if not f or f.get("moist") is None:
        return item("water", title, "unknown", L("No soil moisture estimate.", "मिट्टी की नमी का अनुमान नहीं।"), missing=[L("Soil moisture estimate", "नमी अनुमान")],
                    checks=[L("Check moisture by hand at root depth.", "जड़ की गहराई पर हाथ से नमी जाँचें।")])
    m, sensitive = f["moist"], ctx["crop"]["water_sensitive"]
    obs = [L(f"Modelled soil moisture {m} m³/m³ (3-9 cm)", f"अनुमानित मिट्टी नमी {m} m³/m³ (3-9 cm)")]
    level, concern = "ok", L("Moisture estimate is in the normal range.", "नमी का अनुमान सामान्य सीमा में है।")
    if m < t["soil_dry_m3"]:
        level, concern = ("high" if sensitive and f["rain3"] < 5 else "watch"), L("Possible moisture stress.", "पानी की कमी हो सकती है।")
    elif m > t["soil_wet_m3"] or f["rain3"] >= t["rain_high_mm"]:
        level, concern = "watch", L("Possible excess water.", "पानी ज़्यादा हो सकता है।")
    if sensitive:
        obs.append(L(f"{ctx['crop']['stage']} is a water-sensitive stage", f"{ctx['crop']['stage']} अवस्था में पानी ज़रूरी है"))
    return item("water", title, level, concern, obs, [ctx["forecast"]["source"]], checks=[L("Dig to root depth and feel the soil.", "जड़ तक खोदकर मिट्टी छूकर देखें।")])


def plant_risk(ctx, t, f):
    title = L("Plant health risk", "पौध स्वास्थ्य जोखिम")
    scan, obs, levels, checks, src = ctx["scan"], [], [], [], []
    if scan and scan.status == "screened":
        names = ", ".join(c.get("en", "?") for c in scan.result["conditions"])
        hi = ", ".join(c.get("hi", c.get("en", "?")) for c in scan.result["conditions"])
        levels.append("watch")
        obs.append(L(f"Photo screening suggests: {names} ({scan.result['confidence']} confidence)", f"फोटो जाँच का अनुमान: {hi}"))
        checks.append(L("Show affected plants to a KVK expert before treating.", "इलाज से पहले KVK विशेषज्ञ को पौधे दिखाएँ।"))
        src.append("Plant photo screening (cloud AI)")
    if f and f.get("hum") is not None and f["hum"] >= t["humidity_watch_pct"]:
        levels.append("watch")
        obs.append(L(f"High humidity {round(f['hum'])}% favours some diseases", f"ज़्यादा नमी {round(f['hum'])}% से कुछ रोग बढ़ते हैं"))
        checks.append(L("Inspect lower leaves for spots.", "नीचे की पत्तियों पर धब्बे देखें।"))
        src.append(ctx["forecast"]["source"])
    for o in ctx["observations"][:3]:
        obs.append(L(f"You noted: {o.text}", f"आपने लिखा: {o.text}"))
    missing = [] if scan and scan.status == "screened" else [L("Usable leaf photo screening", "पत्ती की साफ़ फोटो जाँच")]
    level = worst(levels) if levels else "unknown"
    concern = L("Possible disease-related concern.", "रोग से जुड़ी चिंता हो सकती है।") if levels else L("Not enough information to judge plant health.", "पौधे की सेहत बताने के लिए जानकारी कम है।")
    return item("plant", title, level, concern, obs, src, missing, checks or [L("Upload a clear leaf photo.", "पत्ती की साफ़ फोटो डालें।")],
                L("Screening is preliminary and can be wrong.", "जाँच शुरुआती है और गलत हो सकती है।"))


def soil_risk(ctx, t, f):
    title = L("Soil risk", "मिट्टी जोखिम")
    if not ctx["soil"]:
        return item("soil", title, "unknown", L("No soil report added.", "मिट्टी की रिपोर्ट नहीं जोड़ी गई।"), missing=[L("Soil test report", "मिट्टी जाँच रिपोर्ट")],
                    checks=[L("Get a Soil Health Card test.", "Soil Health Card जाँच कराएँ।")])
    low = [r for r in ctx["soil_reading"] if r["status"] == "watch"]
    absent = [k.upper() for k in ("ph", "n", "p", "k", "oc") if getattr(ctx["soil"], k) is None]
    return item("soil", title, "watch" if low else ("unknown" if len(absent) == 5 else "ok"),
                L("Some soil values are outside the reference band.", "कुछ मान संदर्भ सीमा से बाहर हैं।") if low else L("Recorded values are within reference bands.", "दर्ज मान संदर्भ सीमा में हैं।"),
                [L(f"{r['name']}: {r['value']} {r['unit']} - {r['note']['en']}", f"{r['name']}: {r['value']} {r['unit']} - {r['note']['hi']}") for r in low],
                [f"Soil report ({ctx['soil'].source})"], [L(x, x) for x in absent],
                [L("Ask KVK for a crop-wise nutrient plan.", "फसल के हिसाब से खाद योजना KVK से लें।")],
                L("Lab values describe the soil on the test date, not today.", "लैब के मान जाँच के दिन के हैं, आज के नहीं।"))


def irrigation_risk(ctx, t, f):
    title = L("Irrigation risk", "सिंचाई जोखिम")
    last = ctx["last_irrigation"]
    missing = [] if last else [L("Last irrigation date", "आखिरी सिंचाई की तारीख")]
    if not f:
        missing.append(L("Weather forecast", "मौसम अनुमान"))
        return item("irrigation", title, "unknown", L("Cannot assess without a forecast.", "मौसम अनुमान के बिना आकलन नहीं।"), missing=missing)
    obs, level, concern = [], "ok", L("No conflict found between weather and irrigation.", "मौसम और सिंचाई में कोई टकराव नहीं।")
    if f["rain3"] >= t["rain_watch_mm"]:
        level, concern = "watch", L("Rain is forecast: irrigating now may add excess water.", "बारिश का अनुमान है: अभी सिंचाई से पानी ज़्यादा हो सकता है।")
        obs.append(L(f"{f['rain3']} mm forecast in 3 days", f"3 दिन में {f['rain3']} mm अनुमान"))
    if last:
        gap = (date.today() - last.on).days
        obs.append(L(f"Last irrigation {gap} days ago", f"आखिरी सिंचाई {gap} दिन पहले"))
        if gap >= t["irrigation_gap_days"] and f["rain3"] < t["rain_watch_mm"]:
            level, concern = "watch", L("A long gap since irrigation: check field moisture.", "सिंचाई को काफ़ी दिन हुए: खेत की नमी जाँचें।")
    elif level == "ok":
        level, concern = "unknown", L("Add your last irrigation date.", "आखिरी सिंचाई की तारीख जोड़ें।")
    return item("irrigation", title, level, concern, obs, [ctx["forecast"]["source"], "Your irrigation log"], missing,
                [L("Check soil moisture before irrigating.", "सिंचाई से पहले नमी जाँचें।")])


def data_risk(ctx, t, f):
    title = L("Data reliability risk", "डेटा भरोसा जोखिम")
    obs, missing, level = [], [], "ok"
    w, soil = ctx["forecast"], ctx["soil"]
    if not w:
        missing.append(L("Weather forecast", "मौसम अनुमान"))
    elif w["stale"]:
        obs.append(L(f"Weather data is {w['age_hours']} hours old", f"मौसम डेटा {w['age_hours']} घंटे पुराना है"))
    if not soil:
        missing.append(L("Soil report", "मिट्टी रिपोर्ट"))
    elif not soil.tested_on:
        missing.append(L("Soil test date", "मिट्टी जाँच की तारीख"))
    else:
        months = (date.today() - soil.tested_on).days // 30
        if months > t["soil_report_max_months"]:
            obs.append(L(f"Soil report is {months} months old", f"मिट्टी रिपोर्ट {months} महीने पुरानी है"))
    for ok, name in ((ctx["farm"].sowing_date, L("Sowing date", "बुवाई तारीख")), (ctx["last_irrigation"], L("Last irrigation date", "आखिरी सिंचाई"))):
        if not ok:
            missing.append(name)
    if obs or missing:
        level = "high" if len(missing) >= 3 else "watch"
    concern = L("Some inputs are missing or old.", "कुछ जानकारी अधूरी या पुरानी है।") if level != "ok" else L("Key inputs are present and recent.", "मुख्य जानकारी पूरी और ताज़ा है।")
    return item("data", title, level, concern, obs, ["Farm records"], missing, [L("Fill the missing fields.", "अधूरी जानकारी भरें।")] if level != "ok" else [],
                L("This rates the inputs, not the farm.", "यह जानकारी की गुणवत्ता बताता है, खेत की नहीं।"))


def assess(ctx, t):
    f = facts(ctx)
    return [fn(ctx, t, f) for fn in (weather_risk, water_risk, plant_risk, soil_risk, irrigation_risk, data_risk)]


def irrigation_plan(ctx, t):
    """Planning insights only. Deliberately no water quantity or duration."""
    f, last, crop = facts(ctx), ctx["last_irrigation"], ctx["crop"]
    notes, missing = [], []
    if not f:
        missing.append(L("Weather forecast", "मौसम अनुमान"))
    if not last:
        missing.append(L("Last irrigation date", "आखिरी सिंचाई"))
    if not crop["stage"]:
        missing.append(L("Growth stage or sowing date", "अवस्था या बुवाई तारीख"))
    if not ctx["farm"].irrigation_method:
        missing.append(L("Irrigation method", "सिंचाई का तरीका"))
    if not ctx["farm"].soil_type:
        missing.append(L("Soil type", "मिट्टी का प्रकार"))
    if f:
        if f["rain3"] >= t["rain_watch_mm"]:
            notes.append(L("Rain is likely: consider waiting and recheck the forecast.", "बारिश संभव है: रुकने पर विचार करें, अनुमान फिर देखें।"))
        elif f.get("moist") is not None and f["moist"] < t["soil_dry_m3"]:
            notes.append(L("Soil looks dry in the model: check the field soon.", "मॉडल में मिट्टी सूखी लग रही है: जल्द खेत जाँचें।"))
        else:
            notes.append(L("No urgent signal: decide after a field check.", "कोई तुरंत संकेत नहीं: खेत देखकर तय करें।"))
    if crop["water_sensitive"]:
        notes.append(L(f"{crop['stage']} is sensitive to water stress.", f"{crop['stage']} अवस्था पानी की कमी से जल्दी प्रभावित होती है।"))
    soil_type = (ctx["farm"].soil_type or "").lower()
    if soil_type == "sandy":
        notes.append(L("Sandy soil dries fast: check more often.", "रेतीली मिट्टी जल्दी सूखती है: बार-बार जाँचें।"))
    if soil_type == "clay":
        notes.append(L("Clay soil holds water: watch for waterlogging.", "चिकनी मिट्टी पानी रोकती है: जलभराव देखें।"))
    return {"notes": notes, "missing": missing}
