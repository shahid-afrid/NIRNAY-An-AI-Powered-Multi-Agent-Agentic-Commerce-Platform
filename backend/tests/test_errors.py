from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.core.errors import ConflictError, NotFoundError, register_error_handlers


class Payload(BaseModel):
    name: str


def build_app() -> FastAPI:
    app = FastAPI()
    register_error_handlers(app)

    @app.get("/missing")
    def missing():
        raise NotFoundError("Laptop not found.")

    @app.get("/conflict")
    def conflict():
        raise ConflictError("Already exists.", code="duplicate")

    @app.get("/boom")
    def boom():
        raise RuntimeError("database password is hunter2")

    @app.post("/validate")
    def validate(payload: Payload):
        return payload

    return app


client = TestClient(build_app(), raise_server_exceptions=False)


def test_app_errors_have_consistent_shape():
    response = client.get("/missing")
    assert response.status_code == 404
    assert response.json() == {"error": {"code": "not_found", "message": "Laptop not found."}}


def test_custom_error_code():
    assert client.get("/conflict").json()["error"]["code"] == "duplicate"


def test_unexpected_errors_hide_internal_details():
    response = client.get("/boom")
    assert response.status_code == 500
    assert "hunter2" not in response.text
    assert response.json()["error"]["code"] == "internal_error"


def test_validation_errors_list_fields():
    response = client.post("/validate", json={})
    assert response.status_code == 422
    body = response.json()["error"]
    assert body["code"] == "validation_error"
    assert body["details"][0]["field"] == "name"
