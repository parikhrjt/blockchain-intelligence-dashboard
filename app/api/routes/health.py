"""Health check endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import __version__
from app.api.schemas import HealthResponse
from app.core.config import get_settings
from app.db.session import get_db

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check(db: Session = Depends(get_db)) -> HealthResponse:
    settings = get_settings()
    db_ok = False
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    return HealthResponse(
        status="healthy" if db_ok else "degraded",
        version=__version__,
        database="connected" if db_ok else "disconnected",
        scheduler_enabled=settings.scheduler_enabled,
        components={"database": db_ok},
    )
