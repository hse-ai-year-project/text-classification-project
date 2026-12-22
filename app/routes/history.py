from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.db.models import User
from app.db.repositories.predictions import delete_predictions, list_predictions
from app.db.session import Database
from app.dependencies import get_current_user
from app.schemas.errors import ErrorResponse
from app.schemas.history import DeletedCount, DeletePeriod, HistoryItem, HistoryPage, HistoryParams

router = APIRouter(
    prefix="/history",
    tags=["history"],
    responses={
        401: {"model": ErrorResponse, "description": "Требуется действительный токен"},
        503: {"model": ErrorResponse, "description": "База данных недоступна"},
    },
)
CurrentUser = Annotated[User, Depends(get_current_user)]


# (Саша): вернуть историю пользователя
# Пустая строка: адрес равен самому prefix, то есть /history
@router.get("", summary="Получить свои прогнозы")
def get_history(
    user: CurrentUser, db: Database, params: Annotated[HistoryParams, Query()]
) -> HistoryPage:
    """Сначала новые записи. total учитывает фильтры до разбиения на страницы.

    Обе даты необязательны. Время в UTC с Z. Нижняя граница входит в период,
    верхняя исключается. Пример запроса `/history?label=NEUTRAL&page=1&page_size=5`.
    """
    items, total = list_predictions(db, user.id, params)
    return HistoryPage(
        items=[HistoryItem.model_validate(item) for item in items],
        total=total,
        page=params.page,
        page_size=params.page_size,
    )


# (Саша): удалить историю за период
@router.delete("", summary="Удалить свои прогнозы за период")
def delete_history(
    user: CurrentUser, db: Database, period: Annotated[DeletePeriod, Query()]
) -> DeletedCount:
    """Обе даты обязательны, date_from должна быть раньше date_to. Время в UTC с Z.

    Начало периода входит в выборку, конец исключается. Чтобы удалить прогнозы
    за 21 декабря, укажите 2026-12-21T00:00:00Z и 2026-12-22T00:00:00Z.
    Повторный запрос без новых записей вернёт `{"deleted": 0}`.
    """
    return DeletedCount(deleted=delete_predictions(db, user.id, period))
