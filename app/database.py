"""Koneksi SQLAlchemy dan dependency session per request."""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import NullPool
from sqlalchemy.engine import make_url

from app.config import settings


class Base(DeclarativeBase):
    """Base metadata ORM."""


engine = None
if settings.database_url:
    _engine_options: dict[str, object] = {"pool_pre_ping": True}
    database_url = make_url(settings.database_url)
    if database_url.drivername.startswith("sqlite"):
        _engine_options["connect_args"] = {"check_same_thread": False}
    elif database_url.port == 6543:
        # Supabase transaction pooler is intended for short-lived serverless requests.
        _engine_options["poolclass"] = NullPool
        _engine_options["connect_args"] = {"prepare_threshold": None}
    engine = create_engine(settings.database_url, **_engine_options)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, class_=Session)


def get_db() -> Generator[Session, None, None]:
    """Buka dan tutup session database pada satu request."""
    if engine is None:
        raise RuntimeError("DATABASE_URL wajib diatur ke koneksi Supabase pada .env atau environment.")
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
