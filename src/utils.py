"""Служебные функции: чтение данных, приветствие, фильтры, внешние API."""
import time
import json
import logging
import os
from datetime import datetime, timedelta
from typing import Any


import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
logging.basicConfig(level=logging.INFO, format=LOG_FORMAT)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OPERATIONS_PATH = os.path.join(BASE_DIR, "data", "operations.xls")
SETTINGS_PATH = os.path.join(BASE_DIR, "user_settings.json")

EXCHANGE_API_KEY = os.getenv("EXCHANGE_API_KEY")
STOCKS_API_KEY = os.getenv("STOCKS_API_KEY")

DATE_FORMATS = ("%d.%m.%Y %H:%M:%S", "%d.%m.%Y", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d")


_CACHE: dict[str, tuple[float, Any]] = {}
CACHE_TTL = 300  # секунд


def _cache_get(key: str) -> Any | None:
    cached = _CACHE.get(key)
    if cached and time.time() - cached[0] < CACHE_TTL:
        return cached[1]
    return None


def _cache_set(key: str, value: Any) -> None:
    _CACHE[key] = (time.time(), value)


def read_excel_file(path: str = OPERATIONS_PATH) -> pd.DataFrame:
    """Читает Excel и приводит даты и суммы к нужным типам."""
    try:
        df = pd.read_excel(path)
    except FileNotFoundError:
        logger.error(f"Файл не найден: {path}")
        raise
    df["Дата операции"] = pd.to_datetime(
        df["Дата операции"], format="%d.%m.%Y %H:%M:%S", errors="coerce"
    )
    df["Сумма платежа"] = pd.to_numeric(df["Сумма платежа"], errors="coerce")
    df = df.dropna(subset=["Дата операции", "Сумма платежа"])
    df["Номер карты"] = df["Номер карты"].astype(str)
    return df


def get_user_settings() -> dict[str, Any]:
    with open(SETTINGS_PATH, encoding="utf-8") as f:
        return json.load(f)


def get_greeting(dt: datetime) -> str:
    """Приветствие по времени: 06–12 утро, 12–18 день, 18–23 вечер, остальное — ночь."""
    if 6 <= dt.hour < 12:
        return "Доброе утро"
    if 12 <= dt.hour < 18:
        return "Добрый день"
    if 18 <= dt.hour < 23:
        return "Добрый вечер"
    return "Доброй ночи"


def parse_date(date_str: str) -> datetime:
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            pass
    raise ValueError(f"Неизвестный формат даты: {date_str}")


def filter_by_range(df: pd.DataFrame, end_dt: datetime, period: str = "M") -> pd.DataFrame:
    """Отбирает транзакции с начала периода (неделя/месяц/год/всё) до end_dt включительно."""
    if period == "M":
        start = end_dt.replace(day=1, hour=0, minute=0, second=0)
    elif period == "W":
        start = (end_dt - timedelta(days=end_dt.weekday())).replace(hour=0, minute=0, second=0)
    elif period == "Y":
        start = end_dt.replace(month=1, day=1, hour=0, minute=0, second=0)
    elif period == "ALL":
        start = datetime.min
    else:
        raise ValueError(f"Неизвестный период: {period}")
    mask = (df["Дата операции"] >= start) & (df["Дата операции"] <= end_dt)
    return df.loc[mask]


def get_currency_rates(currencies: list[str]) -> list[dict[str, Any]]:
    """Курсы валют к рублю с кешем и одной повторной попыткой."""
    cache_key = "rates_" + ",".join(currencies)
    cached = _cache_get(cache_key)
    if cached is not None:
        return cached
    rates: list[dict[str, Any]] = []
    for attempt in range(2):
        try:
            url = "https://api.apilayer.com/exchangerates_data/latest"
            resp = requests.get(url, params={"base": "RUB", "symbols": ",".join(currencies)},
                                headers={"apikey": EXCHANGE_API_KEY}, timeout=20)
            resp.raise_for_status()
            data = resp.json()
            rates = [{"currency": cur, "rate": round(1 / data["rates"][cur], 2)}
                     for cur in currencies]
            break
        except requests.RequestException as err:
            logger.error(f"Ошибка API курсов валют (попытка {attempt + 1}): {err}")
    if not rates:
        rates = [{"currency": cur, "rate": 0.0} for cur in currencies]
    _cache_set(cache_key, rates)
    return rates


def get_stock_prices(stocks: list[str]) -> list[dict[str, Any]]:
    """Цены акций: один пакетный запрос, кеш, пауза между попытками."""
    cache_key = "stocks_" + ",".join(stocks)
    cached = _cache_get(cache_key)
    if cached is not None:
        return cached
    symbols = ",".join(stocks)
    result: list[dict[str, Any]] = []
    for attempt in range(2):
        try:
            resp = requests.get(
                "https://api.twelvedata.com/price",
                params={"symbol": symbols, "apikey": STOCKS_API_KEY},
                timeout=20,
            )
            resp.raise_for_status()
            data = resp.json()
            if not isinstance(data, dict) or "code" in data:
                raise requests.RequestException(f"API вернул ошибку: {data}")
            result = []
            for stock in stocks:
                price = data.get(stock, {}).get("price")
                result.append({"stock": stock, "price": float(price) if price else 0.0})
            if all(item["price"] > 0 for item in result):
                _cache_set(cache_key, result)
                return result
            logger.warning(f"Не по всем тикерам пришли цены (попытка {attempt + 1}): {data}")
        except requests.RequestException as err:
            logger.error(f"Ошибка API акций (попытка {attempt + 1}): {err}")
        time.sleep(30)  # ждём, пока освободится минутное окно лимита
    if not result:
        result = [{"stock": stock, "price": 0.0} for stock in stocks]
    _cache_set(cache_key, result)
    return result
