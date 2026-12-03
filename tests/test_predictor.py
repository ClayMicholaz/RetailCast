from datetime import date

import pytest
from pydantic import ValidationError

from app.schemas import PredictionCreate
from app.services.predictor import PredictorService


@pytest.fixture(scope="module")
def predictor() -> PredictorService:
    return PredictorService()


def test_predictor_returns_sales_and_interval(predictor: PredictorService) -> None:
    result = predictor.predict({
        "store_id": 1, "week_date": date.fromisoformat(predictor.summary["date_range"][1]),
        "holiday_flag": False, "temperature": 55.0, "fuel_price": 3.0,
        "cpi": 210.0, "unemployment": 7.0,
    })
    assert result["predicted_sales"] > 0
    assert result["lower_bound"] < result["predicted_sales"] < result["upper_bound"]
    assert result["demand_level"] in {"Rendah", "Sedang", "Tinggi"}
    assert result["store_avg_sales"] > 0


def test_predictor_flags_extrapolated_dates(predictor: PredictorService) -> None:
    result = predictor.predict({
        "store_id": 1, "week_date": date(2035, 1, 5), "holiday_flag": False,
        "temperature": 55.0, "fuel_price": 3.0, "cpi": 210.0, "unemployment": 7.0,
    })
    assert result["extrapolation"] is True
    assert any("ekstrapolasi" in warning.lower() for warning in result["warnings"])


def test_input_rejects_store_outside_supported_ids() -> None:
    with pytest.raises(ValidationError):
        PredictionCreate(
            store_id=46, week_date="2012-10-26", holiday_flag=False,
            temperature=55, fuel_price=3, cpi=210, unemployment=7,
        )
