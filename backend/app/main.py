"""FastAPI application entry point. Run with: uvicorn app.main:app --reload"""

import logging

from fastapi import FastAPI

from app.api.router import api_router
from app.core.config import get_settings
from app.core.logging import configure_logging

logger = logging.getLogger("nirnay")


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(title=settings.app_name, version="0.1.0")
    app.include_router(api_router, prefix=settings.api_prefix)

    logger.info("NIRNAY backend started (env=%s)", settings.app_env)
    return app


app = create_app()
