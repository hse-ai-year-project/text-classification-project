from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import Prediction
from app.db.repositories.predictions import create_prediction
from app.schemas.common import Label


def test_info(client: TestClient) -> None:
    result = client.get("/info")
    assert result.status_code == 200
    assert result.json()["labels"] == list(Label)
    assert result.json()["model_version"] == "v1"


def test_prediction_owner(
    client: TestClient,
    db: Session,
    make_user: Callable[[str], tuple[int, dict[str, str]]],
) -> None:
    user_id, headers = make_user("sasha")
    data = {"text": "Company reports a huge loss"}
    result = client.post("/forward", json=data, headers=headers)
    assert result.status_code == 200
    scores = result.json()["probabilities"]
    assert set(scores) == set(Label)
    assert sum(scores.values()) == pytest.approx(1)
    assert result.json()["label"] == max(scores, key=scores.get)
    guest = client.post("/forward", json=data)
    assert guest.status_code == 200
    rows = db.scalars(select(Prediction).order_by(Prediction.id)).all()
    assert [row.user_id for row in rows] == [user_id, None]
    assert guest.json()["prediction_id"] == rows[1].id

    history = client.get("/history", headers=headers).json()
    assert history["total"] == 1
    item = history["items"][0]
    assert item["id"] == result.json()["prediction_id"]
    assert item["text"] == data["text"]
    assert item["label"] == result.json()["label"] == Label.NEGATIVE.value
    assert item["model_version"] == result.json()["model_version"]


def test_invalid_request_creates_no_prediction(client: TestClient, db: Session) -> None:
    for value in ["", "Basic xyz", "Bearer", "Bearer invalid"]:
        response = client.post("/forward", json={"text": "News"}, headers={"Authorization": value})
        assert response.status_code == 401
        assert response.headers["WWW-Authenticate"] == "Bearer"
    for data in [
        {},
        {"text": ""},
        {"text": " \n "},
        {"text": "a" * 5001},
        {"text": "a\x00b"},
    ]:
        assert client.post("/forward", json=data).status_code == 422
    assert db.scalar(select(Prediction)) is None


def test_create_prediction_rollback(db: Session) -> None:
    with pytest.raises(ValidationError):
        create_prediction(db, text=" ", label=Label.NEUTRAL, model_version="v1", user_id=None)
    with pytest.raises(IntegrityError):
        create_prediction(db, text="News", label=Label.NEUTRAL, model_version="v1", user_id=123)
    assert db.scalar(select(Prediction)) is None
    row = create_prediction(db, text="News", label=Label.NEUTRAL, model_version="v1", user_id=None)
    assert row.id is not None
    assert db.scalar(select(Prediction.id)) == row.id
