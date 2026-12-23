import pytest

from app.ml.predictor import predict
from app.schemas.common import Label


def test_saved_model() -> None:
    assert predict("Company reports a huge loss") is Label.NEGATIVE
    assert predict("The board will meet on Tuesday") is Label.NEUTRAL


def test_blank_headline() -> None:
    with pytest.raises(ValueError, match="пустым"):
        predict("   ")
