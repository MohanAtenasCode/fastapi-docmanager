from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_register():
    response = client.post("/users/register", json={
        "email": "pytest@example.com",
        "password": "123456"
    })
    assert response.status_code == 200

def test_login():
    response = client.post("/users/login", json={
        "email": "pytest@example.com",
        "password": "123456"
    })
    assert response.status_code == 200
    assert "access_token" in response.json()