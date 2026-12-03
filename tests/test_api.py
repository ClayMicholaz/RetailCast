from collections.abc import Generator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from fastapi.staticfiles import StaticFiles
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.config import ROOT_DIR
from app.main import app as web_app
from app.routers import api, pages
from app.services.predictor import PredictorService


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    # Database sementara mengisolasi CRUD test dari PostgreSQL pengembang.
    test_engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(test_engine)
    test_session = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False, class_=Session)

    def override_db() -> Generator[Session, None, None]:
        with test_session() as db:
            yield db

    test_app = FastAPI()
    test_app.state.templates = web_app.state.templates
    test_app.exception_handlers.update(web_app.exception_handlers)
    test_app.mount("/static", StaticFiles(directory=ROOT_DIR / "app" / "static"), name="static")
    test_app.include_router(pages.router)
    test_app.include_router(api.router)
    test_app.dependency_overrides[get_db] = override_db
    test_app.dependency_overrides[api.get_predictor] = lambda: PredictorService()
    test_app.dependency_overrides[pages.get_predictor] = lambda: PredictorService()
    with TestClient(test_app) as test_client:
        yield test_client
    test_app.dependency_overrides.clear()
    Base.metadata.drop_all(test_engine)
    test_engine.dispose()


def test_prediction_create_read_delete(client: TestClient) -> None:
    response = client.post("/api/predictions", json={
        "store_id": 1, "week_date": "2012-10-26", "holiday_flag": False,
        "temperature": 55.0, "fuel_price": 3.0, "cpi": 210.0, "unemployment": 7.0,
    })
    assert response.status_code == 201
    created = response.json()
    assert created["id"]
    assert created["predicted_sales"] > 0

    listed = client.get("/api/predictions")
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert listed.json()["items"][0]["id"] == created["id"]

    fetched = client.get(f"/api/predictions/{created['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["store_id"] == 1

    deleted = client.delete(f"/api/predictions/{created['id']}")
    assert deleted.status_code == 204
    assert client.get(f"/api/predictions/{created['id']}").status_code == 404


def test_api_validation_error_is_structured(client: TestClient) -> None:
    response = client.post("/api/predictions", json={
        "store_id": 0, "week_date": "2012-10-26", "holiday_flag": False,
        "temperature": 55.0, "fuel_price": 3.0, "cpi": 210.0, "unemployment": 7.0,
    })
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_pages_render_with_artifact_and_database(client: TestClient) -> None:
    for path in ("/", "/predict", "/history", "/contact"):
        response = client.get(path)
        assert response.status_code == 200
        assert "RetailCast" in response.text
