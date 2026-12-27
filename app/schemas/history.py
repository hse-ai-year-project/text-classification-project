import re
from datetime import UTC, datetime
from typing import Annotated, Self

from pydantic import (
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from app.schemas.common import Label


def check_utc(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z", value
    ):
        raise ValueError("Укажите время в UTC с Z, например 2026-12-21T00:00:00Z")
    return value


UtcTime = Annotated[AwareDatetime, BeforeValidator(check_utc)]
Start = Annotated[
    UtcTime,
    Field(
        description="С этого момента включительно (UTC)",
        examples=["2026-12-21T00:00:00Z"],
    ),
]
End = Annotated[
    UtcTime,
    Field(
        description="До этого момента, исключая его (UTC)",
        examples=["2026-12-22T00:00:00Z"],
    ),
]


class DeletePeriod(BaseModel):
    model_config = ConfigDict(extra="forbid")

    date_from: Start
    date_to: End

    @model_validator(mode="after")
    def check_order(self) -> Self:
        if self.date_from >= self.date_to:
            raise ValueError("date_from должна быть раньше date_to")
        return self


class HistoryParams(BaseModel):
    model_config = ConfigDict(extra="forbid")

    date_from: Start | None = None
    date_to: End | None = None
    label: Label | None = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=5, ge=1, le=100)


class HistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(examples=[42])
    text: str = Field(examples=["Company raises its full-year earnings forecast"])
    label: Label = Field(examples=["POSITIVE"])
    model_version: str = Field(examples=["v1"])
    created_at: datetime = Field(examples=["2026-12-21T10:00:00Z"])

    @field_validator("created_at")
    @classmethod
    def as_utc(cls, value: datetime) -> datetime:
        # SQLite возвращает сохранённое время UTC без часового пояса.
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)


class HistoryPage(BaseModel):
    items: list[HistoryItem]
    total: int = Field(examples=[1])
    page: int = Field(examples=[1])
    page_size: int = Field(examples=[5])


class DeletedCount(BaseModel):
    deleted: int = Field(examples=[2])
