"""Latih dan evaluasi model penjualan secara kronologis."""

from __future__ import annotations

import json
import warnings
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import RandomizedSearchCV, TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ml.runtime_export import export_runtime_model

ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "data" / "Walmart_Sales.csv"
ARTIFACT_DIR = ROOT / "ml" / "artifacts"
TARGET = "Weekly_Sales"
CATEGORICAL = ["Store"]
NUMERIC = [
    "Holiday_Flag", "Temperature", "Fuel_Price", "CPI", "Unemployment",
    "Year", "Month", "WeekOfYear",
]
FEATURES = CATEGORICAL + NUMERIC
REQUIRED = ["Store", "Date", TARGET, "Holiday_Flag", "Temperature", "Fuel_Price", "CPI", "Unemployment"]


def _write_json(path: Path, value: Any) -> None:
    """Tulis JSON dengan angka numpy dan tanggal yang dapat dibaca."""
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, default=str, allow_nan=False), encoding="utf-8")


def _feature_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """Bentuk fitur kalender tanpa memakai nilai target masa depan."""
    base_features = CATEGORICAL + [name for name in NUMERIC if name not in {"Year", "Month", "WeekOfYear"}]
    result = frame[base_features].copy()
    result["Year"] = frame["Date"].dt.year.to_numpy()
    result["Month"] = frame["Date"].dt.month.to_numpy()
    result["WeekOfYear"] = frame["Date"].dt.isocalendar().week.astype(int).to_numpy()
    result["Store"] = result["Store"].astype(str)
    return result


