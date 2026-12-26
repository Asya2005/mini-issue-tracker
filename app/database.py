"""Збереження даних у SQLite (docs/architecture.md §2, ADR-01).

Лише параметризовані запити; бізнес-правил тут немає.
"""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS issues (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    status      TEXT NOT NULL CHECK (status IN ('OPEN', 'IN_PROGRESS', 'CLOSED')),
    priority    TEXT NOT NULL CHECK (priority IN ('low', 'medium', 'high')),
    assignee_id INTEGER REFERENCES users(id),
    created_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS comments (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    issue_id   INTEGER NOT NULL REFERENCES issues(id),
    author_id  INTEGER NOT NULL REFERENCES users(id),
    text       TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""

SEED_USERS = ((1, "Agent A"), (2, "Agent B"))


class Database:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    @contextmanager
    def transaction(self):
        """Одна транзакція: commit при успіху, rollback при будь-якому винятку."""
        conn = self.connect()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init(self) -> None:
        """Створює таблиці й користувачів; повторний виклик нічого не дублює (R-61)."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.transaction() as conn:
            conn.executescript(SCHEMA)
            conn.executemany(
                "INSERT OR IGNORE INTO users (id, name) VALUES (?, ?)", SEED_USERS
            )


def row_to_dict(row: sqlite3.Row | None) -> dict | None:
    return dict(row) if row is not None else None


# --- users -------------------------------------------------------------------

def list_users(conn: sqlite3.Connection) -> list[dict]:
    return [dict(r) for r in conn.execute("SELECT id, name FROM users ORDER BY id")]


def user_exists(conn: sqlite3.Connection, user_id: int) -> bool:
    row = conn.execute("SELECT 1 FROM users WHERE id = ?", (user_id,)).fetchone()
    return row is not None


# --- issues ------------------------------------------------------------------

def insert_issue(
    conn: sqlite3.Connection,
    *,
    title: str,
    description: str,
    status: str,
    priority: str,
    created_at: str,
) -> int:
    cur = conn.execute(
        "INSERT INTO issues (title, description, status, priority, assignee_id, created_at)"
        " VALUES (?, ?, ?, ?, NULL, ?)",
        (title, description, status, priority, created_at),
    )
    return cur.lastrowid


def get_issue(conn: sqlite3.Connection, issue_id: int) -> dict | None:
    row = conn.execute(
        "SELECT id, title, description, status, priority, assignee_id, created_at"
        " FROM issues WHERE id = ?",
        (issue_id,),
    ).fetchone()
    return row_to_dict(row)


def list_issues(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        "SELECT id, title, description, status, priority, assignee_id, created_at"
        " FROM issues ORDER BY id"
    )
    return [dict(r) for r in rows]


def update_issue(conn: sqlite3.Connection, issue: dict) -> None:
    """Записує повний набір редагованих полів однієї заявки (один UPDATE)."""
    conn.execute(
        "UPDATE issues SET title = ?, description = ?, priority = ?, assignee_id = ?,"
        " status = ? WHERE id = ?",
        (
            issue["title"],
            issue["description"],
            issue["priority"],
            issue["assignee_id"],
            issue["status"],
            issue["id"],
        ),
    )


# --- comments ----------------------------------------------------------------

def insert_comment(
    conn: sqlite3.Connection, *, issue_id: int, author_id: int, text: str, created_at: str
) -> dict:
    cur = conn.execute(
        "INSERT INTO comments (issue_id, author_id, text, created_at) VALUES (?, ?, ?, ?)",
        (issue_id, author_id, text, created_at),
    )
    row = conn.execute(
        "SELECT id, issue_id, author_id, text, created_at FROM comments WHERE id = ?",
        (cur.lastrowid,),
    ).fetchone()
    return dict(row)


def list_comments(conn: sqlite3.Connection, issue_id: int) -> list[dict]:
    rows = conn.execute(
        "SELECT id, issue_id, author_id, text, created_at FROM comments"
        " WHERE issue_id = ? ORDER BY id",
        (issue_id,),
    )
    return [dict(r) for r in rows]
