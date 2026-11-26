import os
from pathlib import Path

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from alembic import command
from app.config import settings
from app.db import get_db
from app.main import app

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _test_database_url() -> str:
    url = make_url(os.environ.get("TEST_DATABASE_URL") or settings.database_url)
    if not url.database.endswith("_test"):
        url = url.set(database=f"{url.database}_test")
    return url.render_as_string(hide_password=False)


@pytest.fixture(scope="session")
def db_engine():
    url = make_url(_test_database_url())
    admin_engine = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as conn:
        exists = conn.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": url.database}
        ).scalar()
        if not exists:
            conn.execute(text(f'CREATE DATABASE "{url.database}"'))
    admin_engine.dispose()

    cfg = Config(str(PROJECT_ROOT / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", _test_database_url())
    command.upgrade(cfg, "head")

    engine = create_engine(_test_database_url())
    yield engine
    engine.dispose()


@pytest.fixture()
def db(db_engine):
    connection = db_engine.connect()
    transaction = connection.begin()
    session = sessionmaker(bind=connection, join_transaction_mode="create_savepoint")()

    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()
        app.dependency_overrides.clear()


@pytest.fixture()
def client(db):
    return TestClient(app)


@pytest.fixture()
def author(client):
    response = client.post("/api/authors", json={"name": "Тестовый автор", "bio": "Для автотестов"})
    assert response.status_code == 201
    return response.json()


@pytest.fixture()
def book(client, author):
    response = client.post(
        "/api/books",
        json={
            "title": "Тестовая книга",
            "publication_year": 2000,
            "isbn": "978-5-00-000001-0",
            "author_ids": [author["id"]],
        },
    )
    assert response.status_code == 201
    return response.json()
