import os

# Tests use a dedicated database so development data is never touched.
os.environ.setdefault(
    "DATABASE_URL",
    os.environ.get("TEST_DATABASE_URL", "postgresql+psycopg://nirnay:nirnay@localhost:5432/nirnay_test"),
)
