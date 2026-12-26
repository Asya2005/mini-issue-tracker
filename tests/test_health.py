from app.database import Database


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_reinit_does_not_duplicate_users(db_path):
    db = Database(db_path)
    db.init()
    db.init()
    with db.transaction() as conn:
        assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 2
