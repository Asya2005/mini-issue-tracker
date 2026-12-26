# ЛР2. Реалізація функціональності з AI-асистентом — короткий звіт

**Виконала:** Никифорова А.Д., ПЗПІ-23-7 (команда з однієї особи).
**Версії:** `lab02-skill-v0` → `lab02-ai-draft` → `lab02-implemented`.
**Режим AI:** агентний — Claude Code (desktop), модель Claude Opus 5.5, з доступом до
репозиторію; агент сам запускав лише `pytest` і `ruff`.

## 1. Реалізовані вимоги
FR-01…FR-07 реалізовано повністю (9 маршрутів `api-contract.md` §1–§9), FR-08 — ні (ЛР4).
Структура: `app/main.py` (`create_app(db_path)`), `routes.py`, `schemas.py`, `services.py`,
`database.py`; тести — `tests/`. Кожен тест працює з окремою SQLite-базою в `tmp_path`.
Простежуваність до реальних тестів — `docs/traceability.csv` (7/7 FR = 100 %).

## 2. Результати перевірок
- `python -m pytest -q` → **77 passed** (`reports/lr2/pytest-final.log`): T01–T14 і додаткові AC.
- `python -m ruff check app tests --select E4,E7,E9,F,I` → **All checks passed!** (`reports/lr2/ruff-final.log`).
- Демонстрація через HTTP (`reports/lr2/demo-*.log`): створення двох заявок → призначення
  виконавця 2 → коментар → `CLOSED` → спроба `OPEN` дає **409** → фільтри
  `OPEN&low` і `CLOSED&high` повертають по одній заявці → після перезапуску сервера заявка
  й коментар на місці.

| Сценарій | Тест(и) | Результат |
|---|---|---|
| T01 | `test_t01_create_minimal_body_defaults` | ✅ |
| T02 | `test_t02_title_length_boundaries` (6 випадків) | ✅ |
| T03 | `test_t03_list_and_details_match_created` | ✅ |
| T04 | `test_t04_filter_by_status`, `test_t04_no_matches_returns_empty_list` | ✅ |
| T05 | `test_t05_filter_by_priority`, `test_t05_invalid_filter_value_422` | ✅ |
| T06 | `test_t06_filters_combined_and` | ✅ |
| T07 | `test_t07_partial_patch_keeps_missing_fields`, `test_t07_null_forbidden_for_non_nullable` | ✅ |
| T08 | `test_t08_assign_and_unassign`, `test_t08_unknown_assignee_422` | ✅ |
| T09 | `test_t09_allowed_transitions`, `test_t09_same_status_is_200` | ✅ |
| T10 | `test_t10_closed_cannot_reopen` | ✅ |
| T11 | `test_t11_valid_comment_appears_in_list`, `test_t11_invalid_comment_text_422` | ✅ |
| T12 | `test_t12_comment_unknown_issue_404`, `test_t12_comment_on_closed_allowed` | ✅ |
| T13 | `test_t13_data_survives_restart` | ✅ |
| T14 | `test_t14_empty_unknown_or_status_patch_422` | ✅ |

## 3. Skill tracker-slice
Розміщення: `.agents/skills/tracker-slice/` і копія для Claude Code в `.claude/skills/tracker-slice/`.

**Крок 0 — перевірка вибору Skill.** Поля `name` (`tracker-slice`, збігається з текою) і
`description` (один рядок, < 1024 символів, із межами «коли ні») відповідають формату.
Запити для перевірки (кожен — у новому сеансі агента):

| Запит | Очікування | Фактично |
|---|---|---|
| «Додай PATCH /issues/{id}/status за таблицею станів» | спрацьовує | заповнюється за результатом нового сеансу |
| «Тест T10 падає: CLOSED → OPEN повертає 200. Виправ» | спрацьовує | — " — |
| «Реалізуй додавання коментаря до заявки» | спрацьовує | — " — |
| «Поясни, чим 409 відрізняється від 422» | не спрацьовує | — " — |
| «Онови README: додай команди запуску» | не спрацьовує | — " — |
| «Як створити віртуальне середовище у Windows?» | не спрацьовує | — " — |

Обмеження: у сеансі, де виконувалась реалізація, автоматичний вибір Skill у новому
сеансі не перевірявся — це робиться окремими короткими сеансами і фіксується в таблиці.

