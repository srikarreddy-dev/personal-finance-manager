from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.engine import URL, make_url
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings


def normalize_database_url(raw_url: str) -> URL:
    url = make_url(raw_url)
    if url.drivername in {"postgres", "postgresql"}:
        url = url.set(drivername="postgresql+psycopg")
    if url.drivername != "postgresql+psycopg":
        raise RuntimeError("Only PostgreSQL via Psycopg 3 is supported by the cloud application.")

    query = dict(url.query)
    if url.host not in {"localhost", "127.0.0.1", "::1"}:
        query["sslmode"] = "require"
    return url.set(query=query)


def build_engine(raw_url: str):
    return create_engine(
        normalize_database_url(raw_url),
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=5,
        pool_timeout=20,
        pool_recycle=1800,
        connect_args={"connect_timeout": 10, "application_name": "zero-to-freedom"},
    )


engine = build_engine(get_settings().database_url) if get_settings().database_url else None
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    if engine is None:
        raise RuntimeError("Database engine is not configured.")
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
