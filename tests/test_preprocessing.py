from app.ml.preprocessing import prepare_features


def test_financial_tokens() -> None:
    assert prepare_features("$AAPL didn't fall 3.5%") == ("$aapl didn't fall 3.5%", 4)


def test_original_word_count() -> None:
    assert prepare_features("AT&amp;T 🚀 www.example.com") == ("at&t urltoken", 3)
