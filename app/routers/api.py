"""Endpoint JSON untuk prediksi, riwayat, dan informasi model."""

from __future__ import annotations

import csv
import io
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.schemas import PredictionCreate, PredictionRead
from app.services.predictor import PredictorService

router = APIRouter(prefix="/api", tags=["RetailCast API"])


def get_predictor(request: Request) -> PredictorService:
    """Ambil singleton model yang dibuat pada lifespan aplikasi."""
    return request.app.state.predictor


@router.post("/predictions", status_code=status.HTTP_201_CREATED)
def create_prediction(
    payload: PredictionCreate, db: Annotated[Session, Depends(get_db)],
    predictor: Annotated[PredictorService, Depends(get_predictor)],
) -> dict[str, object]:
    try:
        result = predictor.predict(payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    row = crud.create_prediction(db, payload, result)
    return {**PredictionRead.model_validate(row).model_dump(mode="json"),
            "difference_percent": result["difference_percent"],
            "warnings": result["warnings"], "extrapolation": result["extrapolation"]}


@router.get("/predictions")
def read_predictions(
    db: Annotated[Session, Depends(get_db)],
    q: str | None = None, store_id: int | None = Query(default=None, ge=1, le=45),
    demand_level: str | None = Query(default=None, pattern="^(Rendah|Sedang|Tinggi)$"),
    sort: str = Query(default="newest", pattern="^(newest|oldest|sales)$"),
    page: int = Query(default=1, ge=1), per_page: int = Query(default=12, ge=1, le=100),
) -> dict[str, object]:
    rows, total = crud.list_predictions(db, q=q, store_id=store_id, demand_level=demand_level,
                                        sort=sort, page=page, per_page=per_page)
    return {"items": [PredictionRead.model_validate(row).model_dump(mode="json") for row in rows],
            "total": total, "page": page, "per_page": per_page,
            "pages": (total + per_page - 1) // per_page}


@router.get("/predictions/{prediction_id}")
def read_prediction(prediction_id: int, db: Annotated[Session, Depends(get_db)]) -> dict[str, object]:
    row = crud.get_prediction(db, prediction_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Prediksi tidak ditemukan.")
    return PredictionRead.model_validate(row).model_dump(mode="json")


@router.delete("/predictions/{prediction_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_prediction(prediction_id: int, db: Annotated[Session, Depends(get_db)]) -> Response:
    if not crud.delete_prediction(db, prediction_id):
        raise HTTPException(status_code=404, detail="Prediksi tidak ditemukan.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/model-info")
def model_info(predictor: Annotated[PredictorService, Depends(get_predictor)]) -> dict[str, object]:
    return predictor.model_info()


@router.get("/stores/{store_id}/latest")
def latest_store_values(
    store_id: int, predictor: Annotated[PredictorService, Depends(get_predictor)],
) -> dict[str, object]:
    if not 1 <= store_id <= 45:
        raise HTTPException(status_code=422, detail="Store ID harus antara 1 dan 45.")
    latest = predictor.latest_for_store(store_id)
    if latest is None:
        raise HTTPException(status_code=404, detail="Data historis toko tidak ditemukan.")
    return {"store_id": store_id, **latest}


@router.get("/history/export.csv")
def export_history(db: Annotated[Session, Depends(get_db)]) -> StreamingResponse:
    rows, _ = crud.list_predictions(db, page=1, per_page=100_000, sort="newest")
    stream = io.StringIO()
    columns = ["id", "store_id", "week_date", "holiday_flag", "temperature", "fuel_price", "cpi",
               "unemployment", "predicted_sales", "lower_bound", "upper_bound", "store_avg_sales",
               "demand_level", "model_name", "model_version", "created_at"]
    writer = csv.DictWriter(stream, fieldnames=columns)
    writer.writeheader()
    for row in rows:
        writer.writerow({column: getattr(row, column) for column in columns})
    stream.seek(0)
    return StreamingResponse(iter([stream.getvalue()]), media_type="text/csv",
                             headers={"Content-Disposition": "attachment; filename=retailcast-history.csv"})
