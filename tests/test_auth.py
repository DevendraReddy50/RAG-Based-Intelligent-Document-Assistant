from datetime import datetime, timedelta, timezone
import uuid

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from rag_assistant.auth import User
from rag_assistant.main import create_app


SECRET = "test-jwt-secret-that-is-at-least-32-bytes-long"
ACCOUNT = {
    "full_name": "Example Person",
    "email": "example@example.com",
    "password": "SecurePassword123!",
    "confirm_password": "SecurePassword123!",
}


@pytest.fixture
def client():
    app = create_app(
        auth_database_url="sqlite:///:memory:",
        jwt_secret=SECRET,
        jwt_ttl_seconds=3600,
    )
    with TestClient(app) as test_client:
        yield test_client
    app.state.auth_engine.dispose()


def register(client, payload=None):
    return client.post("/auth/register", json=payload or ACCOUNT)


def bearer(response):
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_register_persists_only_bcrypt_hash_and_returns_access_token(client):
    response = register(client)

    assert response.status_code == 201
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 3600
    assert body["user"]["email"] == ACCOUNT["email"]
    assert "password" not in body["user"]
    with client.app.state.auth_session_factory() as session:
        user = session.scalar(select(User).where(User.email == ACCOUNT["email"]))
        assert user.password_hash != ACCOUNT["password"]
        assert user.password_hash.startswith("$2b$")


def test_duplicate_email_is_case_insensitive(client):
    assert register(client).status_code == 201
    duplicate = {**ACCOUNT, "email": "EXAMPLE@EXAMPLE.COM"}

    response = register(client, duplicate)

    assert response.status_code == 409
    assert "already exists" in response.json()["detail"]


@pytest.mark.parametrize(
    ("changes", "expected_status"),
    [
        ({"email": "not-an-email"}, 422),
        ({"password": "weak", "confirm_password": "weak"}, 422),
        ({"confirm_password": "DifferentPassword123!"}, 422),
    ],
)
def test_registration_validates_account_fields(client, changes, expected_status):
    response = register(client, {**ACCOUNT, **changes})
    assert response.status_code == expected_status


def test_login_and_current_user_endpoint(client):
    assert register(client).status_code == 201

    response = client.post(
        "/auth/login",
        json={"email": ACCOUNT["email"], "password": ACCOUNT["password"]},
    )

    assert response.status_code == 200
    current = client.get("/auth/me", headers=bearer(response))
    assert current.status_code == 200
    assert current.json()["email"] == ACCOUNT["email"]


def test_login_uses_generic_invalid_credentials_error(client):
    assert register(client).status_code == 201

    response = client.post(
        "/auth/login",
        json={"email": ACCOUNT["email"], "password": "WrongPassword123!"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


def test_rag_endpoints_require_a_valid_bearer_token(client):
    assert client.post("/ask", json={"question": "Question?"}).status_code == 401
    assert client.post("/ask/stream", json={"question": "Question?"}).status_code == 401
    assert client.delete("/documents/document-1").status_code == 401
    response = client.post(
        "/documents/upload",
        files={"file": ("example.pdf", b"%PDF-1.7", "application/pdf")},
    )
    assert response.status_code == 401


def test_logout_revokes_the_access_token(client):
    created = register(client)
    headers = bearer(created)

    response = client.post("/auth/logout", headers=headers)

    assert response.status_code == 204
    assert client.get("/auth/me", headers=headers).status_code == 401


def test_expired_token_is_rejected(client):
    created = register(client)
    user_id = created.json()["user"]["id"]
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {
            "sub": user_id,
            "jti": str(uuid.uuid4()),
            "iat": now - timedelta(minutes=2),
            "exp": now - timedelta(minutes=1),
        },
        SECRET,
        algorithm="HS256",
    )

    assert client.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401
