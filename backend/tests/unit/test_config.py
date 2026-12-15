import pytest

from app.config import ConfigError, load_settings
from app.main import create_app

VALID = {"DATABASE_URL": "postgresql+psycopg://skinwise:s3cret-pw@db:5432/skinwise_test"}


@pytest.mark.parametrize("variable", ["LLM_PROVIDER", "PRODUCT_SOURCE"])
def test_unknown_mode_value_stops_startup(variable: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", VALID["DATABASE_URL"])
    monkeypatch.setenv(variable, "something-else")

    with pytest.raises(ConfigError, match=variable):
        create_app()


def test_missing_database_url_stops_startup() -> None:
    with pytest.raises(ConfigError, match="DATABASE_URL"):
        load_settings({})


def test_config_error_does_not_repeat_the_rejected_value() -> None:
    with pytest.raises(ConfigError) as error:
        load_settings({**VALID, "LLM_PROVIDER": "pasted-secret-key"})

    assert "pasted-secret-key" not in str(error.value)


def test_providers_are_fake_by_default() -> None:
    settings = load_settings(VALID)

    assert (settings.llm_provider, settings.product_source) == ("fake", "fake")
