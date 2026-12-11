import uuid

from app.core.security import create_access_token

ACCOUNT = {"email": "dev@example.com", "full_name": "Dev Patel", "password": "build4India"}


def register(client):
    assert client.post("/api/v1/auth/register", json=ACCOUNT).status_code == 201


def login(client, password=ACCOUNT["password"], email=ACCOUNT["email"]):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def test_login_returns_token_and_me_works(client):
    register(client)
    response = login(client, email="DEV@example.com")
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer" and body["user"]["email"] == "dev@example.com"

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.status_code == 200
    assert me.json()["full_name"] == "Dev Patel"


def test_wrong_password_and_unknown_email_give_same_error(client):
    register(client)
    wrong = login(client, password="wrongpass1")
    unknown = login(client, email="nobody@example.com")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_me_requires_token(client):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "not_authenticated"


def test_expired_and_tampered_tokens_are_rejected(client):
    register(client)
    user_id = login(client).json()["user"]["id"]
    expired = create_access_token(uuid.UUID(user_id), expires_minutes=-1)
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401

    good = login(client).json()["access_token"]
    tampered = good[:-2] + ("aa" if good[-2:] != "aa" else "bb")
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tampered}"}).status_code == 401


def test_token_for_deleted_user_is_rejected(client):
    token = create_access_token(uuid.uuid4())
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401
