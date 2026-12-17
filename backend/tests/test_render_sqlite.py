"""Synthetic-only tests for the separate disposable launcher."""
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.hosted_sandbox import COOKIE
from app.render_sqlite import create_app

HOST = "fiction.onrender.com"
ORIGIN = "https://fiction.vercel.app"
HEADERS = {"Origin": ORIGIN, "X-Demo-Key": "1" * 64}


@pytest.fixture(autouse=True)
def configure(monkeypatch, tmp_path):
    monkeypatch.setenv("DEMO_SQLITE_ENABLED", "fictional-only")
    monkeypatch.setenv("DEMO_PROXY_KEY", HEADERS["X-Demo-Key"])
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME", HOST)
    monkeypatch.setenv("DEMO_ORIGIN", ORIGIN)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))


@pytest.mark.parametrize("name,value", [
    ("DEMO_SQLITE_ENABLED", ""), ("DEMO_PROXY_KEY", "short"),
    ("DATABASE_URL", "sqlite:///forbidden.sqlite"),
    ("DEMO_ORIGIN", "http://fiction.vercel.app"),
    ("RENDER_EXTERNAL_HOSTNAME", "other.invalid"),
])
def test_invalid_configuration(name, value, monkeypatch, tmp_path):
    monkeypatch.setenv(name, value)
    with pytest.raises(RuntimeError):
        create_app()
    assert not list(tmp_path.iterdir())


def test_direct_access_and_spoofed_headers():
    with TestClient(create_app(), base_url="http://" + HOST) as client:
        assert client.get("/healthz").status_code == 200
        for headers in [
            {"Origin": ORIGIN, "Forwarded": "proto=https", "X-Forwarded-Proto": "https"},
            {**HEADERS, "Host": "other.invalid"}, {**HEADERS, "Origin": "https://other.invalid"},
            {**HEADERS, "X-Demo-Key": "2" * 64},
        ]:
            response = client.post("/sandbox/session", json={}, headers=headers)
            assert response.status_code == 403
            assert "access-control-allow-origin" not in response.headers
        assert client.get("/api/profile", headers=HEADERS).status_code == 403


def test_migration_cookie_and_restart(tmp_path):
    with TestClient(create_app(), base_url="https://" + HOST, headers=HEADERS) as client:
        db, = tmp_path.glob("migramind-synthetic-*/sandbox-synthetic.sqlite")
        assert db.is_file()
        start = client.post("/sandbox/session", json={})
        assert start.status_code == 200
        raw = start.cookies[COOKIE]
        csrf = {"X-Sandbox-CSRF": start.json()["csrf_token"]}
        assert client.get("/sandbox/records").status_code == 401
        assert client.post("/sandbox/records", headers=csrf, json={"preset": "episode_example"}).is_success
        assert len(client.get("/sandbox/records", headers=csrf).json()["records"]) == 1
    assert not Path(db).exists()
    with TestClient(create_app(), base_url="https://" + HOST, headers=HEADERS) as fresh:
        assert fresh.get("/sandbox/records", headers={**csrf, "Cookie": f"{COOKIE}={raw}"}).status_code == 401
