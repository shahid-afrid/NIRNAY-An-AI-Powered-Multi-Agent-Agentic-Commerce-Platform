from app.core.security import verify_password
from app.models import User

VALID = {"email": "Asha@Example.com", "full_name": "Asha Rao", "password": "codeR2026"}


def test_register_creates_user_with_hashed_password(client, db):
    response = client.post("/api/v1/auth/register", json=VALID)
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "asha@example.com"
    assert "password" not in body and "password_hash" not in body

    user = db.query(User).one()
    assert user.password_hash != VALID["password"]
    assert verify_password(VALID["password"], user.password_hash)
    assert user.profile is not None


def test_duplicate_email_is_rejected_case_insensitively(client):
    client.post("/api/v1/auth/register", json=VALID)
    response = client.post("/api/v1/auth/register", json={**VALID, "email": "ASHA@example.com"})
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "email_taken"


def test_weak_password_is_rejected(client):
    response = client.post("/api/v1/auth/register", json={**VALID, "password": "short"})
    assert response.status_code == 422
    response = client.post("/api/v1/auth/register", json={**VALID, "password": "onlyletters"})
    assert response.status_code == 422


def test_invalid_email_and_blank_name_are_rejected(client):
    assert client.post("/api/v1/auth/register", json={**VALID, "email": "not-an-email"}).status_code == 422
    assert client.post("/api/v1/auth/register", json={**VALID, "full_name": "   "}).status_code == 422
