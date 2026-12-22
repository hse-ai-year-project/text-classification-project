from typing import Annotated

from fastapi import Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordBearer

from app.db.models import User
from app.db.session import Database
from app.services.auth import user_from_token

oauth2 = OAuth2PasswordBearer(tokenUrl="/auth/token", auto_error=False)


def unauthorized() -> HTTPException:
    return HTTPException(
        status_code=401,
        detail="Требуется действительный токен",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_optional_user(
    request: Request, db: Database, token: Annotated[str | None, Depends(oauth2)]
) -> User | None:
    if "authorization" not in request.headers:
        return None
    if not token or len(request.headers.getlist("authorization")) != 1:
        raise unauthorized()
    user = user_from_token(db, token)
    if user is None:
        raise unauthorized()
    return user


def get_current_user(user: Annotated[User | None, Depends(get_optional_user)]) -> User:
    if user is None:
        raise unauthorized()
    return user
