import os
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.database import get_db
from app.main import app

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
# Run the real revision against the isolated schema, not a duplicate test schema definition.
with test_engine.begin() as connection:
    migration_config = Config("alembic.ini")
    migration_config.attributes["connection"] = connection
    command.upgrade(migration_config, "head")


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
