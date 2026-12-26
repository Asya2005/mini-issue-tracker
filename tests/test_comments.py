"""Сценарії коментарів (зріз C): T11, T12, AC-07-xx."""

import pytest

from app.database import Database


@pytest.fixture
def issue(client):
    r = client.post("/issues", json={"title": "Issue with comments"})
    assert r.status_code == 201
    return r.json()


def test_t11_valid_comment_appears_in_list(client, issue):
    """T11 / AC-07-01: валідний коментар → 201 і є у списку в порядку створення."""
    first = client.post(f"/issues/{issue['id']}/comments", json={"author_id": 1, "text": "Reproduced"})
    second = client.post(f"/issues/{issue['id']}/comments", json={"author_id": 2, "text": "  Fixing  "})
    assert first.status_code == 201 and second.status_code == 201
    body = second.json()
    assert body["issue_id"] == issue["id"]
    assert body["author_id"] == 2
    assert body["text"] == "Fixing"
    assert body["created_at"].endswith("Z")
    listed = client.get(f"/issues/{issue['id']}/comments").json()
    assert [c["id"] for c in listed] == [first.json()["id"], body["id"]]


@pytest.mark.parametrize("text", ["", "   ", "x" * 1001])
def test_t11_invalid_comment_text_422(client, issue, text):
    """T11 / AC-07-02: порожній, пробіли, > 1000 символів → 422."""
    r = client.post(f"/issues/{issue['id']}/comments", json={"author_id": 1, "text": text})
    assert r.status_code == 422
    assert client.get(f"/issues/{issue['id']}/comments").json() == []


def test_comment_max_length_ok(client, issue):
    r = client.post(f"/issues/{issue['id']}/comments", json={"author_id": 1, "text": "x" * 1000})
    assert r.status_code == 201


def test_t12_comment_unknown_issue_404(client):
    """T12 / AC-07-03: коментар до невідомої заявки → 404 (POST і GET)."""
    r = client.post("/issues/999/comments", json={"author_id": 1, "text": "Hello"})
    assert r.status_code == 404
    assert client.get("/issues/999/comments").status_code == 404


def test_t12_comment_on_closed_allowed(client, issue, db_path):
    """T12 / AC-07-04: коментувати CLOSED дозволено (стан підготовлено напряму в тестовій БД)."""
    with Database(db_path).transaction() as conn:
        conn.execute("UPDATE issues SET status = 'CLOSED' WHERE id = ?", (issue["id"],))
    r = client.post(f"/issues/{issue['id']}/comments", json={"author_id": 2, "text": "After close"})
    assert r.status_code == 201


@pytest.mark.parametrize("author_id", [3, 0, "1"])
def test_comment_unknown_author_422(client, issue, author_id):
    """AC-07-05, R-04: невідомий автор або рядок замість цілого → 422."""
    r = client.post(f"/issues/{issue['id']}/comments", json={"author_id": author_id, "text": "Hi"})
    assert r.status_code == 422
    assert "detail" in r.json()
