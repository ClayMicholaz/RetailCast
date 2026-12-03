"""Model ORM yang selaras dengan database/schema.sql."""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, Index, Integer, Numeric, SmallInteger, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Prediction(Base):
    """Satu hasil prediksi permintaan mingguan."""

    __tablename__ = "predictions"
    __table_args__ = (
        CheckConstraint("store_id BETWEEN 1 AND 45", name="ck_predictions_store_id_range"),
        CheckConstraint("demand_level IN ('Rendah', 'Sedang', 'Tinggi')", name="ck_predictions_demand_level"),
        Index("ix_predictions_created_at", "created_at"),
        Index("ix_predictions_store_id", "store_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    store_id: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    week_date: Mapped[date] = mapped_column(Date, nullable=False)
    holiday_flag: Mapped[bool] = mapped_column(Boolean, nullable=False)
    temperature: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    fuel_price: Mapped[Decimal | None] = mapped_column(Numeric(6, 3))
    cpi: Mapped[Decimal | None] = mapped_column(Numeric(8, 3))
    unemployment: Mapped[Decimal | None] = mapped_column(Numeric(6, 3))
    predicted_sales: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    lower_bound: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    upper_bound: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    store_avg_sales: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    demand_level: Mapped[str] = mapped_column(String(10), nullable=False)
    model_name: Mapped[str | None] = mapped_column(String(50))
    model_version: Mapped[str | None] = mapped_column(String(30))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
