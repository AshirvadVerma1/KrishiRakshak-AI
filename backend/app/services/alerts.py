from datetime import date, timedelta

from sqlalchemy import select

from ..models.models import Alert, now
from ..utils.text import L


def sync(db, ctx, risks):
    """Rule-based in-app alerts. One per key; resolved when the condition clears."""
    wanted = {}
    by = {r["category"]: r for r in risks}
    w = by["weather"]
    if w["level"] in ("high", "watch"):
        wanted["weather"] = ("weather", L(f"Weather warning: {', '.join(o['en'] for o in w['observations'])}", f"मौसम चेतावनी: {', '.join(o['hi'] for o in w['observations'])}"))
    if by["irrigation"]["level"] == "watch":
        wanted["irrigation"] = ("irrigation", by["irrigation"]["concern"])
    s = ctx["scan"]
    if s and s.status == "screened" and s.created < now() - timedelta(days=5):
        wanted[f"followup-{s.id}"] = ("plant", L("Follow up: check the plants you photographed.", "दोबारा जाँचें: जिन पौधों की फोटो ली थी।"))
    soil = ctx["soil"]
    if soil and soil.tested_on and (date.today() - soil.tested_on).days > 730:
        wanted["soil-old"] = ("soil", L("Your soil report is over 2 years old.", "आपकी मिट्टी रिपोर्ट 2 साल से पुरानी है।"))
    miss = by["data"]["missing"]
    if miss:
        wanted["missing"] = ("data", L("Missing information: " + ", ".join(m["en"] for m in miss), "अधूरी जानकारी: " + ", ".join(m["hi"] for m in miss)))

    fid = ctx["farm"].id
    active = {a.key: a for a in db.scalars(select(Alert).where(Alert.farm_id == fid, Alert.resolved.is_(False))).all()}
    for key, (cat, msg) in wanted.items():
        if key not in active:
            db.add(Alert(farm_id=fid, key=key, category=cat, message=msg))
        elif active[key].message != msg:
            active[key].message = msg
    for key, a in active.items():
        if key not in wanted:
            a.resolved = True
    db.commit()
    return [a.dict() for a in db.scalars(select(Alert).where(Alert.farm_id == fid, Alert.resolved.is_(False)).order_by(Alert.id.desc())).all()]
