from datetime import date

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import select

from ..agents import orchestrator
from ..config import MAX_UPLOAD
from ..database.db import get_db
from ..models.models import Alert, CropHistory, Farm, Irrigation, Observation, PlantScan, Report, SoilReport
from ..schemas.schemas import AskIn, FarmIn, IrrigationIn, NoteIn, SoilIn
from ..security.auth import rate_limit, require_farmer
from ..services import alerts, plant, risk, soil, weather

router = APIRouter(prefix="/api/farmer", tags=["farmer"])


def own_farm(farm_id: int, user=Depends(require_farmer), db=Depends(get_db)) -> Farm:
    farm = db.get(Farm, farm_id)
    if not farm or farm.user_id != user.id:
        raise HTTPException(404, "Farm not found")
    return farm


def rows(db, model, farm_id, limit=50):
    return [r.dict() for r in db.scalars(select(model).where(model.farm_id == farm_id).order_by(model.id.desc()).limit(limit)).all()]


def read_upload(file: UploadFile, kinds: dict) -> tuple[bytes, str]:
    data = file.file.read(MAX_UPLOAD + 1)
    if len(data) > MAX_UPLOAD:
        raise HTTPException(413, "File is larger than 5 MB")
    # trust the file's first bytes, not the name or the declared type
    mime = next((m for sig, m in kinds.items() if data.startswith(sig)), None)
    if mime == "image/webp" and data[8:12] != b"WEBP":
        mime = None
    if not mime:
        raise HTTPException(415, "Unsupported file type")
    return data, mime


IMAGES = {b"\xff\xd8\xff": "image/jpeg", b"\x89PNG": "image/png", b"RIFF": "image/webp"}


@router.get("/geocode")
def geocode(place: str, user=Depends(require_farmer)):
    rate_limit(f"geo:{user.id}", 30, 60)
    try:
        return weather.geocode(place[:80])
    except Exception:
        raise HTTPException(502, "Location service is not reachable. Enter latitude and longitude yourself.")


@router.get("/farms")
def farms(user=Depends(require_farmer), db=Depends(get_db)):
    return [f.dict() for f in db.scalars(select(Farm).where(Farm.user_id == user.id).order_by(Farm.id)).all()]


@router.post("/farms", status_code=201)
def add_farm(body: FarmIn, user=Depends(require_farmer), db=Depends(get_db)):
    if len(farms(user, db)) >= 20:
        raise HTTPException(400, "Farm limit reached")
    farm = Farm(user_id=user.id, **body.model_dump())
    db.add(farm)
    db.commit()
    return farm.dict()


@router.put("/farms/{farm_id}")
def edit_farm(body: FarmIn, farm=Depends(own_farm), db=Depends(get_db)):
    if farm.crop != body.crop or (farm.sowing_date and farm.sowing_date != body.sowing_date):
        db.add(CropHistory(farm_id=farm.id, crop=farm.crop, sowing_date=farm.sowing_date))
    moved = (farm.lat, farm.lon) != (body.lat, body.lon)
    for k, v in body.model_dump().items():
        setattr(farm, k, v)
    if moved:  # old weather belongs to the old place
        from ..models.models import Snapshot
        db.query(Snapshot).filter(Snapshot.farm_id == farm.id).delete()
    db.commit()
    return farm.dict()


@router.delete("/farms/{farm_id}", status_code=204)
def delete_farm(farm=Depends(own_farm), db=Depends(get_db)):
    db.delete(farm)
    db.commit()


@router.get("/farms/{farm_id}/dashboard")
def dashboard(refresh: bool = False, farm=Depends(own_farm), db=Depends(get_db)):
    if refresh:
        rate_limit(f"refresh:{farm.id}", 6, 300)
    ctx = orchestrator.context(db, farm, refresh)
    t = risk.thresholds(db)
    risks = risk.assess(ctx, t)
    soil_rows = db.scalars(select(SoilReport).where(SoilReport.farm_id == farm.id).order_by(SoilReport.tested_on, SoilReport.id)).all()
    return {
        "farm": farm.dict(), "crop": ctx["crop"], "forecast": ctx["forecast"],
        "history": weather.snapshot(db, farm, "history", 24, refresh),
        "soil_latest": ctx["soil_reading"], "soil_reports": [r.dict() for r in soil_rows],
        "irrigations": rows(db, Irrigation, farm.id), "irrigation_plan": risk.irrigation_plan(ctx, t),
        "scans": rows(db, PlantScan, farm.id, 20), "observations": rows(db, Observation, farm.id, 20),
        "crop_history": rows(db, CropHistory, farm.id), "reports": rows(db, Report, farm.id, 10),
        "risks": risks, "alerts": alerts.sync(db, ctx, risks), "market": orchestrator.market_summary(db, farm.crop),
        "thresholds": t,
    }


