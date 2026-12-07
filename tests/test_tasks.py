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


def test_create_task(client):
    payload = {"title": "Write tests", "description": "Cover the task API"}

    response = client.post("/tasks", json=payload)

    assert response.status_code == 201
    task = response.json()
    assert isinstance(task["id"], int)
    assert task == {**payload, "id": task["id"], "completed": False}


def test_fetch_created_task(client):
    created = client.post(
        "/tasks",
        json={
            "title": "Read a task",
            "description": "Look it up by ID",
            "completed": True,
        },
    )
    assert created.status_code == 201
    task = created.json()

    response = client.get(f"/tasks/{task['id']}")

    assert response.status_code == 200
    assert response.json() == task
    assert response.json()["completed"] is True


def test_missing_task_returns_404(client):
    response = client.get("/tasks/999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Task not found"}


def test_task_survives_reconnect(clients):
    payload = {"title": "Persist a task", "description": "Reconnect to SQLite"}
    with clients() as first_client:
        created = first_client.post("/tasks", json=payload)
        assert created.status_code == 201
        task = created.json()

    with clients() as second_client:
        response = second_client.get(f"/tasks/{task['id']}")
        assert response.status_code == 200
        assert response.json() == task
