"""Контрольні запити для підготовки мутацій ЛР3 (окремо від прогонів T0/T1).

Запуск із кореня робочої копії, код якої перевіряється:
    python scripts/lr3_control.py
Кожна перевірка — у власній тимчасовій БД.
"""

import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app


def fresh_client(tmp: Path, name: str) -> TestClient:
    return TestClient(create_app(tmp / f"{name}.db"), raise_server_exceptions=False)


def main() -> None:
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)

        c = fresh_client(tmp, "m1")
        i = c.post("/issues", json={"title": "Reopen check"}).json()
        c.patch(f"/issues/{i['id']}/status", json={"status": "CLOSED"})
        r = c.patch(f"/issues/{i['id']}/status", json={"status": "OPEN"})
        print(f"M1 CLOSED->OPEN: HTTP {r.status_code}; GET status = {c.get(f'/issues/{i['id']}').json()['status']}")

        c = fresh_client(tmp, "m2")
        i = c.post("/issues", json={"title": "Atomic check", "priority": "medium"}).json()
        c.patch(f"/issues/{i['id']}", json={"assignee_id": 1})
        before = c.get(f"/issues/{i['id']}").json()
        r = c.patch(f"/issues/{i['id']}", json={"priority": "high", "assignee_id": 999})
        after = c.get(f"/issues/{i['id']}").json()
        print(f"M2 before: priority={before['priority']}, assignee_id={before['assignee_id']}")
        print(f"M2 PATCH priority=high, assignee_id=999: HTTP {r.status_code}")
        print(f"M2 after GET: priority={after['priority']}, assignee_id={after['assignee_id']}")

        c = fresh_client(tmp, "m3")
        for title in ("Save button", "O'Brien"):
            r = c.post("/issues", json={"title": title})
            got = c.get(f"/issues/{r.json()['id']}").json()["title"] if r.status_code == 201 else None
            print(f"M3 POST title={title!r}: HTTP {r.status_code}; GET title = {got!r}")


if __name__ == "__main__":
    main()
