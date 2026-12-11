import pytest

from app.db.transaction import transaction
from app.models import User
from app.repositories.user_repository import UserRepository


def test_get_by_email_is_case_insensitive(db):
    repo = UserRepository(db)
    with transaction(db):
        repo.add(User(email="dev@example.com", full_name="Dev", password_hash="h"))
    assert repo.get_by_email("  DEV@example.com ").full_name == "Dev"


def test_transaction_rolls_back_on_error(db):
    repo = UserRepository(db)
    with pytest.raises(RuntimeError), transaction(db):
        repo.add(User(email="gone@example.com", full_name="Gone", password_hash="h"))
        raise RuntimeError("fail")
    assert repo.get_by_email("gone@example.com") is None
