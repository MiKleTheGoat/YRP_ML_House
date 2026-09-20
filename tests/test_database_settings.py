import pytest

from yrp_ml_house.infrastructure.persistence.postgres.settings import DatabaseSettings


def test_database_settings_loads_env(monkeypatch: pytest.MonkeyPatch) -> None:
    password = "pa:ss@word"

    monkeypatch.setenv("YRP_DB_HOST", "db.internal")
    monkeypatch.setenv("YRP_DB_PORT", "6543")
    monkeypatch.setenv("YRP_DB_DATABASE", "yrp_test")
    monkeypatch.setenv("YRP_DB_USER", "test_user")
    monkeypatch.setenv("YRP_DB_PASSWORD", password)
    monkeypatch.setenv("YRP_DB_ECHO", "true")

    settings = DatabaseSettings(_env_file=None)

    assert settings.host == "db.internal"
    assert settings.port == 6543
    assert settings.database == "yrp_test"
    assert settings.user == "test_user"
    assert settings.echo is True

    assert settings.password.get_secret_value() == password
    assert password not in repr(settings)
    assert password not in str(settings.url)

    assert settings.url.drivername == "postgresql+asyncpg"
    assert settings.url.host == "db.internal"
    assert settings.url.port == 6543
    assert settings.url.database == "yrp_test"
    assert settings.url.username == "test_user"
    assert settings.url.password == password
