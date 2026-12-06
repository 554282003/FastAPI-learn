import pytest
from fastapi.testclient import TestClient

import main


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(main, "todo_tasks", [])
    monkeypatch.setattr(main, "id_generator", main.get_id())
    with TestClient(main.app) as test_client:
        yield test_client


def test_create_task(client):
    payload = {"title": "Write tests", "description": "Cover the task API"}

    response = client.post("/tasks", json=payload)

    assert response.status_code == 200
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
    assert created.status_code == 200
    task = created.json()

    response = client.get(f"/tasks/{task['id']}")

    assert response.status_code == 200
    assert response.json() == task
    assert response.json()["completed"] is True


def test_missing_task_returns_404(client):
    response = client.get("/tasks/999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Task not found"}
