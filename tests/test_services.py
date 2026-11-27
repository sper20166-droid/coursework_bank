# tests/test_services.py
import json

import pandas as pd

from src.services import (investment_bank, profitable_categories,
                          search_person_transfers, search_phone_numbers,
                          simple_search)

transactions = [
    {"Дата операции": "2021-12-05", "Сумма операции": 1712},
    {"Дата операции": "2021-12-10", "Сумма операции": 100},
    {"Дата операции": "2021-11-10", "Сумма операции": 500},  # не тот месяц
]


def test_investment_bank_50():
    assert investment_bank("2021-12", transactions, 50) == 38 + 0  # 1750-1712 + 100-100


TRANSACTIONS = [
    {"Дата операции": pd.Timestamp("2021-12-05"), "Сумма операции": -1000.0,
     "Категория": "Супермаркеты", "Описание": "Пятёрочка"},
    {"Дата операции": pd.Timestamp("2021-12-10"), "Сумма операции": -250.0,
     "Категория": "Фастфуд", "Описание": "МТС +7 921 112-22-33"},
    {"Дата операции": pd.Timestamp("2021-12-14"), "Сумма операции": -3000.0,
     "Категория": "Переводы", "Описание": "Светлана Т."},
    {"Дата операции": pd.Timestamp("2021-12-20"), "Сумма операции": 5000.0,
     "Категория": "Пополнения", "Описание": "Внесение наличных"},
]


def test_profitable_categories_ignores_income():
    data = json.loads(profitable_categories(TRANSACTIONS, 2021, 12))
    assert data["Супермаркеты"] == 10.0
    assert "Пополнения" not in data


def test_simple_search_case_insensitive():
    data = json.loads(simple_search(TRANSACTIONS, "пятёрОЧКА"))
    assert len(data) == 1 and data[0]["Описание"] == "Пятёрочка"


def test_search_phone_numbers():
    data = json.loads(search_phone_numbers(TRANSACTIONS))
    assert len(data) == 1 and "МТС" in data[0]["Описание"]


def test_search_person_transfers():
    data = json.loads(search_person_transfers(TRANSACTIONS))
    assert len(data) == 1 and data[0]["Описание"] == "Светлана Т."
