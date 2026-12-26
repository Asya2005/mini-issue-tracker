"""Приймальні сценарії заявок (ЛР2, розділ 5). ID сценаріїв — у назвах і docstring."""

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


def create(client, **body):
    body.setdefault("title", "Default issue")
    r = client.post("/issues", json=body)
    assert r.status_code == 201, r.text
    return r.json()


# --- Зріз A: створення й читання --------------------------------------------

def test_t01_create_minimal_body_defaults(client):
    """T01 / AC-01-01: мінімальне тіло → 201, id, OPEN, medium, порожній опис."""
    r = client.post("/issues", json={"title": "Login button"})
    assert r.status_code == 201
    issue = r.json()
    assert isinstance(issue["id"], int)
    assert issue["status"] == "OPEN"
    assert issue["priority"] == "medium"
    assert issue["description"] == ""
    assert issue["assignee_id"] is None
    assert issue["created_at"].endswith("Z")


@pytest.mark.parametrize(
    "title, expected",
    [("ab", 422), ("abc", 201), ("x" * 120, 201), ("x" * 121, 422), ("  ab  ", 422), ("  abc  ", 201)],
)
def test_t02_title_length_boundaries(client, title, expected):
    """T02 / AC-01-02: довжина після trim 2/3/120/121."""
    r = client.post("/issues", json={"title": title})
    assert r.status_code == expected
    if expected == 201:
        assert r.json()["title"] == title.strip()
    else:
        assert client.get("/issues").json() == []


def test_t03_list_and_details_match_created(client):
    """T03 / AC-02-01, AC-02-02: список і деталі відповідають створеним; невідомий id → 404."""
    a = create(client, title="First issue", description="desc A", priority="high")
    b = create(client, title="Second issue")
    listed = client.get("/issues").json()
    assert [i["id"] for i in listed] == [a["id"], b["id"]]
    assert client.get(f"/issues/{a['id']}").json() == a
    r = client.get("/issues/9999")
    assert r.status_code == 404
    assert "detail" in r.json()


def test_t13_data_survives_restart(db_path):
    """T13 / AC-01-05: повторний запуск із тим самим файлом БД зберігає заявку."""
    with TestClient(create_app(db_path)) as first:
        created = create(first, title="Persistent issue")
    with TestClient(create_app(db_path)) as second:
        assert second.get(f"/issues/{created['id']}").json() == created
        assert len(second.get("/users").json()) == 2


def test_list_empty(client):
    """AC-02-03: без заявок → []."""
    r = client.get("/issues")
    assert r.status_code == 200 and r.json() == []


def test_users_reference(client):
    assert client.get("/users").json() == [
        {"id": 1, "name": "Agent A"},
        {"id": 2, "name": "Agent B"},
    ]


@pytest.mark.parametrize("field", ["status", "id", "created_at", "assignee_id"])
def test_create_rejects_system_and_unknown_fields(client, field):
    """AC-01-03, R-02, D-02: клієнт не задає системні поля."""
    r = client.post("/issues", json={"title": "Valid title", field: "OPEN"})
    assert r.status_code == 422
    assert client.get("/issues").json() == []


@pytest.mark.parametrize("length, expected", [(2000, 201), (2001, 422)])
def test_description_length_boundary(client, length, expected):
    """AC-01-04."""
    r = client.post("/issues", json={"title": "Valid title", "description": "d" * length})
    assert r.status_code == expected


@pytest.mark.parametrize("body", [{"title": None}, {"title": 123}, {}, {"title": "ok title", "priority": "High"}])
def test_create_invalid_types(client, body):
    """R-04, регістр enum важливий."""
    assert client.post("/issues", json=body).status_code == 422
