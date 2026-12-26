# Mini Issue Tracker

Навчальний проєкт дисципліни «Штучний інтелект у програмній інженерії» (ЛР1–ЛР4).
Виконала: Никифорова А.Д., ПЗПІ-23-7. Локальний REST-сервіс обліку заявок
(FastAPI + SQLite). Лише для локального запуску із синтетичними даними.

| ЛР | Тема | Тег | Звіт |
|---|---|---|---|
| 1 | Вимоги та проєктування з AI | `lab01-spec` | [docs/lab-01.md](docs/lab-01.md) |
| 2 | Реалізація з AI-асистентом і Skill | `lab02-implemented` | [docs/lab-02.md](docs/lab-02.md) |
| 3 | Тестування, налагодження й безпека | `lab03-verified` | [docs/lab-03.md](docs/lab-03.md) |

## Встановлення (Python 3.13)

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
```
Якщо політика PowerShell забороняє `Activate.ps1`, викликайте `.venv\Scripts\python.exe` напряму, як нижче.

## Запуск

```powershell
.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --host 127.0.0.1
```
Документація API: <http://127.0.0.1:8000/docs>. База — `data/app.db` (не комітиться);
інший файл можна задати змінною `TRACKER_DB`.

## Перевірки

```powershell
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m ruff check app tests --select E4,E7,E9,F,I
```
Покриття й безпека (ЛР3):
```powershell
.venv\Scripts\python.exe -m pytest --cov=app --cov-branch --cov-report=term-missing
.venv\Scripts\python.exe -m bandit -r app
```
Тести створюють окрему тимчасову БД для кожного тесту (`tmp_path`) і не торкаються `data/app.db`.

## Приклад API

```powershell
curl.exe -X POST http://127.0.0.1:8000/issues -H "Content-Type: application/json" -d "{\"title\":\"Login button misaligned\",\"priority\":\"high\"}"
curl.exe "http://127.0.0.1:8000/issues?status=OPEN&priority=high"
```

| Метод і шлях | Призначення |
|---|---|
| `GET /health`, `GET /users` | перевірка запуску; два тестові користувачі |
| `POST /issues`, `GET /issues`, `GET /issues/{id}` | створення, список із фільтрами `status`/`priority`, одна заявка |
| `PATCH /issues/{id}` | часткове редагування `title`, `description`, `priority`, `assignee_id` |
| `PATCH /issues/{id}/status` | зміна статусу за матрицею переходів |
| `POST`/`GET /issues/{id}/comments` | коментарі |

Повний контракт — [docs/api-contract.md](docs/api-contract.md); правила — [docs/requirements.md](docs/requirements.md).

## AI-асистент і Skill
Skill `tracker-slice` лежить у `.agents/skills/tracker-slice/` (Codex, Copilot, Cursor тощо);
для Claude Code — копія в `.claude/skills/tracker-slice/` (символьні посилання на Windows
потребують прав адміністратора, тому використано копію). Журнал звернень — [docs/ai-log.md](docs/ai-log.md).

## Навчальні обмеження
Автентифікації немає: `assignee_id` і `author_id` — довідник із двох тестових користувачів,
а не підтвердження особи. Немає видалення, пагінації, пошуку, Docker і розгортання.
