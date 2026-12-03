"""Isi sembilan contoh prediksi memakai model dan baris referensi asli."""

from __future__ import annotations

import sys
from pathlib import Path

# Jalankan dari lokasi mana pun sambil tetap menemukan package `app` di root.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import crud
from app.database import Base, SessionLocal, engine
from app.schemas import PredictionCreate
from app.services.predictor import PredictorService
from sqlalchemy.exc import OperationalError


def _database_error_message(error: OperationalError) -> str:
    """Jelaskan kegagalan koneksi tanpa membocorkan DATABASE_URL."""
    detail = str(error.orig).lower()
    if "password authentication failed" in detail:
        return (
            "Supabase menolak credential pada DATABASE_URL. Cocokkan user/password "
            "dengan URI Transaction Pooler di Supabase Dashboard > Connect. "
            "URL-encode karakter khusus pada password."
        )
    return (
        "RetailCast tidak dapat membuka database Supabase. Pastikan proyek aktif dan DATABASE_URL "
        f"menggunakan URI Transaction Pooler. Detail koneksi: {error.orig}"
    )


def seed() -> None:
    if engine is None:
        raise SystemExit("Set DATABASE_URL koneksi Supabase di .env terlebih dahulu.")
    predictor = PredictorService()
    try:
        Base.metadata.create_all(bind=engine)
        demo_version = f"demo-{predictor.model_version}"
        with SessionLocal() as db:
            # Hapus batch seed sebelumnya agar skrip dapat dijalankan ulang.
            from sqlalchemy import delete
            from app.models import Prediction

            db.execute(delete(Prediction).where(Prediction.model_version == demo_version))
            db.commit()
            stores = sorted(predictor.summary["stores"].keys(), key=int)
            selected_stores = stores[:: max(1, len(stores) // 9)][:9]
            created_ids: list[int] = []
            for store_text in selected_stores:
                store_id = int(store_text)
                latest = predictor.latest_for_store(store_id)
                if latest is None:
                    continue
                payload = PredictionCreate(
                    store_id=store_id, week_date=latest["week_date"],
                    holiday_flag=latest["holiday_flag"], temperature=latest["temperature"],
                    fuel_price=latest["fuel_price"], cpi=latest["cpi"],
                    unemployment=latest["unemployment"],
                )
                result = predictor.predict(payload.model_dump())
                result["model_version"] = demo_version
                row = crud.create_prediction(db, payload, result)
                created_ids.append(row.id)
    except OperationalError as exc:
        raise SystemExit(_database_error_message(exc)) from None
    print(f"Seed demo selesai: {len(created_ids)} prediksi tersimpan (ID {created_ids}).")


if __name__ == "__main__":
    seed()
