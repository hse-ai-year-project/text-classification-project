from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field

from app.schemas.common import Label


def check_text(text: str) -> str:
    if not text.strip() or "\x00" in text:
        raise ValueError("Заголовок пуст или содержит нулевой байт")
    return text


Headline = Annotated[str, Field(min_length=1, max_length=5000), AfterValidator(check_text)]


class ForwardRequest(BaseModel):
    text: Headline = Field(examples=["Company reports a huge loss"])


class ForwardResponse(BaseModel):
    probabilities: dict[Label, float]
    prediction_id: int
    label: Label
    model_version: str


class InfoResponse(BaseModel):
    description: str
    model: str
    model_version: str
    labels: list[Label]
