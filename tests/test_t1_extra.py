"""Доповнення T1 (ЛР3): прогалини T0 відносно критеріїв ЛР1.

Походження кожного тесту — у docstring: [AI] прийнято без змін, [AI→змінено] виправлено
під час рев'ю оракулів, [рев'ю] додано під час рев'ю. Чернетка — reports/lr3/t-ai-draft.txt.
"""

import pytest

STATUSES = ["OPEN", "IN_PROGRESS", "CLOSED"]
ALLOWED = {("OPEN", "IN_PROGRESS"), ("OPEN", "CLOSED"), ("IN_PROGRESS", "CLOSED")}
PATH_TO = {"OPEN": [], "IN_PROGRESS": ["IN_PROGRESS"], "CLOSED": ["CLOSED"]}


def new_issue(client, **body):
    body.setdefault("title", "Extra issue")
    r = client.post("/issues", json=body)
    assert r.status_code == 201
    return r.json()


@pytest.mark.parametrize("current", STATUSES)
@pytest.mark.parametrize("target", STATUSES)
def test_full_transition_matrix(client, current, target):
    """[AI→змінено] AC-05-01…AC-05-03: усі 9 клітинок матриці §5.1.

    Рев'ю: кроки підготовки тепер перевіряються (інакше CLOSED→CLOSED проходив би й тоді,
    коли закриття не спрацювало); для «без змін» порівнюється вся заявка.
    """
    issue = new_issue(client)
    for step in PATH_TO[current]:
        assert client.patch(f"/issues/{issue['id']}/status", json={"status": step}).status_code == 200
    before = client.get(f"/issues/{issue['id']}").json()
    assert before["status"] == current
    r = client.patch(f"/issues/{issue['id']}/status", json={"status": target})
    after = client.get(f"/issues/{issue['id']}").json()
    if current == target:
        assert r.status_code == 200
        assert after == before
    elif (current, target) in ALLOWED:
        assert r.status_code == 200
        assert after == {**before, "status": target}
    else:
        assert r.status_code == 409
        assert after == before


@pytest.mark.parametrize("title", ["O'Brien", "Save button"])
def test_title_with_apostrophe_saved_exactly(client, title):
    """[AI] FR-07 / R-01: назва з апострофом зберігається без змін (контроль — Save button)."""
    issue = new_issue(client, title=title)
    assert issue["title"] == title
    assert client.get(f"/issues/{issue['id']}").json()["title"] == title


@pytest.mark.parametrize("title, expected", [("ab", 422), ("  abc  ", 200), ("y" * 121, 422)])
def test_patch_title_boundaries(client, title, expected):
    """[AI→змінено] AC-04-02 / R-01: межі title діють і в PATCH.

    Рев'ю: додано повторний GET — збережено нормалізоване значення або старе при 422.
    """
    issue = new_issue(client)
    r = client.patch(f"/issues/{issue['id']}", json={"title": title})
    assert r.status_code == expected
    stored = client.get(f"/issues/{issue['id']}").json()["title"]
    assert stored == (title.strip() if expected == 200 else issue["title"])


def test_patch_atomic_when_schema_rejects_one_field(client):
    """[AI→змінено] AC-04-04: priority коректний, description задовгий → 422, обидва поля як були.

    Рев'ю: перевіряється вся заявка, а не лише priority.
    """
    issue = new_issue(client, priority="low", description="old")
    r = client.patch(f"/issues/{issue['id']}", json={"priority": "high", "description": "d" * 2001})
    assert r.status_code == 422
    assert client.get(f"/issues/{issue['id']}").json() == issue


def test_comment_on_closed_via_api(client):
    """[AI→змінено] AC-07-04: закрити через API, потім коментувати.

    Рев'ю: перевірено, що закриття вдалося і коментар з'явився у списку.
    """
    issue = new_issue(client)
    assert client.patch(f"/issues/{issue['id']}/status", json={"status": "CLOSED"}).status_code == 200
    r = client.post(f"/issues/{issue['id']}/comments", json={"author_id": 1, "text": "Post-close note"})
    assert r.status_code == 201
    texts = [c["text"] for c in client.get(f"/issues/{issue['id']}/comments").json()]
    assert texts == ["Post-close note"]


def test_error_bodies_have_detail_without_traceback(client):
    """[AI] NFR-02: 404/409/422 мають detail і не містять traceback чи SQL."""
    issue = new_issue(client)
    client.patch(f"/issues/{issue['id']}/status", json={"status": "CLOSED"})
    responses = [
        client.get("/issues/999"),
        client.patch(f"/issues/{issue['id']}/status", json={"status": "OPEN"}),
        client.post("/issues", json={"title": "x"}),
    ]
    for r in responses:
        assert "detail" in r.json()
        assert "Traceback" not in r.text and "SELECT" not in r.text


def test_non_integer_issue_id_422(client):
    """[AI] R-04: нечисловий id у шляху → 422."""
    assert client.get("/issues/abc").status_code == 422


def test_comments_order_after_close(client):
    """[AI] R-53: коментарі кількох авторів у порядку створення, навіть після CLOSED."""
    issue = new_issue(client)
    a = client.post(f"/issues/{issue['id']}/comments", json={"author_id": 2, "text": "first"}).json()
    client.patch(f"/issues/{issue['id']}/status", json={"status": "CLOSED"})
    b = client.post(f"/issues/{issue['id']}/comments", json={"author_id": 1, "text": "second"}).json()
    ids = [c["id"] for c in client.get(f"/issues/{issue['id']}/comments").json()]
    assert ids == [a["id"], b["id"]]


def test_description_is_not_normalized(client):
    """[рев'ю] D-10: опис зберігається як є, з крайніми пробілами; порожній дозволений."""
    issue = new_issue(client, description="  keep spaces  ")
    assert client.get(f"/issues/{issue['id']}").json()["description"] == "  keep spaces  "
    r = client.patch(f"/issues/{issue['id']}", json={"description": ""})
    assert r.status_code == 200 and r.json()["description"] == ""


def test_unknown_assignee_on_closed_is_422_not_409(client):
    """[рев'ю] R-62: перевірка довідника (422) виконується раніше за перевірку стану (409)."""
    issue = new_issue(client)
    assert client.patch(f"/issues/{issue['id']}/status", json={"status": "CLOSED"}).status_code == 200
    r = client.patch(f"/issues/{issue['id']}", json={"assignee_id": 999})
    assert r.status_code == 422
    assert client.get(f"/issues/{issue['id']}").json()["assignee_id"] is None
