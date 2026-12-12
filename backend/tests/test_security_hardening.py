import pytest
from pydantic import ValidationError

from app.core.config import DEV_JWT_SECRET, Settings


def test_api_responses_carry_security_headers(client):
    response = client.get("/api/v1/health")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["cache-control"] == "no-store"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]


def test_error_responses_carry_them_too(client):
    response = client.get("/api/v1/orders")
    assert response.status_code == 401 and response.headers["x-content-type-options"] == "nosniff"


def test_the_api_docs_keep_working(client):
    assert "content-security-policy" not in client.get("/docs").headers


@pytest.mark.parametrize("secret", [DEV_JWT_SECRET, "replace-with-a-long-random-secret-at-least-32-chars"])
def test_production_refuses_the_secrets_in_this_repository(secret):
    with pytest.raises(ValidationError, match="JWT_SECRET_KEY"):
        Settings(app_env="production", jwt_secret_key=secret, _env_file=None)


def test_production_starts_with_a_real_secret():
    settings = Settings(app_env="production", jwt_secret_key="k" * 48, _env_file=None)
    assert settings.app_env == "production"
