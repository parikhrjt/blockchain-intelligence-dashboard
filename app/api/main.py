"""FastAPI application factory and middleware."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import __version__
from app.api.routes import alerts, health, prices, tvl, wallets
from app.api.schemas import IngestRequest, SyncResponse
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.logging import get_logger, setup_logging
from app.db.session import init_db
from app.ingestion.pipeline import IngestionPipeline
from app.scheduler.jobs import start_scheduler, stop_scheduler

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    settings = get_settings()
    logger.info("app_starting", env=settings.app_env, version=__version__)
    try:
        init_db()
        logger.info("database_ready")
    except Exception as exc:
        logger.warning("database_init_deferred", error=str(exc))

    if settings.scheduler_enabled:
        try:
            start_scheduler()
            logger.info("scheduler_started", interval_min=settings.fetch_interval_minutes)
        except Exception as exc:
            logger.warning("scheduler_start_failed", error=str(exc))

    yield

    stop_scheduler()
    logger.info("app_shutdown")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        description=(
            "Public-data blockchain analytics — whale alerts, TVL tracking, DeFi intelligence"
        ),
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router, tags=["Health"])
    app.include_router(prices.router, tags=["Prices"])
    app.include_router(tvl.router, tags=["TVL"])
    app.include_router(wallets.router, tags=["Wallets"])
    app.include_router(alerts.router, tags=["Alerts"])

    @app.post("/sync", response_model=SyncResponse, tags=["Ingestion"])
    async def trigger_sync(body: IngestRequest | None = None):
        """Manually trigger a full data sync cycle."""
        from app.db.session import get_session_factory

        body = body or IngestRequest()
        db = get_session_factory()()
        try:
            pipeline = IngestionPipeline(db)
            result = pipeline.run_full_sync(mock_tx_count=body.mock_tx_count)
            return SyncResponse(status="ok", **result)
        finally:
            db.close()

    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError):
        status = 400 if exc.__class__.__name__ == "ValidationError" else 500
        logger.error("app_error", error=exc.message, details=exc.details, path=request.url.path)
        return JSONResponse(
            status_code=status,
            content={"error": exc.message, "details": exc.details},
        )

    @app.exception_handler(Exception)
    async def generic_error_handler(request: Request, exc: Exception):
        logger.error("unhandled_error", error=str(exc), path=request.url.path)
        return JSONResponse(
            status_code=500,
            content={"error": "Internal server error", "details": None},
        )

    return app


app = create_app()
