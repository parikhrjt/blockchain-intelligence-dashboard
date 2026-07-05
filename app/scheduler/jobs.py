"""Background scheduler for periodic data fetches."""

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.core.config import get_settings
from app.core.logging import get_logger
from app.db.session import get_session_factory
from app.ingestion.pipeline import IngestionPipeline

logger = get_logger(__name__)

_scheduler: BackgroundScheduler | None = None


def _run_sync_job() -> None:
    db = get_session_factory()()
    try:
        pipeline = IngestionPipeline(db)
        result = pipeline.run_full_sync(mock_tx_count=10)
        logger.info("scheduled_sync_complete", **result)
    except Exception as exc:
        logger.error("scheduled_sync_failed", error=str(exc))
    finally:
        db.close()


def start_scheduler() -> BackgroundScheduler:
    global _scheduler
    settings = get_settings()
    if _scheduler is not None:
        return _scheduler

    _scheduler = BackgroundScheduler(daemon=True)
    _scheduler.add_job(
        _run_sync_job,
        trigger=IntervalTrigger(minutes=settings.fetch_interval_minutes),
        id="data_sync",
        replace_existing=True,
    )
    _scheduler.start()
    return _scheduler


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
