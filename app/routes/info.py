from pathlib import Path

from fastapi import APIRouter

from app.core.config import settings
from app.ml.predictor import load_model
from app.schemas.common import Label
from app.schemas.prediction import InfoResponse

router = APIRouter(tags=["service"])


@router.get("/info", summary="Описание сервиса и модели")
def info() -> InfoResponse:
    return InfoResponse(
        description="Определяет тональность финансовых заголовков на английском языке.",
        model="Logistic Regression (TF-IDF + количество слов)",
        model_version=load_model(Path(settings.model_path).resolve())["version"],
        labels=list(Label),
    )
