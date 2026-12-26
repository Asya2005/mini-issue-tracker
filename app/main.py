"""Фабрика застосунку Mini Issue Tracker.

Запуск: python -m uvicorn app.main:create_app --factory --host 127.0.0.1
Тести передають власний db_path у tmp_path (NFR-03).
"""

import os
from pathlib import Path

from fastapi import FastAPI

from app.database import Database

DEFAULT_DB_PATH = Path("data") / "app.db"


def create_app(db_path: str | Path | None = None) -> FastAPI:
    path = Path(db_path or os.environ.get("TRACKER_DB", DEFAULT_DB_PATH))
    db = Database(path)
    db.init()

    app = FastAPI(title="Mini Issue Tracker", version="0.2.0")
    app.state.db = db

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    return app
