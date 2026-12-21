from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/history", tags=["history"])


# (Саша): вернуть историю пользователя
# Пустая строка: адрес равен самому prefix, то есть /history
@router.get("")
def get_history() -> None:

    raise HTTPException(status_code=501, detail="Not implemented yet")


# (Саша): удалить историю за период
@router.delete("")
def delete_history() -> None:

    raise HTTPException(status_code=501, detail="Not implemented yet")
