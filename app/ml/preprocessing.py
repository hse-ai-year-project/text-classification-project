import html
import re
import unicodedata

TOKEN_PATTERN = re.compile(r"\$?[a-z][a-z0-9]*(?:[&'-][a-z0-9]+)*|\d+(?:[.,]\d+)*%?")


def clean_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", html.unescape(text)).lower()
    text = text.replace("’", "'").replace("‘", "'")
    return re.sub(r"https?://\S+|www\.\S+", "urltoken", text)


def prepare_features(text: str) -> tuple[str, int]:
    """Как в ML.ipynb, длину считаем до очистки и токенизации."""
    tokens = TOKEN_PATTERN.findall(clean_text(text))
    return " ".join(tokens), len(text.split())
