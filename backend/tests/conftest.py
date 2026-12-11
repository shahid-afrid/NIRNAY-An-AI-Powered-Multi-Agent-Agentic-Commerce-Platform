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
