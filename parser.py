"""
Сборщик вакансий с портала «Работа России» (Trudvsem.ru) через открытый API.

Собирает вакансии по запросу и сохраняет в CSV. Этот CSV затем используется
скриптом dashboard.py для построения интерактивного дашборда.

Запуск:
    python parser.py
"""

import csv
import sys
import time
from pathlib import Path

import requests

# На Windows консоль по умолчанию плохо печатает кириллицу — переводим в UTF-8.
sys.stdout.reconfigure(encoding="utf-8")

API_URL = "http://opendata.trudvsem.ru/api/v1/vacancies"
HEADERS = {"User-Agent": "vacancies-dashboard/1.0 (educational portfolio project)"}
PER_PAGE = 100        # максимум на страницу, который разрешает API
MAX_RESULTS = 2000    # защитный потолок
DELAY = 0.3           # пауза между запросами, сек


def fetch_page(text: str, offset: int) -> dict:
    """Запрашивает одну страницу результатов (offset — номер страницы с 0)."""
    params = {"text": text, "limit": PER_PAGE, "offset": offset}
    response = requests.get(API_URL, headers=HEADERS, params=params, timeout=15)
    response.raise_for_status()
    return response.json()


def extract_vacancy(item: dict) -> dict:
    """Достаёт нужные поля из одной вакансии (она лежит в ключе 'vacancy')."""
    v = item.get("vacancy", {})
    return {
        "name": v.get("job-name"),
        "employer": (v.get("company") or {}).get("name"),
        "region": (v.get("region") or {}).get("name"),
        "salary_from": v.get("salary_min"),
        "salary_to": v.get("salary_max"),
        "currency": v.get("currency"),
        "schedule": v.get("schedule"),
        "employment": v.get("employment"),
        "url": v.get("vac_url"),
    }


def collect_vacancies(text: str) -> list[dict]:
    """Обходит страницы и собирает список вакансий по запросу."""
    first = fetch_page(text, offset=0)
    total = first.get("meta", {}).get("total", 0)
    print(f"Найдено вакансий по запросу '{text}': {total}")

    results = first.get("results") or {}
    vacancies = [extract_vacancy(i) for i in (results.get("vacancies") or [])]

    limit = min(total, MAX_RESULTS)
    total_pages = (limit + PER_PAGE - 1) // PER_PAGE
    print(f"Страниц к загрузке: {total_pages}")

    for page in range(1, total_pages):
        print(f"  Загружаю страницу {page + 1}/{total_pages}...")
        data = fetch_page(text, offset=page)
        page_vacs = (data.get("results") or {}).get("vacancies") or []
        if not page_vacs:
            break
        vacancies.extend(extract_vacancy(i) for i in page_vacs)
        time.sleep(DELAY)

    return vacancies


def save_to_csv(vacancies: list[dict], path: Path) -> None:
    """Сохраняет вакансии в CSV (utf-8-sig — корректно открывается в Excel)."""
    if not vacancies:
        print("Нечего сохранять: список пуст.")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(vacancies[0].keys()))
        writer.writeheader()
        writer.writerows(vacancies)
    print(f"Готово: сохранено {len(vacancies)} вакансий в {path}")


def main(text: str, output: str) -> None:
    save_to_csv(collect_vacancies(text), Path(output))


if __name__ == "__main__":
    SEARCH_TEXT = "аналитик данных"     # что ищем (меняй под свою задачу)
    OUTPUT_FILE = "data/vacancies.csv"
    main(SEARCH_TEXT, OUTPUT_FILE)
