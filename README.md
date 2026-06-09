# Парсер вакансий Альфа-Банка

Скрипт собирает все вакансии с сайта [job.alfabank.ru](https://job.alfabank.ru)
через внутренний JSON-API и сохраняет их в один CSV-файл, удобный для открытия
в Excel.

## Возможности

- Постраничный обход API вакансий (`/api/vacancies`).
- Подтягивание справочников (`/api/optionLists`) для расшифровки ID-полей —
  город, бизнес-линия, требуемый опыт, типы занятости.
- Очистка HTML-разметки в текстовых полях (обязанности, требования, условия).
- Дедупликация вакансий по `id`.
- Выгрузка в CSV в кодировке `utf-8-sig` (с BOM) — корректно открывается в Excel.

## Установка

Требуется Python 3.8+.

```bash
# (опционально) виртуальное окружение
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

## Запуск

```bash
# С параметрами по умолчанию -> alfabank_vacancies.csv
python alfabank_vacancies.py

# Свой файл и размер страницы
python alfabank_vacancies.py --output my_file.csv --page-size 100
```

### Параметры

| Параметр      | По умолчанию               | Описание                          |
| ------------- | -------------------------- | --------------------------------- |
| `--output`    | `alfabank_vacancies.csv`   | Имя выходного CSV-файла           |
| `--page-size` | `100`                      | Размер страницы при запросе к API |

## Колонки в CSV

`id`, `code`, `name`, `city`, `business_line`, `experience`, `job_types`,
`archetype`, `group_name`, `min_salary`, `is_hot`, `is_referral`,
`is_internal`, `contact_name`, `contact_phone`, `contact_email`, `created_at`,
`expiration_date`, `duties`, `requirements`, `conditions`, `description`, `url`.

## Дисклеймер

Скрипт обращается к публичному API сайта в образовательных целях. Используйте
его ответственно: между запросами выдерживается небольшая пауза, чтобы не
создавать лишнюю нагрузку на сервер. Соблюдайте условия использования сайта.
