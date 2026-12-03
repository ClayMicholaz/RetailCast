"""Entrypoint FastAPI, lifecycle model, static assets, dan error handler."""

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import ROOT_DIR, settings
from app.database import engine
from app.routers import api, pages
from app.services.predictor import PredictorService


@asynccontextmanager
async def lifespan(application: FastAPI):
    """Muat model dan pastikan konfigurasi database tersedia."""
    if engine is None:
        raise RuntimeError("DATABASE_URL wajib diatur ke koneksi Supabase pada environment.")
    application.state.predictor = PredictorService()
    yield


app = FastAPI(title=settings.app_name, description="Prediksi penjualan mingguan ritel dengan data Walmart.",
              version="1.0.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=ROOT_DIR / "app" / "static"), name="static")
app.state.templates = Jinja2Templates(directory=ROOT_DIR / "app" / "templates")


app.include_router(pages.router)
app.include_router(api.router)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse | HTMLResponse:
    details = [{"field": ".".join(map(str, error["loc"])), "message": error["msg"]} for error in exc.errors()]
    if request.url.path.startswith("/api/"):
        return JSONResponse(status_code=422, content={"error": {"code": "validation_error", "message": "Input tidak valid.", "details": details}})
    return app.state.templates.TemplateResponse(request, "error.html", {
        "title": "Periksa input", "status_code": 422,
        "message": "Ada input halaman yang belum sesuai. Periksa kembali nilai yang dikirim.",
    }, status_code=422)


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse | HTMLResponse:
    if request.url.path.startswith("/api/"):
        return JSONResponse(status_code=exc.status_code, content={"error": {
            "code": "not_found" if exc.status_code == 404 else "request_error",
            "message": str(exc.detail), "details": [],
        }})
    if exc.status_code == 404:
        return app.state.templates.TemplateResponse(request, "404.html", {"title": "Halaman tidak ditemukan"}, status_code=404)
    return app.state.templates.TemplateResponse(request, "error.html", {
        "title": "Terjadi kendala", "status_code": exc.status_code, "message": str(exc.detail),
    }, status_code=exc.status_code)


@app.exception_handler(Exception)
async def unhandled_error(request: Request, exc: Exception) -> JSONResponse | HTMLResponse:
    message = "Terjadi kesalahan pada server. Coba kembali beberapa saat lagi."
    if request.url.path.startswith("/api/"):
        return JSONResponse(status_code=500, content={"error": {"code": "internal_error", "message": message, "details": []}})
    return app.state.templates.TemplateResponse(request, "error.html", {
        "title": "Terjadi kendala", "status_code": 500, "message": message,
    }, status_code=500)
