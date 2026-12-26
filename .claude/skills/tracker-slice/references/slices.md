# Зрізи Mini Issue Tracker

Шляхи — від кореня репозиторію. Правила не копіюються сюди: читай вказані розділи docs/.
Маршрути — у app/routes.py; фабрика застосунку й обробники винятків → HTTP-коди — у app/main.py.
v1: main.py дозволено змінювати лише для реєстрації обробника нового винятку сервісу.

## A. Створення й читання
- Код (app/): schemas.py, services.py, routes.py, database.py
- Тести (tests/): conftest.py, test_issues.py
- Читати: docs/api-contract.md — §3 POST /issues, §4 GET /issues, §5 GET /issues/{id};
  docs/requirements.md — §4 (контракт полів), R-60, R-61
- Критерії: docs/requirements.md — US-01 (AC-01-01…AC-01-05), US-02 (AC-02-01…AC-02-03)
- Сценарії: T01, T02, T03, T13

## B. Зміни й стани
- Код (app/): schemas.py, services.py, routes.py, database.py, main.py (обробник 409)
- Тести (tests/): test_issues.py
- Читати: docs/requirements.md — §5 (матриця переходів), §6 (PATCH R-30…R-39), §7 (R-62);
  docs/api-contract.md — §6, §7
- Критерії: docs/requirements.md — US-04 (AC-04-01…AC-04-05), US-05 (AC-05-01…AC-05-04),
  US-06 (AC-06-01…AC-06-03)
- Сценарії: T07, T08, T09, T10, T14

## C. Коментарі
- Код (app/): schemas.py, services.py, routes.py, database.py, main.py (обробник 422 довідника)
- Тести (tests/): test_comments.py
- Читати: docs/api-contract.md — §8, §9; docs/requirements.md — §4.3, R-50…R-54
- Критерії: docs/requirements.md — US-07 (AC-07-01…AC-07-05)
- Сценарії: T11, T12

## D. Фільтри
- Код (app/): schemas.py, services.py, routes.py
- Тести (tests/): test_issues.py
- Читати: docs/api-contract.md — §4 GET /issues; docs/requirements.md — R-20…R-23
- Критерії: docs/requirements.md — US-03 (AC-03-01…AC-03-04)
- Сценарії: T04, T05, T06

## E. Рекомендація FR-08 (ЛР4)
- Код (app/): triage.py, providers.py, routes.py (лише маршрут triage), main.py (лише налаштування рушія)
- Дані: data/category_cards.json (4 картки зі сталими ID); data/triage-*.jsonl — лише читати
- Тести (tests/): test_triage.py
- Читати: docs/requirements.md — §12 (R-80…R-86), US-08; docs/api-contract.md — §10
- Критерії: docs/requirements.md — US-08 (AC-08-01…AC-08-10)
- Сценарії: таблиця розділу 5 методички ЛР4; агент — AC-08-08…AC-08-10
- Заборонено: справжні ключі API, мережеві виклики в тестах, зміна заявки з triage
