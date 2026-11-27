"""Точка входа: запускает обе страницы."""
from src.views import events_page, home_page

if __name__ == "__main__":
    print(home_page("2021-12-20 15:30:00"))
    print(events_page("2021-12-20", "M"))
