import logging

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app import __version__
from app.core.config import get_settings
from app.db.session import check_database, get_db

router = APIRouter(tags=["health"])
logger = logging.getLogger(__name__)


@router.get("/health")
def health() -> dict:
    settings = get_settings()
    return {"status": "ok", "service": settings.app_name, "version": __version__, "environment": settings.app_env}


@router.get("/health/db")
def database_health(db: Session = Depends(get_db)):
    try:
        check_database(db)
    except SQLAlchemyError:
        logger.exception("Database health check failed")
        return JSONResponse(status_code=503, content={"status": "unavailable", "database": "unreachable"})
    return {"status": "ok", "database": "connected"}


@router.get("/health/ai")
def ai_health() -> dict:
    """Reports whether Gemini is configured. Does not call the API or reveal the key."""
    settings = get_settings()
    return {"configured": bool(settings.gemini_api_key), "model": settings.gemini_model}
