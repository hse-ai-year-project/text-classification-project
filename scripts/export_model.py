"""Повторить лучшую конфигурацию ML.ipynb из корня проекта.

В активной .venv установить pyarrow, nltk, scikit-learn==1.10.0, scipy и joblib.
Выполнить python -m nltk.downloader -d .venv/nltk_data stopwords wordnet.
Из neoyipeng/modernfinbert-training-v2 на Hugging Face (ревизия
ce29c90c1899bd7570b106546e5ebf584ad273c7) сохранить файлы data/*.parquet
в .venv под именами train.parquet, validation.parquet и test.parquet.
Запуск: python -m scripts.export_model
"""

import sys
from functools import cache
from pathlib import Path

import joblib
import pyarrow.parquet as pq
import sklearn
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.preprocessing import StandardScaler

from app.ml.preprocessing import prepare_features

Row = tuple[str, str]


def read_split(name: str) -> list[Row]:
    path = Path(sys.prefix) / f"{name}.parquet"
    data = pq.read_table(path, columns=["text", "label"])
    return list(zip(data["text"].to_pylist(), data["label"].to_pylist(), strict=True))


def deduplicate(train: list[Row], heldout: list[Row]) -> list[Row]:
    # Как в ML.ipynb, совпадение в любом из трёх представлений исключает строку.
    keep = "no not nor never without against down up off over under".split()
    stop = {w for w in stopwords.words("english") if not w.endswith("n't")} - set(keep)
    lemma = cache(WordNetLemmatizer().lemmatize)

    def variants(text: str) -> tuple[str, str, str]:
        tokens, _ = prepare_features(text)
        words = [w for w in tokens.split() if w not in stop]
        return tokens, " ".join(words), " ".join(map(lemma, words))

    excluded = [set(column) for column in zip(*(variants(t) for t, _ in heldout), strict=True)]
    result = []
    for text, label in train:
        if text.startswith("Consumer Inflation Eases To 6.58% In February"):
            continue
        if not any(v in excluded[i] for i, v in enumerate(variants(text))):
            result.append((text, label))
    return result


def main() -> None:
    validation, test = read_split("validation"), read_split("test")
    train = deduplicate(read_split("train"), validation + test)
    print("Train:", len(train), flush=True)
    if len(train) != 34522:
        raise ValueError("Размер train отличается от ML.ipynb")

    vectorizer = TfidfVectorizer(
        tokenizer=str.split, token_pattern=None, lowercase=False, ngram_range=(1, 2)
    )
    scaler = StandardScaler()
    tokens, counts = zip(*(prepare_features(t) for t, _ in train), strict=True)
    x = vectorizer.fit_transform(tokens)
    lengths = scaler.fit_transform([[n] for n in counts])
    model = LogisticRegression(C=10, max_iter=1000, random_state=42)
    model.fit(hstack([x, lengths], format="csr"), [label for _, label in train])

    for name, rows in (("validation", validation), ("test", test)):
        tokens, counts = zip(*(prepare_features(t) for t, _ in rows), strict=True)
        features = hstack(
            [vectorizer.transform(tokens), scaler.transform([[n] for n in counts])], format="csr"
        )
        predictions = model.predict(features)
        score = f1_score([label for _, label in rows], predictions, average="macro")
        print(name, score, predictions[:3])

    path = Path("models/sentiment_v1.joblib")
    path.parent.mkdir(exist_ok=True)
    joblib.dump(
        dict(
            model=model,
            vectorizer=vectorizer,
            scaler=scaler,
            version="v1",
            sklearn_version=sklearn.__version__,
        ),
        path,
        compress=3,
    )
    print(path, path.stat().st_size)


if __name__ == "__main__":
    main()
