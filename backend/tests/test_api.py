import io
import os
import tempfile
from datetime import date, timedelta

os.environ.update(DATA_DIR=tempfile.mkdtemp(), DATABASE_URL="", ADMIN_EMAIL="admin@test.in", ADMIN_PASSWORD="admin-password-1")
for k in list(os.environ):
    if k.endswith("ApiKey"):
        del os.environ[k]

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.agents.orchestrator import route
from app.main import app
from app.services import llm, soil, weather
from app.security import auth
from tests.fakes import fake_http_json


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(weather, "http_json", fake_http_json)
    monkeypatch.setattr(llm, "ask", lambda *a, **k: None)
    auth._hits.clear()


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def farmer(client, mobile="9876543210"):
    r = client.post("/api/auth/farmer/register", json={"name": "Ram", "mobile": mobile, "password": "password123"})
    if r.status_code == 409:
        r = client.post("/api/auth/farmer/login", json={"mobile": mobile, "password": "password123"})
    return {"Authorization": "Bearer " + r.json()["token"]}


def admin(client):
    r = client.post("/api/auth/admin/login", json={"email": "admin@test.in", "password": "admin-password-1"})
    return {"Authorization": "Bearer " + r.json()["token"]}


def new_farm(client, h, **extra):
    body = {"name": "North field", "place": "Bihta", "state": "Bihar", "lat": 25.56, "lon": 84.87, "crop": "wheat",
            "sowing_date": (date.today() - timedelta(days=22)).isoformat(), "irrigation_method": "flood", "soil_type": "loam", **extra}
    r = client.post("/api/farmer/farms", json=body, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_logins_and_areas_are_separate(client):
    f, a = farmer(client), admin(client)
    assert client.get("/api/admin/stats", headers=f).status_code == 403
    assert client.get("/api/farmer/farms", headers=a).status_code == 403
    assert client.get("/api/farmer/farms").status_code == 401
    assert client.post("/api/auth/admin/login", json={"email": "9876543210", "password": "password123"}).status_code == 401
    assert client.post("/api/auth/farmer/login", json={"mobile": "admin@test.in", "password": "admin-password-1"}).status_code == 401


def test_farmer_cannot_touch_another_farm(client):
    fid = new_farm(client, farmer(client))
    other = farmer(client, "9123456780")
    assert client.get(f"/api/farmer/farms/{fid}/dashboard", headers=other).status_code == 404
    assert client.delete(f"/api/farmer/farms/{fid}", headers=other).status_code == 404


def test_login_rate_limit(client):
    bad = {"mobile": "9000000000", "password": "nope"}
    codes = [client.post("/api/auth/farmer/login", json=bad).status_code for _ in range(8)]
    assert codes[0] == 401 and codes[-1] == 429


def test_dashboard_weather_soil_risk_alerts(client):
    h = farmer(client)
    fid = new_farm(client, h)
    base = f"/api/farmer/farms/{fid}"
    d = client.get(base + "/dashboard", headers=h).json()
    assert len(d["forecast"]["days"]) == 7 and len(d["history"]["series"]) == 90
    assert d["crop"]["suggested_stage"] == "Crown root initiation" and d["crop"]["water_sensitive"]
    levels = {r["category"]: r["level"] for r in d["risks"]}
    assert set(levels) == {"weather", "water", "plant", "soil", "irrigation", "data"}
    assert levels["soil"] == "unknown" and levels["water"] == "high"
    assert any(a["category"] == "data" for a in d["alerts"])
    assert client.post(base + "/soil", json={"ph": 8.1, "n": 200, "p": 30, "k": 150, "oc": 0.4, "tested_on": date.today().isoformat()}, headers=h).status_code == 201
    client.post(base + "/irrigation", json={"on": date.today().isoformat()}, headers=h)
    d = client.get(base + "/dashboard", headers=h).json()
    status = {r["key"]: r["status"] for r in d["soil_latest"]}
    assert status == {"ph": "watch", "n": "watch", "p": "ok", "k": "ok", "oc": "watch"}
    assert not any(a["category"] == "data" for a in d["alerts"])


def test_weather_failure_is_reported_not_invented(client, monkeypatch):
    def down(*a):
        raise OSError("offline")
    monkeypatch.setattr(weather, "http_json", down)
    h = farmer(client)
    fid = new_farm(client, h, name="Offline field")
    d = client.get(f"/api/farmer/farms/{fid}/dashboard", headers=h).json()
    assert d["forecast"] is None and d["history"] is None
    assert next(r for r in d["risks"] if r["category"] == "weather")["level"] == "unknown"
    assert client.get("/api/farmer/geocode?place=x", headers=h).status_code == 502


def test_routing():
    assert route("Should I irrigate today?") == ["irrigation", "weather"]
    assert route("पत्तियाँ पीली क्यों हैं") == ["plant", "soil"]
    assert route("mandi price of wheat") == ["market"]
    assert set(route("full report")) == {"weather", "soil", "plant", "irrigation", "market"}


def test_ask_works_without_ai_key_in_both_languages(client):
    h = farmer(client)
    fid = new_farm(client, h)
    for lang in ("en", "hi"):
        r = client.post(f"/api/farmer/farms/{fid}/ask", json={"question": "full report", "lang": lang}, headers=h).json()
        assert r["answer"] and r["ai_used"] is False and r["trace"][-1]["agent"] == "Farmer assistant"


def test_soil_text_parser():
    text = "Date of Test: 04/11/2026\npH 7.8\nEC (dS/m) 0.42\nOrganic Carbon (%) 0.38\nAvailable Nitrogen (N) 215 kg/ha\nAvailable Phosphorus (P) 18.5\nAvailable Potassium (K) 192"
    assert soil.parse_text(text) == {"ph": 7.8, "ec": 0.42, "oc": 0.38, "n": 215, "p": 18.5, "k": 192, "tested_on": "2026-11-04"}


def test_pdf_upload_extraction(client):
    from reportlab.pdfgen import canvas
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    for i, line in enumerate(["pH 6.2", "Organic Carbon (%) 0.6", "Nitrogen (N) 300"]):
        c.drawString(50, 800 - i * 20, line)
    c.save()
    h = farmer(client)
    fid = new_farm(client, h)
    r = client.post(f"/api/farmer/farms/{fid}/soil/extract", files={"file": ("r.pdf", buf.getvalue(), "application/pdf")}, headers=h).json()
    assert r["method"] == "pdf-text" and r["values"] == {"ph": 6.2, "oc": 0.6, "n": 300}


def png(img):
    b = io.BytesIO()
    img.save(b, "PNG")
    return b.getvalue()


def test_plant_scan_quality_gate_and_uncertainty(client, monkeypatch):
    h = farmer(client)
    fid = new_farm(client, h)
    url = f"/api/farmer/farms/{fid}/scan"
    dark = client.post(url, files={"file": ("a.png", png(Image.new("RGB", (500, 500), (5, 5, 5))), "image/png")}, headers=h).json()
    assert dark["status"] == "rejected"
    sharp = png(Image.effect_noise((600, 600), 80).convert("RGB"))
    assert client.post(url, files={"file": ("a.png", sharp, "image/png")}, headers=h).json()["status"] == "unavailable"
    monkeypatch.setattr(llm, "ask", lambda *a, **k: '{"is_plant":true,"confidence":"low","conditions":[]}')
    assert client.post(url, files={"file": ("a.png", sharp, "image/png")}, headers=h).json()["status"] == "uncertain"
    monkeypatch.setattr(llm, "ask", lambda *a, **k: '{"is_plant":true,"confidence":"medium","conditions":[{"en":"Leaf rust","hi":"रतुआ"}]}')
    assert client.post(url, files={"file": ("a.png", sharp, "image/png")}, headers=h).json()["status"] == "screened"
    assert client.post(url, files={"file": ("a.png", b"<svg/>", "image/png")}, headers=h).status_code == 415


def test_admin_functions(client):
    a, f = admin(client), farmer(client, "9555555555")
    price = {"commodity": "Wheat", "market": "Bihta", "state": "Bihar", "on": date.today().isoformat(), "min_price": 2400, "max_price": 2600, "modal_price": 2500}
    assert client.post("/api/admin/prices", json=price, headers=a).status_code == 201
    assert client.post("/api/admin/prices", json={**price, "modal_price": 9000}, headers=a).status_code == 422
    csv = "commodity,market,state,on,min_price,max_price,modal_price\nwheat,Patna,Bihar,2026-12-01,2300,2500,2450\nbad,row\n"
    r = client.post("/api/admin/prices/csv", files={"file": ("p.csv", csv, "text/csv")}, headers=a).json()
    assert r == {"added": 1, "failed_lines": [3]}
    assert client.put("/api/admin/thresholds", json={"heat_watch_c": 33}, headers=a).json()["heat_watch_c"] == 33
    assert client.put("/api/admin/thresholds", json={"nope": 1}, headers=a).status_code == 422
    rows = client.get("/api/admin/farmers", headers=a).json()
    target = next(x for x in rows if x["mobile"].endswith("5555"))
    assert target["mobile"] == "******5555"
    client.post(f"/api/admin/farmers/{target['id']}/toggle", headers=a)
    assert client.get("/api/farmer/farms", headers=f).status_code == 401
    assert client.get("/api/admin/stats", headers=a).json()["totals"]["farmers"] >= 2


def test_farmer_can_export_and_delete_data(client):
    h = farmer(client, "9666666666")
    new_farm(client, h)
    assert len(client.get("/api/farmer/export", headers=h).json()["farms"]) == 1
    assert client.delete("/api/farmer/account", headers=h).status_code == 204
    assert client.get("/api/farmer/farms", headers=h).status_code == 401
