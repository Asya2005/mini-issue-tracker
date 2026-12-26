"""Бізнес-правила Mini Issue Tracker (docs/requirements.md §5–§8).

Сервіс не знає про HTTP: помилки передаються винятками, які маршрути
перетворюють на коди відповіді.
"""

from datetime import datetime, timezone

from app import database
from app.database import Database
from app.schemas import CommentCreate, IssueCreate, IssueUpdate


class NotFoundError(Exception):
    """Заявки не існує → 404."""


class InvalidReferenceError(Exception):
    """Невідомий користувач у полі (R-06) → 422; повідомлення починається з назви поля."""

    def __init__(self, field: str, value: object) -> None:
        super().__init__(f"{field}: unknown user {value}")


class ConflictError(Exception):
    """Операція суперечить стану заявки → 409."""


# Матриця переходів docs/requirements.md §5.1 (R-40): лише ці пари дозволені;
# повтор поточного статусу — успіх без змін (R-41); решта — 409 (R-42).
ALLOWED_TRANSITIONS = {
    ("OPEN", "IN_PROGRESS"),
    ("OPEN", "CLOSED"),
    ("IN_PROGRESS", "CLOSED"),
}


def matches_status(issue: dict, value: str | None) -> bool:
    """Предикат фільтра status: None — не фільтрувати, інакше точний збіг (R-21)."""
    return value is None or issue["status"] == value


def matches_priority(issue: dict, value: str | None) -> bool:
    """Предикат фільтра priority: None — не фільтрувати, інакше точний збіг (R-21)."""
    return value is None or issue["priority"] == value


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

    def list_issues(self, status: str | None = None, priority: str | None = None) -> list[dict]:
        """R-20…R-22: порядок створення; фільтри разом — AND; без збігів — []."""
        with self.db.transaction() as conn:
            issues = database.list_issues(conn)
        return [
            i for i in issues
            if matches_status(i, status) and matches_priority(i, priority)
        ]

    # --- зміни й стани (зріз B) ---------------------------------------------
    def update_issue(self, issue_id: int, data: IssueUpdate) -> dict:
        """Часткове оновлення R-30…R-39: беруться лише передані поля; усе
        перевіряється до запису, тому невдалий запит нічого не змінює (R-37)."""
        changes = data.model_dump(exclude_unset=True)
        # MUTATION M2: поля, крім assignee_id, записуються окремою транзакцією
        # до перевірки виконавця -> частковий запис після відхиленого PATCH.
        early = {k: v for k, v in changes.items() if k != "assignee_id"}
        if early:
            with self.db.transaction() as conn:
                issue = database.get_issue(conn, issue_id)
                if issue is not None and issue["status"] != "CLOSED":
                    issue.update(early)
                    database.update_issue(conn, issue)
        with self.db.transaction() as conn:
            issue = self._require_issue(conn, issue_id)
            if changes.get("assignee_id") is not None:
                self._require_user(conn, "assignee_id", changes["assignee_id"])
            if issue["status"] == "CLOSED":
                raise ConflictError(f"Issue {issue_id} is CLOSED and cannot be edited")
            issue.update(changes)
            database.update_issue(conn, issue)
            return database.get_issue(conn, issue_id)

    def change_status(self, issue_id: int, new_status: str) -> dict:
        with self.db.transaction() as conn:
            issue = self._require_issue(conn, issue_id)
            current = issue["status"]
            if new_status == current:
                return issue  # R-41
            if (current, new_status) not in ALLOWED_TRANSITIONS:
                raise ConflictError(
                    f"Transition {current} -> {new_status} is not allowed"
                )
            issue["status"] = new_status
            database.update_issue(conn, issue)
            return database.get_issue(conn, issue_id)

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
