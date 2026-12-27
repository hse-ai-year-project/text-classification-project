import secrets
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi.testclient import TestClient
from pwdlib import PasswordHash
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models import User

PERIOD = {"date_from": "2026-12-21T00:00:00Z", "date_to": "2026-12-22T00:00:00Z"}


def test_register_and_login(client: TestClient, db: Session) -> None:
    password = secrets.token_urlsafe()
    credentials = {"username": "sasha", "password": password}
    result = client.post("/auth/register", json=credentials)
    assert result.status_code == 201
    user = db.scalar(select(User))
    assert result.json() == {"id": user.id, "username": "sasha"}
    assert user.password_hash != password
    assert PasswordHash.recommended().verify(password, user.password_hash)
    assert client.post("/auth/register", json=credentials).status_code == 400

    now = datetime.now(UTC)
    login = client.post("/auth/token", data=credentials)
    assert login.status_code == 200
    assert set(login.json()) == {"access_token", "token_type"}
    assert login.json()["token_type"] == "bearer"
    token = login.json()["access_token"]
    claims = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    assert claims["sub"] == str(user.id)
    expected = now + timedelta(minutes=settings.access_token_expire_minutes)
    assert abs(claims["exp"] - expected.timestamp()) < 5

    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/history", headers=headers).json()["items"] == []
    db.execute(delete(User).where(User.id == user.id))
    db.commit()
    assert client.get("/history", headers=headers).status_code == 401


def test_invalid_credentials(client: TestClient) -> None:
    credentials = {"username": "sasha", "password": secrets.token_urlsafe()}
    assert client.post("/auth/register", json=credentials).status_code == 201
    for change in (
        {"username": "unknown"},
        {"username": "x\x00y"},
        {"password": "wrong"},
    ):
        result = client.post("/auth/token", data=credentials | change)
        assert result.status_code == 401
        assert result.headers["WWW-Authenticate"] == "Bearer"

    for change in ({"username": "  "}, {"password": "  "}, {"password": 123456789}):
        result = client.post("/auth/register", json=credentials | change)
        assert result.status_code == 422
        assert credentials["password"] not in result.text
        assert "123456789" not in result.text


def test_history_requires_valid_token(client: TestClient) -> None:
    credentials = {"username": "sasha", "password": secrets.token_urlsafe()}
    user_id = client.post("/auth/register", json=credentials).json()["id"]
    secret = settings.jwt_secret
    now = datetime.now(UTC)
    valid = {"sub": str(user_id), "exp": now + timedelta(minutes=1)}
    tokens = [
        jwt.encode(valid, secrets.token_hex(32), algorithm="HS256"),
        jwt.encode(valid | {"exp": now - timedelta(minutes=1)}, secret, algorithm="HS256"),
        jwt.encode({"sub": str(user_id)}, secret, algorithm="HS256"),
        jwt.encode({"exp": valid["exp"]}, secret, algorithm="HS256"),
        jwt.encode(valid | {"sub": "abc"}, secret, algorithm="HS256"),
    ]
    for header in [
        None,
        "Basic abc",
        "Bearer",
        "Bearer invalid",
        *[f"Bearer {t}" for t in tokens],
    ]:
        headers = {"Authorization": header} if header else {}
        for method in ["GET", "DELETE"]:
            response = client.request(method, "/history", headers=headers, params=PERIOD)
            assert response.status_code == 401
            assert response.headers["WWW-Authenticate"] == "Bearer"


def test_swagger(client: TestClient) -> None:
    assert client.get("/docs").status_code == 200
    spec = client.get("/openapi.json").json()
    assert set(spec["paths"]["/history"]) == {"get", "delete"}
    assert "201" in spec["paths"]["/auth/register"]["post"]["responses"]
    assert "200" in spec["paths"]["/auth/token"]["post"]["responses"]
    scheme = spec["components"]["securitySchemes"]["OAuth2PasswordBearer"]
    assert scheme["flows"]["password"]["tokenUrl"] == "/auth/token"
    for method in ["get", "delete"]:
        assert spec["paths"]["/history"][method]["security"] == [{"OAuth2PasswordBearer": []}]


def test_placeholder_secret(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    credentials = {"username": "sasha", "password": secrets.token_urlsafe()}
    assert client.post("/auth/register", json=credentials).status_code == 201
    monkeypatch.setattr(settings, "jwt_secret", "change-me")
    result = client.post("/auth/token", data=credentials)
    assert result.status_code == 503
    assert "access_token" not in result.json()
