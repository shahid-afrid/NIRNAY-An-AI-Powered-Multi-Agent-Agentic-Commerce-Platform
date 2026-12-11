import os

# Tests use a dedicated database so development data is never touched.
os.environ.setdefault(
    "DATABASE_URL",
    os.environ.get("TEST_DATABASE_URL", "postgresql+psycopg://nirnay:nirnay@localhost:5432/nirnay_test"),
)


import pytest
from sqlalchemy.orm import Session


@pytest.fixture()
def db():
    """A fresh schema per test on the PostgreSQL test database."""
    import app.models  # noqa: F401
    from app.db.base import Base
    from app.db.session import engine

    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    Base.metadata.drop_all(engine)


@pytest.fixture()
def client(db):
    """API client whose requests use the per-test database session."""
    from fastapi.testclient import TestClient

    from app.db.session import get_db
    from app.main import app

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
