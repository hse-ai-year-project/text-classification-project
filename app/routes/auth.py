from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm

from app.db.session import Database
from app.schemas.auth import RegisterRequest, TokenResponse, UserResponse
from app.schemas.errors import ErrorResponse
from app.services.auth import authenticate, make_token, register_user

# prefix добавляется к каждому адресу в этом файле
router = APIRouter(prefix="/auth", tags=["auth"])


# (Саша): создать пользователя
@router.post(
    "/register",
    status_code=201,
    summary="Создать пользователя",
    responses={
        400: {"model": ErrorResponse, "description": "Имя пользователя занято"},
        503: {"model": ErrorResponse, "description": "База данных недоступна"},
    },
)
def register(data: RegisterRequest, db: Database) -> UserResponse:
    user = register_user(db, data)
    if user is None:
        raise HTTPException(status_code=400, detail="Имя пользователя занято")
    return UserResponse.model_validate(user)


# (Саша): проверить пароль и выдать JWT
@router.post(
    "/token",
    summary="Получить токен",
    responses={
        401: {"model": ErrorResponse, "description": "Неверное имя пользователя или пароль"},
        503: {"model": ErrorResponse, "description": "База недоступна или не настроен JWT"},
    },
)
def token(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: Database) -> TokenResponse:
    """Передайте username и password в форме. Для входа в Swagger используйте Authorize."""
    user = authenticate(db, form.username, form.password)
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Неверное имя пользователя или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = make_token(user.id)
    if access_token is None:
        raise HTTPException(status_code=503, detail="На сервере не настроена выдача JWT")
    return TokenResponse(access_token=access_token)
