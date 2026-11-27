# Анализ транзакций — курсовая работа SkyPro

Программа анализа банковских транзакций из Excel-файла: веб-страницы,
сервисы и отчёты.

## Возможности

**Страницы (src/views.py)**
- «Главная»: приветствие по времени суток, сумма и кешбэк по картам,
  топ-5 транзакций, курсы валют, цены акций.
- «События»: траты и поступления за период (неделя/месяц/год/всё время),
  топ-7 категорий, переводы и наличные отдельно, курсы и акции.

**Сервисы (src/services.py)**
- `profitable_categories` — кешбэк 1 рубль за 100 рублей трат по категориям.
- `investment_bank` — «Инвесткопилка»: округление трат до заданного шага.
- `simple_search` — поиск по описанию и категории без учёта регистра.
- `search_phone_numbers` — поиск мобильных номеров в описании (регулярные выражения).
- `search_person_transfers` — переводы физлицам («Имя Ф.»).

**Отчёты (src/reports.py)**
- `spending_by_category` — траты по категории за последние 3 месяца от даты.
- `spending_by_weekday` — траты по дням недели.
- `spending_by_workday` — траты в рабочие и выходные дни.
Все отчёты пишутся в папку reports/ через декоратор.

## Установка

1. Python 3.10+
2. `pip install -r requirements.txt` (или `pip install pandas openpyxl xlrd python-dotenv requests pytest flake8`)
3. Положить файл транзакций в `data/operations.xls`

## Переменные окружения

Скопируйте `.env_template` в `.env` и заполните ключами:
- `EXCHANGE_API_KEY` — apilayer exchangerates_data
- `STOCKS_API_KEY` — twelvedata

## Запуск

```powershell
python -m src.main
