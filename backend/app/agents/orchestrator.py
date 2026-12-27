"""Plain-Python multi-agent orchestrator. Each agent has one job; only Assistant and Plant Vision use an LLM."""
import json
import re

from sqlalchemy import select

from ..models.models import Irrigation, MarketPrice, Observation, PlantScan, SoilReport
from ..services import llm, risk, soil
from ..services.crops import crop_info
from ..services.weather import snapshot
from ..utils.text import L

ROUTES = {
    "weather": r"\b(weather|rain\w*|heat|cold|wind\w*|forecast|frost)\b|मौसम|बारिश|गर्मी|ठंड|हवा|पाला",
    "soil": r"\b(soil|ph|npk|nitrogen|fertili\w*|urea)\b|मिट्टी|खाद|यूरिया",
    "plant": r"\b(leaf|leaves|disease\w*|yellow\w*|spots?|pests?|insects?)\b|पत्त|रोग|पील|धब्ब|कीड़",
    "irrigation": r"\b(irrigat\w*|water\w*)\b|सिंचाई|पानी",
    "market": r"\b(price\w*|market\w*|mandi|sell\w*|rates?)\b|भाव|मंडी|बेच|दाम",
}


def route(question: str) -> list:
    q = (question or "").lower()
    chosen = [a for a, rx in ROUTES.items() if re.search(rx, q)]
    if not chosen:
        return list(ROUTES)  # general or full-report request
    if "irrigation" in chosen and "weather" not in chosen:
        chosen.append("weather")
    if "plant" in chosen and "soil" not in chosen:
        chosen.append("soil")
    return chosen


def latest(db, model, farm_id, order):
    return db.scalars(select(model).where(model.farm_id == farm_id).order_by(order.desc(), model.id.desc())).first()


def context(db, farm, refresh=False):
    report = latest(db, SoilReport, farm.id, SoilReport.tested_on)
    return {
        "farm": farm, "crop": crop_info(farm),
        "forecast": snapshot(db, farm, "forecast", 3, refresh),
        "soil": report, "soil_reading": soil.interpret(report) if report else [],
        "last_irrigation": latest(db, Irrigation, farm.id, Irrigation.on),
        "scan": latest(db, PlantScan, farm.id, PlantScan.created),
        "observations": db.scalars(select(Observation).where(Observation.farm_id == farm.id).order_by(Observation.id.desc()).limit(5)).all(),
    }


def market_summary(db, crop):
    rows = db.scalars(select(MarketPrice).where(MarketPrice.commodity == crop.lower()).order_by(MarketPrice.on.desc()).limit(100)).all()
    seen = {}
    for r in rows:
        seen.setdefault((r.market, r.state), r)
    return [r.dict() for r in sorted(seen.values(), key=lambda r: -(r.modal_price or 0))]


def run(db, farm, question, lang="en"):
    ctx = context(db, farm)
    t = risk.thresholds(db)
    chosen = route(question)
    trace = []

    def step(name, status, note):
        trace.append({"agent": name, "status": status, "note": note})

    c = ctx["crop"]
    step("Crop", "ok" if c["stage"] else "missing", L(f"{c['crop']}, stage: {c['stage'] or 'unknown'}, {c['das'] if c['das'] is not None else '?'} days after sowing", f"{c['crop']}, अवस्था: {c['stage'] or 'पता नहीं'}, बुवाई के {c['das'] if c['das'] is not None else '?'} दिन"))
    f = risk.facts(ctx)
    if "weather" in chosen:
        step("Weather", "ok" if f else "missing", L(f"3 days: {f['rain3']} mm rain, {f['tmin']}-{f['tmax']}°C", f"3 दिन: {f['rain3']} mm बारिश, {f['tmin']}-{f['tmax']}°C") if f else L("No forecast", "अनुमान नहीं"))
    if "soil" in chosen:
        low = sum(r["status"] == "watch" for r in ctx["soil_reading"])
        step("Soil", "ok" if ctx["soil"] else "missing", L(f"{low} value(s) to review", f"{low} मान पर ध्यान दें") if ctx["soil"] else L("No soil report", "रिपोर्ट नहीं"))
    if "plant" in chosen:
        s = ctx["scan"]
        step("Plant vision", "ok" if s and s.status == "screened" else "missing", L(f"Latest photo: {s.status}", f"नई फोटो: {s.status}") if s else L("No photo screened", "कोई फोटो जाँची नहीं"))
    plan = None
    if "irrigation" in chosen:
        plan = risk.irrigation_plan(ctx, t)
        step("Irrigation", "ok" if plan["notes"] else "missing", plan["notes"][0] if plan["notes"] else L("Not enough data", "जानकारी कम"))
    market = []
    if "market" in chosen:
        market = market_summary(db, farm.crop)
        top = market[0] if market else None
        step("Market", "ok" if top else "missing", L(f"Highest recorded: ₹{top['modal_price']}/quintal at {top['market']} ({top['on']})", f"सबसे ऊँचा दर्ज भाव: ₹{top['modal_price']}/क्विंटल, {top['market']} ({top['on']})") if top else L("No price data for this crop", "इस फसल का भाव उपलब्ध नहीं"))
    risks = risk.assess(ctx, t)
    attention = [r for r in risks if r["level"] in ("high", "watch")]
    step("Farm risk", "alert" if attention else "ok", L(f"{len(attention)} categories need attention", f"{len(attention)} श्रेणियों पर ध्यान दें"))

    lg = "hi" if lang == "hi" else "en"
    facts_for_ai = {"crop": c, "risks": [{"category": r["category"], "level": r["level"], "concern": r["concern"]["en"], "observations": [o["en"] for o in r["observations"]], "missing": [m["en"] for m in r["missing"]]} for r in risks],
                    "market": market[:3], "agents": [{"agent": s["agent"], "note": s["note"]["en"]} for s in trace]}
    facts_for_ai["crop"] = {k: v for k, v in c.items() if k != "stages"}
    answer = llm.ask(
        f"You are KrishiRakshak, an assistant for Indian farmers. Reply in {'Hindi (Devanagari)' if lg == 'hi' else 'simple English'}. "
        "Use only the findings given. Say what may be wrong, why, what to check and what is missing. Never give pesticide or fertilizer doses or water quantities; advise a KVK expert.",
        f"Findings: {json.dumps(facts_for_ai, ensure_ascii=False, default=str)}\nQuestion: {question}")
    ai = bool(answer)
    if not answer:  # deterministic explanation when no AI key works
        lines = [f"• {r['title'][lg]}: {r['concern'][lg]}" for r in (attention or risks[:3])]
        checks = list(dict.fromkeys(x[lg] for r in attention for x in r["checks"]))[:4]
        if "market" in chosen:
            lines.append(f"• {trace[-2]['note'][lg]}")
        answer = "\n".join(lines + ([("अगले कदम:" if lg == "hi" else "Next checks:")] + [f"- {x}" for x in checks] if checks else []))
    step("Farmer assistant", "ok", L("Explained with cloud AI" if ai else "Explained with built-in rules (no AI key)", "cloud AI से समझाया" if ai else "नियमों से समझाया (AI key नहीं)"))
    return {"answer": answer, "ai_used": ai, "routed_to": chosen, "trace": trace, "risks": risks, "irrigation": plan, "market": market[:5]}
