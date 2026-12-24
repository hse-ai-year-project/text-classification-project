# Эндпоинт для проверки, жив ли сервис

from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import text

from app.core.config import settings
from app.db.session import Database
from app.ml.predictor import load_model
from app.schemas.errors import ErrorResponse


router = APIRouter(tags=["service"])


# Форма ответа
class HealthResponse(BaseModel):
    status: str


@router.get("/health",
            summary="Готовность сервиса",
            # Описание ответа 503 для страницы /docs
            responses={503: {"model": ErrorResponse, "description": "База данных или модель недоступны"}},    
            )
def health(db: Database) -> HealthResponse:
    """Проверка, что база отвечает и модель загружена."""

    # Простой запрос на проверку, выдаст ли БД нам что-то или нет
    db.execute(text("SELECT 1"))

    # Загружаем модель один раз, дальше берет из памяти
    try:
        load_model(Path(settings.model_path).resolve())
    except Exception as error:
        # Сохраняет причину ошибки для отладки
        raise HTTPException(status_code=503, detail="Модель недоступна") from error

    return HealthResponse(status="ok")
