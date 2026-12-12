import uuid

import pytest

from app.core.config import get_settings

ADMIN = {"X-Admin-Key": "test-admin-key-123"}


@pytest.fixture(autouse=True)
def admin_key(monkeypatch):
    monkeypatch.setattr(get_settings(), "catalogue_admin_key", ADMIN["X-Admin-Key"])


def laptop(model, variants):
    return {"brand": "Testbrand", "family": "Series", "model": model, "variants": variants}


def variant(sku, price, ram, gpu="Integrated graphics", **extra):
    return {"sku": sku, "variant_name": f"{ram}GB", "listed_price": price, "ram_gb": ram, "gpu": gpu, **extra}


@pytest.fixture()
def catalogue(client):
    client.post("/api/v1/catalogue/products", headers=ADMIN, json=laptop("A", [
        variant("A-8", 45000, 8), variant("A-16", 52000, 16),
    ]))
    client.post("/api/v1/catalogue/products", headers=ADMIN, json=laptop("G", [
        variant("G-16", 85000, 16, gpu="NVIDIA GeForce RTX 4050 Laptop GPU", gpu_vram_gb=6),
    ]))
    client.post("/api/v1/catalogue/products", headers=ADMIN, json=laptop("U", [
        {"sku": "U-1", "variant_name": "unknown price"},
    ]))
    return client


def test_create_requires_admin_key(client):
    response = client.post("/api/v1/catalogue/products", json=laptop("X", []))
    assert response.status_code == 403
    response = client.post("/api/v1/catalogue/products", headers={"X-Admin-Key": "wrong"}, json=laptop("X", []))
    assert response.status_code == 403


def test_duplicate_sku_is_rejected(client):
    client.post("/api/v1/catalogue/products", headers=ADMIN, json=laptop("A", [variant("A-8", 45000, 8)]))
    response = client.post("/api/v1/catalogue/products", headers=ADMIN, json=laptop("B", [variant("A-8", 1, 8)]))
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "sku_exists"


def test_filter_by_budget_and_ram(catalogue):
    body = catalogue.get("/api/v1/catalogue/variants", params={"max_price": 60000, "min_ram_gb": 16}).json()
    assert [i["sku"] for i in body["items"]] == ["A-16"]
    assert body["total"] == 1


def test_dedicated_gpu_filter_excludes_integrated_and_unknown(catalogue):
    skus = [i["sku"] for i in catalogue.get("/api/v1/catalogue/variants", params={"dedicated_gpu": True}).json()["items"]]
    assert skus == ["G-16"]


def test_pagination_and_unknown_price_sorted_last(catalogue):
    page1 = catalogue.get("/api/v1/catalogue/variants", params={"page_size": 2}).json()
    page2 = catalogue.get("/api/v1/catalogue/variants", params={"page_size": 2, "page": 2}).json()
    assert page1["total"] == 4
    assert [i["sku"] for i in page1["items"]] == ["A-8", "A-16"]
    assert [i["sku"] for i in page2["items"]] == ["G-16", "U-1"]
    assert page2["items"][1]["listed_price"] is None
    assert "listed_price" in page2["items"][1]["missing_specs"]


def test_exact_variant_lookup(catalogue):
    first = catalogue.get("/api/v1/catalogue/variants", params={"min_ram_gb": 16, "max_price": 60000}).json()["items"][0]
    detail = catalogue.get(f"/api/v1/catalogue/variants/{first['id']}").json()
    assert detail["sku"] == "A-16" and detail["brand"] == "Testbrand" and detail["model"] == "A"


def test_unknown_variant_returns_404(client):
    response = client.get(f"/api/v1/catalogue/variants/{uuid.uuid4()}")
    assert response.status_code == 404


def test_invalid_filter_is_rejected(client):
    assert client.get("/api/v1/catalogue/variants", params={"page_size": 500}).status_code == 422
