"""Soil report extraction and interpretation."""
import base64
import io
import re
from datetime import date, datetime

from pypdf import PdfReader

from ..utils.text import L
from . import llm

FIELDS = ["ph", "ec", "oc", "n", "p", "k"]
LIMITS = {"ph": (0, 14), "ec": (0, 50), "oc": (0, 20), "n": (0, 2000), "p": (0, 500), "k": (0, 3000)}
PATTERNS = {
    "ph": r"\bpH\b",
    "ec": r"(?:\bEC\b|electrical\s+conductivity)",
    "oc": r"(?:organic\s+carbon|\bOC\b)",
    "n": r"(?:available\s+nitrogen|nitrogen\s*\(N\)|\bnitrogen\b)",
    "p": r"(?:available\s+phosphorus|phosphorus\s*\(P\)|\bphosphorus\b)",
    "k": r"(?:available\s+potassium|potassium\s*\(K\)|\bpotassium\b)",
}


def parse_text(text: str) -> dict:
    out = {}
    for key, label in PATTERNS.items():
        # label, optional "(unit)" or symbol, then the first number
        m = re.search(label + r"(?:\s*\([^)\n]{0,20}\))?[^\d\n]{0,25}?(\d+(?:\.\d+)?)", text, re.I)
        if m:
            v = float(m.group(1))
            lo, hi = LIMITS[key]
            if lo <= v <= hi:
                out[key] = v
    m = re.search(r"(?:test(?:ing)?\s*date|date\s*of\s*(?:test|sampl\w+)|sample\s*date)\D{0,10}(\d{1,2}[/-]\d{1,2}[/-]\d{4})", text, re.I)
    if m:
        try:
            out["tested_on"] = datetime.strptime(m.group(1).replace("-", "/"), "%d/%m/%Y").date().isoformat()
        except ValueError:
            pass
    return out


PROMPT = ('Read this Indian soil test report. Reply with JSON only: {"ph":num,"ec":num,"oc":num,"n":num,"p":num,"k":num,'
          '"tested_on":"YYYY-MM-DD","fertilizer_advice":"text printed on the report"}. Use null for anything not clearly printed. Never guess.')


def extract(data: bytes, mime: str) -> dict:
    """Returns values for the farmer to verify; nothing is saved here."""
    if mime == "application/pdf":
        try:
            text = "\n".join((pg.extract_text() or "") for pg in PdfReader(io.BytesIO(data)).pages[:5])
        except Exception:
            return {"values": {}, "method": "none", "note": L("This PDF could not be read. Enter values manually.", "यह PDF पढ़ी नहीं जा सकी। मान खुद भरें।")}
        values = parse_text(text)
        if not values and text.strip():
            values = clean(llm.parse_json(llm.ask(PROMPT, text[:6000])) or {})
        if values:
            return {"values": values, "method": "pdf-text", "note": L("Check every value against your report before saving.", "सेव करने से पहले हर मान रिपोर्ट से मिलाएँ।")}
        return {"values": {}, "method": "none", "note": L("No readable text found. Upload a photo of the report or enter values manually.", "पढ़ने लायक text नहीं मिला। रिपोर्ट की फोटो डालें या मान खुद भरें।")}
    url = f"data:{mime};base64,{base64.b64encode(data).decode()}"
    values = clean(llm.parse_json(llm.ask(PROMPT, "Extract the values.", url)) or {})
    if values:
        return {"values": values, "method": "vision-ai", "note": L("Read by AI. Check every value against your report before saving.", "AI ने पढ़ा है। सेव करने से पहले हर मान मिलाएँ।")}
    return {"values": {}, "method": "none", "note": L("Photo reading needs a cloud AI key. Enter values manually.", "फोटो पढ़ने के लिए cloud AI key चाहिए। मान खुद भरें।")}


def clean(raw: dict) -> dict:
    out = {}
    for k in FIELDS:
        try:
            v = float(raw.get(k))
        except (TypeError, ValueError):
            continue
        if LIMITS[k][0] <= v <= LIMITS[k][1]:
            out[k] = v
    try:
        out["tested_on"] = date.fromisoformat(str(raw.get("tested_on"))).isoformat()
    except ValueError:
        pass
    if isinstance(raw.get("fertilizer_advice"), str):
        out["fertilizer_advice"] = raw["fertilizer_advice"][:1000]
    return out


LEVELS = {"low": L("Low", "कम"), "medium": L("Medium", "मध्यम"), "high": L("High", "अधिक")}


def band(v, low, high):
    return "low" if v < low else "high" if v > high else "medium"


def interpret(report) -> list:
    """Soil Health Card style bands. Reference values: confirm with a local soil lab or KVK."""
    out = []

    def add(key, name, value, unit, status, note, level):
        out.append({"key": key, "name": name, "value": value, "unit": unit, "status": status, "note": note, "level": level})

    if report.ph is not None:
        v = report.ph
        if v < 6.5:
            add("ph", "pH", v, "", "watch", L("Acidic", "अम्लीय"), L("Low", "कम"))
        elif v > 7.5:
            add("ph", "pH", v, "", "watch", L("Alkaline", "क्षारीय"), L("High", "अधिक"))
        else:
            add("ph", "pH", v, "", "ok", L("Near neutral", "लगभग सामान्य"), L("Neutral", "सामान्य"))
    if report.ec is not None:
        bad = report.ec > 1
        add("ec", "EC", report.ec, "dS/m", "watch" if bad else "ok", L("Salinity may affect the crop", "खारापन फसल पर असर कर सकता है") if bad else L("Normal", "सामान्य"), LEVELS["high" if bad else "medium"])
    for key, name, unit, lo, hi in (("oc", "Organic carbon", "%", 0.5, 0.75), ("n", "Nitrogen (N)", "kg/ha", 280, 560), ("p", "Phosphorus (P)", "kg/ha", 10, 25), ("k", "Potassium (K)", "kg/ha", 110, 280)):
        v = getattr(report, key)
        if v is None:
            continue
        b = band(v, lo, hi)
        add(key, name, v, unit, "watch" if b == "low" else "ok", L(f"{b.title()} (reference {lo}-{hi} {unit})", f"{LEVELS[b]['hi']} (संदर्भ {lo}-{hi} {unit})"), LEVELS[b])
    return out
