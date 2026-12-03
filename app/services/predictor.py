"""Muat artefak ML sekali dan jalankan prediksi konsisten dengan training."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from app.config import ROOT_DIR


class PredictorService:
    """Model, metrik, referensi data, dan batas input dari satu training run."""

    def __init__(self, artifact_dir: Path | None = None) -> None:
        self.artifact_dir = artifact_dir or ROOT_DIR / "ml" / "artifacts"
        try:
            bundle = joblib.load(self.artifact_dir / "sales_model.joblib")
            self.pipeline = bundle["pipeline"]
            self.model_name = bundle["model_name"]
            self.model_version = bundle["model_version"]
            self.metrics = json.loads((self.artifact_dir / "model_metrics.json").read_text(encoding="utf-8"))
            self.summary = json.loads((self.artifact_dir / "dataset_summary.json").read_text(encoding="utf-8"))
            self.importance = json.loads((self.artifact_dir / "feature_importance.json").read_text(encoding="utf-8"))
            self.eval_data = json.loads((self.artifact_dir / "eval_plot_data.json").read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise RuntimeError("Artefak model belum tersedia. Jalankan `python -m ml.train` terlebih dahulu.") from exc
        self.rmse = float(self.metrics["selected_metrics"]["rmse"])

    def predict(self, values: dict[str, Any]) -> dict[str, Any]:
        target_date = values["week_date"]
        if isinstance(target_date, str):
            target_date = date.fromisoformat(target_date)
        input_frame = pd.DataFrame([{
            "Store": str(values["store_id"]), "Holiday_Flag": int(values["holiday_flag"]),
            "Temperature": values["temperature"], "Fuel_Price": values["fuel_price"],
            "CPI": values["cpi"], "Unemployment": values["unemployment"],
            "Year": target_date.year, "Month": target_date.month,
            "WeekOfYear": target_date.isocalendar().week,
        }])
        predicted = float(self.pipeline.predict(input_frame)[0])

        store_reference = self.summary["stores"].get(str(values["store_id"]))
        if store_reference is None:
            raise ValueError("Toko ini tidak ditemukan pada data historis.")
        average = float(store_reference["average_sales"])
        p33, p66 = float(store_reference["percentile_33"]), float(store_reference["percentile_66"])
        demand = "Rendah" if predicted < p33 else "Tinggi" if predicted > p66 else "Sedang"
        delta_percent = ((predicted - average) / average * 100) if average else 0.0
        warnings: list[str] = []
        ranges = self.summary["feature_ranges"]
        for name, key in (("Temperature", "temperature"), ("Fuel_Price", "fuel_price"),
                          ("CPI", "cpi"), ("Unemployment", "unemployment")):
            observed = ranges[name]
            span = max(float(observed["max"]) - float(observed["min"]), 1.0)
            if not float(observed["min"]) <= float(values[key]) <= float(observed["max"]):
                warnings.append(f"{name} berada di luar rentang data historis; hasil dapat kurang andal.")
            if not float(observed["min"]) - span * 0.1 <= float(values[key]) <= float(observed["max"]) + span * 0.1:
                warnings.append(f"{name} jauh di luar rentang latih beserta margin 10%.")
        date_range = ranges["Date"]
        if target_date.isoformat() < date_range["min"] or target_date.isoformat() > date_range["max"]:
            warnings.append("Tanggal berada di luar periode data historis; hasil ekstrapolasi kurang andal.")

        return {
            "predicted_sales": round(predicted, 2), "lower_bound": round(predicted - self.rmse, 2),
            "upper_bound": round(predicted + self.rmse, 2), "store_avg_sales": round(average, 2),
            "demand_level": demand, "difference_percent": round(delta_percent, 2),
            "model_name": self.model_name, "model_version": self.model_version,
            "warnings": warnings, "extrapolation": bool(warnings),
        }

    def latest_for_store(self, store_id: int) -> dict[str, Any] | None:
        return self.summary.get("latest_by_store", {}).get(str(store_id))

    def model_info(self) -> dict[str, Any]:
        return {
            "metrics": self.metrics, "dataset_summary": self.summary,
            "feature_importance": self.importance, "eval_plot_data": self.eval_data,
        }
