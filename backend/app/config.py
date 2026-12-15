"""Settings from environment variables. A missing or unknown value stops startup."""

import os
from collections.abc import Mapping
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError


class Settings(BaseModel):
    model_config = ConfigDict(frozen=True)

    database_url: str = Field(min_length=1)
    llm_provider: Literal["fake", "claude"] = "fake"
    product_source: Literal["fake", "skinnora"] = "fake"
    # Only the e2e stack turns this on. It adds routes that change stored data.
    enable_test_tools: bool = False


class ConfigError(RuntimeError):
    pass


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    source = os.environ if env is None else env
    values = {
        name: source[name.upper()] for name in Settings.model_fields if name.upper() in source
    }
    try:
        return Settings.model_validate(values)
    except ValidationError as error:
        # Name the variables only: a rejected value could be a pasted secret.
        names = ", ".join(sorted({str(item["loc"][0]).upper() for item in error.errors()}))
        raise ConfigError(f"Missing or unknown value for: {names}. See .env.example.") from None
