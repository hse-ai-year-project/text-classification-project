from functools import lru_cache
from pathlib import Path
from typing import TypedDict

import joblib
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from app.ml.preprocessing import prepare_features
from app.schemas.common import Label

# parents[2] — корень проекта. Ищем модель относительно predictor.py независимо от папки запуска.
DEFAULT_MODEL = Path(__file__).resolve().parents[2] / "models" / "sentiment_v1.joblib"


class ModelData(TypedDict):
    vectorizer: TfidfVectorizer
    scaler: StandardScaler
    model: LogisticRegression
    version: str
    sklearn_version: str


# Декоратор хранит в памяти одну модель. При повторном вызове с тем же путём файл не читается.
@lru_cache(maxsize=1)
def load_model(path: Path) -> ModelData:
    return joblib.load(path)


def predict_probabilities(text: str, *, model_path: Path = DEFAULT_MODEL) -> dict[Label, float]:
    if not text.strip():
        raise ValueError("Заголовок не должен быть пустым")

    data = load_model(model_path)
    tokens, word_count = prepare_features(text)

    # Одна строка данных: текст и один числовой признак.
    tfidf = data["vectorizer"].transform([tokens])
    length = data["scaler"].transform([[word_count]])

    # Как при обучении, длина идёт последним столбцом.
    features = hstack([tfidf, length], format="csr")
    model = data["model"]
    scores = model.predict_proba(features)[0]
    # Порядок вероятностей задаёт обученная модель.
    return {Label(k): float(v) for k, v in zip(model.classes_, scores, strict=True)}


def predict(text: str, *, model_path: Path = DEFAULT_MODEL) -> Label:
    scores = predict_probabilities(text, model_path=model_path)
    return max(scores, key=scores.__getitem__)
