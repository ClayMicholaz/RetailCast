"""Validasi input dan output HTTP."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class PredictionCreate(BaseModel):
    """Input prediksi; nilai di luar rentang latih menghasilkan warning."""

    model_config = ConfigDict(extra="forbid")

    store_id: int = Field(ge=1, le=45)
    week_date: date
    holiday_flag: bool
    temperature: float = Field(ge=-100, le=160)
    fuel_price: float = Field(ge=0, le=100)
    cpi: float = Field(ge=0, le=1000)
    unemployment: float = Field(ge=0, le=100)


class PredictionRead(BaseModel):
    """Representasi prediksi yang tersimpan."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    store_id: int
    week_date: date
    holiday_flag: bool
    temperature: float | None
    fuel_price: float | None
    cpi: float | None
    unemployment: float | None
    predicted_sales: float
    lower_bound: float | None
    upper_bound: float | None
    store_avg_sales: float | None
    demand_level: Literal["Rendah", "Sedang", "Tinggi"]
    model_name: str | None
    model_version: str | None
    created_at: datetime
