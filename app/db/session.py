from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.config import settings

engine = create_engine(settings.database_url, hide_parameters=True)


def get_db() -> Iterator[Session]:
    with Session(engine, expire_on_commit=False) as db:
        yield db


Database = Annotated[Session, Depends(get_db)]
