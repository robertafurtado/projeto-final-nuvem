from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from app import db
from app.main import app


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(db, "initialize", Mock())
    with TestClient(app) as test_client:
        yield test_client


def test_home(client):
    assert client.get("/").status_code == 200
    assert "Lista de tarefas" in client.get("/").text


def test_health_ok(client, monkeypatch):
    monkeypatch.setattr(db, "ping", Mock())
    assert client.get("/health").json() == {"status": "ok", "database": "connected"}


def test_health_unavailable(client, monkeypatch):
    monkeypatch.setattr(db, "ping", Mock(side_effect=RuntimeError("private error")))
    result = client.get("/health")
    assert result.status_code == 503
    assert "private error" not in result.text


def test_list(client, monkeypatch):
    monkeypatch.setattr(db, "list_tasks", Mock(return_value=[]))
    assert client.get("/api/tasks").json() == []


def test_create(client, monkeypatch):
    task = {"id": 1, "title": "EC2", "done": False}
    fn = Mock(return_value=task)
    monkeypatch.setattr(db, "create_task", fn)
    result = client.post("/api/tasks", json={"title": " EC2 "})
    assert result.status_code == 201
    assert result.json() == task
    fn.assert_called_once_with("EC2")


@pytest.mark.parametrize("title", ["", "   ", "x" * 121])
def test_invalid_title(client, title):
    assert client.post("/api/tasks", json={"title": title}).status_code == 422


def test_update(client, monkeypatch):
    fn = Mock(return_value={"id": 1, "title": "EC2", "done": True})
    monkeypatch.setattr(db, "update_task", fn)
    assert client.patch("/api/tasks/1", json={"done": True}).json()["done"]
    fn.assert_called_once_with(1, True)


def test_update_not_found(client, monkeypatch):
    monkeypatch.setattr(db, "update_task", Mock(return_value=None))
    assert client.patch("/api/tasks/999", json={"done": True}).status_code == 404


def test_delete(client, monkeypatch):
    monkeypatch.setattr(db, "delete_task", Mock(return_value={"id": 1}))
    assert client.delete("/api/tasks/1").status_code == 204


def test_delete_not_found(client, monkeypatch):
    monkeypatch.setattr(db, "delete_task", Mock(return_value=None))
    assert client.delete("/api/tasks/999").status_code == 404
