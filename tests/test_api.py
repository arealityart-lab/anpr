"""API auth + round-trip tests. Requires fastapi (UNVERIFIED without pip)."""


def _client():
    from fastapi.testclient import TestClient
    from anpr.api.app import create_app

    return TestClient(create_app(create_all=True))


def test_requires_token(temp_db):
    c = _client()
    # no token -> 401
    assert c.get("/api/events").status_code == 401
    # wrong token -> 401
    assert c.get("/api/events", headers={"Authorization": "Bearer nope"}).status_code == 401


def test_upload_and_export(temp_db):
    c = _client()
    h = {"Authorization": f"Bearer {temp_db['token']}"}
    r = c.post("/api/plates", headers=h, json={"plates": [{"plate": "А123ВС77"}]})
    assert r.status_code == 200
    assert r.json()["upserted"] == 1

    r = c.get("/api/events", headers=h)
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_health_open():
    c = _client()
    assert c.get("/health").json() == {"status": "ok"}
