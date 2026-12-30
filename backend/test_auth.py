import os
os.environ["DATABASE_URL"] = "sqlite:///./test.db"
os.environ["JWT_SECRET"] = "test-only-secret-at-least-32-characters"

from fastapi.testclient import TestClient
from backend.core import Base, engine
from index import app

def test_signup_and_login():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    client = TestClient(app)
    data = {"name": "Test", "email": "t@example.com", "password": "secret123"}
    assert client.post("/api/auth/signup", json=data).status_code == 200
    result = client.post("/api/auth/login", json=data)
    assert result.json()["user"]["role"] == "patient"
