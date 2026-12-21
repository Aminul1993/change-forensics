import pytest

from api import app as app_module, db


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgres://test@localhost/test")
    monkeypatch.setenv("WEBHOOK_SIGNING_SECRET", "test-only-secret")
    return app_module.create_app().test_client()


def test_list_defaults_to_50(client, monkeypatch):
    captured = {}
    monkeypatch.setattr(db, "list_shipments", lambda limit, status=None: captured.update(limit=limit) or [])
    client.get("/shipments")
    assert captured["limit"] == 50


def test_create_requires_recipient_email(client):
    response = client.post("/shipments", json={"reference": "A-1"})
    assert response.status_code == 400
