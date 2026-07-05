"""Seed database with initial data from APIs and mock transactions."""

import sys

from app.core.logging import setup_logging, get_logger
from app.db.session import get_session_factory, init_db
from app.ingestion.pipeline import IngestionPipeline

logger = get_logger(__name__)


def main() -> int:
    setup_logging()
    init_db()
    db = get_session_factory()()
    try:
        pipeline = IngestionPipeline(db)
        result = pipeline.run_full_sync(mock_tx_count=50)
        logger.info("seed_complete", **result)
        print(f"Seed complete: {result}")
        return 0
    except Exception as exc:
        logger.error("seed_failed", error=str(exc))
        print(f"Seed failed: {exc}", file=sys.stderr)
        return 1
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
