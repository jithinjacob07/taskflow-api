import os

# Use a throwaway SQLite file for tests, set before the app is imported.
os.environ["DATABASE_URL"] = "sqlite:///./test.db"

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_create_and_get_task():
    r = client.post("/tasks", json={"title": "Write Terraform", "priority": "high"})
    assert r.status_code == 201
    task = r.json()
    assert task["status"] == "todo"
    assert client.get(f"/tasks/{task['id']}").json()["title"] == "Write Terraform"


def test_validation_rejects_empty_title_and_bad_status():
    assert client.post("/tasks", json={"title": ""}).status_code == 422
    assert client.post("/tasks", json={"title": "x", "status": "blocked"}).status_code == 422


def test_list_filter_and_pagination():
    for i in range(5):
        client.post("/tasks", json={"title": f"t{i}", "status": "done" if i % 2 else "todo"})
    assert len(client.get("/tasks?status=done").json()) == 2
    assert len(client.get("/tasks?limit=3").json()) == 3


def test_patch_only_changes_given_fields():
    tid = client.post("/tasks", json={"title": "Dockerize", "description": "multi-stage"}).json()["id"]
    r = client.patch(f"/tasks/{tid}", json={"status": "in_progress"})
    assert r.json()["status"] == "in_progress"
    assert r.json()["description"] == "multi-stage"


def test_delete_and_404():
    tid = client.post("/tasks", json={"title": "temp"}).json()["id"]
    assert client.delete(f"/tasks/{tid}").status_code == 204
    assert client.get(f"/tasks/{tid}").status_code == 404


def test_stats():
    client.post("/tasks", json={"title": "a"})
    client.post("/tasks", json={"title": "b", "status": "done"})
    s = client.get("/tasks/stats").json()
    assert s["total"] == 2 and s["by_status"]["done"] == 1


def test_metrics_endpoint():
    client.get("/health")
    r = client.get("/metrics")
    assert r.status_code == 200
    assert "http_requests_total" in r.text
