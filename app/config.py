"""Konfigurasi aplikasi dan identitas tim."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(ROOT_DIR / ".env")


def _database_url_from_environment() -> str | None:
    """Terima URI PostgreSQL standar Supabase dan arahkan ke psycopg 3."""
    url = os.getenv("DATABASE_URL", "").strip()
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url.removeprefix("postgres://")
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url.removeprefix("postgresql://")
    return url or None


class Settings:
    """Konfigurasi ringan yang tetap mudah dioverride dari environment."""

    app_name: str = "RetailCast"
    database_url: str | None = _database_url_from_environment()
    app_env: str = os.getenv("APP_ENV", "development")


settings = Settings()

# Ganti placeholder ini dengan informasi kelompok sebelum presentasi.
TEAM_MEMBERS = [
    {
        "name": "Clay Micholaz Fu", "nim": "32240207", "role": "Full-stack & ML",
        "tasks": "Integrasi model, API, dan antarmuka.", "initials": "CMF",
        "github": "https://github.com/ClayMicholaz", "linkedin": "https://www.linkedin.com/in/clay-micholaz-462a7934b/",
    },
    {
        "name": "Jonatan Nilena Wahyudi", "nim": "32240183", "role": "Data & Produk",
        "tasks": "Eksplorasi data, evaluasi model, dan dokumentasi.", "initials": "JNW",
        "github": "", "linkedin": "https://www.linkedin.com/in/jonathan-nilena-0498732aa/",
    },
]
COURSE_INFO = {
    "course": "Pemrograman Web Framework",
    "class": "5PIF4",
    "lecturer": "I Gusti Ngurah Suryantara, S.Kom, M.Kom.",
}
