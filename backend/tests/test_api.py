import os
os.environ["DATABASE_URL"] = "sqlite:///./test_flowforge.db"
os.environ["SECRET_KEY"] = "test-secret-key-that-is-long-enough"
from fastapi.testclient import TestClient
from app.main import app
from app.database import Base, engine

Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)
client = TestClient(app)

def register(email="one@example.com"):
    return client.post("/api/auth/register", json={"email": email, "full_name": "Test User", "password": "correct-horse-battery"})

def login(email="one@example.com"):
    return client.post("/api/auth/login", json={"email": email, "password": "correct-horse-battery"})

def auth():
    pair = login().json()
    return {"Authorization": f"Bearer {pair['access_token']}"}, pair

def test_health():
    assert client.get("/health").json()["status"] == "ok"

def test_register_and_duplicate_rejected():
    assert register().status_code == 201
    assert register().status_code == 409

def test_login_and_me():
    headers, _ = auth()
    assert client.get("/api/users/me", headers=headers).status_code == 200

def test_project_task_comment_activity_flow():
    headers, _ = auth()
    project = client.post("/api/projects", headers=headers, json={"name":"Launch board","description":"Demo"}).json()
    assert project["name"] == "Launch board"
    task = client.post(f"/api/projects/{project['id']}/tasks", headers=headers, json={"title":"Ship API","priority":"high"}).json()
    assert task["status"] == "todo"
    updated = client.patch(f"/api/tasks/{task['id']}", headers=headers, json={"status":"in_progress"}).json()
    assert updated["status"] == "in_progress"
    comment = client.post(f"/api/tasks/{task['id']}/comments", headers=headers, json={"body":"Progress looks good"}).json()
    assert comment["body"] == "Progress looks good"
    assert len(client.get(f"/api/projects/{project['id']}/activity", headers=headers).json()) >= 2

def test_project_isolation():
    headers, _ = auth()
    other = client.post("/api/auth/register", json={"email":"outsider@example.com","full_name":"Outside User","password":"correct-horse-battery"}).status_code
    assert other == 201
    project = client.post("/api/projects", headers=headers, json={"name":"Private project"}).json()
    outsider_headers = {"Authorization": f"Bearer {login('outsider@example.com').json()['access_token']}"}
    assert client.get(f"/api/projects/{project['id']}/tasks", headers=outsider_headers).status_code == 403

def test_refresh_rotation():
    headers, pair = auth()
    rotated = client.post("/api/auth/refresh", json={"refresh_token":pair["refresh_token"]})
    assert rotated.status_code == 200
    replay = client.post("/api/auth/refresh", json={"refresh_token":pair["refresh_token"]})
    assert replay.status_code == 401

def test_pagination_validation():
    headers, _ = auth()
    assert client.get("/api/projects?limit=500", headers=headers).status_code == 422
