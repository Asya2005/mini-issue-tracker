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


# --- Зріз B: зміни й стани ---------------------------------------------------

def set_status(client, issue_id, value):
    return client.patch(f"/issues/{issue_id}/status", json={"status": value})


def test_t07_partial_patch_keeps_missing_fields(client):
    """T07 / AC-04-01: змінюється лише передане поле."""
    issue = create(client, title="Original title", description="Original description")
    r = client.patch(f"/issues/{issue['id']}", json={"priority": "high"})
    assert r.status_code == 200
    after = client.get(f"/issues/{issue['id']}").json()
    assert after == {**issue, "priority": "high"}


@pytest.mark.parametrize("field", ["title", "priority", "description"])
def test_t07_null_forbidden_for_non_nullable(client, field):
    """T07 / AC-04-02: null для title/priority/description → 422, дані без змін."""
    issue = create(client, title="Keep me")
    r = client.patch(f"/issues/{issue['id']}", json={field: None})
    assert r.status_code == 422
    assert client.get(f"/issues/{issue['id']}").json() == issue


def test_t08_assign_and_unassign(client):
    """T08 / AC-06-01, AC-06-02: призначити 2, зняти null."""
    issue = create(client)
    r = client.patch(f"/issues/{issue['id']}", json={"assignee_id": 2})
    assert r.status_code == 200 and r.json()["assignee_id"] == 2
    r = client.patch(f"/issues/{issue['id']}", json={"assignee_id": None})
    assert r.status_code == 200 and r.json()["assignee_id"] is None


@pytest.mark.parametrize("value", [999, 0, "1", True, 1.5])
def test_t08_unknown_assignee_422(client, value):
    """T08 / AC-06-03: невідомий виконавець → 422, виконавець без змін."""
    issue = create(client)
    client.patch(f"/issues/{issue['id']}", json={"assignee_id": 1})
    r = client.patch(f"/issues/{issue['id']}", json={"assignee_id": value})
    assert r.status_code == 422
    assert client.get(f"/issues/{issue['id']}").json()["assignee_id"] == 1


@pytest.mark.parametrize(
    "current, target",
    [("OPEN", "IN_PROGRESS"), ("OPEN", "CLOSED"), ("IN_PROGRESS", "CLOSED")],
)
def test_t09_allowed_transitions(client, current, target):
    """T09 / AC-05-01: дозволені переходи матриці §5.1."""
    issue = create(client)
    if current != "OPEN":
        assert set_status(client, issue["id"], current).status_code == 200
    r = set_status(client, issue["id"], target)
    assert r.status_code == 200
    assert client.get(f"/issues/{issue['id']}").json()["status"] == target


def test_t09_same_status_is_200(client):
    """T09 / AC-05-02: повтор поточного статусу → 200 без змін."""
    issue = create(client)
    set_status(client, issue["id"], "IN_PROGRESS")
    before = client.get(f"/issues/{issue['id']}").json()
    r = set_status(client, issue["id"], "IN_PROGRESS")
    assert r.status_code == 200
    assert client.get(f"/issues/{issue['id']}").json() == before


def test_t10_closed_cannot_reopen(client):
    """T10 / AC-05-03: CLOSED → OPEN → 409; статус лишився CLOSED."""
    issue = create(client)
    assert set_status(client, issue["id"], "CLOSED").status_code == 200
    r = set_status(client, issue["id"], "OPEN")
    assert r.status_code == 409
    assert "detail" in r.json()
    assert client.get(f"/issues/{issue['id']}").json()["status"] == "CLOSED"


@pytest.mark.parametrize("body", [{}, {"foo": 1}, {"status": "CLOSED"}])
def test_t14_empty_unknown_or_status_patch_422(client, body):
    """T14 / AC-04-03: порожній PATCH, невідоме поле, status через загальний PATCH → 422."""
    issue = create(client)
    r = client.patch(f"/issues/{issue['id']}", json=body)
    assert r.status_code == 422
    assert client.get(f"/issues/{issue['id']}").json() == issue


