"""Application factory. Run with `uvicorn app.main:create_app --factory`."""

import langsmith
from fastapi import Depends, FastAPI

from app.adapters.fake_llm import FakeLlm
from app.adapters.skinnora import SkinnoraFetcher
from app.api import (
    agent,
    auth,
    health,
    me,
    profile,
    reactions,
    routine,
    safety,
    searches,
    test_tools,
)
from app.api.errors import register_error_handlers
from app.api.security import check_request_origin
from app.config import ConfigError, Settings, load_settings
from app.db import create_db_engine
from app.services.live_check import Shop
from app.services.ports import LlmClient


def create_app(settings: Settings | None = None) -> FastAPI:
    # LangChain can send every prompt to the LangSmith website. Never here, whatever .env says.
    langsmith.configure(enabled=False)
    settings = settings or load_settings()
    app = FastAPI(
        title="SkinWise",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        # Runs for every route, so later slices cannot forget it.
        dependencies=[Depends(check_request_origin)],
    )
    app.state.settings = settings
    app.state.engine = create_db_engine(settings.database_url)
    app.state.llm = create_llm(settings)
    app.state.shop = create_shop(settings)
    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(me.router)
    app.include_router(profile.router)
    app.include_router(safety.router)
    app.include_router(routine.router)
    app.include_router(searches.router)
    app.include_router(reactions.router)
    app.include_router(agent.router)
    if settings.enable_test_tools:
        app.include_router(test_tools.router)
    return app


def create_shop(settings: Settings) -> Shop | None:
    """One for the whole app, so all users share one request a second. The samples have none."""
    if settings.product_source != "skinnora":
        return None
    return SkinnoraFetcher(settings.scrape_user_agent, settings.scrape_min_interval_seconds)


def create_llm(settings: Settings) -> LlmClient:
    if settings.llm_provider == "fake":
        return FakeLlm()
    if settings.llm_provider == "groq":
        if not settings.groq_api_key:
            raise ConfigError("Missing or unknown value for: GROQ_API_KEY. See .env.example.")
        from app.adapters.groq_llm import GroqLlm

        return GroqLlm(settings.groq_api_key, settings.groq_model, settings.groq_helper_model)
    if not settings.anthropic_api_key:
        raise ConfigError("Missing or unknown value for: ANTHROPIC_API_KEY. See .env.example.")
    from app.adapters.llm import ClaudeLlm  # the SDK is only loaded when it is used

    return ClaudeLlm(settings.anthropic_api_key, settings.llm_model)
