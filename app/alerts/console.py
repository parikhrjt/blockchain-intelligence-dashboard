"""Console alert dispatcher."""

from app.core.logging import get_logger

logger = get_logger(__name__)


def dispatch_console(alert_type: str, severity: str, message: str) -> bool:
    """Log alert to console via structured logging."""
    log_fn = logger.warning if severity in ("high", "critical") else logger.info
    log_fn("alert_dispatched", alert_type=alert_type, severity=severity, message=message)
    return True
