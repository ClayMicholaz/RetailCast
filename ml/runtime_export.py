"""Ekspor model LightGBM dan preprocessor ke format inference Python murni."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib


NUMERIC_FEATURES = [
    "Holiday_Flag", "Temperature", "Fuel_Price", "CPI", "Unemployment",
    "Year", "Month", "WeekOfYear",
]


def _portable_tree(node: dict[str, Any]) -> dict[str, Any]:
    """Simpan hanya nilai yang diperlukan untuk menelusuri satu pohon."""
    if "leaf_value" in node:
        return {"leaf_value": float(node["leaf_value"])}
    return {
        "split_feature": int(node["split_feature"]),
        "threshold": node["threshold"],
        "decision_type": node["decision_type"],
        "default_left": bool(node["default_left"]),
        "missing_type": node["missing_type"],
        "left_child": _portable_tree(node["left_child"]),
        "right_child": _portable_tree(node["right_child"]),
    }


def export_runtime_model(bundle: dict[str, Any], output_path: Path) -> None:
    """Ekspor model terpilih tanpa membawa runtime native LightGBM ke Vercel."""
    if bundle.get("model_name") != "LightGBM":
        raise RuntimeError(
            "Ekspor inference portabel saat ini memerlukan model LightGBM terpilih; "
            f"model yang terpilih: {bundle.get('model_name')}."
        )

    pipeline = bundle["pipeline"]
    preprocessor = pipeline.named_steps["preprocessor"]
    model = pipeline.named_steps["model"]
    numeric_pipeline = preprocessor.named_transformers_["numeric"]
    imputer = numeric_pipeline.named_steps["imputer"]
    scaler = numeric_pipeline.named_steps["scaler"]
    store_encoder = preprocessor.named_transformers_["store"]
    booster = model.booster_.dump_model()

    artifact = {
        "format_version": 1,
        "model_name": bundle["model_name"],
        "model_version": bundle["model_version"],
        "store_categories": [str(value) for value in store_encoder.categories_[0]],
        "numeric_features": NUMERIC_FEATURES,
        "imputer_statistics": [float(value) for value in imputer.statistics_],
        "scaler_mean": [float(value) for value in scaler.mean_],
        "scaler_scale": [float(value) for value in scaler.scale_],
        "average_output": bool(booster["average_output"]),
        "trees": [_portable_tree(tree["tree_structure"]) for tree in booster["tree_info"]],
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(artifact, separators=(",", ":")), encoding="utf-8")


def export_saved_model(artifact_dir: Path) -> Path:
    """Konversi ulang model joblib yang sudah ada tanpa menjalankan training."""
    bundle = joblib.load(artifact_dir / "sales_model.joblib")
    output_path = artifact_dir / "runtime_model.json"
    export_runtime_model(bundle, output_path)
    return output_path


if __name__ == "__main__":
    from app.config import ROOT_DIR

    print(export_saved_model(ROOT_DIR / "ml" / "artifacts"))
