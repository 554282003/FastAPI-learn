from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session

import main


@pytest.fixture
def clients(tmp_path, monkeypatch):
    url = URL.create("sqlite", database=str(tmp_path / "test_tasks.db"))

    @contextmanager
    def start_client():
        engine = create_engine(url)

        def get_test_db():
            with Session(engine) as session:
                yield session

        try:
            with monkeypatch.context() as patch:
                patch.setenv("JWT_SECRET_KEY", "test-only-secret-key-at-least-32-characters")
                patch.setattr(main, "engine", engine)
                patch.setitem(main.app.dependency_overrides, main.get_db, get_test_db)
                with TestClient(main.app) as test_client:
                    yield test_client
        finally:
            engine.dispose()

    return start_client


@pytest.fixture
def client(clients):
    with clients() as test_client:
        yield test_client


def register(client, username):
    response = client.post("/create-user", json={
        "username": username, "email": f"{username}@example.com",
        "password": "test-password-123",
    })
    assert response.status_code == 201
    assert "password" not in response.json()
    return response.json()

def login(client, username):
    response = client.post("/token", data={
        "username": username, "password": "test-password-123",
    })
    assert response.status_code == 200
    return {"Authorization": "Bearer " + response.json()["access_token"]}

def test_authentication(client):
    user = register(client, "alice")
    headers = login(client, "alice")
    assert client.get("/me", headers=headers).json() == user
    assert client.get("/me").status_code == 401
    assert client.get("/me", headers={"Authorization": "Bearer invalid"}).status_code == 401
    assert client.post("/token", data={"username": "alice", "password": "wrong"}).status_code == 401
    assert client.post("/create-user", json={
        "username": "alice", "email": "alice@example.com", "password": "test-password-123"
    }).status_code == 409

def test_expired_token(client):
    from datetime import timedelta
    from auth import create_token
    user = register(client, "alice")
    token = create_token({"sub": str(user["id"])}, timedelta(seconds=-1))
    assert client.get("/me", headers={"Authorization": "Bearer " + token}).status_code == 401

def test_task_ownership(client):
    register(client, "alice")
    register(client, "bob")
    alice = login(client, "alice")
    bob = login(client, "bob")
    payload = {"title": "Write tests", "description": "Cover task API"}
    assert client.post("/tasks", json=payload).status_code == 401
    assert client.get("/tasks").status_code == 401
    created = client.post("/tasks", json=payload, headers=alice)
    assert created.status_code == 201
    task = created.json()
    path = f"/tasks/{task['id']}"
    assert client.get("/tasks", headers=alice).json() == [task]
    assert client.get("/tasks", headers=bob).json() == []
    assert client.get(path, headers=bob).status_code == 404
    assert client.put(path, json=payload, headers=bob).status_code == 404
    assert client.delete(path, headers=bob).status_code == 404
    assert client.get(path, headers=alice).json() == task
    assert client.put(path, json={**payload, "completed": True}, headers=alice).json()["completed"]
    assert client.delete(path, headers=alice).status_code == 204
    assert client.get(path, headers=alice).status_code == 404

def test_task_survives_reconnect(clients):
    with clients() as client:
        register(client, "alice")
        headers = login(client, "alice")
        task = client.post("/tasks", json={"title": "Persist", "description": "SQLite"},
                           headers=headers).json()
    with clients() as client:
        headers = login(client, "alice")
        assert client.get(f"/tasks/{task['id']}", headers=headers).json() == task
