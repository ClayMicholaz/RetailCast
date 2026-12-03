"""Operasi baca/tulis prediksi melalui ORM."""

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models import Prediction
from app.schemas import PredictionCreate


def create_prediction(db: Session, payload: PredictionCreate, result: dict[str, object]) -> Prediction:
    """Simpan input, hasil, dan versi model dalam satu transaksi."""
    row = Prediction(
        **payload.model_dump(),
        predicted_sales=result["predicted_sales"], lower_bound=result["lower_bound"],
        upper_bound=result["upper_bound"], store_avg_sales=result["store_avg_sales"],
        demand_level=result["demand_level"], model_name=result["model_name"],
        model_version=result["model_version"],
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def get_prediction(db: Session, prediction_id: int) -> Prediction | None:
    return db.get(Prediction, prediction_id)


def delete_prediction(db: Session, prediction_id: int) -> bool:
    row = get_prediction(db, prediction_id)
    if row is None:
        return False
    db.delete(row)
    db.commit()
    return True


def list_predictions(
    db: Session, *, q: str | None = None, store_id: int | None = None,
    demand_level: str | None = None, sort: str = "newest", page: int = 1, per_page: int = 12,
) -> tuple[list[Prediction], int]:
    statement = select(Prediction)
    count_statement = select(func.count()).select_from(Prediction)
    if q:
        try:
            query_id = int(q)
        except ValueError:
            query_id = -1
        condition = or_(Prediction.demand_level.ilike(f"%{q}%"), Prediction.model_name.ilike(f"%{q}%"))
        if query_id >= 0:
            condition = or_(condition, Prediction.id == query_id, Prediction.store_id == query_id)
        statement, count_statement = statement.where(condition), count_statement.where(condition)
    if store_id is not None:
        statement, count_statement = statement.where(Prediction.store_id == store_id), count_statement.where(Prediction.store_id == store_id)
    if demand_level:
        statement, count_statement = statement.where(Prediction.demand_level == demand_level), count_statement.where(Prediction.demand_level == demand_level)
    ordering = Prediction.predicted_sales.desc() if sort == "sales" else Prediction.week_date.asc() if sort == "oldest" else Prediction.created_at.desc()
    total = int(db.scalar(count_statement) or 0)
    rows = list(db.scalars(statement.order_by(ordering, Prediction.id.desc()).offset((page - 1) * per_page).limit(per_page)))
    return rows, total


def history_summary(db: Session) -> dict[str, object]:
    """Hitung kartu ringkasan dari isi tabel yang sesungguhnya."""
    row = db.execute(select(
        func.count(Prediction.id), func.avg(Prediction.predicted_sales),
        func.max(Prediction.predicted_sales),
    )).one()
    distribution = {level: int(db.scalar(select(func.count()).where(Prediction.demand_level == level)) or 0)
                    for level in ("Rendah", "Sedang", "Tinggi")}
    return {"total": int(row[0] or 0), "average": float(row[1] or 0), "highest": float(row[2] or 0), "distribution": distribution}
