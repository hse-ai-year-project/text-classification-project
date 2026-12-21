from fastapi import APIRouter, HTTPException

# prefix добавляется к каждому адресу в этом файле
router = APIRouter(prefix="/auth", tags=["auth"])


# (Саша): создать пользователя
@router.post("/register")
def register() -> None:

    raise HTTPException(status_code=501, detail="Not implemented yet")


# (Саша): проверить пароль и выдать JWT
@router.post("/token")
def token() -> None:

    raise HTTPException(status_code=501, detail="Not implemented yet")
