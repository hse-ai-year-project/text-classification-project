from collections.abc import Callable
from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Prediction

Headers = dict[str, str]
START = "2026-12-21T00:00:00Z"
END = "2026-12-22T00:00:00Z"
PERIOD = {"date_from": START, "date_to": END}


@pytest.fixture
def owners(db: Session, make_user: Callable[[str], tuple[int, Headers]]) -> tuple[Headers, Headers]:
    alice_id, alice = make_user("alice")
    bob_id, bob = make_user("bob")
    rows = [
        (alice_id, "Start", "NEUTRAL", START),
        (alice_id, "End", "NEUTRAL", END),
        (alice_id, "Before", "NEGATIVE", "2026-12-20T23:59:59.999999Z"),
        (alice_id, "Noon 1", "POSITIVE", "2026-12-21T12:00:00Z"),
        (alice_id, "Noon 2", "NEUTRAL", "2026-12-21T12:00:00Z"),
        (alice_id, "Late", "NEGATIVE", "2026-12-21T23:59:59.999999Z"),
        (bob_id, "Bob", "NEUTRAL", START),
        (None, "Guest", "NEUTRAL", START),
    ]
    for user_id, text, label, created_at in rows:
        db.add(
            Prediction(
                user_id=user_id,
                text=text,
                label=label,
                model_version="v1",
                created_at=datetime.fromisoformat(created_at),
            )
        )
    db.commit()
    return alice, bob


def history(client: TestClient, headers: Headers, **params: str | int) -> dict:
    response = client.get("/history", headers=headers, params=params)
    assert response.status_code == 200
    return response.json()


def texts(data: dict) -> list[str]:
    return [item["text"] for item in data["items"]]


def test_history_pages(client: TestClient, owners: tuple[Headers, Headers]) -> None:
    alice, bob = owners
    first = history(client, alice)
    second = history(client, alice, page=2)
    assert first["page"] == 1 and second["page"] == 2
    assert first["page_size"] == second["page_size"] == 5
    assert first["total"] == second["total"] == 6
    assert texts(first) == ["End", "Late", "Noon 2", "Noon 1", "Start"]
    assert texts(second) == ["Before"]
    assert len({item["id"] for item in first["items"] + second["items"]}) == 6
    item = first["items"][0]
    assert set(item) == {"id", "text", "label", "model_version", "created_at"}
    assert item["model_version"] == "v1" and item["created_at"] == END
    assert history(client, alice, page=3) == {
        "items": [],
        "total": 6,
        "page": 3,
        "page_size": 5,
    }
    assert texts(history(client, bob)) == ["Bob"]


def test_history_filters(client: TestClient, owners: tuple[Headers, Headers]) -> None:
    alice, _ = owners
    assert texts(history(client, alice, date_from=END)) == ["End"]
    assert texts(history(client, alice, date_to=START)) == ["Before"]
    assert texts(history(client, alice, label="NEUTRAL")) == ["End", "Noon 2", "Start"]
    page = history(client, alice, **PERIOD, label="NEUTRAL", page=2, page_size=1)
    assert page["total"] == 2 and page["page_size"] == 1
    assert texts(page) == ["Start"]
    assert len(history(client, alice, page_size=100)["items"]) == 6


def test_delete_history(client: TestClient, db: Session, owners: tuple[Headers, Headers]) -> None:
    alice, bob = owners
    for expected in (4, 0):
        response = client.delete("/history", headers=alice, params=PERIOD)
        assert response.status_code == 200
        assert response.json() == {"deleted": expected}

    assert texts(history(client, alice)) == ["End", "Before"]
    assert texts(history(client, bob)) == ["Bob"]
    assert db.scalar(select(Prediction.text).where(Prediction.user_id.is_(None))) == "Guest"


def test_invalid_filters(client: TestClient, owners: tuple[Headers, Headers]) -> None:
    alice, _ = owners
    for params in (
        {"page": 0},
        {"page_size": 0},
        {"page_size": 101},
        {"label": "OTHER"},
        {"date_from": "2026-12-21T00:00:00"},
        {"date_to": "2026-12-22T00:00:00+00:00"},
    ):
        assert client.get("/history", headers=alice, params=params).status_code == 422


def test_invalid_delete_preserves_history(
    client: TestClient, db: Session, owners: tuple[Headers, Headers]
) -> None:
    alice, _ = owners
    ids = select(Prediction.id).order_by(Prediction.id)
    before = db.scalars(ids).all()
    for params in (
        {},
        {"date_from": START},
        {"date_to": END},
        {"date_from": START, "date_to": START},
        {"date_from": END, "date_to": START},
        {"date_from": "2026-12-21T00:00:00", "date_to": END},
        {"date_from": START, "date_to": "2026-12-22T25:00:00Z"},
        {"date_from": START, "date_to": "2026-12-22T03:00:00+03:00"},
    ):
        response = client.delete("/history", headers=alice, params=params)
        assert response.status_code == 422
    assert db.scalars(ids).all() == before
