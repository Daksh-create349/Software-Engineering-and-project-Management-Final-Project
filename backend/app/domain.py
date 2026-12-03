"""Shared demo policy. Units are completed years and whole rupees."""
import os
from datetime import date, timedelta
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from typing import Annotated

MIN_RESIDENCE = int(os.getenv("CERTISEVA_MIN_RESIDENCE", "5"))
MAX_RESIDENCE = 120
MAX_INCOME = 999999999
MAX_UPLOAD = 5 * 1024 * 1024
FEE = int(os.getenv("CERTISEVA_DEMO_FEE", "30"))
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=160)]
TYPES = ("domicile", "income")

class Details(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["domicile", "income"]
    name: Text
    address: Text
    village: Text
    residence: int | None = Field(None, ge=0, le=MAX_RESIDENCE, strict=True)
    income: int | None = Field(None, ge=0, le=MAX_INCOME, strict=True)
    self_employed: bool = False
    declaration: bool = False
    consent: bool = False

def required_documents(data):
    extra = ["residence"] if data["kind"] == "domicile" else ["income"]
    if data["kind"] == "income" and data.get("self_employed"):
        extra.append("declaration")
    return ["identity", "address", *extra]

def eligible(data):
    if data["kind"] == "domicile":
        value = data.get("residence")
        return value is not None and value >= MIN_RESIDENCE
    return data.get("income") is not None

def upload_format(data):
    if data.startswith(b"%PDF-") and b"%%EOF" in data[-1024:]:
        return "application/pdf", "pdf"
    if data.startswith(b"\x89PNG\r\n\x1a\n") and data.endswith(b"IEND\xaeB\x60\x82"):
        return "image/png", "png"
    if data.startswith(b"\xff\xd8\xff") and data.endswith(b"\xff\xd9"):
        return "image/jpeg", "jpg"
    return None

def working_days(start, end):
    holidays = {date.fromisoformat(v) for v in os.getenv("CERTISEVA_HOLIDAYS", "").split(",") if v}
    current = date.fromisoformat(start[:10])
    last = date.fromisoformat(end[:10])
    elapsed = 0
    while current < last:
        current += timedelta(days=1)
        elapsed += current.weekday() < 5 and current not in holidays
    return elapsed

