from collections import Counter

from api.routers import analytics
from gmail_parser.categorizer import ALL_CATEGORIES


def test_category_counts_include_custom_and_skip_noise(monkeypatch):
    monkeypatch.setattr(analytics, "get_all_category_names", lambda: ALL_CATEGORIES + ["Side Project"])
    counter = Counter({"Side Project": 5, "Travel": 3, "Noise": 9, "Taxes": 0})
    assert analytics._category_counts(counter) == [
        {"category": "Side Project", "count": 5},
        {"category": "Travel", "count": 3},
    ]
