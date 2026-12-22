from typing import Annotated

from pydantic import AfterValidator, Field


def check_text(text: str) -> str:
    if not text.strip() or "\x00" in text:
        raise ValueError("Заголовок пуст или содержит нулевой байт")
    return text


Headline = Annotated[str, Field(min_length=1, max_length=5000), AfterValidator(check_text)]
