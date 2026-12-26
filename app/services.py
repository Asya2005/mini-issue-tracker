"""Бізнес-правила Mini Issue Tracker (docs/requirements.md §5–§8).

Сервіс не знає про HTTP: помилки передаються винятками, які маршрути
перетворюють на коди відповіді.
"""

from datetime import datetime, timezone

from app import database
from app.database import Database
from app.schemas import CommentCreate, IssueCreate


class NotFoundError(Exception):
    """Заявки не існує → 404."""


class InvalidReferenceError(Exception):
    """Невідомий користувач у полі (R-06) → 422; повідомлення починається з назви поля."""

    def __init__(self, field: str, value: object) -> None:
        super().__init__(f"{field}: unknown user {value}")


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

    # --- comments (зріз C) ---------------------------------------------------
    def add_comment(self, issue_id: int, data: CommentCreate) -> dict:
        with self.db.transaction() as conn:
            self._require_issue(conn, issue_id)
            self._require_user(conn, "author_id", data.author_id)
            # R-54: коментувати можна й заявку CLOSED
            return database.insert_comment(
                conn,
                issue_id=issue_id,
                author_id=data.author_id,
                text=data.text,
                created_at=utc_now(),
            )

    def list_comments(self, issue_id: int) -> list[dict]:
        with self.db.transaction() as conn:
            self._require_issue(conn, issue_id)
            return database.list_comments(conn, issue_id)

    # --- helpers --------------------------------------------------------------
    @staticmethod
    def _require_issue(conn, issue_id: int) -> dict:
        issue = database.get_issue(conn, issue_id)
        if issue is None:
            raise NotFoundError(f"Issue {issue_id} not found")
        return issue

    @staticmethod
    def _require_user(conn, field: str, user_id: int) -> None:
        if not database.user_exists(conn, user_id):
            raise InvalidReferenceError(field, user_id)
