"""Login and access control."""
from app.database import SessionLocal
from app.models import User


def test_register_then_login(client, new_user):
    username, password, _ = new_user()
    resp = client.post("/api/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200
    assert resp.json()["access_token"]


def test_wrong_password_is_rejected(client, new_user):
    username, _, _ = new_user()
    resp = client.post("/api/auth/login", json={"username": username, "password": "wrong-password"})
    assert resp.status_code == 400


def test_password_is_stored_as_a_bcrypt_hash(new_user):
    username, password, _ = new_user()
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.username == username).one()
    finally:
        db.close()
    assert user.hashed_password != password
    assert user.hashed_password.startswith("$2")  # every bcrypt hash starts like this


def test_same_username_cannot_register_twice(client, new_user):
    username, password, _ = new_user()
    resp = client.post(
        "/api/auth/register",
        json={"username": username, "email": "someone-else@example.com", "password": password},
    )
    assert resp.status_code == 400


def test_request_without_a_token_is_rejected(client):
    assert client.get("/api/applications").status_code == 401


def test_request_with_a_broken_token_is_rejected(client):
    resp = client.get("/api/applications", headers={"Authorization": "Bearer not-a-real-token"})
    assert resp.status_code == 401
