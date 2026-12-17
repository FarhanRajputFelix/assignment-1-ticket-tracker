"""API tests. Each test gets a fresh SQLite file via tmp_path, never the real tickets.db."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client(tmp_path: Path) -> TestClient:
    return TestClient(create_app(db_path=str(tmp_path / "test_tickets.db")))


def make_ticket(client: TestClient, **fields) -> dict:
    return client.post("/tickets", json={"title": "A ticket", **fields}).json()


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_create_and_list_ticket(client):
    resp = client.post("/tickets", json={"title": "  Finish PATCH  ", "description": "d", "priority": "high"})
    assert resp.status_code == 201
    created = resp.json()
    assert created["title"] == "Finish PATCH"
    assert created["status"] == "open"

    items = client.get("/tickets").json()
    assert [item["id"] for item in items] == [created["id"]]


def test_update_status_and_priority(client):
    ticket = make_ticket(client)
    resp = client.patch(f"/tickets/{ticket['id']}", json={"status": "in_progress"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "in_progress"
    assert resp.json()["priority"] == ticket["priority"]  # untouched field is kept

    resp = client.patch(f"/tickets/{ticket['id']}", json={"priority": "low", "status": "done"})
    assert resp.json()["priority"] == "low"
    assert resp.json()["status"] == "done"


def test_update_missing_ticket_returns_404(client):
    assert client.patch("/tickets/9999", json={"status": "done"}).status_code == 404


@pytest.mark.parametrize(
    "payload",
    [
        {"title": ""},
        {"title": "   "},
        {"title": "ok", "priority": "critical"},
    ],
)
def test_create_validation_errors_return_422(client, payload):
    assert client.post("/tickets", json=payload).status_code == 422


def test_update_invalid_status_returns_422(client):
    ticket = make_ticket(client)
    assert client.patch(f"/tickets/{ticket['id']}", json={"status": "finished"}).status_code == 422


def test_filter_by_priority_and_status(client):
    low = make_ticket(client, priority="low")
    high = make_ticket(client, priority="high")
    client.patch(f"/tickets/{high['id']}", json={"status": "done"})

    assert [t["id"] for t in client.get("/tickets", params={"priority": "low"}).json()] == [low["id"]]
    assert [t["id"] for t in client.get("/tickets", params={"status": "done"}).json()] == [high["id"]]
    assert client.get("/tickets", params={"priority": "high", "status": "open"}).json() == []
    assert client.get("/tickets", params={"priority": "urgent"}).status_code == 422


def test_delete_ticket(client):
    ticket = make_ticket(client)
    assert client.delete(f"/tickets/{ticket['id']}").status_code == 204
    assert client.get("/tickets").json() == []
    assert client.delete(f"/tickets/{ticket['id']}").status_code == 404
