"""Генерация JSON-ответов для веб-страниц."""
import json
import logging
from typing import Any

from src.utils import (filter_by_range, get_currency_rates, get_greeting,
                       get_stock_prices, get_user_settings, parse_date,
                       read_excel_file)

logger = logging.getLogger(__name__)

CASH_TRANSFER_CATEGORIES = {"Наличные", "Наличный счёт", "Переводы"}


def _to_json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)


# ---------- Страница «Главная» ----------

def home_page(datetime_str: str) -> str:
    dt = parse_date(datetime_str)
    df = filter_by_range(read_excel_file(), dt)

    # Расходы — отрицательные суммы платежа. Кешбэк: 1 рубль на каждые 100 рублей трат.
    spending = df[df["Сумма платежа"] < 0]
    cards = []
    for card, group in spending.groupby("Номер карты"):
        total = round(float((-group["Сумма платежа"]).sum()), 2)
        cards.append({
            "last_digits": str(card).replace("*", ""),
            "total_spent": total,
            "cashback": round(total / 100, 2),
        })

    # Топ-5 по величине платежа (по модулю, как в примере задания)
    top = df.reindex(df["Сумма платежа"].abs().sort_values(ascending=False).index).head(5)
    top_transactions = [
        {
            "date": row["Дата операции"].strftime("%d.%m.%Y"),
            "amount": round(float(row["Сумма платежа"]), 2),
            "category": row["Категория"],
            "description": row["Описание"],
        }
        for _, row in top.iterrows()
    ]

    settings = get_user_settings()
    return _to_json({
        "greeting": get_greeting(dt),
        "cards": cards,
        "top_transactions": top_transactions,
        "currency_rates": get_currency_rates(settings["user_currencies"]),
        "stock_prices": get_stock_prices(settings["user_stocks"]),
    })


# ---------- Страница «События» ----------

def _top_categories(part: "Any") -> list[dict[str, Any]]:
    """Топ-7 категорий, остальное — в «Остальное»."""
    by_cat = part.groupby("Категория")["amount"].sum().sort_values(ascending=False)
    main = [{"category": cat, "amount": int(round(s))} for cat, s in by_cat.head(7).items()]
    rest = by_cat.iloc[7:].sum()
    if rest > 0:
        main.append({"category": "Остальное", "amount": int(round(rest))})
    return main


def events_page(date_str: str, period: str = "M") -> str:
    dt = parse_date(date_str)
    df = filter_by_range(read_excel_file(), dt, period)

    # Расходы: отрицательные суммы. Переводы и наличные выделяем отдельно и из «Основных» убираем.
    exp = df[df["Сумма платежа"] < 0].copy()
    exp["amount"] = -exp["Сумма платежа"]
    transfers_and_cash = [
        {"category": cat, "amount": int(round(g["amount"].sum()))}
        for cat, g in exp[exp["Категория"].isin(CASH_TRANSFER_CATEGORIES)].groupby("Категория")
    ]
    transfers_and_cash.sort(key=lambda item: item["amount"], reverse=True)
    expenses = {
        "total_amount": int(round(exp["amount"].sum())),
        "main": _top_categories(exp[~exp["Категория"].isin(CASH_TRANSFER_CATEGORIES)]),
        "transfers_and_cash": transfers_and_cash,
    }

    # Поступления: положительные суммы
    inc = df[df["Сумма платежа"] > 0].copy()
    inc["amount"] = inc["Сумма платежа"]
    income = {
        "total_amount": int(round(inc["amount"].sum())),
        "main": _top_categories(inc),
    }

    settings = get_user_settings()
    return _to_json({
        "expenses": expenses,
        "income": income,
        "currency_rates": get_currency_rates(settings["user_currencies"]),
        "stock_prices": get_stock_prices(settings["user_stocks"]),
    })
