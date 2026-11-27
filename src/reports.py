"""Отчёты + декоратор записи результата в файл."""
import json
import logging
import os
from datetime import datetime, timedelta
from functools import wraps
from typing import Callable, Optional

import pandas as pd

logger = logging.getLogger(__name__)
REPORTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "reports")
os.makedirs(REPORTS_DIR, exist_ok=True)


def save_report(file_name: Optional[str] = None) -> Callable:
    """Декоратор: без параметра пишет в файл по умолчанию, с параметром — в указанный файл."""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            result = func(*args, **kwargs)
            name = file_name or f"{func.__name__}_report.json"
            path = os.path.join(REPORTS_DIR, name)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2, default=str)
            logger.info(f"Отчет сохранен: {path}")
            return result
        return wrapper
    return decorator


def _last_three_months(df: pd.DataFrame, date: Optional[str]) -> pd.DataFrame:
    end = datetime.strptime(date, "%d.%m.%Y") if date else datetime.now()
    start = end - timedelta(days=91)
    mask = (df["Дата операции"] >= start) & (df["Дата операции"] <= end)
    return df.loc[mask]


@save_report()
def spending_by_category(transactions: pd.DataFrame, category: str,
                         date: Optional[str] = None) -> pd.DataFrame:
    df = _last_three_months(transactions, date)
    cols = ["Дата операции", "Сумма платежа", "Категория", "Описание"]
    return df[df["Категория"] == category][cols]


@save_report()
def spending_by_weekday(transactions: pd.DataFrame, date: Optional[str] = None) -> pd.DataFrame:
    df = _last_three_months(transactions, date)
    df = df[df["Сумма платежа"] > 0].copy()
    df["weekday"] = df["Дата операции"].dt.dayofweek  # 0 — понедельник
    return df.groupby("weekday")["Сумма платежа"].mean().round(2).reset_index()


@save_report()
def spending_by_workday(transactions: pd.DataFrame, date: Optional[str] = None) -> pd.DataFrame:
    df = _last_three_months(transactions, date)
    df = df[df["Сумма платежа"] > 0].copy()
    df["day_type"] = df["Дата операции"].dt.weekday.map(
        lambda w: "выходной" if w >= 5 else "рабочий"
    )
    return df.groupby("day_type")["Сумма платежа"].mean().round(2).reset_index()
