"""Сервисы. Используются элементы функционального программирования (map, filter, lambda)."""
import json
import logging
import math
import re
from collections import defaultdict
from typing import Any

logger = logging.getLogger(__name__)

PHONE_PATTERN = re.compile(
    r"(\+7|8)[\s\-(]*(\d{3})[\s\)-]*(\d{3})[\s\-]*(\d{2})[\s\-]*(\d{2})"
)
INDIVIDUAL_PATTERN = re.compile(r"[А-ЯЁ][а-яё]+\s[А-ЯЁ]\.")


def _to_json(data: Any) -> str:
    """json.dumps с запасным вариантом для дат pandas (Timestamp)."""
    return json.dumps(data, ensure_ascii=False, indent=2, default=str)


def profitable_categories(data: list[dict[str, Any]], year: int, month: int) -> str:
    """Сколько кешбэка (1 рубль на 100 рублей трат) принесёт каждая категория за месяц."""
    result = defaultdict(float)
    for t in filter(
        lambda t: (
            t["Дата операции"].year == year
            and t["Дата операции"].month == month
            and t["Сумма операции"] < 0
        ),
        data,
    ):
        result[t["Категория"]] += abs(float(t["Сумма операции"]))
    answer = {
        cat: round(spent / 100, 2)
        for cat, spent in sorted(result.items(), key=lambda x: -x[1])
    }
    return _to_json(answer)


def investment_bank(month: str, transactions: list[dict[str, Any]], limit: int) -> float:
    """Сумма, которую удалось бы отложить в Инвесткопилку за месяц с шагом округления limit."""
    total = 0.0
    for t in filter(
        lambda t: str(t["Дата операции"])[:7] == month and float(t["Сумма операции"]) > 0,
        transactions,
    ):
        amount = float(t["Сумма операции"])
        total += math.ceil(amount / limit) * limit - amount
    return round(total, 2)


def simple_search(transactions: list[dict[str, Any]], query: str) -> str:
    """Поиск по подстроке в описании или категории, без учёта регистра."""
    query_low = query.lower()
    found = list(
        filter(
            lambda t: query_low in str(t.get("Описание", "")).lower()
            or query_low in str(t.get("Категория", "")).lower(),
            transactions,
        )
    )
    return _to_json(found)


def search_phone_numbers(transactions: list[dict[str, Any]]) -> str:
    """Транзакции с мобильными номерами в описании (+7..., 8..., любые разделители)."""
    found = [t for t in transactions if PHONE_PATTERN.search(str(t.get("Описание", "")))]
    return _to_json(found)


def search_person_transfers(transactions: list[dict[str, Any]]) -> str:
    """Переводы физлицам: категория «Переводы» и описание вида «Валерий А.»."""
    found = [
        t
        for t in transactions
        if t.get("Категория") == "Переводы"
        and INDIVIDUAL_PATTERN.search(str(t.get("Описание", "")))
    ]
    return _to_json(found)
