from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, Column, Date, DateTime, Float, ForeignKey, Integer, String, Text

from ..database.db import Base


def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Row:
    id = Column(Integer, primary_key=True)

    def dict(self):
        out = {}
        for c in self.__mapper__.column_attrs:
            if c.key == "password_hash":
                continue
            v = getattr(self, c.key)
            if isinstance(v, datetime):
                v = v.isoformat(timespec="seconds") + "Z"
            elif hasattr(v, "isoformat"):
                v = v.isoformat()
            out[c.key] = v
        return out


def farm_fk():
    return Column(Integer, ForeignKey("farms.id", ondelete="CASCADE"), index=True, nullable=False)


class User(Row, Base):
    __tablename__ = "users"
    role = Column(String(10), nullable=False)  # farmer | admin
    login = Column(String(120), unique=True, nullable=False)  # farmer: mobile, admin: email
    name = Column(String(80), nullable=False)
    password_hash = Column(String(200), nullable=False)
    active = Column(Boolean, default=True)
    token_version = Column(Integer, default=0)
    created = Column(DateTime, default=now)


class Farm(Row, Base):
    __tablename__ = "farms"
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    name = Column(String(80), nullable=False)
    place = Column(String(80), nullable=False)
    district = Column(String(80))
    state = Column(String(80))
    lat = Column(Float)
    lon = Column(Float)
    crop = Column(String(40), nullable=False)
    stage = Column(String(60))
    area_acres = Column(Float)
    sowing_date = Column(Date)
    irrigation_method = Column(String(40))
    soil_type = Column(String(40))
    created = Column(DateTime, default=now)


class SoilReport(Row, Base):
    __tablename__ = "soil_reports"
    farm_id = farm_fk()
    tested_on = Column(Date)
    ph = Column(Float)
    ec = Column(Float)
    oc = Column(Float)
    n = Column(Float)
    p = Column(Float)
    k = Column(Float)
    fertilizer_advice = Column(Text)
    source = Column(String(20), default="manual")  # manual | pdf | image
    created = Column(DateTime, default=now)


class Irrigation(Row, Base):
    __tablename__ = "irrigations"
    farm_id = farm_fk()
    on = Column("irrigated_on", Date, nullable=False)
    method = Column(String(40))
    note = Column(String(200))


class Observation(Row, Base):
    __tablename__ = "observations"
    farm_id = farm_fk()
    text = Column(String(500), nullable=False)
    created = Column(DateTime, default=now)


class CropHistory(Row, Base):
    __tablename__ = "crop_history"
    farm_id = farm_fk()
    crop = Column(String(40))
    sowing_date = Column(Date)
    closed = Column(DateTime, default=now)


class PlantScan(Row, Base):
    __tablename__ = "plant_scans"
    farm_id = farm_fk()
    quality = Column(JSON)
    result = Column(JSON)
    status = Column(String(20))  # screened | uncertain | rejected | unavailable
    created = Column(DateTime, default=now)


class Snapshot(Row, Base):
    __tablename__ = "snapshots"
    farm_id = farm_fk()
    kind = Column(String(20))  # forecast | history
    data = Column(JSON)
    fetched_at = Column(DateTime, default=now)


class Report(Row, Base):
    __tablename__ = "reports"
    farm_id = farm_fk()
    question = Column(String(1000))
    data = Column(JSON)
    created = Column(DateTime, default=now)


class Alert(Row, Base):
    __tablename__ = "alerts"
    farm_id = farm_fk()
    key = Column(String(80))
    category = Column(String(30))
    message = Column(JSON)
    read = Column(Boolean, default=False)
    resolved = Column(Boolean, default=False)
    created = Column(DateTime, default=now)


class MarketPrice(Row, Base):
    __tablename__ = "market_prices"
    commodity = Column(String(40), index=True)
    market = Column(String(80))
    state = Column(String(60))
    on = Column("price_date", Date)
    min_price = Column(Float)
    max_price = Column(Float)
    modal_price = Column(Float)
    source = Column(String(120))


class Setting(Base):
    __tablename__ = "settings"
    key = Column(String(40), primary_key=True)
    value = Column(Float)


class Audit(Row, Base):
    __tablename__ = "audit"
    actor = Column(String(120))
    action = Column(String(60))
    detail = Column(String(300))
    at = Column(DateTime, default=now)
