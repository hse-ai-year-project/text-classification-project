# Эндпоинт для проверки, жив ли сервис

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["service"])


# Форма ответа
class HealthResponse(BaseModel):
    status: str


@router.get("/health")
def health() -> HealthResponse:
    """Проверка, что сервис запущен."""
    return HealthResponse(status="ok")
