"""Halaman HTML yang dirender oleh Jinja2."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app import crud
from app.config import COURSE_INFO, TEAM_MEMBERS
from app.database import get_db
from app.services.predictor import PredictorService

router = APIRouter(include_in_schema=False)


def get_predictor(request: Request) -> PredictorService:
    return request.app.state.predictor


@router.get("/", response_class=HTMLResponse)
def home(request: Request, predictor: Annotated[PredictorService, Depends(get_predictor)]) -> HTMLResponse:
    return request.app.state.templates.TemplateResponse(request, "home.html", {
        "title": "Demand intelligence", "summary": predictor.summary,
        "metrics": predictor.metrics, "importance": predictor.importance,
    })


@router.get("/predict", response_class=HTMLResponse)
def predict_page(request: Request, predictor: Annotated[PredictorService, Depends(get_predictor)]) -> HTMLResponse:
    return request.app.state.templates.TemplateResponse(request, "predict.html", {
        "title": "Prediksi", "summary": predictor.summary, "metrics": predictor.metrics,
        "stores": sorted(predictor.summary["stores"].keys(), key=int),
    })


@router.get("/history", response_class=HTMLResponse)
def history_page(
    request: Request, db: Annotated[Session, Depends(get_db)],
    predictor: Annotated[PredictorService, Depends(get_predictor)],
    q: str | None = None, store: int | None = None, demand: str | None = None,
    sort: str = "newest", page: int = 1,
) -> HTMLResponse:
    page = max(page, 1)
    if demand not in (None, "Rendah", "Sedang", "Tinggi"):
        demand = None
    rows, total = crud.list_predictions(db, q=q, store_id=store, demand_level=demand,
                                       sort=sort if sort in {"newest", "oldest", "sales"} else "newest",
                                       page=page, per_page=12)
    return request.app.state.templates.TemplateResponse(request, "history.html", {
        "title": "Riwayat", "rows": rows, "total": total, "page": page,
        "pages": max((total + 11) // 12, 1), "summary": crud.history_summary(db),
        "stores": sorted(predictor.summary["stores"].keys(), key=int),
        "chart_data": [{"date": row.week_date.isoformat(), "store": row.store_id,
                        "sales": float(row.predicted_sales), "demand": row.demand_level} for row in rows],
        "filters": {"q": q or "", "store": store or "", "demand": demand or "", "sort": sort},
    })


@router.get("/contact", response_class=HTMLResponse)
def contact_page(request: Request) -> HTMLResponse:
    return request.app.state.templates.TemplateResponse(request, "contact.html", {
        "title": "Tentang tim", "members": TEAM_MEMBERS, "course": COURSE_INFO,
    })