def _preprocessor() -> ColumnTransformer:
    numeric_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])
    return ColumnTransformer([
        ("store", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
        ("numeric", numeric_pipe, NUMERIC),
    ], remainder="drop")


def _time_series_folds(dates: pd.Series, folds: int = 3) -> list[tuple[np.ndarray, np.ndarray]]:
    """Bagi cross-validation berdasarkan minggu agar satu minggu tak terbelah."""
    unique_dates = np.array(sorted(pd.to_datetime(dates).unique()))
    splitter = TimeSeriesSplit(n_splits=folds)
    result: list[tuple[np.ndarray, np.ndarray]] = []
    date_array = pd.to_datetime(dates).to_numpy()
    for train_weeks, valid_weeks in splitter.split(unique_dates):
        train_dates = unique_dates[train_weeks]
        valid_dates = unique_dates[valid_weeks]
        train_idx = np.flatnonzero(np.isin(date_array, train_dates))
        valid_idx = np.flatnonzero(np.isin(date_array, valid_dates))
        if len(train_idx) and len(valid_idx):
            result.append((train_idx, valid_idx))
    return result


def _model_candidates() -> dict[str, tuple[Any, dict[str, list[Any]] | None]]:
    """Siapkan empat kandidat; dependensi boosting dipasang melalui requirements."""
    try:
        from xgboost import XGBRegressor
        from lightgbm import LGBMRegressor
    except ImportError as exc:
        raise RuntimeError("Paket xgboost dan lightgbm wajib terpasang. Jalankan: pip install -r requirements-dev.txt") from exc

    return {
        "Linear Regression": (LinearRegression(), None),
        "Random Forest": (RandomForestRegressor(random_state=42, n_jobs=-1), {
            "model__n_estimators": [100, 180, 260],
            "model__max_depth": [None, 10, 18, 26],
            "model__min_samples_leaf": [1, 2, 4],
            "model__max_features": [0.7, 1.0],
        }),
        "XGBoost": (XGBRegressor(random_state=42, n_jobs=1, objective="reg:squarederror", verbosity=0), {
            "model__n_estimators": [100, 180, 260],
            "model__max_depth": [3, 4, 6],
            "model__learning_rate": [0.025, 0.05, 0.08],
            "model__subsample": [0.8, 1.0],
            "model__colsample_bytree": [0.8, 1.0],
        }),
        "LightGBM": (LGBMRegressor(random_state=42, n_jobs=1, verbosity=-1), {
            "model__n_estimators": [100, 180, 260],
            "model__num_leaves": [15, 31, 47],
            "model__learning_rate": [0.025, 0.05, 0.08],
            "model__max_depth": [-1, 8, 14],
            "model__subsample": [0.8, 1.0],
            "model__colsample_bytree": [0.8, 1.0],
        }),
    }


def _describe_columns(frame: pd.DataFrame) -> dict[str, dict[str, float | str | None]]:
    descriptions: dict[str, dict[str, float | str | None]] = {}
    for column in frame.columns:
        values = frame[column]
        if pd.api.types.is_numeric_dtype(values):
            descriptions[column] = {
                "min": float(values.min()), "max": float(values.max()),
                "mean": float(values.mean()), "std": float(values.std()),
            }
        else:
            descriptions[column] = {"min": str(values.min()), "max": str(values.max()), "mean": None, "std": None}
    return descriptions


def _outlier_report(frame: pd.DataFrame) -> dict[str, dict[str, float | int]]:
    report: dict[str, dict[str, float | int]] = {}
    for column in [name for name in REQUIRED if pd.api.types.is_numeric_dtype(frame[name])]:
        q1, q3 = frame[column].quantile([0.25, 0.75])
        spread = q3 - q1
        lower, upper = q1 - 1.5 * spread, q3 + 1.5 * spread
        report[column] = {
            "count": int(((frame[column] < lower) | (frame[column] > upper)).sum()),
            "lower_fence": float(lower), "upper_fence": float(upper),
        }
    return report


def _score(actual: np.ndarray, predicted: np.ndarray) -> dict[str, float]:
    denominator = np.maximum(np.abs(actual), np.finfo(float).eps)
    return {
        "mae": float(mean_absolute_error(actual, predicted)),
        "rmse": float(np.sqrt(mean_squared_error(actual, predicted))),
        "r2": float(r2_score(actual, predicted)),
        "mape": float(np.mean(np.abs((actual - predicted) / denominator)) * 100),
    }


def _importance(pipeline: Pipeline) -> list[dict[str, float | str]]:
    names = pipeline.named_steps["preprocessor"].get_feature_names_out()
    model = pipeline.named_steps["model"]
    raw = getattr(model, "feature_importances_", None)
    if raw is None and hasattr(model, "coef_"):
        raw = np.abs(np.ravel(model.coef_))
    if raw is None:
        return []
    grouped: dict[str, float] = {}
    for name, value in zip(names, raw, strict=False):
        # Semua kolom one-hot toko digabung menjadi satu faktor "Store".
        clean_name = "Store" if name.startswith("store__Store_") else name.split("__", maxsplit=1)[-1]
        grouped[clean_name] = grouped.get(clean_name, 0.0) + float(value)
    total = sum(grouped.values()) or 1.0
    return [{"feature": key, "importance": value / total} for key, value in sorted(grouped.items(), key=lambda item: item[1], reverse=True)]


def train() -> dict[str, Any]:
    if not DATA_FILE.exists():
        raise FileNotFoundError(f"Dataset tidak ditemukan: {DATA_FILE}")

    raw = pd.read_csv(DATA_FILE)
    missing_columns = sorted(set(REQUIRED) - set(raw.columns))
    if missing_columns:
        raise ValueError(f"Kolom wajib tidak ditemukan: {', '.join(missing_columns)}")

    initial_rows = len(raw)
    missing_before = {name: int(count) for name, count in raw[REQUIRED].isna().sum().items()}
    raw["Date"] = pd.to_datetime(raw["Date"], dayfirst=True, errors="coerce")
    invalid_dates = int(raw["Date"].isna().sum())
    raw = raw.dropna(subset=["Date"])
    duplicate_rows = int(raw.duplicated().sum())
    duplicate_store_weeks = int(raw.duplicated(subset=["Store", "Date"]).sum())
    raw = raw.drop_duplicates().drop_duplicates(subset=["Store", "Date"], keep="last")
    raw["Store"] = pd.to_numeric(raw["Store"], errors="coerce")
    for name in [TARGET, *NUMERIC[:5]]:
        raw[name] = pd.to_numeric(raw[name], errors="coerce")
    raw = raw.dropna(subset=["Store", TARGET])
    if raw.empty:
        raise ValueError("Dataset tidak memiliki baris target yang dapat digunakan.")

    raw = raw.sort_values(["Date", "Store"], kind="stable").reset_index(drop=True)
    unique_dates = np.array(sorted(raw["Date"].unique()))
    split_at = max(1, min(len(unique_dates) - 1, int(len(unique_dates) * 0.8)))
    cutoff = unique_dates[split_at]
    train_frame = raw[raw["Date"] < cutoff].copy()
    test_frame = raw[raw["Date"] >= cutoff].copy()
    if train_frame.empty or test_frame.empty:
        raise ValueError("Split kronologis gagal membentuk data train dan test.")

    x_train, y_train = _feature_frame(train_frame), train_frame[TARGET].to_numpy(dtype=float)
    x_test, y_test = _feature_frame(test_frame), test_frame[TARGET].to_numpy(dtype=float)
    cv = _time_series_folds(train_frame["Date"])
    if not cv:
        raise ValueError("Data terlalu sedikit untuk TimeSeriesSplit.")

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    results: dict[str, Any] = {}
    fitted: dict[str, Pipeline] = {}
    candidates = _model_candidates()
    for name, (estimator, search_space) in candidates.items():
        pipeline = Pipeline([("preprocessor", _preprocessor()), ("model", estimator)])
        best_params: dict[str, Any] = {}
        if search_space:
            # Budget kecil agar pelatihan dapat diulang di komputer mahasiswa.
            search = RandomizedSearchCV(
                pipeline, search_space, n_iter=4, scoring="neg_root_mean_squared_error",
                cv=cv, random_state=42, n_jobs=1, refit=True, error_score="raise",
            )
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                search.fit(x_train, y_train)
            pipeline = search.best_estimator_
            best_params = {key.replace("model__", ""): value for key, value in search.best_params_.items()}
        else:
            pipeline.fit(x_train, y_train)
        predicted = pipeline.predict(x_test)
        results[name] = {**_score(y_test, predicted), "best_params": best_params}
        fitted[name] = pipeline

    selected_name = min(results, key=lambda name: (results[name]["rmse"], -results[name]["r2"]))
    selected_pipeline = fitted[selected_name]
    selected_prediction = selected_pipeline.predict(x_test)
    selected_metrics = results[selected_name]
    training_time = datetime.now(timezone.utc).isoformat()

    metrics = {
        "trained_at": training_time,
        "model_version": datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S"),
        "selected_model": selected_name,
        "selection_reason": "RMSE test terendah; R2 menjadi pemecah seri.",
        "metrics": results,
        "selected_metrics": selected_metrics,
        "train_size": len(train_frame), "test_size": len(test_frame),
        "train_date_range": [train_frame["Date"].min().date().isoformat(), train_frame["Date"].max().date().isoformat()],
        "test_date_range": [test_frame["Date"].min().date().isoformat(), test_frame["Date"].max().date().isoformat()],
        "best_hyperparameters": selected_metrics["best_params"],
        "sklearn_version": __import__("sklearn").__version__,
    }
    summary: dict[str, Any] = {
        "row_count": int(len(raw)), "column_count": int(raw.shape[1]),
        "store_count": int(raw["Store"].nunique()),
        "date_range": [raw["Date"].min().date().isoformat(), raw["Date"].max().date().isoformat()],
        "missing_values_before_cleaning": missing_before,
        "invalid_dates": invalid_dates,
        "duplicate_rows": duplicate_rows,
        "duplicate_store_weeks": duplicate_store_weeks,
        "cleaned_rows": int(len(raw)), "dropped_rows": int(initial_rows - len(raw)),
        "outliers_iqr": _outlier_report(raw), "column_statistics": _describe_columns(raw),
        "holiday_week_count": int(raw.loc[raw["Holiday_Flag"] == 1, "Date"].nunique()),
        "holiday_weeks": [pd.Timestamp(date).date().isoformat() for date in sorted(raw.loc[raw["Holiday_Flag"] == 1, "Date"].unique())],
        "weekly_trend": [
            {"date": date.date().isoformat(), "mean_sales": float(value)}
            for date, value in raw.groupby("Date", sort=True)[TARGET].mean().items()
        ],
        "stores": {},
        "feature_ranges": {},
    }
    # Threshold permintaan dihitung hanya dari porsi train untuk menghindari kebocoran.
    for store, rows in train_frame.groupby("Store"):
        sales = rows[TARGET]
        summary["stores"][str(int(store))] = {
            "average_sales": float(sales.mean()),
            "percentile_33": float(sales.quantile(0.33)),
            "percentile_66": float(sales.quantile(0.66)),
        }
    for store, rows in raw.groupby("Store"):
        last = rows.sort_values("Date").iloc[-1]
        summary.setdefault("latest_by_store", {})[str(int(store))] = {
            "week_date": last["Date"].date().isoformat(),
            "holiday_flag": bool(last["Holiday_Flag"]),
            "temperature": float(last["Temperature"]), "fuel_price": float(last["Fuel_Price"]),
            "cpi": float(last["CPI"]), "unemployment": float(last["Unemployment"]),
        }
    for column in ["Temperature", "Fuel_Price", "CPI", "Unemployment"]:
        values = raw[column].dropna()
        summary["feature_ranges"][column] = {"min": float(values.min()), "max": float(values.max())}
    summary["feature_ranges"]["Date"] = {"min": summary["date_range"][0], "max": summary["date_range"][1]}

    eval_data = [
        {"date": row.Date.date().isoformat(), "store": int(row.Store),
         "actual": float(actual), "predicted": float(predicted)}
        for row, actual, predicted in zip(test_frame.itertuples(), y_test, selected_prediction, strict=True)
    ]
    bundle = {"pipeline": selected_pipeline, "model_name": selected_name, "model_version": metrics["model_version"]}
    joblib.dump(bundle, ARTIFACT_DIR / "sales_model.joblib")
    export_runtime_model(bundle, ARTIFACT_DIR / "runtime_model.json")
    _write_json(ARTIFACT_DIR / "model_metrics.json", metrics)
    _write_json(ARTIFACT_DIR / "feature_importance.json", _importance(selected_pipeline))
    _write_json(ARTIFACT_DIR / "eval_plot_data.json", eval_data)
    _write_json(ARTIFACT_DIR / "dataset_summary.json", summary)

    print("\nRetailCast - evaluasi kronologis")
    print(f"Data train: {len(train_frame):,} | data test: {len(test_frame):,}")
    print(f"Model terpilih: {selected_name} (RMSE ${selected_metrics['rmse']:,.2f}; R2 {selected_metrics['r2']:.4f})")
    for name, score in results.items():
        print(f"{name:18} MAE ${score['mae']:>12,.2f} | RMSE ${score['rmse']:>12,.2f} | R2 {score['r2']:.4f} | MAPE {score['mape']:.2f}%")
    if selected_metrics["r2"] < 0.8:
        print("Catatan: R² di bawah 0.8. Periksa drift antar minggu, batas fitur, serta keterbatasan fitur tanpa lag penjualan.")
    return metrics


if __name__ == "__main__":
    train()
