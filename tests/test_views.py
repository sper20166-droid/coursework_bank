# tests/test_views.py
from datetime import datetime
from src.utils import get_greeting


def test_greeting_all_ranges():
    checks = {
        "07:00": "Доброе утро", "11:59": "Доброе утро",
        "12:00": "Добрый день", "17:59": "Добрый день",
        "18:00": "Добрый вечер", "22:59": "Добрый вечер",
        "23:00": "Доброй ночи", "05:59": "Доброй ночи",
    }
    for time_, expected in checks.items():
        assert get_greeting(datetime(2021, 12, 20, *map(int, time_.split(":")))) == expected
