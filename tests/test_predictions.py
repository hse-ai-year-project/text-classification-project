from collections.abc import Callable, Iterator
from typing import Annotated

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import Prediction, User
from app.db.repositories.predictions import create_prediction
from app.db.session import Database, get_db
from app.dependencies import get_optional_user
from app.schemas.common import Label
from app.schemas.prediction import Headline


class ForwardRequest(BaseModel):
    text: Headline


@pytest.fixture
def forward(db: Session) -> Iterator[TestClient]:
    # Только для проверки стыка с /forward до подключения модели.
    api = FastAPI()
    api.dependency_overrides[get_db] = lambda: db

    @api.post("/forward", openapi_extra={"security": [{}]})
    def predict(
        data: ForwardRequest,
        db: Database,
        user: Annotated[User | None, Depends(get_optional_user)],
    ) -> dict[str, int | str]:
        row = create_prediction(
            db,
            text=data.text,
            label=Label.NEUTRAL,
            model_version="v1",
            user_id=user.id if user else None,
        )
        return {
            "prediction_id": row.id,
            "label": row.label,
            "model_version": row.model_version,
        }

    with TestClient(api) as test_client:
        yield test_client


def test_prediction_owner(
    client: TestClient,
    forward: TestClient,
    db: Session,
    make_user: Callable[[str], tuple[int, dict[str, str]]],
) -> None:
    user_id, headers = make_user("sasha")
    data = {"text": "Company reports quarterly revenue"}
    result = forward.post("/forward", json=data, headers=headers)
    assert result.status_code == 200
    guest = forward.post("/forward", json=data)
    assert guest.status_code == 200
    rows = db.scalars(select(Prediction).order_by(Prediction.id)).all()
    assert [row.user_id for row in rows] == [user_id, None]
    assert guest.json()["prediction_id"] == rows[1].id

    history = client.get("/history", headers=headers).json()
    assert history["total"] == 1
    item = history["items"][0]
    assert item["id"] == result.json()["prediction_id"]
    assert item["text"] == data["text"]
    assert item["label"] == result.json()["label"] == Label.NEUTRAL.value
    assert item["model_version"] == result.json()["model_version"]


def test_invalid_request_creates_no_prediction(forward: TestClient, db: Session) -> None:
    for value in ["", "Basic xyz", "Bearer", "Bearer invalid"]:
        response = forward.post("/forward", json={"text": "News"}, headers={"Authorization": value})
        assert response.status_code == 401
        assert response.headers["WWW-Authenticate"] == "Bearer"
    for data in [
        {},
        {"text": ""},
        {"text": " \n "},
        {"text": "a" * 5001},
        {"text": "a\x00b"},
    ]:
        assert forward.post("/forward", json=data).status_code == 422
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
