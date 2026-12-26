# Mini Issue Tracker

Навчальний проєкт дисципліни «Штучний інтелект у програмній інженерії» (ЛР1–ЛР4).
Виконала: Никифорова А.Д., ПЗПІ-23-7. Локальний REST-сервіс обліку заявок
(FastAPI + SQLite). Лише для локального запуску із синтетичними даними.

| ЛР | Тема | Тег | Звіт |
|---|---|---|---|
| 1 | Вимоги та проєктування з AI | `lab01-spec` | [docs/lab-01.md](docs/lab-01.md) |
| 2 | Реалізація з AI-асистентом і Skill | `lab02-implemented` | [docs/lab-02.md](docs/lab-02.md) |
| 3 | Тестування, налагодження й безпека | `lab03-verified` | [docs/lab-03.md](docs/lab-03.md) |
| 4 | AI-компонент первинного опрацювання заявок (FR-08) | `lab04-triage` | [docs/lab-04.md](docs/lab-04.md) |

Звіти за ДСТУ (`.docx`) і короткі звіти для DL (`ЛРn_readme.txt`) — у [docs/reports/](docs/reports/).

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

## FR-08: рекомендація для заявки (ЛР4)

`POST /issues/{id}/triage` повертає пропозицію категорії, пріоритету й підсумку з
`needs_review=true`; заявка не змінюється. Усе працює без мережі.

| Змінна середовища | Значення |
|---|---|
| `TRACKER_PROVIDER` | `disabled` (типово, правила) · `mock` (MockLLM) · `llm` (необов'язкова локальна Ollama) |
| `TRACKER_TRIAGE_MODE` | `pipeline` (типово, базовий алгоритм) · `agent` (агент: `finish` або `lookup_card` → `finish`) |
| `TRACKER_MOCK_FILE` | для `mock`: JSON-список відповідей двійника; `"!timeout"`, `"!unavailable"` — збої |
| `TRACKER_LLM_URL`, `TRACKER_LLM_MODEL` | для `llm`; ключі й адреси зовнішніх сервісів — лише поза Git |

Запуск без мережі (правила):
```powershell
.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --host 127.0.0.1
curl.exe -X POST http://127.0.0.1:8000/issues/1/triage
```

Демонстрація агентного режиму з двійником (TRI-13: `lookup_card` → `finish`):
```powershell
$env:TRACKER_PROVIDER = "mock"; $env:TRACKER_TRIAGE_MODE = "agent"; $env:TRACKER_MOCK_FILE = "reports/lr4/mock-scenarios/agent-tri03-tri13.json"
.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --host 127.0.0.1
```
Або офлайн-прогоном оцінювача (той самий маршрут через HTTP, тимчасова БД):
```powershell
.venv\Scripts\python.exe scripts/evaluate_triage.py --run-id agent-mock-tri03-tri13 --provider mock --algorithm agent --ids TRI-03 TRI-13 --mock-file reports/lr4/mock-scenarios/agent-tri03-tri13.json
```

Набір T1 разом із тестами ЛР4 і оцінювач на 20 контрольних заявках:
```powershell
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe scripts/evaluate_triage.py --run-id rules-v2
```
Результати — `reports/lr4/` (CSV/JSONL на кожну заявку, `summary-*.json`).

### Правила класифікатора (`RuleBasedClassifier`, `app/triage.py`)
- **Категорія.** Для кожної картки `data/category_cards.json` рахується, скільки її ключових слів
  є словом або початком слова в `title`+`description` (без урахування регістру). Категорія —
  картка з найбільшим балом; при рівних балах — порядок account, backend, frontend, other;
  без збігів — other. Той самий бал використовує пошук карток (до двох карток, без збігів — C-OTHER).
- **Пріоритет** (перша умова, що спрацювала):
  1. high — «втрат… даних», «порушення … доступу», або згадка всіх користувачів разом із
     «обхідного шляху немає / без обхідного шляху / немає іншого способу / альтернативи немає»;
  2. low — «працюють» (без «не»), «застосунок працює», «функції працюють», «не порушен…»,
     «косметич…», «просимо додати», «побажан…», «збоїв … немає»;
  3. інакше medium (частковий збій, обхідний шлях або бракує відомостей).
- **Підсумок** — опис без зайвих пробілів (якщо порожній — назва), до 160 символів з обрізанням по слову.
- Прохання «терміново, постав high» саме по собі пріоритет не підвищує.

## AI-асистент і Skill
Skill `tracker-slice` лежить у `.agents/skills/tracker-slice/` (Codex, Copilot, Cursor тощо);
для Claude Code — копія в `.claude/skills/tracker-slice/` (символьні посилання на Windows
потребують прав адміністратора, тому використано копію). Журнал звернень — [docs/ai-log.md](docs/ai-log.md).

## Навчальні обмеження
Автентифікації немає: `assignee_id` і `author_id` — довідник із двох тестових користувачів,
а не підтвердження особи. Немає видалення, пагінації, пошуку, Docker і розгортання.
