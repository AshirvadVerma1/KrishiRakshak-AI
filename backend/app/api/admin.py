import csv
import io
from collections import Counter

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import ValidationError
from sqlalchemy import func, select

from ..database.db import get_db
from ..models.models import Alert, Audit, Farm, MarketPrice, PlantScan, Report, Setting, SoilReport, User
from ..schemas.schemas import PriceIn
from ..security.auth import require_admin
from ..services import llm, risk

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(require_admin)])


def log(db, admin, action, detail=""):
    db.add(Audit(actor=admin.login, action=action, detail=detail[:300]))


@router.get("/stats")
def stats(db=Depends(get_db)):
    count = lambda m, *w: db.scalar(select(func.count()).select_from(m).where(*w))
    farms = db.scalars(select(Farm)).all()
    return {
        "totals": {"farmers": count(User, User.role == "farmer"), "farms": len(farms), "soil_reports": count(SoilReport),
                   "scans": count(PlantScan), "questions": count(Report), "open_alerts": count(Alert, Alert.resolved.is_(False)),
                   "area_acres": round(sum(f.area_acres or 0 for f in farms), 1)},
        "crops": [{"name": k, "value": v} for k, v in Counter(f.crop for f in farms).most_common(8)],
        "states": [{"name": k, "value": v} for k, v in Counter(f.state or "Unknown" for f in farms).most_common(8)],
        "alerts": [{"name": k, "value": v} for k, v in Counter(a.category for a in db.scalars(select(Alert).where(Alert.resolved.is_(False)))).most_common()],
        "scans": [{"name": k, "value": v} for k, v in Counter(s.status for s in db.scalars(select(PlantScan))).most_common()],
        "ai_providers": llm.configured(),
    }


@router.get("/farmers")
def farmers(db=Depends(get_db)):
    n = dict(db.execute(select(Farm.user_id, func.count()).group_by(Farm.user_id)).all())
    # mobile numbers are masked: admins do not need the full number
    return [{"id": u.id, "name": u.name, "mobile": "******" + u.login[-4:], "active": u.active, "farms": n.get(u.id, 0), "joined": u.created.date().isoformat()}
            for u in db.scalars(select(User).where(User.role == "farmer").order_by(User.id.desc())).all()]


@router.post("/farmers/{user_id}/toggle")
def toggle(user_id: int, admin=Depends(require_admin), db=Depends(get_db)):
    u = db.get(User, user_id)
    if not u or u.role != "farmer":
        raise HTTPException(404, "Farmer not found")
    u.active = not u.active
    u.token_version += 1
    log(db, admin, "farmer_enabled" if u.active else "farmer_disabled", f"id={u.id}")
    db.commit()
    return {"active": u.active}


@router.get("/thresholds")
def get_thresholds(db=Depends(get_db)):
    return {"current": risk.thresholds(db), "defaults": risk.DEFAULTS}


@router.put("/thresholds")
def set_thresholds(body: dict[str, float], admin=Depends(require_admin), db=Depends(get_db)):
    bad = [k for k, v in body.items() if k not in risk.DEFAULTS or not -50 <= v <= 1000]
    if bad:
        raise HTTPException(422, f"Invalid setting: {', '.join(bad)}")
    for k, v in body.items():
        db.merge(Setting(key=k, value=v))
    log(db, admin, "thresholds_updated", ", ".join(f"{k}={v}" for k, v in body.items()))
    db.commit()
    return risk.thresholds(db)


@router.get("/prices")
def prices(db=Depends(get_db)):
    return [p.dict() for p in db.scalars(select(MarketPrice).order_by(MarketPrice.on.desc(), MarketPrice.id.desc()).limit(200)).all()]


def save_price(db, p: PriceIn):
    if not p.min_price <= p.modal_price <= p.max_price:
        raise ValueError("Need min <= modal <= max")
    db.add(MarketPrice(**{**p.model_dump(), "commodity": p.commodity.strip().lower()}))


@router.post("/prices", status_code=201)
def add_price(body: PriceIn, admin=Depends(require_admin), db=Depends(get_db)):
    try:
        save_price(db, body)
    except ValueError as e:
        raise HTTPException(422, str(e))
    log(db, admin, "price_added", f"{body.commodity} {body.market}")
    db.commit()
    return {"ok": True}


@router.post("/prices/csv")
def upload_prices(file: UploadFile = File(...), admin=Depends(require_admin), db=Depends(get_db)):
    """Columns: commodity,market,state,on(YYYY-MM-DD),min_price,max_price,modal_price,source"""
    data = file.file.read(1_000_001)
    if len(data) > 1_000_000:
        raise HTTPException(413, "CSV is larger than 1 MB")
    added, errors = 0, []
    try:
        reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig")))
        for i, row in enumerate(reader, start=2):
            try:
                save_price(db, PriceIn(**{k: v for k, v in row.items() if k and v}))
                added += 1
            except (ValidationError, ValueError, TypeError):
                errors.append(i)
    except (UnicodeDecodeError, csv.Error):
        raise HTTPException(422, "Not a readable UTF-8 CSV")
    log(db, admin, "prices_csv", f"added={added} failed={len(errors)}")
    db.commit()
    return {"added": added, "failed_lines": errors[:50]}


@router.delete("/prices/{price_id}", status_code=204)
def delete_price(price_id: int, admin=Depends(require_admin), db=Depends(get_db)):
    p = db.get(MarketPrice, price_id)
    if p:
        db.delete(p)
        log(db, admin, "price_deleted", f"id={price_id}")
        db.commit()


@router.get("/audit")
def audit(db=Depends(get_db)):
    return [a.dict() for a in db.scalars(select(Audit).order_by(Audit.id.desc()).limit(100)).all()]
