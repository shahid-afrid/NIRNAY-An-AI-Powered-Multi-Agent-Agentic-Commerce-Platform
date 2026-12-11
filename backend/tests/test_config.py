from app.core.config import Settings


def test_cors_origins_are_split_from_comma_string():
    settings = Settings(cors_origins="http://a.test, http://b.test", _env_file=None)
    assert settings.cors_origins == ["http://a.test", "http://b.test"]


def test_log_level_is_upper_cased():
    assert Settings(log_level="debug", _env_file=None).log_level == "DEBUG"


def test_short_jwt_secret_is_rejected():
    import pytest
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        Settings(jwt_secret_key="short", _env_file=None)


def test_production_requires_real_jwt_secret():
    import pytest
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        Settings(app_env="production", _env_file=None)
