from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator


class Register(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    mobile: str = Field(pattern=r"^[6-9]\d{9}$")
    password: str = Field(min_length=8, max_length=100)


class FarmerLogin(BaseModel):
    mobile: str = Field(max_length=15)
    password: str = Field(max_length=100)


class AdminLogin(BaseModel):
    email: str = Field(max_length=120)
    password: str = Field(max_length=100)


class FarmIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    place: str = Field(min_length=2, max_length=80)
    district: Optional[str] = Field(None, max_length=80)
    state: Optional[str] = Field(None, max_length=80)
    lat: Optional[float] = Field(None, ge=-90, le=90)
    lon: Optional[float] = Field(None, ge=-180, le=180)
    crop: str = Field(min_length=1, max_length=40)
    stage: Optional[str] = Field(None, max_length=60)
    area_acres: Optional[float] = Field(None, gt=0, le=100000)
    sowing_date: Optional[date] = None
    irrigation_method: Optional[str] = Field(None, max_length=40)
    soil_type: Optional[str] = Field(None, max_length=40)

    @field_validator("sowing_date")
    @classmethod
    def not_future(cls, v):
        if v and v > date.today():
            raise ValueError("Sowing date cannot be in the future")
        return v


class SoilIn(BaseModel):
    tested_on: Optional[date] = None
    ph: Optional[float] = Field(None, ge=0, le=14)
    ec: Optional[float] = Field(None, ge=0, le=50)
    oc: Optional[float] = Field(None, ge=0, le=20)
    n: Optional[float] = Field(None, ge=0, le=2000)
    p: Optional[float] = Field(None, ge=0, le=500)
    k: Optional[float] = Field(None, ge=0, le=3000)
    fertilizer_advice: Optional[str] = Field(None, max_length=1000)
    source: Literal["manual", "pdf", "image"] = "manual"

    @field_validator("tested_on")
    @classmethod
    def not_future(cls, v):
        if v and v > date.today():
            raise ValueError("Test date cannot be in the future")
        return v


class IrrigationIn(BaseModel):
    on: date
    method: Optional[str] = Field(None, max_length=40)
    note: Optional[str] = Field(None, max_length=200)


class NoteIn(BaseModel):
    text: str = Field(min_length=2, max_length=500)


class AskIn(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    lang: Literal["en", "hi"] = "en"


class PriceIn(BaseModel):
    commodity: str = Field(min_length=1, max_length=40)
    market: str = Field(min_length=1, max_length=80)
    state: str = Field(min_length=1, max_length=60)
    on: date
    min_price: float = Field(ge=0)
    max_price: float = Field(ge=0)
    modal_price: float = Field(gt=0)
    source: str = Field("Admin entry", max_length=120)
