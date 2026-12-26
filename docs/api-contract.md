# Mini Issue Tracker — API-контракт (ЛР1)

Базова адреса: `http://127.0.0.1:8000`. Формат — JSON, UTF-8. Інтерактивна документація — `/docs`.
Поля, типи, межі й бізнес-правила визначено **лише** в [`requirements.md`](requirements.md):
тут на них даються посилання (`R-xx`, `§`), а не повторні формулювання.

## Спільні угоди

**Ресурс Issue (відповідь)**
```json
{"id": 1, "title": "Login button misaligned", "description": "", "status": "OPEN",
 "priority": "medium", "assignee_id": null, "created_at": "2026-12-26T10:15:00.123456Z"}
```
**Ресурс Comment (відповідь)**
```json
{"id": 1, "issue_id": 1, "author_id": 1, "text": "Reproduced on Chrome", "created_at": "2026-12-26T10:20:00.000000Z"}
```
**Помилки.** Тіло завжди має поле `detail`.
- 404 — `{"detail": "Issue 42 not found"}`
- 409 — `{"detail": "Transition CLOSED -> OPEN is not allowed"}`
- 422 — `{"detail": [{"loc": ["body", "title"], "msg": "...", "type": "..."}]}` (формат FastAPI)
  або `{"detail": "assignee_id: unknown user 999"}` для перевірки довідника (назва поля — на початку, NFR-02).

**Порядок перевірок** для однозначності кодів — `requirements.md` R-62:
422 (форма) → 404 → 422 (користувач) → 409.

## Зведення маршрутів

| # | Метод і шлях | Призначення | Успіх | Помилки |
|---|---|---|---|---|
| 1 | `GET /health` | технічна перевірка запуску | 200 | — |
| 2 | `GET /users` | два тестові користувачі | 200 | — |
| 3 | `POST /issues` | створити заявку (FR-01) | 201 | 422 |
| 4 | `GET /issues` | список, фільтри `status`, `priority` (FR-02) | 200 | 422 |
| 5 | `GET /issues/{id}` | одна заявка (FR-02) | 200 | 404, 422 |
| 6 | `PATCH /issues/{id}` | часткове редагування (FR-03, FR-05) | 200 | 404, 409, 422 |
| 7 | `PATCH /issues/{id}/status` | зміна статусу (FR-04) | 200 | 404, 409, 422 |
| 8 | `POST /issues/{id}/comments` | додати коментар (FR-06) | 201 | 404, 422 |
| 9 | `GET /issues/{id}/comments` | коментарі заявки (FR-06) | 200 | 404, 422 |
| 10 | `POST /issues/{id}/triage` | рекомендація AI (FR-08, ЛР4) | 200 | 404, 422 (нечисловий id) |

`{id}` — додатне ціле; нечислове значення → 422.

---

### 1. `GET /health`
Відповідь 200: `{"status": "ok"}`.

### 2. `GET /users`
Відповідь 200: `[{"id": 1, "name": "Agent A"}, {"id": 2, "name": "Agent B"}]`.

