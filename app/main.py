"""Фабрика застосунку Mini Issue Tracker.

Запуск: python -m uvicorn app.main:create_app --factory --host 127.0.0.1
Тести передають власний db_path у tmp_path (NFR-03).
"""

import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.database import Database
from app.routes import router
from app.services import (
    ConflictError,
    InvalidReferenceError,
    IssueService,
    NotFoundError,
)

DEFAULT_DB_PATH = Path("data") / "app.db"


def create_app(db_path: str | Path | None = None) -> FastAPI:
    path = Path(db_path or os.environ.get("TRACKER_DB", DEFAULT_DB_PATH))
    db = Database(path)
    db.init()

    app = FastAPI(title="Mini Issue Tracker", version="0.2.0")
    app.state.db = db
    app.state.service = IssueService(db)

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
