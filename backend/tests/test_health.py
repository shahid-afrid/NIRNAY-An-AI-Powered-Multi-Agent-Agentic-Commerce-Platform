from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_ok():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "NIRNAY"


def test_unknown_route_returns_404():
    assert client.get("/api/v1/does-not-exist").status_code == 404


def test_health_reports_the_release_version():
    from app import __version__

    assert client.get("/api/v1/health").json()["version"] == __version__ == "1.0.0"
