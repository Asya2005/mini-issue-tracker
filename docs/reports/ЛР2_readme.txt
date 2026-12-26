ЗВІТ З ЛАБОРАТОРНОЇ РОБОТИ №2
Тема: Реалізація функціональності з AI-асистентом
Дисципліна: Штучний інтелект у програмній інженерії
Виконала: Никифорова А.Д., ст. гр. ПЗПІ-23-7 (команда з однієї особи)
Репозиторій (один для ЛР1–ЛР4): https://github.com/Asya2005/mini-issue-tracker
Версія ЛР2: тег lab02-implemented — https://github.com/Asya2005/mini-issue-tracker/tree/lab02-implemented
Короткий звіт у репозиторії: docs/lab-02.md
Звіт за ДСТУ: docs/reports/ЛР2_Никифорова_ПЗПІ-23-7.docx

Що зроблено:
- FastAPI + SQLite, FR-01…FR-07, 9 маршрутів; запуск і тести — README.md.
- Skill tracker-slice: .agents/skills/tracker-slice/ (+ копія .claude/skills/), v0 -> v1.
- AI-патч зрізу B за Skill: тег lab02-ai-draft, рев'ю додало тести для 3 пропущених AC.
- pytest: 77 passed; ruff: All checks passed; логи і демонстрація — reports/lr2/.
- Мікроексперимент AI/без AI: docs/experiment-lr2.csv.
- Теги: lab02-skill-v0, lab02-ai-draft, lab02-implemented.

Використання AI: Claude Code (Anthropic), модель Claude Opus 5.5; усі звернення,
рішення та перевірки — у docs/ai-log.md.
