"""Фабрика застосунку Mini Issue Tracker.

Запуск: python -m uvicorn app.main:create_app --factory --host 127.0.0.1
Тести передають власний db_path у tmp_path (NFR-03).

Налаштування FR-08 (ЛР4) читаються під час запуску зі змінних середовища:
  TRACKER_PROVIDER     disabled (типово) | mock | llm
  TRACKER_TRIAGE_MODE  pipeline (типово) | agent
  TRACKER_MOCK_FILE    для mock: JSON-список відповідей двійника ("!timeout", "!unavailable" — збої)
  TRACKER_LLM_URL, TRACKER_LLM_MODEL  для llm (локальна Ollama); ключі — лише поза Git
"""

import json
import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.database import Database
from app.providers import MockLLM, OllamaProvider, ProviderUnavailable
from app.routes import router
from app.services import (
    ConflictError,
    InvalidReferenceError,
    IssueService,
    NotFoundError,
)
from app.triage import TriageEngine

DEFAULT_DB_PATH = Path("data") / "app.db"


def mock_from_file(path: str) -> MockLLM:
    special = {"!timeout": TimeoutError("mock timeout"),
               "!unavailable": ProviderUnavailable("mock unavailable")}
    items = json.loads(Path(path).read_text(encoding="utf-8"))
    return MockLLM(*(special.get(item, item) for item in items))


def triage_engine_from_env() -> TriageEngine:
    mode = os.environ.get("TRACKER_PROVIDER", "disabled")
    algorithm = os.environ.get("TRACKER_TRIAGE_MODE", "pipeline")
    provider = None
    if mode == "mock":
        mock_file = os.environ.get("TRACKER_MOCK_FILE")
        provider = mock_from_file(mock_file) if mock_file else MockLLM()
    elif mode == "llm":
        provider = OllamaProvider(
            os.environ.get("TRACKER_LLM_URL", "http://127.0.0.1:11434"),
            os.environ.get("TRACKER_LLM_MODEL", "qwen2.5:3b"),
        )
    return TriageEngine(provider=provider, provider_mode=mode, algorithm=algorithm)


def create_app(db_path: str | Path | None = None, *,
               triage_engine: TriageEngine | None = None) -> FastAPI:
    path = Path(db_path or os.environ.get("TRACKER_DB", DEFAULT_DB_PATH))
    db = Database(path)
    db.init()

    app = FastAPI(title="Mini Issue Tracker", version="0.3.0")
    app.state.db = db
    app.state.service = IssueService(db)
    app.state.triage = triage_engine or triage_engine_from_env()

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.exception_handler(NotFoundError)
    def not_found(_: Request, exc: NotFoundError) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @app.exception_handler(InvalidReferenceError)
    def invalid_reference(_: Request, exc: InvalidReferenceError) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": str(exc)})

    @app.exception_handler(ConflictError)
    def conflict(_: Request, exc: ConflictError) -> JSONResponse:
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    app.include_router(router)
    return app