@router.post("/farms/{farm_id}/soil/extract")
def soil_extract(file: UploadFile = File(...), farm=Depends(own_farm)):
    rate_limit(f"ocr:{farm.user_id}", 10, 300)
    data, mime = read_upload(file, {b"%PDF": "application/pdf", **IMAGES})
    return soil.extract(data, mime)


@router.post("/farms/{farm_id}/soil", status_code=201)
def add_soil(body: SoilIn, farm=Depends(own_farm), db=Depends(get_db)):
    if all(getattr(body, k) is None for k in soil.FIELDS):
        raise HTTPException(422, "Enter at least one soil value")
    row = SoilReport(farm_id=farm.id, **body.model_dump())
    db.add(row)
    db.commit()
    return row.dict()


@router.post("/farms/{farm_id}/irrigation", status_code=201)
def add_irrigation(body: IrrigationIn, farm=Depends(own_farm), db=Depends(get_db)):
    if body.on > date.today():
        raise HTTPException(422, "Date cannot be in the future")
    row = Irrigation(farm_id=farm.id, **body.model_dump())
    db.add(row)
    db.commit()
    return row.dict()


@router.post("/farms/{farm_id}/observations", status_code=201)
def add_note(body: NoteIn, farm=Depends(own_farm), db=Depends(get_db)):
    row = Observation(farm_id=farm.id, text=body.text)
    db.add(row)
    db.commit()
    return row.dict()


@router.post("/farms/{farm_id}/scan", status_code=201)
def scan(file: UploadFile = File(...), farm=Depends(own_farm), db=Depends(get_db)):
    rate_limit(f"scan:{farm.user_id}", 10, 300)
    data, _ = read_upload(file, IMAGES)
    try:
        info, status, result = plant.screen(data, farm.crop)
    except Exception:
        raise HTTPException(422, "This image could not be read")
    row = PlantScan(farm_id=farm.id, quality=info, result=result, status=status)  # the photo itself is not stored
    db.add(row)
    db.commit()
    return row.dict()


@router.post("/farms/{farm_id}/ask")
def ask(body: AskIn, farm=Depends(own_farm), db=Depends(get_db)):
    rate_limit(f"ask:{farm.user_id}", 15, 60)
    out = orchestrator.run(db, farm, body.question, body.lang)
    db.add(Report(farm_id=farm.id, question=body.question, data={"answer": out["answer"], "lang": body.lang, "routed_to": out["routed_to"], "risk_levels": {r["category"]: r["level"] for r in out["risks"]}}))
    db.commit()
    return out


@router.post("/farms/{farm_id}/alerts/{alert_id}/read")
def read_alert(alert_id: int, farm=Depends(own_farm), db=Depends(get_db)):
    a = db.get(Alert, alert_id)
    if not a or a.farm_id != farm.id:
        raise HTTPException(404, "Alert not found")
    a.read = True
    db.commit()
    return a.dict()


@router.get("/export")
def export(user=Depends(require_farmer), db=Depends(get_db)):
    """Farmer-controlled data: everything stored about this account."""
    out = []
    for f in db.scalars(select(Farm).where(Farm.user_id == user.id)).all():
        out.append({**f.dict(), **{m.__tablename__: rows(db, m, f.id, 1000) for m in (SoilReport, Irrigation, Observation, CropHistory, PlantScan, Report, Alert)}})
    return {"account": user.dict(), "farms": out}


@router.delete("/account", status_code=204)
def delete_account(user=Depends(require_farmer), db=Depends(get_db)):
    db.delete(db.merge(user))
    db.commit()
