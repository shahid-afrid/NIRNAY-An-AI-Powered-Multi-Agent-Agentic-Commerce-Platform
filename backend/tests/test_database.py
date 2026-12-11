"""Integration tests: these need a running PostgreSQL (see README)."""

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.db import session as db_session
from app.main import app

client = TestClient(app)


def test_database_health_connects_to_postgres():
    response = client.get("/api/v1/health/db")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}


def test_database_health_reports_unavailable(monkeypatch):
    def broken(_db):
        raise OperationalError("SELECT 1", {}, Exception("down"))

    monkeypatch.setattr("app.api.routes.health.check_database", broken)
    response = client.get("/api/v1/health/db")
    assert response.status_code == 503
    assert response.json()["status"] == "unavailable"


def test_engine_targets_postgres():
    assert db_session.engine.dialect.name == "postgresql"
