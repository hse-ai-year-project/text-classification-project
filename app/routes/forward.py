from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.config import settings
from app.db.models import User
from app.db.repositories.predictions import create_prediction
from app.db.session import Database
from app.dependencies import get_optional_user
from app.ml.predictor import load_model, predict_probabilities
from app.schemas.errors import ErrorResponse
from app.schemas.prediction import ForwardRequest, ForwardResponse

router = APIRouter(tags=["forward"])


@router.post(
    "/forward",
    summary="Определить тональность заголовка",
    openapi_extra={"security": [{}]},
    responses={
        401: {"model": ErrorResponse, "description": "Недействительный токен"},
        503: {"model": ErrorResponse, "description": "База данных недоступна"},
    },
)
def forward(
    data: ForwardRequest,
    db: Database,
    user: Annotated[User | None, Depends(get_optional_user)],
) -> ForwardResponse:
    """JWT необязателен. Только прогнозы с токеном попадают в личную историю."""
    path = Path(settings.model_path).resolve()
    scores = predict_probabilities(data.text, model_path=path)
    label = max(scores, key=scores.__getitem__)
    row = create_prediction(
        db,
        text=data.text,
        label=label,
        model_version=load_model(path)["version"],
        user_id=user.id if user else None,
    )
    return ForwardResponse(
        prediction_id=row.id, label=label, model_version=row.model_version, probabilities=scores
    )