### 3. `POST /issues`
- **Body:** `title` (обов'язкове), `description` (необов'язкове), `priority` (необов'язкове). Межі — §4.2, R-01, R-05.
  Будь-яке інше поле (`id`, `status`, `created_at`, `assignee_id`) → 422 (R-02, R-03, D-02).
- **201:** ресурс Issue.
- **422:** `title` відсутній, `null`, не рядок, після trim < 3 або > 120; `description` > 2000 або `null`; невідомий `priority`; невідоме поле.

Приклад успіху:
```http
POST /issues
{"title": "  Login button misaligned  ", "priority": "high"}
→ 201
{"id": 1, "title": "Login button misaligned", "description": "", "status": "OPEN",
 "priority": "high", "assignee_id": null, "created_at": "2026-12-26T10:15:00.123456Z"}
```
Приклад помилки:
```http
POST /issues
{"title": "ab", "status": "CLOSED"}
→ 422
{"detail": [{"loc": ["body", "title"], "msg": "Value error, title must be 3..120 characters after trimming", ...},
            {"loc": ["body", "status"], "msg": "Extra inputs are not permitted", ...}]}
```

### 4. `GET /issues`
- **Query:** `status` ∈ {`OPEN`,`IN_PROGRESS`,`CLOSED`} (необов'язковий), `priority` ∈ {`low`,`medium`,`high`} (необов'язковий). Разом — AND (R-21).
- **200:** масив Issue в порядку створення (R-20); без збігів — `[]` (R-22).
- **422:** невідоме значення фільтра (D-03).

```http
GET /issues?status=OPEN&priority=high
→ 200
[{"id": 1, "title": "Login button misaligned", "status": "OPEN", "priority": "high", ...}]
```

### 5. `GET /issues/{id}`
- **200:** Issue. **404:** заявки немає. **422:** `id` не ціле.

### 6. `PATCH /issues/{id}`
- **Body:** будь-яка непорожня підмножина `title`, `description`, `priority`, `assignee_id`.
  Поведінка для кожного випадку — **таблиця R-30…R-39** (`requirements.md` §6).
- **200:** оновлена Issue. **404:** R-39. **409:** R-38 (заявка `CLOSED`).
  **422:** R-34, R-35, R-36, R-37, невідомий `assignee_id` (R-06).

```http
PATCH /issues/1
{"assignee_id": 2, "priority": "low"}
→ 200
{"id": 1, ..., "priority": "low", "assignee_id": 2, ...}
```
```http
PATCH /issues/1
{"priority": "high", "assignee_id": 999}
→ 422  {"detail": "assignee_id: unknown user 999"}     # priority у БД залишився "low" (R-37)
```

### 7. `PATCH /issues/{id}/status`
- **Body:** `{"status": "<OPEN|IN_PROGRESS|CLOSED>"}` — єдине обов'язкове поле.
- Результат кожної комбінації — **матриця §5.1** (`requirements.md`).
- **200:** Issue (зокрема без змін, R-41). **404:** заявки немає. **409:** заборонена клітинка матриці (R-42). **422:** R-43.

```http
PATCH /issues/1/status
{"status": "CLOSED"}
→ 200  {"id": 1, ..., "status": "CLOSED", ...}
```
Приклад помилки:
```http
PATCH /issues/1/status
{"status": "OPEN"}
→ 409  {"detail": "Transition CLOSED -> OPEN is not allowed"}   # GET /issues/1 → status CLOSED
```

### 8. `POST /issues/{id}/comments`
- **Body:** `author_id` (обов'язкове, 1 або 2), `text` (обов'язкове, D-07). Інші поля → 422.
- **201:** Comment. Для заявки `CLOSED` дозволено (R-54).
- **404:** заявки немає. **422:** порожній/задовгий `text`, невідомий `author_id`, невідоме поле.

```http
POST /issues/1/comments
{"author_id": 1, "text": "Reproduced on Chrome"}
→ 201  {"id": 1, "issue_id": 1, "author_id": 1, "text": "Reproduced on Chrome", "created_at": "..."}
```
Приклад помилки:
```http
POST /issues/1/comments
{"author_id": 1, "text": "   "}
→ 422  {"detail": [{"loc": ["body", "text"], "msg": "Value error, text must be 1..1000 characters after trimming", ...}]}
```

### 9. `GET /issues/{id}/comments`
- **200:** масив Comment у порядку створення (R-53); без коментарів — `[]`. **404:** заявки немає.

### 10. `POST /issues/{id}/triage` (ЛР4)
Тіло запиту не потрібне. Заявка й коментарі не змінюються (R-81). **404:** заявки немає —
провайдера не викликано. Збій провайдера не дає 5xx: повертається 200 з резервною порадою.

```json
{
  "issue_id": 3,
  "suggestion": {"category": "frontend", "priority": "low",
                 "summary": "Колір рамки кнопки відрізняється від макета. Кнопка та всі інші функції працюють."},
  "source": "rule_based",
  "fallback_used": true,
  "error_code": "disabled",
  "needs_review": true,
  "retrieved_card_ids": [],
  "latency_ms": 1.2
}
```

| Поле | Значення |
|---|---|
| `source` | `llm` \| `mock` \| `rule_based` — джерело фінальної поради (визначає застосунок, не провайдер) |
| `fallback_used`, `error_code` | `false`/`null` за успіху; інакше `true` і `timeout` \| `invalid_output` \| `unavailable` \| `disabled` |
| `needs_review` | завжди `true` |
| `retrieved_card_ids` | ID карток, тексти яких передано провайдеру; без передачі — `[]` |
| `latency_ms` | виміряний час обробки, ≥ 0 |
