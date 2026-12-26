"""Бізнес-правила Mini Issue Tracker (docs/requirements.md §5–§8).

Сервіс не знає про HTTP: помилки передаються винятками, які маршрути
перетворюють на коди відповіді.
"""

from datetime import datetime, timezone

from app import database
from app.database import Database
from app.schemas import IssueCreate


class NotFoundError(Exception):
    """Заявки не існує → 404."""


def utc_now() -> str:
    """D-09: ISO 8601 UTC із суфіксом Z."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


class IssueService:
    def __init__(self, db: Database) -> None:
        self.db = db

    # --- users ---------------------------------------------------------------
    def list_users(self) -> list[dict]:
        with self.db.transaction() as conn:
            return database.list_users(conn)

    # --- issues: створення й читання (зріз A) -------------------------------
    def create_issue(self, data: IssueCreate) -> dict:
        with self.db.transaction() as conn:
            issue_id = database.insert_issue(
                conn,
                title=data.title,
                description=data.description,
                status="OPEN",
                priority=data.priority,
                created_at=utc_now(),
            )
            return database.get_issue(conn, issue_id)

    def get_issue(self, issue_id: int) -> dict:
        with self.db.transaction() as conn:
            return self._require_issue(conn, issue_id)

    def list_issues(self) -> list[dict]:
        with self.db.transaction() as conn:
            return database.list_issues(conn)

    # --- helpers --------------------------------------------------------------
    @staticmethod
    def _require_issue(conn, issue_id: int) -> dict:
        issue = database.get_issue(conn, issue_id)
        if issue is None:
            raise NotFoundError(f"Issue {issue_id} not found")
        return issue