**AI-патч зі Skill (крок 5).** Зріз B виконано агентом за процедурою Skill v0: прочитано
`requirements.md` §5–§7 і `api-contract.md` §6–§7 → перелічено T07–T10, T14 → план →
diff у `schemas.py`, `services.py`, `routes.py`, `database.py`, `main.py` → `pytest` і `ruff`
(1 запуск, зелений). Стан збережено тегом **`lab02-ai-draft`** і патчем
`reports/lr2/ai-draft-slice-b.patch`.

Рев'ю AI-draft (коміт «рев'ю AI-draft зрізу B»):
- **Прийнято без змін:** реалізація — матриця переходів як множина дозволених пар,
  `model_dump(exclude_unset=True)` для PATCH, перевірка всього запиту до одного `UPDATE`
  в транзакції, порядок перевірок R-62 (422 довідника раніше за 409).
- **Змінено:** додано пропущені агентом тести AC-04-04 (атомарність), AC-04-05 (PATCH
  `CLOSED` → 409), AC-05-04 (невалідний статус), 3 заборонені клітинки матриці, 404 для
  PATCH; у T08 додано `True` і `1.5` як невалідні `assignee_id`. Код після цього не
  змінювався — усі нові тести пройшли, тобто draft був коректним, але недоперевіреним.
- **Перевірене ризикове місце:** `IssueUpdate` має `title: StrictStr = None`. Перевірено,
  що типове `None` не валідується, а явний `null` дає 422 (`test_t07_null_forbidden_*`).
- **Відхилено:** нічого — зайвих файлів чи залежностей агент не додавав.

**Зміни Skill v0 → v1** (коміт «Skill tracker-slice v1»):
1. Крок 3 процедури: «перелічи **усі** AC зрізу й назви тест для кожного; AC без тесту —
   прогалина в цьому ж diff». *Причина:* у draft зрізу B агент покрив лише сценарії
   T-xx і пропустив три AC (див. рев'ю).
2. `references/slices.md`: у дозволені файли зрізів B і C додано `main.py` (лише для
   обробника нового винятку) і `database.py`. *Причина:* для 409 (`ConflictError`) і 422
   довідника (`InvalidReferenceError`) агенту довелося змінювати `main.py`, якого не було
   в переліку v0, — зміну погоджено вручну.

## 4. Ризикові місця, перевірені вручну
- SQL лише параметризований (`?`), динамічних SQL-рядків немає: `update_issue` пише
  фіксований набір колонок замість збирання `SET` з ключів запиту.
- `PRAGMA foreign_keys = ON` для кожного з'єднання; транзакція з `rollback` на виняток.
- Відповіді помилок не містять traceback/SQL — лише `detail`.
- `create_app` не створюється під час імпорту модуля, тому тести не торкаються `data/app.db`.

## 5. Мікроексперимент AI / без AI
Протокол — `docs/experiment-lr2.csv`. Спільні перевірки `tests/test_predicates.py`
(None — без фільтра, точний збіг, регістр, незмінність входу) написано до реалізації.

| Гілка | Результат |
|---|---|
| `matches_priority`, AI + Skill | ~1 хв до зеленого прогону, 4/4 перевірки з першої спроби, 0 правок, 1 запуск тестів агентом |
| `matches_status`, без AI | виконується студенткою вручну окремо: видалити функцію, написати її самостійно з таймером, запустити ті самі тести й заповнити рядок CSV |

**Обмеження висновків:** одна виконавиця → порівняння послідовне; задачі тривіальні; AI-гілка
означає «AI + Skill». Статистичних висновків із двох реалізацій не робиться: можна лише
сказати, що для однорядкової чистої функції з готовими тестами AI не дає суттєвого виграшу
порівняно з часом на читання й перевірку diff.

## 6. Висновки
Skill зменшив обсяг контексту, який треба передавати вручну (агент сам знайшов потрібні
розділи `docs/`), але перший draft показав, що «пройшли тести» ≠ «покрито всі критерії» —
звідси головна зміна v1. Атомарність PATCH доведено тестом із повторним `GET`.

## 7. Внесок
Никифорова А.Д. — постановка задач агенту, рев'ю diff, рішення щодо прийняття змін, оновлення
Skill, перевірка демонстрації; Claude Code — генерація коду й тестів за Skill.

## 8. Артефакти
`app/`, `tests/`, `.agents/skills/tracker-slice/`, `README.md`, `requirements-lock.txt`,
`docs/experiment-lr2.csv`, `docs/ai-log.md`, `docs/traceability.csv`, `reports/lr2/`.
Теги: `lab02-skill-v0`, `lab02-ai-draft`, `lab02-implemented`.
