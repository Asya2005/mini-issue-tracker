ЗВІТ З ЛАБОРАТОРНОЇ РОБОТИ №1
Тема: Вимоги та проєктування з AI-асистентом
Дисципліна: Штучний інтелект у програмній інженерії
Виконала: Никифорова А.Д., ст. гр. ПЗПІ-23-7 (команда з однієї особи)
Репозиторій (один для ЛР1–ЛР4): https://github.com/Asya2005/mini-issue-tracker
Версія ЛР1: тег lab01-spec — https://github.com/Asya2005/mini-issue-tracker/tree/lab01-spec
Короткий звіт у репозиторії: docs/lab-01.md
Звіт за ДСТУ: docs/reports/ЛР1_Никифорова_ПЗПІ-23-7.docx

Що зроблено:
- Специфікація docs/requirements.md: 8 FR, 6 NFR з метриками, контракт даних User/Issue/Comment,
  повна матриця переходів 3x3, правила PATCH з атомарністю, каталог помилок R-62, журнал рішень D-01…D-10.
- 8 user stories, 29 критеріїв приймання Given/When/Then для FR-01…FR-07.
- docs/architecture.md (ER, компоненти, ADR-01, ADR-02), docs/api-contract.md (10 маршрутів).
- Матриця простежуваності docs/traceability.csv: покриття FR-01…FR-07 = 7/7 (100 %).
- AI-журнал docs/ai-log.md (AI-01…AI-03): з 8 пропозицій AI прийнято 3, відхилено 5;
  рев'ю AI знайшло суперечність NFR-02 і прикладу API — виправлено.

Використання AI: Claude Code (Anthropic), модель Claude Opus 5.5; усі звернення,
рішення та перевірки — у docs/ai-log.md.