def test_patch_atomic_on_mixed_valid_and_invalid(client):
    """AC-04-04 / R-37: коректна й некоректна зміна разом → 422, нічого не збережено."""
    issue = create(client, priority="medium")
    client.patch(f"/issues/{issue['id']}", json={"assignee_id": 1})
    before = client.get(f"/issues/{issue['id']}").json()
    r = client.patch(f"/issues/{issue['id']}", json={"priority": "high", "assignee_id": 999})
    assert r.status_code == 422
    assert r.json()["detail"].startswith("assignee_id")
    assert client.get(f"/issues/{issue['id']}").json() == before


def test_patch_closed_issue_409(client):
    """AC-04-05 / R-38: редагування CLOSED → 409, дані без змін."""
    issue = create(client)
    set_status(client, issue["id"], "CLOSED")
    before = client.get(f"/issues/{issue['id']}").json()
    r = client.patch(f"/issues/{issue['id']}", json={"title": "New title"})
    assert r.status_code == 409
    assert client.get(f"/issues/{issue['id']}").json() == before


def test_patch_unknown_issue_404(client):
    """R-39."""
    assert client.patch("/issues/999", json={"title": "Whatever"}).status_code == 404


@pytest.mark.parametrize(
    "path, target",
    [
        (["IN_PROGRESS"], "OPEN"),
        (["CLOSED"], "OPEN"),
        (["CLOSED"], "IN_PROGRESS"),
    ],
)
def test_forbidden_transitions_409(client, path, target):
    """AC-05-03 / R-42: заборонені клітинки матриці §5.1 → 409, статус не змінився."""
    issue = create(client)
    for step in path:
        assert set_status(client, issue["id"], step).status_code == 200
    r = set_status(client, issue["id"], target)
    assert r.status_code == 409
    assert client.get(f"/issues/{issue['id']}").json()["status"] == path[-1]


@pytest.mark.parametrize("body", [{"status": "DONE"}, {"status": "closed"}, {"status": None}, {}])
def test_invalid_status_value_422(client, body):
    """AC-05-04 / R-43."""
    issue = create(client)
    r = client.patch(f"/issues/{issue['id']}/status", json=body)
    assert r.status_code == 422
    assert client.get(f"/issues/{issue['id']}").json()["status"] == "OPEN"


def test_status_unknown_issue_404(client):
    assert client.patch("/issues/999/status", json={"status": "CLOSED"}).status_code == 404


# --- Зріз D: фільтри -----------------------------------------------------------

@pytest.fixture
def four_issues(client):
    """Чотири заявки з усіма комбінаціями OPEN/CLOSED × high/low."""
    made = {}
    for st in ("OPEN", "CLOSED"):
        for pr in ("high", "low"):
            issue = create(client, title=f"{st} {pr} issue", priority=pr)
            if st == "CLOSED":
                set_status(client, issue["id"], "CLOSED")
            made[(st, pr)] = issue["id"]
    return made


def test_t04_filter_by_status(client, four_issues):
    """T04 / AC-03-01: лише заявки зі статусом OPEN."""
    r = client.get("/issues", params={"status": "OPEN"})
    assert r.status_code == 200
    assert [i["id"] for i in r.json()] == [four_issues[("OPEN", "high")], four_issues[("OPEN", "low")]]


def test_t04_no_matches_returns_empty_list(client, four_issues):
    """T04 / AC-03-03: нуль збігів → [] і 200."""
    r = client.get("/issues", params={"status": "IN_PROGRESS"})
    assert r.status_code == 200 and r.json() == []


def test_t05_filter_by_priority(client, four_issues):
    """T05: фільтр priority окремо."""
    ids = [i["id"] for i in client.get("/issues", params={"priority": "low"}).json()]
    assert ids == [four_issues[("OPEN", "low")], four_issues[("CLOSED", "low")]]


@pytest.mark.parametrize("params", [{"priority": "urgent"}, {"priority": "High"}, {"status": "open"}])
def test_t05_invalid_filter_value_422(client, params):
    """T05 / AC-03-04 / D-03: невідоме значення фільтра → 422."""
    assert client.get("/issues", params=params).status_code == 422


def test_t06_filters_combined_and(client, four_issues):
    """T06 / AC-03-02: два фільтри разом — лише перетин."""
    r = client.get("/issues", params={"status": "OPEN", "priority": "high"})
    assert [i["id"] for i in r.json()] == [four_issues[("OPEN", "high")]]
