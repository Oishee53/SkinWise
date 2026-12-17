"""Application factory. Run with `uvicorn app.main:create_app --factory`."""

from fastapi import Depends, FastAPI

from app.api import auth, health, me, profile, safety, test_tools
from app.api.errors import register_error_handlers
from app.api.security import check_request_origin
from app.config import Settings, load_settings
from app.db import create_db_engine


def create_app(settings: Settings | None = None) -> FastAPI:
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
    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(me.router)
    app.include_router(profile.router)
    app.include_router(safety.router)
    if settings.enable_test_tools:
        app.include_router(test_tools.router)
    return app
