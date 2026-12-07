import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.database import get_db
from app.main import app
from app.models import Base

raw_url = os.environ.get("TEST_DATABASE_URL", "")
if not raw_url:
    raise RuntimeError(
        "TEST_DATABASE_URL is required; tests must run against disposable CI PostgreSQL."
    )
parsed = make_url(raw_url)
if parsed.drivername not in {"postgresql", "postgresql+psycopg"}:
    raise RuntimeError("Tests only accept PostgreSQL.")
if parsed.host not in {"127.0.0.1", "localhost", "::1"} or parsed.database != "finance_ci":
    raise RuntimeError("Tests only accept the dedicated loopback finance_ci database.")

admin_engine = create_engine(raw_url, pool_pre_ping=True)
schema_name = "test_" + uuid4().hex
with admin_engine.begin() as connection:
    connection.execute(text('CREATE SCHEMA "' + schema_name + '"'))
test_engine = create_engine(raw_url, connect_args={"options": "-csearch_path=" + schema_name})
TestingSession = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)
Base.metadata.create_all(bind=test_engine)
with test_engine.begin() as connection:
    connection.execute(text("""
        CREATE FUNCTION prevent_goal_entry_mutation() RETURNS trigger AS $$
        BEGIN RAISE EXCEPTION 'append-only ledger'; END; $$ LANGUAGE plpgsql
    """))
    connection.execute(text("""
        CREATE TRIGGER trg_goal_entries_append_only BEFORE UPDATE OR DELETE ON goal_entries
        FOR EACH ROW EXECUTE FUNCTION prevent_goal_entry_mutation()
    """))


@pytest.fixture()
def db_session():
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db_session):
    def override():
        yield db_session
    app.dependency_overrides[get_db] = override
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture(scope="session", autouse=True)
def cleanup_schema():
    yield
    test_engine.dispose()
    with admin_engine.begin() as connection:
        connection.execute(text('DROP SCHEMA IF EXISTS "' + schema_name + '" CASCADE'))
    admin_engine.dispose()
