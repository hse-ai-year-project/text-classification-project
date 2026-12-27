from enum import StrEnum

# Файл определяет, какие ответы может давать модель.
# Класс нужен, чтобы не было разночтения.


class Label(StrEnum):
    """Допустимые метки тональности."""

    NEGATIVE = "NEGATIVE"
    NEUTRAL = "NEUTRAL"
    POSITIVE = "POSITIVE"
