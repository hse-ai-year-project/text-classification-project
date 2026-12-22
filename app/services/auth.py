import secrets
from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models import User
from app.db.repositories.users import create_user, get_by_username
from app.schemas.auth import RegisterRequest

ALGORITHM = "HS256"
pwd = PasswordHash.recommended()
# При неизвестном имени тоже выполняем проверку хеша.
DUMMY_HASH = pwd.hash(secrets.token_urlsafe())


def register_user(db: Session, data: RegisterRequest) -> User | None:
    return create_user(db, data.username, pwd.hash(data.password.get_secret_value()))


def authenticate(db: Session, username: str, password: str) -> User | None:
    if "\x00" in username:
        return None
    user = get_by_username(db, username.strip())
    password_hash = user.password_hash if user else DUMMY_HASH
    return user if pwd.verify(password, password_hash) else None


def jwt_configured() -> bool:
    # С коротким ключом из .env.example сервис не выдаёт и не принимает токены.
    return (
        len(settings.jwt_secret.strip().encode()) >= 32 and settings.access_token_expire_minutes > 0
    )


def make_token(user_id: int) -> str | None:
    if not jwt_configured():
        return None
    expires = datetime.now(UTC) + timedelta(minutes=settings.access_token_expire_minutes)
    return jwt.encode(
        {"sub": str(user_id), "exp": expires}, settings.jwt_secret, algorithm=ALGORITHM
    )


def user_from_token(db: Session, token: str) -> User | None:
    if not jwt_configured():
        return None
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[ALGORITHM],
            options={"require": ["sub", "exp"]},
        )
        user_id = int(payload["sub"])
    except (jwt.InvalidTokenError, ValueError, TypeError):
        return None
    if user_id < 1 or user_id > 2**31 - 1 or str(user_id) != payload["sub"]:
        return None
    return db.get(User, user_id)
