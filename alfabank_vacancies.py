#!/usr/bin/env python3
"""
Парсер вакансий Альфа-Банка (job.alfabank.ru).
Собирает все вакансии через внутренний API и сохраняет в один CSV-файл.

Зависимости: requests
    pip install requests

Запуск:
    python alfabank_vacancies.py
    python alfabank_vacancies.py --output my_file.csv --page-size 100
"""

import argparse
import csv
import html
import re
import sys
import time

import requests

BASE = "https://job.alfabank.ru"
VACANCIES_URL = f"{BASE}/api/vacancies"
OPTIONS_URL = f"{BASE}/api/optionLists"

# Справочники, которые нужно подтянуть для расшифровки ID-полей
OPTION_LISTS = [
    "cities",
    "business_lines",
    "experiences",
    "archetypes",
    "job_types_special",
    "tags",
    "offices",
]

HEADERS = {
    "accept": "application/json",
    "user-agent": "Mozilla/5.0 (compatible; vacancy-parser/1.0)",
}

# Итоговый порядок колонок в CSV
COLUMNS = [
    "id", "code", "name", "city", "business_line", "experience", "job_types",
    "archetype", "group_name", "min_salary", "is_hot", "is_referral",
    "is_internal", "contact_name", "contact_phone", "contact_email",
    "created_at", "expiration_date", "duties", "requirements", "conditions",
    "description", "url",
]


def strip_html(value: str) -> str:
    """Убирает HTML-теги и схлопывает пробелы."""
    if not value:
        return ""
    text = re.sub(r"<br\s*/?>", " ", str(value), flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def fetch_option_maps(session: requests.Session) -> dict:
    """Загружает справочники и строит словари {alias: {id: text}}."""
    params = [("listIds", lst) for lst in OPTION_LISTS]
    resp = session.get(OPTIONS_URL, params=params, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    maps = {}
    for lst in data:
        alias = lst.get("alias") or lst.get("code")
        maps[alias] = {it["id"]: it.get("text", "") for it in lst.get("items", [])}
    return maps


def fetch_all_vacancies(session: requests.Session, page_size: int = 100) -> list:
    """Проходит по всем страницам API и возвращает список вакансий."""
    items = []
    skip = 0
    total = None

    while True:
        resp = session.get(
            VACANCIES_URL,
            params={"take": page_size, "skip": skip},
            headers=HEADERS,
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()

        if total is None:
            total = data.get("total", 0)
            print(f"Всего вакансий по данным API: {total}")

        batch = data.get("items", [])
        if not batch:
            break

        items.extend(batch)
        print(f"  загружено {len(items)} / {total}")
        skip += page_size

        if total and len(items) >= total:
            break

        time.sleep(0.2)  # лёгкая пауза, чтобы не нагружать сервер

    return items


def lookup(maps: dict, name: str, key) -> str:
    return maps.get(name, {}).get(key, key or "")


def lookup_list(maps: dict, name: str, keys) -> str:
    if not isinstance(keys, list):
        return ""
    vals = [lookup(maps, name, k) for k in keys]
    return "; ".join(v for v in vals if v)


def build_record(v: dict, maps: dict) -> dict:
    slug = v.get("slug") or v.get("id")
    return {
        "id": v.get("id", ""),
        "code": v.get("code", ""),
        "name": v.get("name", ""),
        "city": lookup(maps, "cities", v.get("cityId")),
        "business_line": lookup(maps, "business_lines", v.get("businessLineId")),
        "experience": lookup(maps, "experiences", v.get("experienceId")),
        "job_types": lookup_list(maps, "job_types_special", v.get("jobTypeIds")),
        "archetype": v.get("archetypeId", ""),
        "group_name": v.get("groupName", ""),
        "min_salary": v.get("minSalary", ""),
        "is_hot": "да" if v.get("isHot") else "",
        "is_referral": "да" if v.get("isReferral") else "",
        "is_internal": "да" if v.get("isInternal") else "",
        "contact_name": v.get("contactFullName", ""),
        "contact_phone": v.get("contactPhone", ""),
        "contact_email": v.get("contactEmail", ""),
        "created_at": v.get("createdAt", ""),
        "expiration_date": v.get("expirationDate", ""),
        "duties": strip_html(v.get("duties")),
        "requirements": strip_html(v.get("requirements")),
        "conditions": strip_html(v.get("conditions")),
        "description": strip_html(v.get("descriptionText") or v.get("description")),
        "url": f"{BASE}/vacancies/{slug}",
    }


def main():
    parser = argparse.ArgumentParser(description="Парсер вакансий Альфа-Банка")
    parser.add_argument("--output", default="alfabank_vacancies.csv",
                        help="Имя выходного CSV-файла")
    parser.add_argument("--page-size", type=int, default=100,
                        help="Размер страницы при запросе к API")
    args = parser.parse_args()

    session = requests.Session()

    print("Загружаю справочники...")
    maps = fetch_option_maps(session)

    print("Загружаю вакансии...")
    vacancies = fetch_all_vacancies(session, page_size=args.page_size)

    # Дедупликация по id (на случай пересечений между страницами)
    seen = set()
    unique = []
    for v in vacancies:
        vid = v.get("id")
        if vid not in seen:
            seen.add(vid)
            unique.append(v)

    print(f"Уникальных вакансий: {len(unique)}")

    records = [build_record(v, maps) for v in unique]

    # utf-8-sig -> BOM, чтобы корректно открывалось в Excel
    with open(args.output, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(records)

    print(f"Готово! Сохранено {len(records)} вакансий в {args.output}")


if __name__ == "__main__":
    try:
        main()
    except requests.HTTPError as e:
        print(f"Ошибка HTTP: {e}", file=sys.stderr)
        sys.exit(1)
