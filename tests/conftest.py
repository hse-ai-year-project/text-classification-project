import os
import secrets
from collections.abc import Callable, Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db.models import Base

# Не подключаемся к рабочей базе и не используем рабочий ключ.
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["JWT_SECRET"] = secrets.token_hex(32)


@pytest.fixture
def db() -> Iterator[Session]:
    url = os.getenv("TEST_DATABASE_URL", "sqlite://")
    options = {"check_same_thread": False} if url.startswith("sqlite") else {}
    engine = create_engine(url, connect_args=options)
    with engine.connect() as connection:
        if engine.dialect.name == "sqlite":
            connection.exec_driver_sql("PRAGMA foreign_keys=ON")
            connection.exec_driver_sql("BEGIN")
        else:
            connection.exec_driver_sql("CREATE SCHEMA test_history")
            connection.exec_driver_sql("SET LOCAL search_path TO test_history")

        Base.metadata.create_all(connection)
        # Все commit() приложения остаются внутри транзакции теста.
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            yield session
        connection.rollback()
    engine.dispose()


@pytest.fixture
def client(db: Session, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    from app.db.session import get_db
    from app.main import app

    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: db)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def make_user(client: TestClient) -> Callable[[str], tuple[int, dict[str, str]]]:
    def register_and_login(username: str) -> tuple[int, dict[str, str]]:
        credentials = {"username": username, "password": secrets.token_urlsafe()}
        response = client.post("/auth/register", json=credentials)
        assert response.status_code == 201
        login = client.post("/auth/token", data=credentials)
        assert login.status_code == 200
        token = login.json()["access_token"]
        return response.json()["id"], {"Authorization": f"Bearer {token}"}

    return register_and_login
