"""Muat artefak ML sekali dan jalankan prediksi konsisten dengan training."""

from __future__ import annotations

import json
from datetime import date
import math
from pathlib import Path
from typing import Any

from app.config import ROOT_DIR


class PredictorService:
    """Model, metrik, referensi data, dan batas input dari satu training run."""

    def __init__(self, artifact_dir: Path | None = None) -> None:
        self.artifact_dir = artifact_dir or ROOT_DIR / "ml" / "artifacts"
        try:
            self.runtime_model = json.loads((self.artifact_dir / "runtime_model.json").read_text(encoding="utf-8"))
            self.model_name = self.runtime_model["model_name"]
            self.model_version = self.runtime_model["model_version"]
            self.metrics = json.loads((self.artifact_dir / "model_metrics.json").read_text(encoding="utf-8"))
            self.summary = json.loads((self.artifact_dir / "dataset_summary.json").read_text(encoding="utf-8"))
            self.importance = json.loads((self.artifact_dir / "feature_importance.json").read_text(encoding="utf-8"))
            self.eval_data = json.loads((self.artifact_dir / "eval_plot_data.json").read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise RuntimeError("Artefak inference belum tersedia. Jalankan `python -m ml.train` terlebih dahulu.") from exc
        self.rmse = float(self.metrics["selected_metrics"]["rmse"])

    @staticmethod
    def _tree_score(node: dict[str, Any], features: list[float]) -> float:
        while "leaf_value" not in node:
            value = features[node["split_feature"]]
            if math.isnan(value):
                go_left = node["default_left"]
            elif node["decision_type"] == "<=":
                go_left = value <= float(node["threshold"])
            elif node["decision_type"] == "<":
                go_left = value < float(node["threshold"])
            else:
                raise ValueError(f"Operator split LightGBM tidak didukung: {node['decision_type']}")
            node = node["left_child"] if go_left else node["right_child"]
        return float(node["leaf_value"])

    def _model_features(self, values: dict[str, Any], target_date: date) -> list[float]:
        store = str(values["store_id"])
        categories = self.runtime_model["store_categories"]
        features = [float(store == category) for category in categories]
        numeric_values = [
            int(bool(values["holiday_flag"])), values["temperature"], values["fuel_price"],
            values["cpi"], values["unemployment"], target_date.year, target_date.month,
            target_date.isocalendar().week,
        ]
        medians = self.runtime_model["imputer_statistics"]
        means = self.runtime_model["scaler_mean"]
        scales = self.runtime_model["scaler_scale"]
        for index, value in enumerate(numeric_values):
            number = float(value) if value is not None else math.nan
            if math.isnan(number):
                number = medians[index]
            features.append((number - means[index]) / scales[index])
        return features

    def _predict_model(self, features: list[float]) -> float:
        trees = self.runtime_model["trees"]
        prediction = sum(self._tree_score(tree, features) for tree in trees)
        if self.runtime_model["average_output"] and trees:
            prediction /= len(trees)
        return prediction

    def predict(self, values: dict[str, Any]) -> dict[str, Any]:
        target_date = values["week_date"]
        if isinstance(target_date, str):
            target_date = date.fromisoformat(target_date)
        predicted = self._predict_model(self._model_features(values, target_date))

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
