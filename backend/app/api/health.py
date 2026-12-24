"""GET /api/health: is the API up and can it reach its database?"""

import logging
from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError

from app.api.errors import AppError, ErrorBody
from app.config import Settings
from app.db import read_schema_version
from app.services.ports import AgentLlm

logger = logging.getLogger("skinwise")
router = APIRouter(prefix="/api")


class HealthResponse(BaseModel):
    status: Literal["ok"]
    schema_version: str
    llm_provider: Literal["fake", "claude", "groq"]
    product_source: Literal["fake", "skinnora"]
    test_tools: bool
    agent: bool  # this AI can work with tools, so the page can show "Ask"


@router.get("/health", responses={503: {"model": ErrorBody}})
def health(request: Request) -> HealthResponse:
    settings: Settings = request.app.state.settings
    try:
        version = read_schema_version(request.app.state.engine)
    except SQLAlchemyError as error:
        # Type only: the full error text contains the connection address.
        logger.error("database unavailable (%s)", type(error).__name__)
        raise AppError(
            503, "database_unavailable", "SkinWise cannot reach its database.", "Try again soon."
        ) from None
    return HealthResponse(
        status="ok",
        schema_version=version,
        llm_provider=settings.llm_provider,
        product_source=settings.product_source,
        test_tools=settings.enable_test_tools,
        agent=isinstance(request.app.state.llm, AgentLlm),
    )
